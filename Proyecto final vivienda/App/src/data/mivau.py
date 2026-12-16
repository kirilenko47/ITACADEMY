"""Lector de los CSV de datos abiertos del MIVAU (`MIVAU-CSV`, T05d) y territorios sin código del MIVAU.

Los CSV (`VDP006_01`, `VDP005_01`...) traen una fila por dato: año, trimestre o mes, comunidad autónoma, provincia
(con sus códigos `CODAUTO` y `CPRO`, que siguen los del INE) y el valor con punto decimal. `read_csv` los pasa a la
tabla larga del tratamiento: las columnas propias de cada fichero ("Régimen", "Estado"...), `periodo` (`2026T2`,
`2026M06`, `2025`), `nivel`, `codigo`, `territorio` y `valor`.

En noviembre de 2026 el MIVAU pasó sus CSV a unos nombres comunes (`COD_CCAA`, `NOM_CCAA`, `COD_PROV`, `NOM_PROV`,
`ANIO`, `TRIMESTRE`) y a la coma decimal, marca el dato que falta con "n.s." o "." y, en `VDP004_01`, dice el nivel de
cada fila (`NIVEL_TERRITORIAL`) y repite filas. El lector acepta los dos formatos: las marcas no son dato, las filas
repetidas con el mismo valor se quitan y el nivel declarado tiene que ser el que dan los códigos.

El MIVAU no escribe los territorios como el INE ("Castilla-La Mancha", "Asturias (Principado de )", "TOTAL
NACIONAL") y a veces junta Ceuta y Melilla. `PlaceIndex` busca cada nombre en G01 (tabla 6150 del INE) con unas
pocas equivalencias (`ALIASES`). Lo que G01 no resuelve no tiene código: la lectura falla o, con `drop_uncoded`,
quita sus filas y lo dice; las de "Ceuta y Melilla" se quitan siempre. Las comunidades de una sola provincia salen en
los dos niveles (`complete_single_province`): el MIVAU da unas veces la comunidad y otras la provincia.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from pathlib import Path

import pandas as pd

from src.data.ine import NATIONAL_CODE, NATIONAL_NAME, Names, fold

NATIONAL = {"total nacional", "nacional"}
COMBINED = {"ceuta y melilla"}  # dos ciudades juntas: sin código en G01; sus filas se quitan siempre y se dicen
# Comunidad autónoma de una sola provincia -> su provincia (códigos del INE). Un test lo compara con G01.
SINGLE_PROVINCE = {"03": "33", "04": "07", "06": "39", "13": "28", "14": "30", "15": "31", "17": "26", "18": "51",
                   "19": "52"}
# Nombre del MIVAU (ya normalizado con `place_key`) -> nombre de G01 normalizado. Sirve para los dos niveles.
ALIASES = {
    "comunidad valenciana": "comunitat valenciana",
    "asturias, ppdo. de": "asturias, principado de",
    "navarra, com. foral de": "navarra, comunidad foral de",
    "navarra, c. foral de": "navarra, comunidad foral de",
    "madrid, c. de": "madrid, comunidad de",
    "murcia, reg. de": "murcia, region de",
    "araba": "araba/alava",
    "alava": "araba/alava",
    "alicante": "alicante/alacant",
    "castellon": "castellon/castello",
    "valencia": "valencia/valencia",
    "vizcaya": "bizkaia",
    "guipuzcoa": "gipuzkoa",
    "gerona": "girona",
    "lerida": "lleida",
    "orense": "ourense",
    "a coruna": "coruna, a",
    "la coruna": "coruna, a",
    "las palmas": "palmas, las",
    "la rioja": "rioja, la",
    "illes balears": "balears, illes",
    "baleares": "balears, illes",
    # Erratas y formas cortas de la tabla 35103500 (municipios).
    "cordaba": "cordoba",
    "valladodid": "valladolid",
    "santa cruz detenerife": "santa cruz de tenerife",
    "tenerife": "santa cruz de tenerife",
}
# Valores de una columna de provincia que no son una provincia: la fila es de la comunidad.
NO_PROVINCE = {"", "null", "total", "total ccaa", "nan", "-"}
FOOTNOTE = re.compile(r"\s*\((\d+|\*+)\)\s*$|\s*\*+\s*$")
LEADING_NOTE = re.compile(r"^\s*\(\*+\)\s*")
BRACKETS = re.compile(r"^(.*?)\s*\(\s*(.*?)\s*\)$")

# Columnas de los CSV por su papel. Desde el 2026-10-22, VDP005_01 y VDP007_01 las escriben en mayúsculas
# ("MES", "COMUNIDAD_AUTONOMA") y el valor de VDP007_01 es "NUM_VIVIENDAS". Desde noviembre de 2026 (Last-Modified del
# 5 al 19), VDP002_01, VDP004_01, VDP005_01 y VDP007_01 usan "COD_CCAA", "NOM_CCAA", "COD_PROV", "NOM_PROV", "ANIO" y
# "TRIMESTRE", y el precio del suelo se llama "PRECIO_MEDIO_SUELO_EUR_M2".
YEAR = ("Año", "AÑO", "ANIO")
QUARTER = ("Trimestre", "TRIMESTRE")
MONTH = ("Mes_Numero", "Mes", "MES")
CCAA_CODE = ("CODAUTO", "CODCOMUNIDAD", "COD_CCAA")
CCAA_NAME = ("Comunidad_Autónoma", "Comunidad Autónoma", "COMUNIDAD", "COMUNIDAD_AUTONOMA", "NOM_CCAA")
PROVINCE_CODE = ("CPRO", "CODPROVINCIA", "COD_PROV")
PROVINCE_NAME = ("Provincia", "PROVINCIA", "NOM_PROV")
VALUE = ("Valor", "VALOR", "Número de viviendas", "NUM_VIVIENDAS", "PRECIO_MEDIO_SUELO_EUR_M2")
# Nivel que declara cada fila (VDP004_01 desde noviembre de 2026): se comprueba con el que dan sus códigos y no se guarda.
LEVEL = ("NIVEL_TERRITORIAL",)
LEVELS = {"nacional": "nacional", "ccaa": "ccaa", "provincia": "provincia"}  # valor sin tildes ni mayúsculas -> nivel
# Con el año en "ANIO" (formato de noviembre de 2026), los decimales van con coma ("68,45"); antes, con punto.
COMMA_DECIMAL_YEARS = ("ANIO",)
# Celdas del valor que no son dato: vacías, "." y "n.s." (VDP004_01 desde noviembre de 2026, también "n.s" y "n,s,").
NO_DATA = ("", ".", "n.s.", "n.s", "n,s,")


def place_key(label: object) -> str:
    """Nombre para comparar: sin tildes ni mayúsculas, sin llamadas de nota ("(1)", "(**)") y con el artículo
    o la forma jurídica tras una coma, como en G01: "Asturias (Principado de )" -> "asturias, principado de"."""
    text = LEADING_NOTE.sub("", str(label))
    text = FOOTNOTE.sub("", text).strip()
    match = BRACKETS.match(text)
    if match and match[1]:
        text = f"{match[1]}, {match[2]}"
    text = fold(text)
    text = re.sub(r"\s*-\s*", "-", text)
    text = re.sub(r"\s*/\s*", "/", text)
    text = re.sub(r"\s*,\s*", ", ", text).strip(" ,")
    return ALIASES.get(text, text)


class PlaceIndex:
    """Nombres de G01 por nivel. `find` da el código y el nombre de G01 de un nombre del MIVAU, o None."""

    def __init__(self, names: Names) -> None:
        self.by_name: dict[tuple[str, str], tuple[str, str]] = {}
        self.by_code: dict[tuple[str, str], str] = {}
        for (level, _), (code, name) in names.items():
            self.by_name[(level, place_key(name))] = (code, name)
            self.by_code[(level, code)] = name
        if not self.by_name:
            raise ValueError("G01 no tiene nombres: hace falta para los territorios del MIVAU")

    def find(self, level: str, label: object) -> tuple[str, str] | None:
        return self.by_name.get((level, place_key(label)))

    def name_of(self, level: str, code: str) -> str | None:
        return self.by_code.get((level, code))


def is_national(label: object) -> bool:
    return place_key(label) in NATIONAL


def code_number(value: object) -> int | None:
    """Código numérico del MIVAU ("01", "1", "1.0"), o None si está vacío o es "null"."""
    text = str(value).strip()
    if fold(text) in NO_PROVINCE:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return int(number) if number.is_integer() else None


def complete_single_province(data: pd.DataFrame, columns: Iterable[str],
                             index: PlaceIndex) -> tuple[pd.DataFrame, int]:
    """Copia cada fila de una comunidad de una sola provincia al otro nivel si la tabla no lo trae.

    Madrid sale como comunidad en unos ficheros y como provincia en otros: con las dos, las tablas se comparan y la
    app encuentra el dato en el nivel que busque. La copia lleva el nombre de G01 de su nivel ("Madrid, Comunidad
    de" o "Madrid"). `columns` son las demás columnas de la clave. Devuelve la tabla y cuántas filas añadió.
    """
    to_province = {ccaa: province for ccaa, province in SINGLE_PROVINCE.items()}
    to_ccaa = {province: ccaa for ccaa, province in SINGLE_PROVINCE.items()}
    key = ["periodo", "nivel", "codigo", *columns]
    copies = []
    for level, other, mapping in (("ccaa", "provincia", to_province), ("provincia", "ccaa", to_ccaa)):
        rows = data[(data["nivel"] == level) & data["codigo"].isin(mapping)]
        if not rows.empty:
            codes = rows["codigo"].map(mapping)
            copies.append(rows.assign(nivel=other, codigo=codes,
                                      territorio=[index.name_of(other, code) for code in codes]))
    if not copies:
        return data, 0
    extra = pd.concat(copies, ignore_index=True)
    present = pd.MultiIndex.from_frame(data[key].astype(str))
    extra = extra[~pd.MultiIndex.from_frame(extra[key].astype(str)).isin(present)]
    return pd.concat([data, extra], ignore_index=True), len(extra)


# --- CSV ----------------------------------------------------------------------------------------

def find_column(columns: Iterable[str], options: tuple[str, ...]) -> str | None:
    found = [name for name in columns if name in options]
    if len(found) > 1:
        raise ValueError(f"Columnas con el mismo papel: {found}")
    return found[0] if found else None


def csv_period(year: str, quarter: str | None, month: str | None) -> str:
    if not re.fullmatch(r"\d{4}", year):
        raise ValueError(f"Año con un formato desconocido: {year!r}")
    if quarter is not None:
        if quarter not in {"1", "2", "3", "4"}:
            raise ValueError(f"Trimestre con un formato desconocido: {quarter!r}")
        return f"{year}T{quarter}"
    if month is not None:
        number = int(month) if month.isdigit() else 0
        if not 1 <= number <= 12:
            raise ValueError(f"Mes con un formato desconocido: {month!r}")
        return f"{year}M{number:02d}"
    return year


def csv_place(row: Mapping[str, str], index: PlaceIndex, notes: set[str]) -> tuple[str, str, str] | None:
    """(nivel, código, nombre de G01) de una fila del CSV, o None si G01 no la resuelve ("Ceuta y Melilla").

    El código de provincia (`CPRO`) manda y el nombre se comprueba; sin código, la fila es de la comunidad si la
    provincia está vacía o es un total. Un código que no cuadra con el nombre hace fallar la lectura.
    """
    ccaa_name, province_name = row.get("ccaa_name", ""), row.get("province_name", "")
    if is_national(ccaa_name) or is_national(province_name):
        return "nacional", NATIONAL_CODE, NATIONAL_NAME
    province_code = code_number(row.get("province_code", ""))
    if province_code is not None and 1 <= province_code <= 52:
        code = f"{province_code:02d}"
        name = index.name_of("provincia", code)
        found = index.find("provincia", province_name)
        if name is None:
            return None
        if found is None or found[0] != code:
            notes.add(f"provincia {code}: el fichero la llama {province_name!r} y G01, {name!r}")
        return "provincia", code, name
    found = index.find("provincia", province_name)
    if found is not None:
        return "provincia", *found
    if fold(province_name) not in NO_PROVINCE and place_key(province_name) != place_key(ccaa_name):
        return None
    found = index.find("ccaa", ccaa_name)
    if found is None:
        return None
    ccaa_code = code_number(row.get("ccaa_code", ""))
    if ccaa_code is not None and 1 <= ccaa_code <= 19 and f"{ccaa_code:02d}" != found[0]:
        raise ValueError(f"La comunidad {ccaa_name!r} lleva el código {ccaa_code} y en G01 es {found[0]}")
    return "ccaa", *found


def place_label(combo: tuple[str, ...]) -> str:
    """Territorio de una fila sin código, para las comprobaciones: sus campos no vacíos ("0 / Ceuta y Melilla")."""
    return " / ".join(part for part in combo if part) or "(sin territorio)"


def read_csv(
    path: Path,
    keep: Mapping[str, tuple[str, ...]] | None = None,
    names: Names | None = None,
    drop: tuple[str, ...] = (),
    drop_uncoded: bool = False,
) -> pd.DataFrame:
    """Tabla larga de un CSV del MIVAU. `keep` filtra filas por columna; `drop` quita columnas que repiten otra.

    `attrs`: `sin_codigo` (territorios sin código, con sus filas), `comprobaciones` (nombres que no son los de G01,
    celdas marcadas sin dato, filas repetidas, filas copiadas al otro nivel) y `detalle` (separador, columna del valor
    y, en el formato de noviembre de 2026, la coma decimal). Las celdas vacías o marcadas sin dato se quitan.
    """
    if names is None:
        raise ValueError(f"{path.name}: los territorios del MIVAU necesitan G01")
    text_head = path.read_text(encoding="utf-8-sig")[:2000].splitlines()[0]
    sep = ";" if text_head.count(";") >= text_head.count(",") else ","
    raw = pd.read_csv(path, sep=sep, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    raw.columns = [" ".join(str(c).split()) for c in raw.columns]
    raw = raw.apply(lambda column: column.str.strip())
    for column, values in (keep or {}).items():
        if column not in raw.columns:
            raise ValueError(f"{path.name}: la columna {column!r} no está en el fichero. Columnas: {list(raw.columns)}")
        absent = sorted(set(values) - set(raw[column]))
        if absent:
            raise ValueError(f"{path.name}: valores de {column!r} que no están en el fichero: {absent}")
        raw = raw[raw[column].isin(values)]
    roles = {role: find_column(raw.columns, options) for role, options in (
        ("year", YEAR), ("quarter", QUARTER), ("month", MONTH), ("ccaa_code", CCAA_CODE), ("ccaa_name", CCAA_NAME),
        ("province_code", PROVINCE_CODE), ("province_name", PROVINCE_NAME), ("value", VALUE), ("level", LEVEL))}
    if roles["year"] is None or roles["value"] is None:
        raise ValueError(f"{path.name}: sin columna de año o de valor. Columnas: {list(raw.columns)}")
    comma = roles["year"] in COMMA_DECIMAL_YEARS
    values, marks = read_values(raw[roles["value"]], comma, path.name)
    raw = raw.assign(valor=values)
    raw = raw[raw["valor"].notna()]
    period_columns = [roles[r] for r in ("year", "quarter", "month") if roles[r]]
    periods = {combo: csv_period(*_period_parts(combo, roles)) for combo in
               raw[period_columns].drop_duplicates().itertuples(index=False, name=None)}
    raw["periodo"] = [periods[combo] for combo in raw[period_columns].itertuples(index=False, name=None)]
    geo_roles = [r for r in ("ccaa_code", "ccaa_name", "province_code", "province_name") if roles[r]]
    geo_columns = [roles[r] for r in geo_roles]
    index, notes, places = PlaceIndex(names), set(), {}
    for combo in raw[geo_columns].drop_duplicates().itertuples(index=False, name=None):
        places[combo] = csv_place(dict(zip(geo_roles, combo)), index, notes)
    resolved = [places[combo] for combo in raw[geo_columns].itertuples(index=False, name=None)]
    uncoded = pd.Series([place is None for place in resolved], index=raw.index)
    dropped = []
    if uncoded.any():
        labels = [place_label(combo) for combo in raw.loc[uncoded, geo_columns].itertuples(index=False, name=None)]
        dropped = [f"{label} ({count} filas)" for label, count in sorted(pd.Series(labels).value_counts().items())]
        combined = raw[geo_columns].apply(lambda column: column.map(place_key).isin(COMBINED)).any(axis=1)
        unknown = {place_label(combo) for combo in
                   raw.loc[uncoded & ~combined, geo_columns].itertuples(index=False, name=None)}
        if len(unknown) and not drop_uncoded:
            raise ValueError(f"{path.name}: territorios sin código en G01: {'; '.join(sorted(unknown))}")
    raw[["nivel", "codigo", "territorio"]] = pd.DataFrame(
        [place or ("", "", "") for place in resolved], index=raw.index, columns=["nivel", "codigo", "territorio"])
    raw = raw[~uncoded]
    if roles["level"]:
        check_levels(raw[roles["level"]], raw["nivel"], path.name)
    others = [c for c in raw.columns if c not in {*period_columns, *geo_columns, roles["value"], roles["level"], "valor",
                                                  "periodo", "nivel", "codigo", "territorio"}]
    missing = sorted(set(drop) - set(others))
    if missing:
        raise ValueError(f"{path.name}: `drop` nombra columnas que no están: {missing}")
    kept = [c for c in others if c not in drop]
    key = ["periodo", "nivel", "codigo", *kept]
    if drop and raw.duplicated(key).sum() > raw.duplicated([*key, *drop]).sum():
        raise ValueError(f"{path.name}: quitar {list(drop)} junta filas distintas")
    data = raw[[*kept, "periodo", "nivel", "codigo", "territorio", "valor"]]
    repeated = int(data.duplicated().sum())  # VDP004_01: cada comunidad, una vez por provincia; Navarra, dos veces
    data = data.drop_duplicates(ignore_index=True)
    data, copied = complete_single_province(data, kept, index)
    checks = sorted(notes)
    if marks:
        counted = [f"{count} «{mark}»" for mark, count in sorted(marks.items(), key=lambda item: (-item[1], item[0]))]
        listed = counted[0] if len(counted) == 1 else f"{', '.join(counted[:-1])} y {counted[-1]}"
        checks.append(f"Celdas sin dato: {listed}. No son cero: se quitan.")
    if repeated:
        checks.append(f"{repeated} filas repetidas con el mismo valor en el fichero: se quitan.")
    if copied:
        checks.append(f"{copied} filas de comunidades de una sola provincia copiadas al otro nivel.")
    data.attrs["sin_codigo"] = dropped
    data.attrs["comprobaciones"] = checks
    data.attrs["detalle"] = {"separador": sep, "columna_valor": roles["value"], **({"decimal": "coma"} if comma else {})}
    return data


def read_values(cells: pd.Series, comma: bool, name: str) -> tuple[pd.Series, dict[str, int]]:
    """Números de la columna del valor (vacío donde no hay dato) y las marcas sin dato con sus celdas.

    Con `comma` (formato de noviembre de 2026), "68,45" es 68,45 y un valor con punto ("1.234") no se lee: sería un
    punto de miles o un error. Sin `comma`, el punto es el decimal y "5,5" no es un número. Un valor que no es un número
    ni una marca de `NO_DATA` hace fallar la lectura.
    """
    empty = cells.isin(NO_DATA)
    marks = {str(mark): int(count) for mark, count in cells[empty & cells.ne("")].value_counts().items()}
    filled = cells[~empty]
    text = filled.where(~filled.str.contains(".", regex=False), "").str.replace(",", ".", regex=False) if comma else filled
    numbers = pd.to_numeric(text, errors="coerce")
    bad = numbers.isna()
    if bad.any():
        raise ValueError(f"{name}: {int(bad.sum())} valores no son números: {sorted(set(filled[bad]))[:5]}")
    return numbers.reindex(cells.index), marks


def check_levels(declared: pd.Series, resolved: pd.Series, name: str) -> None:
    """Falla si el nivel que declara una fila (`NIVEL_TERRITORIAL`) no es el que dan su código y su nombre."""
    wanted = declared.map(lambda value: LEVELS.get(fold(value), ""))
    unknown = sorted(set(declared[wanted == ""]))
    if unknown:
        raise ValueError(f"{name}: niveles territoriales desconocidos: {unknown}")
    wrong = wanted != resolved
    if wrong.any():
        first = wrong.idxmax()
        raise ValueError(f"{name}: {int(wrong.sum())} filas declaran un nivel y sus códigos dan otro. Ejemplo: "
                         f"{declared[first]!r} y {resolved[first]!r}")


def _period_parts(combo: tuple[str, ...], roles: Mapping[str, str | None]) -> tuple[str, str | None, str | None]:
    parts = iter(combo)
    year = next(parts)
    quarter = next(parts) if roles["quarter"] else None
    month = next(parts) if roles["month"] else None
    return year, quarter, month
