"""Lector de los XLS del Boletín online: MIVAU (`BOL-XLS`, vivienda) y MITMS (`BOLC-XLS`, construcción). T05d.

Los ficheros son hojas para leer, no tablas: títulos, cabeceras en varias filas, notas al pie y nombres de territorio
sin código (`docs/HALLAZGOS-T05.md`). `read_xls` reconoce cuatro formas y las pasa a la tabla larga del tratamiento
(`periodo`, `nivel`, `codigo`, `territorio`, `bandera` y `valor`, más las columnas propias de cada forma):

- **Ancha** (`read_wide`): una fila por territorio y una columna por periodo. Trimestral ("Año 2026" sobre "1º",
  "2º (**)"), mensual ("2026 por meses" sobre "Ene.") o anual (1991, 1992...). Las columnas de "Variación" no se
  leen. Si el año abarca varias columnas con nombre ("Total", "Principales", "No principales"), salen en `categoria`.
- **Una hoja por trimestre** (`read_quarter_sheets`, fichero 340101d0): la cabecera de dos filas pasa a `residencia`
  y `nacionalidad`.
- **Construcción** (`read_bolc`, hojas `APAREJA_*` del MITMS): una fila por año y por mes, del más reciente al más
  antiguo, y columnas sin nombre: `columna` lleva la letra de Excel (E, F...).
- **Municipios** (`read_municipal_sheets`, fichero 35103500): una hoja por trimestre con provincia, municipio y las
  columnas de valor tasado y de número de tasaciones.

"n.r" (dato no representativo), "-" y las celdas vacías no son dato. `bandera` vale "p" en los datos que el
fichero marca como provisionales ("2º (**)", "(**) Segundo trimestre de 2026"). "Ceuta y Melilla" junta dos
ciudades y no tiene código: sus filas se quitan y se dicen.
"""
from __future__ import annotations

import io
import re
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

import pandas as pd

from src.data.ine import NATIONAL_CODE, NATIONAL_NAME, Names, fold
from src.data.mivau import COMBINED, SINGLE_PROVINCE, PlaceIndex, complete_single_province, is_national, place_key

Rows = list[list[object]]
MISSING_TEXT = {"", "n.r", "n.r.", "nr", "-", "--", "..", "...", "nd", "n.d.", "(*)"}
MONTHS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9, "oct": 10,
          "nov": 11, "dic": 12}
ORDINALS = {"primer": "1", "segundo": "2", "tercer": "3", "cuarto": "4"}
YEAR_LABEL = re.compile(r"^ano (\d{4})(\s*\(\*+\))?$")
MONTHLY_LABEL = re.compile(r"^(\d{4}) por meses(\s*\(\*+\))?$")
NOTE_MARK = re.compile(r"\s*\(\*+\)\s*")
QUARTER_LABEL = re.compile(r"^([1-4])\s*[oº°]")
QUARTER_SHEET = re.compile(r"^([1-4])t\s*(\d{4})$")
MUNICIPAL_SHEET = re.compile(r"^t([1-4])a(\d{4})$")
QUARTER_TITLE = re.compile(r"(primer|segundo|tercer|cuarto) trimestre de (\d{4})")
LABEL_COLUMN = 1  # columna B
OUTPUT = ["periodo", "nivel", "codigo", "territorio", "bandera", "valor"]


# --- Celdas -------------------------------------------------------------------------------------

def text(cell: object) -> str:
    if cell is None or (isinstance(cell, float) and cell != cell):
        return ""
    if isinstance(cell, float) and cell.is_integer():
        return str(int(cell))
    return " ".join(str(cell).split())


def value(cell: object) -> float | None:
    """Número de una celda. Vacío, "n.r" o "-": None. Otro texto hace fallar la lectura."""
    if isinstance(cell, bool):
        raise ValueError(f"Celda que no es un número: {cell!r}")
    if isinstance(cell, (int, float)):
        return None if cell != cell else float(cell)
    label = text(cell)
    if fold(label) in MISSING_TEXT:
        return None
    try:
        return float(label.replace(",", "."))
    except ValueError:
        raise ValueError(f"Celda que no es un número: {label!r}") from None


