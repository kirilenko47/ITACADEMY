"""Lector del libro de SERPAVI del MIVAU: alquiler declarado en el IRPF, 2011–2024 (A04, T05e).

El libro (unos 68 MB) tiene seis hojas: `Metadatos` y una por nivel (CCAA, provincias, municipios, distritos y
secciones censales). Cada hoja de datos trae el código y el nombre del territorio y 20 campos por año: el recuento de
viviendas alquiladas y la mediana y los percentiles 25 y 75 del alquiler mensual por m², del alquiler mensual de la
vivienda entera y de la superficie, cada uno para la vivienda colectiva (VC) y la unifamiliar (VU). El campo lleva el
año al final: `ALQM2_LV_M_VC_24` es la mediana del alquiler por m² de la vivienda colectiva en 2024.

La serie guarda un extracto: las hojas de CCAA y de provincias (`docs/DECISIONS.md`). La hoja de CCAA acaba en una
fila sin etiqueta con el total de España, que solo trae los recuentos: entra como nivel `nacional`.
`Metadatos` escribe los campos de otra forma (`ALQM2mes_LV_M_VC_AA`): el lector comprueba que cada campo descrito está
en las hojas. La descripción de algunos campos VU dice "VC" (errata de la fuente): manda el código del campo.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from src.data.ine import NATIONAL_CODE, NATIONAL_NAME, Names, code_cell, fold

SHEETS = {"CCAA": "ccaa", "Provincias": "provincia"}
METADATA_SHEET = "Metadatos"
COUNT = "Viviendas alquiladas"
RENT_M2 = "Alquiler mensual por m²"
RENT = "Alquiler mensual por vivienda"
AREA = "Superficie"
MEASURES = {"BI_ALVHEPCO_T": COUNT, "ALQM2_LV": RENT_M2, "ALQTBID12": RENT, "SLVM2": AREA}
TYPES = {"VC": "Vivienda colectiva", "VU": "Vivienda unifamiliar"}
STATISTICS = {"M": "Mediana", "25": "Percentil 25", "75": "Percentil 75", "": "Total"}
UNITS = {COUNT: "Viviendas", RENT_M2: "€/m² al mes", RENT: "€ al mes", AREA: "m²"}
# BI_ALVHEPCO_TVC_11 (recuento) y ALQM2_LV_M_VC_11, ALQTBID12_25_VU_24, SLVM2_75_VC_15 (estadísticos).
FIELD = re.compile(r"^(?:(BI_ALVHEPCO_T)|(ALQM2_LV|ALQTBID12|SLVM2)_(M|25|75)_)(VC|VU)_(\d{2})$")
METADATA_FIELD = re.compile(r"^(BI_ALVHEPCO_T|ALQM2mes_LV|ALQTBID12|SLVM2)(?:_(M|25|75))?_?(VC|VU)_AA$")


def parse_field(name: str) -> tuple[str, str, str, str] | None:
    """(medida, tipología, estadístico, año) de un campo de las hojas, o None si no es un campo de datos."""
    match = FIELD.match(name)
    if not match:
        return None
    count, measure, statistic, kind, year = match.groups()
    return MEASURES[count or measure], TYPES[kind], STATISTICS[statistic or ""], f"20{year}"


def metadata_fields(book: pd.ExcelFile) -> set[tuple[str, str, str]]:
    """(medida, tipología, estadístico) de los campos que define `Metadatos`, con su código pasado al de las hojas."""
    sheet = pd.read_excel(book, sheet_name=METADATA_SHEET, header=None, dtype=object)
    found = set()
    for cell in sheet.iloc[:, 0].dropna().astype(str):
        match = METADATA_FIELD.match(cell.strip())
        if match:
            measure, statistic, kind = match.groups()
            measure = "ALQM2_LV" if measure == "ALQM2mes_LV" else measure
            found.add((MEASURES[measure], TYPES[kind], STATISTICS[statistic or ""]))
    return found


def read_sheet(book: pd.ExcelFile, sheet: str, level: str, by_code: dict[tuple[str, str], str]) -> tuple[pd.DataFrame, list[str]]:
    """Una hoja en formato largo y sus comprobaciones. Falla si un campo no se reconoce o un código no está en G01."""
    table = pd.read_excel(book, sheet_name=sheet, dtype=object)
    columns = [str(c).strip() for c in table.columns]
    code_column, name_column, *fields = columns
    table.columns = columns
    table = table.copy()  # un solo bloque: añadir columnas a una hoja de 280 campos fragmentados avisa en el registro
    unknown = [field for field in fields if parse_field(field) is None]
    if unknown:
        raise ValueError(f"Hoja {sheet}: campos que el lector no reconoce: {unknown[:5]}")
    table["codigo"] = table[code_column].map(lambda v: code_cell(v, 2) if pd.notna(v) and str(v).strip() else "")
    table["territorio"] = table[name_column].map(lambda v: str(v).strip() if pd.notna(v) else "")
    total = table[(table["codigo"] == "") & (table["territorio"] == "")]
    places = table.drop(index=total.index)
    if (places["codigo"] == "").any():
        raise ValueError(f"Hoja {sheet}: filas con nombre y sin código: {places.loc[places['codigo'] == '', 'territorio'].tolist()}")
    checks = []
    if len(total):
        if level != "ccaa" or len(total) > 1 or total.index[0] != table.index[-1]:
            raise ValueError(f"Hoja {sheet}: fila sin etiqueta fuera del final de la hoja de CCAA")
        filled = [f for f in fields if pd.notna(total.iloc[0][f])]
        if any(parse_field(f)[0] != COUNT for f in filled):
            raise ValueError(f"Hoja {sheet}: la fila del total trae campos que no son recuentos")
        checks.append(f"Hoja {sheet}: la última fila, sin etiqueta, es el total de España (solo recuentos, "
                      f"{len(filled)} celdas): entra como nivel nacional.")
    absent = sorted(set(places["codigo"]) - {code for (lvl, code) in by_code if lvl == level})
    if absent:
        raise ValueError(f"Hoja {sheet}: códigos que no están en G01: {absent}")
    renamed = [f"{name} ({by_code[(level, code)]})" for code, name in zip(places["codigo"], places["territorio"])
               if fold(name) != fold(by_code[(level, code)])]
    if renamed:
        checks.append(f"Hoja {sheet}: {len(renamed)} nombres distintos de G01 (manda el código): {'; '.join(renamed)}.")
    places = places.assign(nivel=level, territorio=[by_code[(level, code)] for code in places["codigo"]])
    total = total.assign(nivel="nacional", codigo=NATIONAL_CODE, territorio=NATIONAL_NAME)
    frames = []
    for part in (total, places):
        long = part.melt(id_vars=["nivel", "codigo", "territorio"], value_vars=fields, var_name="campo",
                         value_name="valor").dropna(subset=["valor"])
        frames.append(long)
    data = pd.concat(frames, ignore_index=True)
    parsed = pd.DataFrame([parse_field(f) for f in data["campo"]], columns=["medida", "tipologia", "estadistico", "periodo"],
                          index=data.index)
    data = pd.concat([data.drop(columns="campo"), parsed], axis=1)
    data["valor"] = pd.to_numeric(data["valor"], errors="raise").astype(float)
    empty = len(places) * len(fields) - int(places[fields].notna().sum().sum())
    checks.append(f"Hoja {sheet}: {len(places)} territorios, {len(fields)} campos; {empty} celdas vacías "
                  f"(sin dato o menos de 10 testigos).")
    return data, checks


def gaps_by_place(data: pd.DataFrame) -> str:
    """Años sin la mediana del alquiler por m² de la vivienda colectiva, por comunidad (Navarra y País Vasco)."""
    years = sorted(data["periodo"].unique())
    rows = data[(data["nivel"] == "ccaa") & (data["medida"] == RENT_M2) & (data["estadistico"] == "Mediana")
                & (data["tipologia"] == TYPES["VC"])]
    gaps = []
    for name, group in rows.groupby("territorio"):
        missing = sorted(set(years) - set(group["periodo"]))
        if missing:
            gaps.append(f"{name}: {missing[0]}–{missing[-1]}" if len(missing) > 1 else f"{name}: {missing[0]}")
    absent = sorted(set(data.loc[data["nivel"] == "ccaa", "territorio"]) - set(rows["territorio"]))
    gaps += [f"{name}: ningún año" for name in absent]
    return "; ".join(gaps)


def total_check(data: pd.DataFrame) -> str:
    """El total de España frente a la suma de las comunidades, en los recuentos."""
    counts = data[data["medida"] == COUNT]
    national = counts[counts["nivel"] == "nacional"].set_index(["periodo", "tipologia"])["valor"]
    regions = counts[counts["nivel"] == "ccaa"].groupby(["periodo", "tipologia"])["valor"].sum()
    joined = pd.concat([national.rename("total"), regions.rename("suma")], axis=1, join="inner")
    differ = joined[(joined["total"] - joined["suma"]).abs() > 0.5]
    text = f"Total de España frente a la suma de las comunidades: {len(joined) - len(differ)} de {len(joined)} iguales"
    if len(differ):
        first = differ.index[0]
        text += f"; difiere en {', '.join(f'{p} {t}' for p, t in differ.index)} (por ejemplo, {first[0]} {first[1]}: " \
                f"{differ.iloc[0]['total']:,.0f} y {differ.iloc[0]['suma']:,.0f})"
    return text + "."


def read_book(path: Path, names: Names | None) -> pd.DataFrame:
    """Hojas de CCAA y provincias en formato largo: periodo, nivel, codigo, territorio, medida, tipologia, estadistico,
    valor. `attrs`: comprobaciones y detalle (hojas del libro)."""
    if names is None:
        raise ValueError(f"{path.name}: SERPAVI necesita G01 para los nombres")
    by_code = {(level, code): name for (level, _), (code, name) in names.items()}
    with pd.ExcelFile(path, engine="openpyxl") as book:
        missing = sorted((set(SHEETS) | {METADATA_SHEET}) - set(book.sheet_names))
        if missing:
            raise ValueError(f"{path.name}: faltan las hojas {missing}. Hojas: {book.sheet_names}")
        described = metadata_fields(book)
        frames, checks = [], []
        for sheet, level in SHEETS.items():
            data, sheet_checks = read_sheet(book, sheet, level, by_code)
            frames.append(data)
            checks += sheet_checks
        sheets = list(book.sheet_names)
    data = pd.concat(frames, ignore_index=True)
    found = set(zip(data["medida"], data["tipologia"], data["estadistico"]))
    if described != found:
        raise ValueError(f"{path.name}: Metadatos y hojas no casan: solo en Metadatos {sorted(described - found)}; "
                         f"solo en las hojas {sorted(found - described)}")
    checks.append(f"Los {len(described)} campos de Metadatos están en las hojas, para cada año "
                  f"({data['periodo'].min()}–{data['periodo'].max()}).")
    gaps = gaps_by_place(data)
    if gaps:
        checks.append(f"Comunidades sin mediana del alquiler por m² (vivienda colectiva) en algún año: {gaps}.")
    checks.append(total_check(data))
    data.attrs["comprobaciones"] = checks
    data.attrs["detalle"] = {"hojas": sheets, "hojas_leidas": list(SHEETS)}
    return data
