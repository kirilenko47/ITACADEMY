"""Lector de los CSV del INE (T05b).

Los ficheros `csv_bdsc` de INEbase (jaxiT3 y tpx) traen una línea de cabecera, columnas de dimensión, la
columna `Periodo` y el valor en la última columna (`Total`), con punto de miles y coma decimal
(`docs/DATASETS.md`, sección 2; `docs/HALLAZGOS-T05.md`). `read_table` los pasa a una tabla larga:

- una columna por dimensión, con el nombre y las etiquetas del INE;
- `periodo`: etiqueta del INE normalizada (`2026T2`, `2026M08`, `2025`; las fechas puntuales,
  como "1 de julio de 2026", pasan a `2026-07-01`);
- `nivel`, `codigo` y `territorio` en lugar de las columnas geográficas (España tiene el código `00`). Una columna
  puede mezclar comunidades y provincias con el mismo código ("01 Andalucía" y "01 Araba/Álava" en la 59524, T05f):
  el nombre de G01 dice el nivel;
- `valor`, numérico. Las celdas vacías (el INE publica vacío el periodo siguiente) se quitan.

Lee también la relación de municipios (G01, T05e) y los microdatos del fichero de personas del Censo 2021 (D08, T05g):
`read_census_microdata` cuenta las personas de la muestra por las columnas que se pidan.
"""
from __future__ import annotations

import re
import unicodedata
import zipfile
from collections.abc import Iterable, Mapping
from datetime import date
from pathlib import Path

import pandas as pd

NATIONAL_CODE = "00"
NATIONAL_NAME = "España"
LEVELS = ("nacional", "ccaa", "provincia", "isla", "municipio", "distrito")
# Columna con comunidades y provincias juntas: su nivel sale de cada etiqueta (`resolve_mixed`).
MIXED = "ccaa o provincia"
# Columnas geográficas por su nombre, sin tildes ni mayúsculas: el INE no escribe igual el mismo nombre.
GEO_COLUMNS = {
    "total nacional": "nacional",
    "nacional": "nacional",
    "comunidades y ciudades autonomas": "ccaa",
    "comunidades autonomas": "ccaa",
    "comunidad autonoma y provincia": MIXED,
    "provincias": "provincia",
    "islas": "isla",
    "municipios": "municipio",
    "municipio": "municipio",
    "distritos": "distrito",
}
NATIONAL_LABELS = {"total nacional", "nacional", "total"}
MISSING = {"", '""', ".", "..", "...", "-", "_"}
CODED = re.compile(r"^(\d{2,7})\s+(\S.*)$")
# Punto de miles en grupos de tres y coma decimal: "1.5" y "0.123" no son números del INE (no deben leerse
# como 15 y 123). Un número con punto de miles no empieza por 0.
SPANISH_NUMBER = r"-?([1-9]\d{0,2}(\.\d{3})+|\d+)(,\d+)?"
MONTHS = {
    name: number
    for number, name in enumerate(
        ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
        start=1,
    )
}
MONTH_NAMES = {number: name for name, number in MONTHS.items()}
PERIODS = (
    (re.compile(r"^(\d{4})T([1-4])$"), "T"),
    (re.compile(r"^(\d{4})M(0[1-9]|1[0-2])$"), "M"),
    (re.compile(r"^(\d{4})S([12])$"), "S"),
    (re.compile(r"^(\d{4})$"), "A"),
    (re.compile(r"^(\d{4})-(\d{2})-(\d{2})$"), "F"),
)
DAY = re.compile(r"^(\d{1,2}) de ([a-z]+) de (\d{4})$")
CHUNK_ROWS = 500_000

# Nombre sin código de una CCAA o provincia -> (código, nombre). Lo da la tabla G01 (`g01_names`).
Names = Mapping[tuple[str, str], tuple[str, str]]