def year_of(cell: object) -> int | None:
    """Año de una celda (2025 o "2025 (*)"), o None."""
    if isinstance(cell, (int, float)) and not isinstance(cell, bool):
        return int(cell) if float(cell).is_integer() and 1900 <= cell <= 2100 else None
    label = NOTE_MARK.sub("", text(cell)).strip()
    return int(label) if re.fullmatch(r"(19|20)\d\d", label) else None


def letter(index: int) -> str:
    """Letra de columna de Excel para un índice que empieza en 0."""
    name, index = "", index + 1
    while index:
        index, rest = divmod(index - 1, 26)
        name = chr(65 + rest) + name
    return name


def cell(rows: Rows, row: int, column: int) -> object:
    return rows[row][column] if row < len(rows) and column < len(rows[row]) else ""


def open_book(path: Path) -> list[tuple[str, Rows]]:
    """Hojas de un XLS o un XLSX (el MIVAU sirve XLSX con extensión .xls): (nombre, filas de celdas)."""
    content = path.read_bytes()
    if content.startswith(b"PK\x03\x04"):
        from openpyxl import load_workbook

        book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        sheets = [(ws.title, [list(row) for row in ws.iter_rows(values_only=True)]) for ws in book.worksheets]
        book.close()
        return sheets
    import xlrd

    book = xlrd.open_workbook(file_contents=content, on_demand=True)
    return [(sheet.name, [sheet.row_values(i) for i in range(sheet.nrows)]) for sheet in book.sheets()]


# --- Territorios --------------------------------------------------------------------------------

def place(label: str, index: PlaceIndex) -> tuple[str, str, str] | None:
    """(nivel, código, nombre) de una etiqueta del Boletín. Una comunidad de una sola provincia sale como
    comunidad ("Cantabria"); `complete_single_province` la copia a provincia. None si G01 no la conoce."""
    if is_national(label):
        return "nacional", NATIONAL_CODE, NATIONAL_NAME
    for level in ("ccaa", "provincia"):
        found = index.find(level, label)
        if found:
            return level, *found
    return None


def add_places(records: list[dict], index: PlaceIndex, name: str, drop_uncoded: bool,
               columns: Iterable[str] = ()) -> pd.DataFrame:
    """Tabla con `nivel`, `codigo` y `territorio`. "Ceuta y Melilla" se quita siempre; otra etiqueta sin código
    hace fallar la lectura, salvo con `drop_uncoded`. `attrs`: `sin_codigo` y `comprobaciones`."""
    columns = list(columns)
    data = pd.DataFrame(records, columns=["etiqueta", *columns, "periodo", "bandera", "valor"])
    labels = {label: place(label, index) for label in data["etiqueta"].unique()}
    unknown = sorted(label for label, found in labels.items() if found is None and place_key(label) not in COMBINED)
    if unknown and not drop_uncoded:
        raise ValueError(f"{name}: territorios sin código en G01: {unknown}")
    missing = [label for label, found in labels.items() if found is None]
    counts = data["etiqueta"].value_counts()
    dropped = [f"{label} ({counts[label]} filas)" for label in sorted(missing)]
    data = data[~data["etiqueta"].isin(missing)]
    places = pd.DataFrame([labels[label] for label in data["etiqueta"]], index=data.index,
                          columns=["nivel", "codigo", "territorio"])
    data = pd.concat([data.drop(columns="etiqueta"), places], axis=1)[[*columns, *OUTPUT]]
    key = ["periodo", "nivel", "codigo", *columns]
    repeated = data[data.duplicated(key, keep=False)]
    if not repeated.empty:
        spread = repeated.groupby(key)["valor"].agg(lambda v: v.max() - v.min())
        if (spread.abs() > 1e-9).any():
            raise ValueError(f"{name}: un territorio sale dos veces con valores distintos: {spread[spread > 0].index[0]}")
        data = data.drop_duplicates(key)
    data, copied = complete_single_province(data.reset_index(drop=True), columns, index)
    checks = [f"{copied} filas de comunidades de una sola provincia copiadas al otro nivel."] if copied else []
    data.attrs["sin_codigo"] = dropped
    data.attrs["comprobaciones"] = checks
    return data


