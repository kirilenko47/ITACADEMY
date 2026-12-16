"""Lector de las series del CGPJ "Efecto de la crisis en los órganos judiciales": lanzamientos y ejecuciones
hipotecarias por trimestre (F09, T05e).

El CGPJ publica dos libros: uno por provincias y otro por Tribunal Superior de Justicia (TSJ, uno por comunidad
autónoma). Cada hoja es un procedimiento: una fila por territorio, que acaba en la fila TOTAL (España), y una columna
por trimestre ("13-T1") con la suma del año tras el cuarto ("Total 2013"). Bajo la tabla, otra con las tasas de
variación, que el lector no lee. "-" es una celda sin dato. Los nombres van en mayúsculas y sin tildes en el libro de
provincias ("A CORUÑA", "CASTELLON"); el de TSJ abrevia ("MADRID, COMUNIDAD").

Ceuta y Melilla no tienen fila: sus juzgados dependen del TSJ de Andalucía.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from src.data.ine import NATIONAL_CODE, NATIONAL_NAME, Names, fold
from src.data.mivau import SINGLE_PROVINCE, PlaceIndex

TOTAL = "Lanzamientos practicados"
MORTGAGE = "Lanzamientos por ejecución hipotecaria"
LEASE = "Lanzamientos por la Ley de Arrendamientos Urbanos"
OTHER = "Otros lanzamientos"
FORECLOSURES = "Ejecuciones hipotecarias presentadas"
PARTS = (MORTGAGE, LEASE, OTHER)
# Hoja de cada medida, por su nombre sin tildes ni mayúsculas. Cada patrón debe dar una sola hoja del libro.
SHEETS = {
    TOTAL: re.compile(r"^lanzamientos pract.*total"),
    MORTGAGE: re.compile(r"^lanzamientos e\.? ?hipotecaria"),
    LEASE: re.compile(r"^lanzamientos l\.? ?a\.? ?u\b"),
    OTHER: re.compile(r"^lanzamientos\.? otros"),
    FORECLOSURES: re.compile(r"^ej\.? ?hipot"),
}
QUARTER = re.compile(r"^(\d{2})-T([1-4])$")
YEAR_TOTAL = re.compile(r"^total (\d{4})$")
HEADER_ROWS = 15  # la cabecera está en las primeras filas
MISSING = {"", "-", "nan", "none"}
THOUSANDS = re.compile(r"-?\d{1,3}(\.\d{3})+")  # cifra en texto con punto de miles
# Palabras que no distinguen un territorio: "CASTILLA - LEÓN" y "Castilla y León" tienen las mismas palabras.
STOPWORDS = {"y", "i", "de", "del", "la", "las", "el", "los"}
# Nombres del libro de TSJ -> nombre de G01 (ya normalizados con `place_key` del MIVAU).
TSJ_NAMES = {
    "asturias, principado": "Asturias, Principado de",
    "madrid, comunidad": "Madrid, Comunidad de",
    "murcia, region": "Murcia, Región de",
    "navarra, com. foral": "Navarra, Comunidad Foral de",
}


def sheet_key(name: str) -> str:
    return " ".join(fold(name).split())


def find_sheets(sheet_names: list[str]) -> dict[str, str]:
    """Medida -> hoja del libro. Falla si una medida no tiene hoja o tiene más de una."""
    found = {}
    for measure, pattern in SHEETS.items():
        matches = [name for name in sheet_names if pattern.search(sheet_key(name))]
        if len(matches) != 1:
            raise ValueError(f"Hoja de {measure!r}: {matches or 'ninguna'}. Hojas: {sheet_names}")
        found[measure] = matches[0]
    return found


def cell_text(value: object) -> str:
    return "" if pd.isna(value) else " ".join(str(value).split())


def header_row(sheet: pd.DataFrame, name: str) -> int:
    """La fila de las primeras con más trimestres ("13-T1"). Falla si ninguna tiene cuatro."""
    counts = [sum(bool(QUARTER.match(cell_text(c))) for c in row) for row in sheet.head(HEADER_ROWS).itertuples(index=False)]
    best = max(range(len(counts)), key=counts.__getitem__) if counts else 0
    if not counts or counts[best] < 4:
        raise ValueError(f"Hoja {name!r}: sin fila de cabecera con trimestres en las {HEADER_ROWS} primeras filas")
    return best


def place_rows(sheet: pd.DataFrame, header: int, name: str) -> tuple[int, list[int]]:
    """Columna de los nombres y filas de la tabla de cifras, de la cabecera a TOTAL (incluida)."""
    first_quarter = next(i for i, c in enumerate(sheet.iloc[header]) if QUARTER.match(cell_text(c)))
    body = sheet.iloc[header + 1:]
    texts = [sum(bool(cell_text(v)) and not isinstance(v, (int, float)) for v in body.iloc[:, i])
             for i in range(first_quarter)]
    if not texts or max(texts) == 0:
        raise ValueError(f"Hoja {name!r}: sin columna de nombres antes del primer trimestre")
    label = max(range(len(texts)), key=texts.__getitem__)
    rows = []
    for index in body.index:
        text = cell_text(sheet.at[index, label])
        if not text or (fold(text) == "total" and not rows):  # un "TOTAL" antes del primer territorio es un título
            continue
        rows.append(index)
        if fold(text) == "total":
            return label, rows
    raise ValueError(f"Hoja {name!r}: la tabla no acaba en una fila TOTAL")


def number(value: object) -> float | None:
    """Cifra de una celda, None si no hay dato ("-"). Falla si la celda trae otro texto."""
    if isinstance(value, (int, float)) and not pd.isna(value):
        return float(value)
    text = cell_text(value).lower()
    if text in MISSING:
        return None
    if "," in text or THOUSANDS.fullmatch(text):  # "1.234" son 1234 lanzamientos, no 1,234
        text = text.replace(".", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"Celda que no es una cifra: {value!r}") from None


def words(label: str) -> frozenset[str]:
    """Palabras de un nombre sin tildes, signos ni artículos: {"castilla", "leon"}."""
    return frozenset(w for w in re.split(r"[^a-z]+", fold(label)) if w and w not in STOPWORDS)


def by_words(label: str, level: str, index: PlaceIndex) -> tuple[str, str] | None:
    """El territorio de G01 con las mismas palabras que el nombre del libro, si solo hay uno."""
    matches = {found for (lvl, _), found in index.by_name.items() if lvl == level and words(found[1]) == words(label)}
    return matches.pop() if len(matches) == 1 else None


def locate(label: str, level: str, index: PlaceIndex) -> tuple[str, str, str]:
    """(nivel, código, nombre de G01) de un nombre del libro. TOTAL es España.

    Orden: el nombre (con los alias del MIVAU), los alias del libro de TSJ, la provincia de una comunidad de una
    sola provincia ("MADRID") y, por último, las mismas palabras ("CASTILLA - LEÓN" es Castilla y León)."""
    if fold(label) == "total":
        return "nacional", NATIONAL_CODE, NATIONAL_NAME
    found = index.find(level, label)
    if found is None and level == "ccaa":
        alias = TSJ_NAMES.get(fold(label))
        found = index.find("ccaa", alias) if alias else None
        if found is None:  # comunidad de una provincia con el nombre de la provincia: "CANTABRIA"
            province = index.find("provincia", label)
            to_ccaa = {p: c for c, p in SINGLE_PROVINCE.items()}
            if province and province[0] in to_ccaa:
                code = to_ccaa[province[0]]
                found = code, index.name_of("ccaa", code) or ""
    found = found or by_words(label, level, index)
    if found is None:
        raise ValueError(f"Territorio sin código en G01 ({level}): {label!r}")
    return level, *found


def read_sheet(sheet: pd.DataFrame, name: str, measure: str, level: str, index: PlaceIndex) -> tuple[pd.DataFrame, list[str]]:
    """Una hoja en formato largo y la comprobación de sus columnas de año (suma de los cuatro trimestres)."""
    header = header_row(sheet, name)
    label, rows = place_rows(sheet, header, name)
    quarters, years = {}, {}
    for column, cell in enumerate(sheet.iloc[header]):
        text = cell_text(cell)
        if match := QUARTER.match(text):
            quarters[column] = f"20{match[1]}T{match[2]}"
        elif match := YEAR_TOTAL.match(fold(text)):
            years[column] = match[1]
    places, unknown, renamed = {}, [], {}
    for row in rows:
        text = cell_text(sheet.at[row, label])
        try:
            places[row] = locate(text, level, index)
        except ValueError:
            unknown.append(text)
            continue
        if places[row][0] != "nacional" and index.find(level, text) is None:
            renamed[text] = places[row][2]
    if unknown:
        raise ValueError(f"Hoja {name.strip()!r}: territorios sin código en G01 ({level}): {', '.join(unknown)}")
    records, compared, differ = [], 0, []
    for row in rows:
        level_found, code, territory = places[row]
        values = {period: number(sheet.at[row, column]) for column, period in quarters.items()}
        records += [(period, level_found, code, territory, measure, value)
                    for period, value in values.items() if value is not None]
        for column, year in years.items():
            parts = [values.get(f"{year}T{q}") for q in range(1, 5)]
            stated = number(sheet.at[row, column])
            if stated is None or any(p is None for p in parts):
                continue
            compared += 1
            if abs(sum(parts) - stated) > 0.5:
                differ.append(f"{territory} {year}")
    data = pd.DataFrame(records, columns=["periodo", "nivel", "codigo", "territorio", "medida", "valor"])
    if data.duplicated(["periodo", "nivel", "codigo"]).any():
        raise ValueError(f"Hoja {name!r}: un territorio sale dos veces")
    data.attrs["nombres"] = renamed
    periods = sorted(quarters.values())
    check = (f"{name.strip()}: {len(rows) - 1} territorios y España, {periods[0]} … {periods[-1]}; "
             f"{compared - len(differ)} de {compared} sumas anuales cuadran con sus trimestres")
    return data, [check + (f" (no: {', '.join(differ[:5])})." if differ else ".")]


def read_book(path: Path, level: str, names: Names | None) -> pd.DataFrame:
    """Lanzamientos (total y por tipo) y ejecuciones hipotecarias presentadas de un libro, en formato largo.

    `level`: "provincia" (libro por provincias) o "ccaa" (libro por TSJ). `attrs`: comprobaciones y detalle.
    """
    if names is None:
        raise ValueError(f"{path.name}: el CGPJ necesita G01 para los códigos")
    index = PlaceIndex(names)
    frames, checks, errors, renamed = [], [], [], {}
    with pd.ExcelFile(path, engine="openpyxl") as book:
        sheets = find_sheets(book.sheet_names)
        for measure, name in sheets.items():
            try:
                cells = pd.read_excel(book, sheet_name=name, header=None, dtype=object)
                data, sheet_checks = read_sheet(cells, name, measure, level, index)
            except ValueError as error:  # se leen todas las hojas para dar todos los fallos de una vez
                errors.append(str(error))
                continue
            frames.append(data)
            checks += sheet_checks
            renamed |= data.attrs["nombres"]
    if errors:
        raise ValueError(f"{path.name}: " + " | ".join(errors))
    data = pd.concat(frames, ignore_index=True)
    if renamed:
        checks.append(f"{len(renamed)} nombres del libro distintos de los de G01: "
                      + "; ".join(f"{label} → {name}" for label, name in sorted(renamed.items())) + ".")
    checks.append(parts_check(data))
    data.attrs["comprobaciones"] = checks
    data.attrs["detalle"] = {"hojas_leidas": {measure: name.strip() for measure, name in sheets.items()}}
    return data


def parts_check(data: pd.DataFrame) -> str:
    """Lanzamientos por ejecución hipotecaria, por la LAU y otros frente al total."""
    wide = data.pivot_table(index=["periodo", "nivel", "codigo"], columns="medida", values="valor", aggfunc="first")
    complete = wide.dropna(subset=[TOTAL, *PARTS])
    differ = complete[(complete[list(PARTS)].sum(axis=1) - complete[TOTAL]).abs() > 0.5]
    text = (f"Los tres tipos de lanzamiento suman el total en {len(complete) - len(differ)} de {len(complete)} "
            f"filas con los cuatro datos")
    if len(differ):
        first = differ.index[0]
        text += (f"; no en {len(differ)} (por ejemplo, {first[2]} {first[0]}: {differ.iloc[0][list(PARTS)].sum():.0f} "
                 f"y {differ.iloc[0][TOTAL]:.0f})")
    return text + "."


def national_vs_provinces(data: pd.DataFrame) -> str:
    """La fila TOTAL (España) frente a la suma de las provincias, por trimestre y medida."""
    summed = data[data["nivel"] == "provincia"].groupby(["periodo", "medida"])["valor"].sum()
    national = data[data["nivel"] == "nacional"].set_index(["periodo", "medida"])["valor"]
    joined = pd.concat([summed.rename("provincias"), national.rename("espana")], axis=1, join="inner")
    differ = joined[(joined["provincias"] - joined["espana"]).abs() > 0.5]
    text = f"España frente a la suma de las provincias: {len(joined) - len(differ)} de {len(joined)} cifras iguales"
    if len(differ):
        first = differ.index[0]
        text += (f"; no en {len(differ)} (por ejemplo, {first[1]} {first[0]}: {differ.iloc[0]['provincias']:.0f} y "
                 f"{differ.iloc[0]['espana']:.0f})")
    return text + "."


def provinces_vs_regions(data: pd.DataFrame, province_ccaa: dict[str, str]) -> str:
    """Suma de las provincias de cada comunidad frente a la cifra de su TSJ, por trimestre y medida."""
    provinces = data[data["nivel"] == "provincia"].assign(ccaa=lambda d: d["codigo"].map(province_ccaa))
    summed = provinces.groupby(["periodo", "medida", "ccaa"])["valor"].sum()
    regions = data[data["nivel"] == "ccaa"].set_index(["periodo", "medida", "codigo"])["valor"]
    regions.index = regions.index.set_names(["periodo", "medida", "ccaa"])
    joined = pd.concat([summed.rename("provincias"), regions.rename("tsj")], axis=1, join="inner")
    differ = joined[(joined["provincias"] - joined["tsj"]).abs() > 0.5]
    text = (f"Suma de las provincias frente al TSJ de su comunidad: {len(joined) - len(differ)} de {len(joined)} "
            f"cifras iguales")
    if len(differ):
        by_region = differ.reset_index()["ccaa"].value_counts()
        text += "; difieren en " + ", ".join(f"{code} ({count})" for code, count in by_region.items())
    return text + "."