def fold(text: str) -> str:
    """Minúsculas, sin tildes y con un solo espacio: para comparar nombres del INE."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return " ".join(plain.lower().split())


# --- Números y periodos -------------------------------------------------------------------------

def parse_numbers(values: pd.Series) -> pd.Series:
    """Cifras con punto de miles y coma decimal ("19.874.860", "111,095"). Vacío: NaN.

    Falla si una celda no vacía no es un número: un cambio de formato no debe pasar en silencio.
    """
    text = values.astype(str).str.strip()
    missing = text.isin(MISSING)
    bad = ~missing & ~text.str.fullmatch(SPANISH_NUMBER)
    if bad.any():
        examples = sorted(set(text[bad]))[:5]
        raise ValueError(f"{int(bad.sum())} celdas no son números del INE: {examples}")
    clean = text.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(clean.where(~missing)).astype("float64")


def normalize_period(label: str) -> str:
    """Etiqueta de periodo del INE normalizada. Las fechas puntuales pasan a AAAA-MM-DD."""
    text = " ".join(str(label).split())
    for pattern, _ in PERIODS:
        if pattern.match(text):
            return text
    match = DAY.match(fold(text))
    if match and match[2] in MONTHS:
        return date(int(match[3]), MONTHS[match[2]], int(match[1])).isoformat()
    raise ValueError(f"Periodo con un formato desconocido: {label!r}")


def frequency(period: str) -> str:
    """T trimestral, M mensual, S semestral, A anual y F fecha puntual."""
    for pattern, kind in PERIODS:
        if pattern.match(period):
            return kind
    raise ValueError(f"Periodo sin normalizar: {period!r}")


def period_start(period: str) -> date:
    """Primer día del periodo; la fecha misma si es una fecha puntual."""
    kind = frequency(period)
    year = int(period[:4])
    if kind == "T":
        return date(year, 3 * int(period[5]) - 2, 1)
    if kind == "M":
        return date(year, int(period[5:7]), 1)
    if kind == "S":
        return date(year, 6 * int(period[5]) - 5, 1)
    if kind == "A":
        return date(year, 1, 1)
    return date.fromisoformat(period)


def period_sort_key(period: str) -> tuple[date, str]:
    return period_start(period), frequency(period)


def spanish_period(period: str) -> str:
    """Periodo para leer en la app: "2T 2026", "agosto de 2026", "1S 2026", "2025", "1 de julio de 2026"."""
    kind = frequency(period)
    if kind == "T":
        return f"{period[5]}T {period[:4]}"
    if kind == "M":
        return f"{MONTH_NAMES[int(period[5:7])]} de {period[:4]}"
    if kind == "S":
        return f"{period[5]}S {period[:4]}"
    if kind == "A":
        return period
    day = date.fromisoformat(period)
    return f"{day.day} de {MONTH_NAMES[day.month]} de {day.year}"


# --- Territorio ---------------------------------------------------------------------------------

def geo_level(column: str) -> str | None:
    return GEO_COLUMNS.get(fold(column))


class UncodedPlace(ValueError):
    """Etiqueta geográfica sin código que G01 tampoco resuelve ("Resto Cantabria" en la tabla 59060)."""


def squeeze(text: str) -> str:
    """Quita los espacios de los extremos y deja uno entre palabras: la 76127 escribe "Clases  ECOICOP ver.2"."""
    return " ".join(text.split())


def resolve_place(level: str, label: str, names: Names | None) -> tuple[str, str, str]:
    """(nivel, código, nombre) de una etiqueta geográfica del INE ("08 Barcelona", "Andalucía", "Total Nacional")."""
    if fold(label) in NATIONAL_LABELS:
        return "nacional", NATIONAL_CODE, NATIONAL_NAME
    match = CODED.match(label.strip())
    if match:
        code, name = match[1], match[2].strip()
        if names is not None and level in ("ccaa", "provincia"):
            known = {value[0]: value[1] for key, value in names.items() if key[0] == level}
            if code not in known:
                raise ValueError(f"Código de {level} que no está en G01: {label!r}")
            name = known[code]
        return level, code, name
    if names is not None and (level, fold(label)) in names:
        code, name = names[(level, fold(label))]
        return level, code, name
    raise UncodedPlace(f"{level} sin código y sin equivalencia en G01: {label!r}")


def bare(name: str) -> str:
    """Solo letras y cifras, sin tildes ni mayúsculas: "Castilla-La Mancha" y "Castilla - La Mancha" son el mismo."""
    return re.sub(r"[^a-z0-9]", "", fold(name))


def resolve_mixed(label: str, names: Names | None) -> tuple[str, str, str]:
    """(nivel, código, nombre) de una etiqueta de una columna con comunidades y provincias ("04 Balears, Illes").

    El código no basta: la CCAA 04 es Illes Balears y la provincia 04, Almería. Vale el nivel en que G01 da ese código
    con ese nombre (sin contar espacios ni signos). Un nombre que G01 no tiene hace fallar la lectura: elegir el nivel
    por el código podría convertir una comunidad en la provincia del mismo número.
    """
    match = CODED.match(label.strip())
    if names is None or not match:
        raise UncodedPlace(f"Comunidad o provincia sin código, o sin G01 para saber el nivel: {label!r}")
    code, name = match[1], bare(match[2])
    found = [(level, known) for (level, _), (known_code, known) in names.items()
             if level in ("ccaa", "provincia") and known_code == code and bare(known) == name]
    if len(found) != 1:
        raise UncodedPlace(f"Comunidad o provincia que G01 no tiene con ese código y ese nombre: {label!r}")
    return found[0][0], code, found[0][1]


def place_of(row: tuple[str, ...], levels: tuple[str, ...]) -> tuple[str, str]:
    """Nivel y etiqueta de la columna geográfica más precisa con valor de una fila."""
    for value, level in zip(reversed(row), reversed(levels)):
        if value.strip():
            return level, value.strip()
    return "nacional", "Total Nacional"


def add_places(
    data: pd.DataFrame,
    geo: list[str],
    keep_levels: Iterable[str] = (),
    names: Names | None = None,
    drop_uncoded: bool = False,
) -> tuple[pd.DataFrame, list[str]]:
    """Cambia las columnas geográficas por `nivel`, `codigo` y `territorio`.

    `keep_levels` deja solo esos niveles (vacío: todos). Las filas que se quitan no necesitan código, salvo las de
    una columna con comunidades y provincias: su nivel sale de G01. Una etiqueta sin código que G01 no resuelve hace
    fallar la lectura, con la lista de todas; con `drop_uncoded`, sus filas se quitan. Devuelve la tabla y las
    etiquetas quitadas.
    """
    wanted = set(keep_levels)
    unknown = wanted - set(LEVELS)
    if unknown:
        raise ValueError(f"Niveles territoriales desconocidos: {sorted(unknown)}")
    levels = tuple(geo_level(column) or "" for column in geo)
    keys = list(data[geo].itertuples(index=False, name=None)) if geo else [()] * len(data)
    places: dict[tuple[str, ...], tuple[str, str, str] | None] = {}
    uncoded: dict[str, str] = {}
    for combo in sorted(set(keys)):
        level, label = place_of(combo, levels)
        nivel = "nacional" if fold(label) in NATIONAL_LABELS else level
        places[combo] = None
        if wanted and nivel not in wanted and nivel != MIXED:
            continue
        try:
            place = resolve_mixed(label, names) if nivel == MIXED else resolve_place(nivel, label, names)
        except UncodedPlace as exc:
            uncoded[label] = str(exc)
            continue
        if not wanted or place[0] in wanted:
            places[combo] = place
    if uncoded and not drop_uncoded:
        labels = sorted(uncoded)
        more = f" y {len(labels) - 20} más" if len(labels) > 20 else ""
        raise UncodedPlace(f"{uncoded[labels[0]]}. Etiquetas sin resolver: {labels[:20]}{more}")
    resolved = [places[key] for key in keys]
    mask = [place is not None for place in resolved]
    out = data.loc[mask].drop(columns=geo).copy()
    kept = [place for place in resolved if place is not None]
    out["nivel"] = [place[0] for place in kept]
    out["codigo"] = [place[1] for place in kept]
    out["territorio"] = [place[2] for place in kept]
    return out, sorted(uncoded)


# --- Lectura ------------------------------------------------------------------------------------

def read_raw(path: Path, keep: Mapping[str, Iterable[str]] | None = None) -> pd.DataFrame:
    """Lee el CSV como texto, por trozos, y deja solo las filas con los valores de `keep`.

    Falla si una columna de `keep` no existe o si uno de sus valores no sale en la tabla: así se ve si el
    INE renombra una categoría. Los trozos permiten leer la tabla 56945 (191 MB) con poca memoria.
    """
    keep = {squeeze(column): {squeeze(value) for value in values} for column, values in (keep or {}).items()}
    seen: dict[str, set[str]] = {column: set() for column in keep}
    parts = []
    reader = pd.read_csv(
        path, sep=";", dtype=str, keep_default_na=False, na_filter=False,
        encoding="utf-8-sig", chunksize=CHUNK_ROWS,
    )
    for chunk in reader:
        chunk.columns = [squeeze(str(column)) for column in chunk.columns]
        for column in chunk.columns[:-1]:  # el valor (última columna) lo valida parse_numbers
            values = chunk[column].unique()
            clean = {value: squeeze(value) for value in values}
            if any(key != value for key, value in clean.items()):
                chunk[column] = chunk[column].map(clean)
        missing = [column for column in keep if column not in chunk.columns]
        if missing:
            raise ValueError(f"Columnas que no están en la tabla: {missing}. Columnas: {list(chunk.columns)}")
        mask = pd.Series(True, index=chunk.index)
        for column, values in keep.items():
            seen[column].update(set(chunk[column].unique()) & values)
            mask &= chunk[column].isin(values)
        parts.append(chunk.loc[mask])
    absent = {column: sorted(values - seen[column]) for column, values in keep.items() if values - seen[column]}
    if absent:
        raise ValueError(f"Valores que no salen en la tabla: {absent}")
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def read_table(
    path: Path,
    keep: Mapping[str, Iterable[str]] | None = None,
    levels: Iterable[str] = (),
    names: Names | None = None,
    period: str = "",
    drop_uncoded: bool = False,
) -> pd.DataFrame:
    """Tabla larga de un CSV del INE: dimensiones, `periodo`, `nivel`, `codigo`, `territorio` y `valor`.

    `period` es el periodo de las tablas que no traen columna `Periodo` (la 59531 del Censo 2021).
    Las etiquetas de texto se leen con un solo espacio entre palabras. Con `drop_uncoded`, las filas de
    territorios sin código se quitan y sus etiquetas quedan en `attrs["sin_codigo"]`.
    """
    raw = read_raw(path, keep)
    columns = list(raw.columns)
    if len(columns) < 2 or columns[-1] != "Total":
        raise ValueError(f"La última columna no es 'Total': {columns}")
    if "Periodo" in columns:
        periods = raw["Periodo"]
        unique = {label: normalize_period(label) for label in periods.unique()}
        raw = raw.assign(periodo=periods.map(unique)).drop(columns=["Periodo"])
    elif period:
        raw = raw.assign(periodo=normalize_period(period))
    else:
        raise ValueError("La tabla no tiene columna 'Periodo' y la serie no da un periodo fijo")
    raw = raw.assign(valor=parse_numbers(raw["Total"])).drop(columns=["Total"])
    raw = raw.loc[raw["valor"].notna()]
    geo = [column for column in raw.columns if geo_level(column)]
    data, uncoded = add_places(raw, geo, levels, names, drop_uncoded)
    dims = [c for c in data.columns if c not in ("periodo", "nivel", "codigo", "territorio", "valor")]
    out = data[dims + ["periodo", "nivel", "codigo", "territorio", "valor"]].reset_index(drop=True)
    out.attrs["sin_codigo"] = uncoded
    return out


# --- Relación de municipios (G01, T05e) -----------------------------------------------------------

MUNICIPALITY_COLUMNS = ("CODAUTO", "CPRO", "CMUN", "NOMBRE")


def code_cell(value: object, width: int) -> str:
    """Código del INE como texto: 1, 1.0 y "01" dan "01" con `width` = 2."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip().zfill(width)