# --- Hoja ancha ---------------------------------------------------------------------------------

def first_data_row(rows: Rows) -> int:
    for number, row in enumerate(rows):
        if is_national(text(cell(rows, number, LABEL_COLUMN))):
            return number
    raise ValueError("No hay fila TOTAL NACIONAL en la columna B")


def header_row(rows: Rows, start: int) -> tuple[int, str]:
    """Fila de los años (la más cercana encima de los datos) y su tipo: trimestral, mensual o anual."""
    for number in range(start - 1, -1, -1):
        labels = [fold(text(c)) for c in rows[number][LABEL_COLUMN + 1:]]
        if any(YEAR_LABEL.match(label) for label in labels):
            return number, "T"
        if any(MONTHLY_LABEL.match(label) for label in labels):
            return number, "M"
        if sum(year_of(c) is not None for c in rows[number][LABEL_COLUMN + 1:]) >= 2:
            return number, "A"
    raise ValueError("No hay fila de años encima de los datos")


def column_years(row: list[object], kind: str) -> tuple[dict[int, tuple[int, str]], set[int]]:
    """(año, bandera) de cada columna: el de su celda o el de la última celda de año a su izquierda; "p" si el año
    lleva "(*)". Un texto que no es un año ("Variación") corta: devuelve también esas columnas, que no se leen."""
    years: dict[int, tuple[int, str]] = {}
    cut: set[int] = set()
    current = None
    for column in range(LABEL_COLUMN + 1, len(row)):
        label = fold(text(row[column]))
        found = None
        if kind == "T" and (match := YEAR_LABEL.match(label)):
            found = int(match[1])
        elif kind == "M" and (match := MONTHLY_LABEL.match(label)):
            found = int(match[1])
        elif kind == "A":
            found = year_of(row[column])
        if found is not None:
            current = (found, "p" if "(*" in label else "")
        elif label:
            current = None  # "Variación" u otro texto: lo que sigue no es un periodo
            cut.add(column)
        if current is not None:
            years[column] = current
        elif cut:
            cut.add(column)
    return years, cut


def sub_labels(rows: Rows, first: int, last: int, columns: Iterable[int]) -> dict[int, str]:
    """Texto de las filas de cabecera entre los años y los datos, por columna ("1º", "Ene.", "No principales")."""
    labels = {}
    for column in columns:
        parts = [text(cell(rows, number, column)) for number in range(first, last)]
        labels[column] = " ".join(p for p in parts if p and fold(p) != "(trimestre)")
    return labels


def column_period(year: int, kind: str, label: str, year_flag: str = "") -> tuple[str, str, str]:
    """(periodo, categoría, bandera) de una columna de una hoja ancha."""
    flag = "p" if "(*" in label or year_flag else ""
    if kind == "T":
        match = QUARTER_LABEL.match(fold(label))
        if not match:
            raise ValueError(f"Columna de {year} sin trimestre: {label!r}")
        return f"{year}T{match[1]}", "", flag
    if kind == "M":
        month = MONTHS.get(fold(label)[:3])
        if not month:
            raise ValueError(f"Columna de {year} sin mes: {label!r}")
        return f"{year}M{month:02d}", "", flag
    return str(year), NOTE_MARK.sub(" ", label).strip(), flag


def read_wide(rows: Rows) -> tuple[list[dict], bool]:
    """Filas (etiqueta, periodo, categoría, bandera, valor) de una hoja ancha y si trae categorías."""
    start = first_data_row(rows)
    header, kind = header_row(rows, start)
    years, cut = column_years(rows[header], kind)
    labels = sub_labels(rows, header + 1, start, years)
    columns = {column: column_period(year, kind, labels[column], flag) for column, (year, flag) in years.items()}
    has_category = any(category for _, category, _ in columns.values())
    records = []
    for number in range(start, len(rows)):
        label = text(cell(rows, number, LABEL_COLUMN))
        if not label:
            continue
        unread = [letter(c) for c in range(LABEL_COLUMN + 1, len(rows[number]))
                  if c not in columns and c not in cut and value(rows[number][c]) is not None]
        if unread:
            raise ValueError(f"fila {number + 1} ({label}): números en columnas sin periodo: {unread}")
        for column, (period, category, flag) in columns.items():
            try:
                found = value(cell(rows, number, column))
            except ValueError as exc:
                raise ValueError(f"fila {number + 1} ({label}), columna {letter(column)}: {exc}") from None
            if found is not None:
                records.append({"etiqueta": label, "categoria": category, "periodo": period, "bandera": flag,
                                "valor": found})
    return records, has_category


# --- Una hoja por trimestre (340101d0) ----------------------------------------------------------

def sheet_quarter(name: str, rows: Rows) -> tuple[str, str]:
    """Periodo de la hoja ("1t 2007" -> 2007T1), comprobado con el título, y su bandera: "p" si el título lleva
    "(*)" o "(**)" delante ("(**) Segundo trimestre de 2026")."""
    match = QUARTER_SHEET.match(fold(name))
    if not match:
        raise ValueError(f"Hoja que no es un trimestre: {name!r}")
    period = f"{match[2]}T{match[1]}"
    for row in rows[:20]:
        for found in row:
            label = text(found)
            title = QUARTER_TITLE.search(fold(label))
            if title:
                if f"{title[2]}T{ORDINALS[title[1]]}" != period:
                    raise ValueError(f"La hoja {name!r} dice {label!r}")
                return period, "p" if label.startswith("(*") else ""
    raise ValueError(f"La hoja {name!r} no dice su trimestre")


def read_quarter_sheets(sheets: list[tuple[str, Rows]]) -> list[dict]:
    """Filas (etiqueta, residencia, nacionalidad, periodo, bandera, valor) de 340101d0: una hoja por trimestre."""
    records = []
    for name, rows in sheets:
        period, flag = sheet_quarter(name, rows)
        start = first_data_row(rows)
        group_row = next((n for n in range(start - 1, -1, -1)
                          if any(text(c) == "TOTAL" for c in rows[n][LABEL_COLUMN + 1:])), None)
        if group_row is None:
            raise ValueError(f"La hoja {name!r} no tiene la cabecera TOTAL")
        groups, current = {}, ""
        for column in range(LABEL_COLUMN + 1, len(rows[group_row])):
            label = text(rows[group_row][column])
            current = label or current
            if current:
                groups[column] = "Total" if current == "TOTAL" else current
        subs = sub_labels(rows, group_row + 1, start, groups)
        for number in range(start, len(rows)):
            label = text(cell(rows, number, LABEL_COLUMN))
            if not label:
                continue
            for column, group in groups.items():
                found = value(cell(rows, number, column))
                if found is not None:
                    records.append({"etiqueta": label, "residencia": group, "nacionalidad": subs[column] or "Total",
                                    "periodo": period, "bandera": flag, "valor": found})
    return records


# --- Construcción (MITMS, hojas APAREJA) --------------------------------------------------------