def read_municipalities(path: Path) -> pd.DataFrame:
    """Relación de municipios del INE (`diccionarioAA.xlsx`): codigo_ccaa, provincia, codigo (5 cifras) y territorio.

    La hoja abre con un título; la cabecera es la fila con CODAUTO, CPRO, CMUN y NOMBRE. El dígito de control (DC)
    no se guarda: el código del municipio en las tablas del INE es provincia y municipio, sin él.
    """
    sheet = pd.read_excel(path, header=None, dtype=object, engine="openpyxl")
    header = next((i for i, row in sheet.iterrows()
                   if set(MUNICIPALITY_COLUMNS) <= {str(cell).strip().upper() for cell in row}), None)
    if header is None:
        raise ValueError(f"{path.name}: sin cabecera con {', '.join(MUNICIPALITY_COLUMNS)}")
    table = sheet.iloc[header + 1:].copy()
    table.columns = [str(cell).strip().upper() for cell in sheet.iloc[header]]
    table = table.dropna(subset=["CPRO", "CMUN", "NOMBRE"], how="all")
    if table[list(MUNICIPALITY_COLUMNS)].isna().any().any():
        raise ValueError(f"{path.name}: filas con celdas vacías en {MUNICIPALITY_COLUMNS}")
    out = pd.DataFrame({
        "codigo_ccaa": table["CODAUTO"].map(lambda v: code_cell(v, 2)),
        "provincia": table["CPRO"].map(lambda v: code_cell(v, 2)),
        "codigo": [code_cell(p, 2) + code_cell(m, 3) for p, m in zip(table["CPRO"], table["CMUN"])],
        "territorio": table["NOMBRE"].map(lambda v: " ".join(str(v).split())),
    })
    bad = out[~out["codigo"].str.fullmatch(r"\d{5}")]
    if len(bad) or out["codigo"].duplicated().any():
        raise ValueError(f"{path.name}: códigos de municipio mal formados o repetidos: {bad['codigo'].tolist()[:5]}")
    return out.reset_index(drop=True)