def read_bolc(rows: Rows) -> list[dict]:
    """Filas (columna, periodo, valor) de una hoja APAREJA del MITMS: total nacional, años y meses.

    Los meses van del más reciente al más antiguo y el año solo sale en el primer mes de cada año; cada mes debe ser
    el anterior al de la fila de encima. Las columnas de valor empiezan a la derecha de la de los meses.
    """
    if not any(is_national(text(c)) for row in rows[:8] for c in row):
        raise ValueError("La hoja no dice TOTAL NACIONAL en su título")
    width = max(len(row) for row in rows)
    month_counts = [sum(fold(text(cell(rows, n, c)))[:3] in MONTHS and len(text(cell(rows, n, c))) <= 5
                        for n in range(len(rows))) for c in range(width)]
    month_column = max(range(width), key=month_counts.__getitem__)
    year_counts = [sum(year_of(cell(rows, n, c)) is not None for n in range(len(rows))) for c in range(month_column)]
    if not year_counts or max(year_counts) == 0:
        raise ValueError("La hoja no tiene columna de años")
    year_column = max(range(month_column), key=year_counts.__getitem__)
    records, year, previous = [], None, None
    for number, row in enumerate(rows):
        own_year = year_of(cell(rows, number, year_column))
        month_label = fold(text(cell(rows, number, month_column)))
        values = {letter(c): value(cell(rows, number, c)) for c in range(month_column + 1, width)}
        if not any(v is not None for v in values.values()):
            continue
        if month_label:
            month = MONTHS.get(month_label[:3])
            if month is None:
                raise ValueError(f"Fila {number + 1}: mes desconocido {month_label!r}")
            year = own_year or year
            if year is None:
                raise ValueError(f"Fila {number + 1}: mes sin año")
            current = year * 12 + month - 1
            if previous is not None and current != previous - 1:
                raise ValueError(f"Fila {number + 1}: el mes no sigue al de la fila de encima")
            previous, period = current, f"{year}M{month:02d}"
        elif own_year is not None:
            period = str(own_year)
        else:
            raise ValueError(f"Fila {number + 1}: datos sin año ni mes")
        records += [{"etiqueta": "TOTAL NACIONAL", "columna": column, "periodo": period, "bandera": "", "valor": found}
                    for column, found in values.items() if found is not None]
    return records


# --- Entrada ------------------------------------------------------------------------------------

def layout(sheets: list[tuple[str, Rows]]) -> str:
    names = [fold(name.strip()) for name, _ in sheets]
    if all(QUARTER_SHEET.match(name) for name in names):
        return "trimestres"
    if all(MUNICIPAL_SHEET.match(name) for name in names):
        return "municipios"
    if len(names) == 1 and names[0].startswith("apareja"):
        return "construccion"
    return "ancha"


def read_xls(
    path: Path,
    keep: Mapping[str, tuple[str, ...]] | None = None,
    names: Names | None = None,
    drop_uncoded: bool = False,
    municipalities: Sequence[Path] = (),
) -> pd.DataFrame:
    """Tabla larga de un XLS del Boletín online. `keep` filtra por las columnas de la forma (`categoria`,
    `residencia`, `nacionalidad`, `columna`, `medida`, `antiguedad`). `municipalities` son los CSV del INE con los
    códigos de municipio (`MUNICIPALITY_SOURCES`), que solo usa la forma de municipios.
    `attrs`: `sin_codigo`, `comprobaciones` y `detalle` (forma y hojas)."""
    if names is None:
        raise ValueError(f"{path.name}: los territorios del Boletín necesitan G01")
    sheets = open_book(path)
    kind = layout(sheets)
    index = PlaceIndex(names)
    if kind == "municipios":
        if not municipalities or not all(town.exists() for town in municipalities):
            raise ValueError(f"{path.name}: los municipios necesitan las tablas {', '.join(MUNICIPALITY_SOURCES)} del INE")
        data = read_municipal_sheets(sheets, index, municipality_list(municipalities), path.name, drop_uncoded)
        columns = ["medida", "antiguedad"]
    else:
        if kind == "trimestres":
            records, columns = read_quarter_sheets(sheets), ["residencia", "nacionalidad"]
        elif kind == "construccion":
            records, columns = read_bolc(sheets[0][1]), ["columna"]
        else:
            records, has_category = [], False
            for name, rows in sheets:
                try:
                    found, category = read_wide(rows)
                except ValueError as exc:
                    raise ValueError(f"{path.name}, hoja {name!r}: {exc}") from None
                records += found
                has_category |= category
            columns = ["categoria"] if has_category else []
        data = add_places(records, index, path.name, drop_uncoded, columns)
    for column, values in (keep or {}).items():
        if column not in data.columns:
            raise ValueError(f"{path.name}: `keep` nombra {column!r}, que no sale de la hoja. Columnas: {columns}")
        absent = sorted(set(values) - set(data[column]))
        if absent:
            raise ValueError(f"{path.name}: valores de {column!r} que no están en el fichero: {absent}")
        data = data[data[column].isin(values)]
    data.attrs["detalle"] = {"forma": kind, "hojas": len(sheets)}
    return data.reset_index(drop=True)


# --- Municipios (35103500) ----------------------------------------------------------------------

# Tablas del INE con código y nombre de municipio: el Censo 2021 (59531: 3.139 municipios y 46 "Resto de") y el
# alquiler (59060, IPVA).
# Se juntan con todos sus nombres: la 59531 escribe "Castelló de la Plana" y la 59060, "Castelló de la Plana/Castellón
# de la Plana". Los "Resto de <provincia>" (código acabado en 999) no son municipios.
MUNICIPALITY_SOURCES = ("ine_59531", "ine_59060")
MUNICIPALITY_COLUMNS = ("Municipios", "Municipio")
ARTICLES = ("el", "la", "los", "las", "l", "o", "a", "os", "as", "es", "els", "les", "sa", "ses", "s")
# Municipio del Boletín (clave de `name_keys`) -> código del INE, cuando las claves no bastan.
MUNICIPALITY_ALIASES = {
    "santa eulalia del rio": "07054",  # Santa Eulària des Riu
    "palma de mallorca": "07040",  # Palma
    "mahon": "07032",  # Maó
    "vitoria": "01059",  # Vitoria-Gasteiz
    "san cristobal laguna": "38023",  # San Cristóbal de La Laguna
    "santa coloma gramanet": "08245",  # Santa Coloma de Gramenet
}
GROUPS = {"valor": "Valor tasado", "tasaciones": "Número de tasaciones"}
AGES = (("hasta", "Hasta 5 años"), ("mas de", "Más de 5 años"), ("total", "Total"))


def municipality_list(paths: Sequence[Path]) -> pd.DataFrame:
    """Códigos y nombres de municipio del INE (columna "Municipios" o "Municipio": "01001 Alegría-Dulantzi"). Un
    código sale una vez por cada nombre distinto; el primero es el que se guarda."""
    frames = []
    for path in paths:
        header = pd.read_csv(path, sep=";", dtype=str, nrows=0, encoding="utf-8-sig").columns
        column = next((name for name in MUNICIPALITY_COLUMNS if name in header), None)
        if column is None:
            raise ValueError(f"{path.name}: sin columna de municipios ({' o '.join(MUNICIPALITY_COLUMNS)})")
        labels = pd.read_csv(path, sep=";", dtype=str, keep_default_na=False, encoding="utf-8-sig", usecols=[column])
        found = labels[column].drop_duplicates().str.extract(r"^(\d{5})\s+(\S.*)$").dropna()
        frames.append(found[~found[0].str.endswith("999")])
    found = pd.concat(frames, ignore_index=True).drop_duplicates()
    found.columns = ["codigo", "territorio"]
    found = found.reset_index(drop=True)
    seen: set[str] = set()
    counts = []
    for path, frame in zip(paths, frames):
        codes = set(frame[0]) - seen
        counts.append(f"{len(codes)} de {path.stem}")
        seen |= codes
    found.attrs["listas"] = counts
    return found