# --- Microdatos del Censo 2021 (D08, T05g) ---------------------------------------------------------

CENSUS_PARQUET = "md_CensoPersonas_2021.parquet"  # dentro del ZIP del fichero de personas (`ine_censo21_personas`)
CENSUS_FACTOR = 10  # muestra del 10 % de los hogares, sin factor de elevación: cada persona cuenta por 10
HOUSEHOLD_ORDER = "NORDEN"  # número de orden de la persona en su hogar: "01" sale una vez por hogar
WEIGHT_COLUMN = re.compile(r"FACTOR|PESO|PONDER|ELEVA", re.IGNORECASE)  # con un peso, el factor 10 ya no vale


def thousands(number: int) -> str:
    """4707186 -> "4.707.186"."""
    return f"{number:,}".replace(",", ".")


def read_census_microdata(path: Path, columns: Iterable[str], period: str) -> pd.DataFrame:
    """Personas de los microdatos del Censo 2021 por `columns` (códigos del INE, como texto), por 10. España.

    El fichero de personas trae a todas las personas de una muestra del 10 % de los hogares y no lleva factor de
    elevación (diseño de registro: "Un registro para cada una de las personas contenidas en el 10% de hogares
    seleccionados"): cada persona cuenta por 10. Lee del ZIP el Parquet, solo esas columnas y `NORDEN`. Sale cada
    combinación de los códigos que aparecen, con 0 si nadie de la muestra la tiene. Un código vacío, o una columna
    que parezca un peso (`WEIGHT_COLUMN`), hace fallar la lectura. `attrs["comprobaciones"]`: personas y hogares de
    la muestra (`NORDEN` 01).
    """
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    columns = list(columns)
    if not columns or not period:
        raise ValueError("Los microdatos del censo necesitan las columnas que se cuentan y el periodo")
    with zipfile.ZipFile(path) as archive:
        parquet = pq.ParquetFile(pa.BufferReader(archive.read(CENSUS_PARQUET)))
    weights = [name for name in parquet.schema_arrow.names if WEIGHT_COLUMN.search(name)]
    if weights:
        raise ValueError(f"{CENSUS_PARQUET}: trae columnas de peso ({', '.join(weights)}): cada persona ya no "
                         f"cuenta por {CENSUS_FACTOR}")
    table = parquet.read(columns=[*columns, HOUSEHOLD_ORDER])
    codes = {}
    for name in columns:
        values = pc.fill_null(pc.utf8_trim_whitespace(pc.cast(table[name], pa.string())), "")
        empty = pc.sum(pc.equal(values, "")).as_py() or 0
        if empty:
            raise ValueError(f"{CENSUS_PARQUET}: {thousands(empty)} personas sin código en {name}")
        codes[name] = values
    households = pc.sum(pc.equal(pc.utf8_trim_whitespace(table[HOUSEHOLD_ORDER]), "01")).as_py() or 0
    if not households:
        raise ValueError(f"{CENSUS_PARQUET}: ninguna persona con {HOUSEHOLD_ORDER} 01: ¿cambió el fichero?")
    counts = pa.table(codes).group_by(columns).aggregate([(columns[0], "count")]).to_pandas()
    grid = pd.MultiIndex.from_product([sorted(counts[name].unique()) for name in columns], names=columns)
    found = counts.set_index(columns)[f"{columns[0]}_count"].reindex(grid, fill_value=0)
    out = (found * CENSUS_FACTOR).astype("float64").reset_index(name="valor")
    out = out.assign(periodo=normalize_period(period), nivel="nacional", codigo=NATIONAL_CODE,
                     territorio=NATIONAL_NAME)[[*columns, "periodo", "nivel", "codigo", "territorio", "valor"]]
    out.attrs["comprobaciones"] = [
        f"Microdatos del Censo 2021: {thousands(table.num_rows)} personas de {thousands(households)} hogares de la "
        f"muestra ({HOUSEHOLD_ORDER} 01); cada persona cuenta por {CENSUS_FACTOR}: "
        f"{thousands(table.num_rows * CENSUS_FACTOR)} personas."]
    return out