def name_keys(name: str) -> set[str]:
    """Formas de comparar un nombre de municipio: cada parte de un nombre bilingüe ("Elche/Elx"), sin tildes, con
    el artículo delante o sin él ("Ejido (El)" y "Ejido, El" dan "el ejido" y "ejido"), y sin guiones."""
    keys = set()
    for part in name.split("/"):
        key = place_key(part)
        key = " ".join(re.sub(r"[-'’]", " ", key).split())
        match = re.match(rf"^(.*?), ({'|'.join(ARTICLES)})$", key)
        if match:
            keys |= {f"{match[2]} {match[1]}", match[1]}
            continue
        keys.add(key)
        words = key.split(" ", 1)
        if len(words) == 2 and words[0] in ARTICLES:
            keys.add(words[1])
    return {key for key in keys if key}


class MunicipalityIndex:
    """Busca un municipio del Boletín en la lista del INE, dentro de su provincia si se conoce."""

    def __init__(self, municipalities: pd.DataFrame) -> None:
        self.by_key: dict[str, set[str]] = {}
        self.names: dict[str, str] = {}
        for code, name in municipalities[["codigo", "territorio"]].itertuples(index=False, name=None):
            self.names.setdefault(code, name)
            for key in name_keys(name):
                self.by_key.setdefault(key, set()).add(code)

    def find(self, label: str, province: str | None) -> tuple[str, str] | None:
        """(código, nombre) del municipio en su provincia, o en toda España si su nombre es único (la provincia
        de la fila de encima puede no ser la suya: el Boletín la escribe en un municipio que no es el primero)."""
        keys = name_keys(label)
        alias = next((MUNICIPALITY_ALIASES[k] for k in keys if k in MUNICIPALITY_ALIASES), None)
        if alias in self.names:
            return alias, self.names[alias]
        found = {code for key in keys for code in self.by_key.get(key, set())}
        inside = {code for code in found if code[:2] == province} if province else found
        chosen = inside if inside else found
        return (code := chosen.pop(), self.names[code]) if len(chosen) == 1 else None

    def hint(self, label: str, province: str | None) -> str:
        """Para las comprobaciones: municipios de la lista con el nombre o sus primeras letras, en la provincia."""
        keys = name_keys(label)
        found = {code for key in keys for code in self.by_key.get(key, set())}
        if not found:
            stem = min(keys, key=len)[:5] if keys else ""
            found = {code for code, name in self.names.items() if (not province or code[:2] == province)
                     and stem and any(stem in key for key in name_keys(name))}
        listed = "; ".join(f"{code} {self.names[code]}" for code in sorted(found)[:4])
        return f"candidatos: {listed}" if listed else "sin candidatos"


def province_code(label: str, index: PlaceIndex) -> str | None:
    found = index.find("provincia", label)
    if found:
        return found[0]
    ccaa = index.find("ccaa", label)
    return SINGLE_PROVINCE.get(ccaa[0]) if ccaa else None


def municipal_columns(rows: Rows, header: int, start: int) -> dict[int, tuple[str, str]]:
    """(medida, antigüedad) de cada columna de valores: la medida de la fila de "Municipio", la antigüedad de las de
    debajo ("Hasta cinco años de antigüedad"). Hasta 2009 solo hay total."""
    columns, current = {}, ""
    width = max(len(rows[n]) for n in range(header, start))
    subs = sub_labels(rows, header + 1, start, range(width))
    for column in range(width):
        label = fold(text(cell(rows, header, column)))
        if label in ("provincia", "municipio"):
            continue
        group = next((name for key, name in GROUPS.items() if key in label), None)
        if label:
            current = group or ""
        if not current:
            continue
        sub = fold(subs[column])
        age = next((name for key, name in AGES if key in sub), None)
        if age:
            columns[column] = (current, age)
    return columns


def read_municipal_sheets(sheets: list[tuple[str, Rows]], index: PlaceIndex, municipalities: pd.DataFrame,
                          name: str, drop_uncoded: bool = False) -> pd.DataFrame:
    """Valor tasado y número de tasaciones por municipio: una hoja por trimestre ("T1A2005"). La provincia solo sale
    en el primer municipio de cada una. El código es el del INE (`municipality_list`)."""
    towns = MunicipalityIndex(municipalities)
    records, unknown, odd, moved = [], {}, [], set()
    for sheet, rows in sheets:
        match = MUNICIPAL_SHEET.match(fold(sheet.strip()))
        period = f"{match[2]}T{match[1]}"
        header = next((n for n, row in enumerate(rows) if [fold(text(c)) for c in row[1:3]] == ["provincia", "municipio"]),
                      None)
        if header is None:
            raise ValueError(f"{name}, hoja {sheet!r}: sin cabecera Provincia y Municipio")
        title = next((text(c) for row in rows[:header] for c in row if QUARTER_TITLE.search(fold(text(c)))), "")
        found = QUARTER_TITLE.search(fold(title))
        if not found or f"{found[2]}T{ORDINALS[found[1]]}" != period:
            raise ValueError(f"{name}, hoja {sheet!r}: el título dice {title!r}")
        start = next(n for n in range(header + 1, len(rows)) if text(cell(rows, n, 2)))
        columns = municipal_columns(rows, header, start)
        if not columns:
            raise ValueError(f"{name}, hoja {sheet!r}: sin columnas de valor")
        province_label = ""
        for number in range(start, len(rows)):
            province_label = text(cell(rows, number, 1)) or province_label
            town = text(cell(rows, number, 2))
            if not town:
                continue
            province = province_code(province_label, index)
            place = towns.find(town, province)
            if place is None:
                label = f"{town} ({province_label}; {towns.hint(town, province)})"
                unknown[label] = unknown.get(label, 0) + 1
                continue
            if province and place[0][:2] != province:
                moved.add(f"{town} ({place[0]}, bajo {province_label})")
            for column, (measure, age) in columns.items():
                try:
                    found_value = value(cell(rows, number, column))
                except ValueError:  # "." o "º" sueltos en una celda de valor: sin dato, y se dice
                    odd.append(f"{sheet.strip()}!{letter(column)}{number + 1} = {text(cell(rows, number, column))!r}")
                    continue
                if found_value is not None:
                    records.append((measure, age, period, "municipio", *place, "", found_value))
    dropped = [f"{label} ({count} filas)" for label, count in sorted(unknown.items())]
    if dropped and not drop_uncoded:
        raise ValueError(f"{name}: municipios sin código del INE: {'; '.join(dropped)}")
    data = pd.DataFrame(records, columns=["medida", "antiguedad", *OUTPUT])
    key = ["periodo", "codigo", "medida", "antiguedad"]
    if data.duplicated(key).any():
        first = data[data.duplicated(key, keep=False)].iloc[0]
        raise ValueError(f"{name}: el municipio {first['territorio']} sale dos veces en {first['periodo']}")
    data.attrs["sin_codigo"] = dropped
    data.attrs["comprobaciones"] = [f"{data['codigo'].nunique()} municipios con código del INE (lista: "
                                    f"{', '.join(municipalities.attrs.get('listas', []))})."]
    if moved:
        data.attrs["comprobaciones"].append(f"{len(moved)} municipios bajo la provincia de otro, buscados en toda "
                                            f"España por su nombre: {'; '.join(sorted(moved))}.")
    if odd:
        data.attrs["comprobaciones"].append(f"{len(odd)} celdas de valor con un texto que no es un número, leídas "
                                            f"como vacías: {'; '.join(odd[:10])}{' …' if len(odd) > 10 else ''}.")
    return data
