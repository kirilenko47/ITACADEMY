"""Libros XLSX de ejemplo, creados con openpyxl, para probar los lectores de T05e sin red.

Imitan la forma vista en los perfiles de la descarga (`data/raw/perfiles/`): la relación de municipios del INE
(`ine_codmun`), el libro de SERPAVI (`mivau_serpavi`), los dos libros del CGPJ (`cgpj_provincias` y `cgpj_tsj`) y el
gráfico PH4.2.1 de la OCDE (`ocde_ph4_2`). Las cifras son inventadas, salvo las que un test compara con un control.
`python -m tests.books` rehace `tests/fixtures/ine_codmun.xlsx`, que el tratamiento de ejemplo lee para G01.
"""
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

FIXTURES = Path(__file__).parent / "fixtures"

# --- Relación de municipios del INE (G01) ---------------------------------------------------------

# CODAUTO, CPRO, CMUN, DC y NOMBRE, con códigos en texto como el fichero real. Provincias de `ine_6150.csv`.
MUNICIPALITIES = [
    ("01", "04", "001", "4", "Abla"),
    ("01", "04", "013", "3", "Almería"),
    ("16", "48", "020", "4", "Bilbao"),
    ("18", "51", "001", "4", "Ceuta"),
    ("19", "52", "001", "0", "Melilla"),
]


def municipalities_book(path: Path, rows: list[tuple] = MUNICIPALITIES) -> Path:
    """Una hoja con el título en la fila 1, la cabecera en la 2 y un municipio por fila."""
    book = Workbook()
    sheet = book.active
    sheet.title = "dic26"
    sheet.append(["Relación de municipios y sus códigos por provincias a 1 de enero de 2026"])
    sheet.append(["CODAUTO", "CPRO", "CMUN", "DC", "NOMBRE"])
    for row in rows:
        sheet.append(list(row))
    book.save(path)
    return path


# --- SERPAVI (A04) --------------------------------------------------------------------------------

# (medida, estadístico, tipología) de los campos de ejemplo; el año va al final del campo ("_24").
SERPAVI_FIELDS = [("BI_ALVHEPCO_T", "", "VC"), ("BI_ALVHEPCO_T", "", "VU"), ("ALQM2_LV", "M", "VC"),
                  ("ALQTBID12", "25", "VC"), ("SLVM2", "75", "VU")]
SERPAVI_YEARS = ("23", "24")
SERPAVI_CCAA = [("01", "Andalucía"), ("16", "País Vasco/Euskadi"), ("18", "Ceuta"), ("19", "Melilla")]
SERPAVI_PROVINCES = [("04", "Almería"), ("48", "Bizkaia"), ("51", "Ceuta"), ("52", "Melilla")]


def serpavi_field(measure: str, statistic: str, kind: str, year: str) -> str:
    return f"{measure}{kind}_{year}" if not statistic else f"{measure}_{statistic}_{kind}_{year}"


def metadata_code(measure: str, statistic: str, kind: str) -> str:
    """El campo como lo escribe la hoja `Metadatos`: `ALQM2mes_LV_M_VC_AA`."""
    measure = "ALQM2mes_LV" if measure == "ALQM2_LV" else measure
    return f"{measure}{kind}_AA" if not statistic else f"{measure}_{statistic}_{kind}_AA"


def serpavi_value(field: str, place: int) -> float:
    """Recuentos enteros y estadísticos con decimales, distintos por territorio y año."""
    year = int(field[-2:])
    return 1000.0 * (place + 1) + year if field.startswith("BI_") else 5.5 + place + year / 100


def serpavi_book(path: Path, ccaa: list[tuple[str, str]] = SERPAVI_CCAA, extra_field: str = "",
                 described: list[tuple[str, str, str]] = SERPAVI_FIELDS) -> Path:
    """`Metadatos`, `CCAA` (con la fila del total de España al final: solo recuentos), `Provincias` y `Municipios`.

    El País Vasco solo trae el recuento de la vivienda colectiva de 2024, como en el libro real (régimen foral)."""
    fields = [serpavi_field(*spec, year) for year in SERPAVI_YEARS for spec in SERPAVI_FIELDS]
    fields += [extra_field] if extra_field else []
    book = Workbook()
    meta = book.active
    meta.title = "Metadatos"
    meta.append(["Campo", "Descripción"])
    for spec in described:
        meta.append([metadata_code(*spec), "Descripción del campo"])
    sheets = {"CCAA": ("CCAA", "LITCCAA", ccaa), "Provincias": ("CPRO", "LITPRO", SERPAVI_PROVINCES)}
    for title, (code_name, label_name, places) in sheets.items():
        sheet = book.create_sheet(title)
        sheet.append([code_name, label_name, *fields])
        totals = dict.fromkeys(fields, 0.0)
        for index, (code, name) in enumerate(places):
            values = [serpavi_value(field, index) for field in fields]
            if code == "16":
                values = [value if field == "BI_ALVHEPCO_TVC_24" else None for field, value in zip(fields, values)]
            for field, value in zip(fields, values):
                totals[field] += value or 0.0
            sheet.append([code, name, *values])
        if title == "CCAA":
            sheet.append([None, None, *[totals[f] if f.startswith("BI_") else None for f in fields]])
    book.create_sheet("Municipios").append(["CPRO", "LITPRO", "CMUN", "LITMUN", *fields])
    book.save(path)
    return path


# --- CGPJ (F09) -----------------------------------------------------------------------------------

CGPJ_SHEETS = {
    "provincia": ["Introducción", "Lanzamientos pract. Total prov", "Lanzamientos E.hipotecaria prov",
                  "Lanzamientos L.A.U. prov", "Lanzamientos. Otros prov", " Ej.Hipot por provincias"],
    "ccaa": ["Introducción", "Lanzamientos practic. total TSJ", "Lanzamientos E.hipotecaria TSJ",
             "Lanzamientos L.A.U  TSJ", "Lanzamientos. Otros TSJ", "Ej. Hipot. presentados TSJ "],
}
CGPJ_QUARTERS = ["25-T1", "25-T2", "25-T3", "25-T4", "26-T1"]
# Cifras por trimestre (25-T1 … 26-T1) de cada tipo de lanzamiento y de las ejecuciones hipotecarias presentadas.
CGPJ_DATA = {
    "ALMERIA": {"hipotecaria": [10, 11, 12, 13, 9], "lau": [20, 21, 22, 23, 18], "otros": [1, 2, 0, 3, 1],
                "ejecuciones": [30, 31, "-", 33, 35]},
    "BIZKAIA": {"hipotecaria": [5, 6, 7, 8, 4], "lau": [15, 16, 17, 18, 12], "otros": [2, 2, 2, 2, 1],
                "ejecuciones": [10, 11, 12, 13, 14]},
}
CGPJ_TSJ = {"ANDALUCÍA": "ALMERIA", "PAÍS VASCO": "BIZKAIA"}


def cgpj_rows(level: str) -> dict[str, dict[str, list]]:
    """Cifras de cada fila del libro, con el total de los lanzamientos y la fila TOTAL (suma de las demás)."""
    places = CGPJ_DATA if level == "provincia" else {name: CGPJ_DATA[source] for name, source in CGPJ_TSJ.items()}
    rows = {}
    for name, values in places.items():
        total = [sum(parts) for parts in zip(values["hipotecaria"], values["lau"], values["otros"])]
        rows[name] = {**values, "total": total}
    rows["TOTAL"] = {kind: [sum(v for v in column if isinstance(v, int)) for column in zip(*(r[kind] for r in rows.values()))]
                     for kind in ("hipotecaria", "lau", "otros", "ejecuciones", "total")}
    return rows


def cgpj_sheet(book: Workbook, title: str, kind: str, rows: dict[str, dict[str, list]], header_row: int) -> None:
    """Títulos, cabecera con los trimestres y el total de 2025, la tabla hasta TOTAL y, debajo, las variaciones."""
    sheet = book.create_sheet(title)
    sheet.cell(2, 2, f"{title.strip()}. Datos por trimestre")
    header = [None, None, *CGPJ_QUARTERS[:4], "Total 2025", CGPJ_QUARTERS[4]]
    for column, text in enumerate(header, start=1):
        sheet.cell(header_row, column, text)
    row = header_row
    for row, (name, values) in enumerate(rows.items(), start=header_row + 1):
        figures = values[kind]
        year = sum(v for v in figures[:4] if isinstance(v, int)) if "-" not in figures[:4] else "-"
        for column, value in enumerate([None, name, *figures[:4], year, figures[4]], start=1):
            sheet.cell(row, column, value)
    start = row + 4
    sheet.cell(start, 3, "Evolución 26-T1/25-T1")
    for offset, name in enumerate(rows, start=1):
        sheet.cell(start + offset, 2, name)
        sheet.cell(start + offset, 3, -0.25)


def cgpj_book(path: Path, level: str = "provincia", rows: dict[str, dict[str, list]] | None = None) -> Path:
    """Libro por provincias o por TSJ con las cinco hojas que lee F09. La del total de lanzamientos lleva dos filas
    de título más, como en el libro real (datos desde la fila 8)."""
    rows = rows or cgpj_rows(level)
    book = Workbook()
    book.active.title = CGPJ_SHEETS[level][0]
    for title, kind in zip(CGPJ_SHEETS[level][1:], ("total", "hipotecaria", "lau", "otros", "ejecuciones")):
        cgpj_sheet(book, title, kind, rows, header_row=7 if kind == "total" else 5)
    book.save(path)
    return path


# --- OCDE, Affordable Housing Database (O11) ------------------------------------------------------

AHD_ROWS = [("Netherlands", 34.06838104, 2021), ("EU", 7.990085845, "-"), ("OECD", 7.07298015, "-"),
            ("Slovak republic", 2.5, 2021), ("Spain", 1.130820313, 2019)]


def ahd_book(path: Path, rows: list[tuple] = AHD_ROWS) -> Path:
    """Hoja `Figure PH4.2.1`: títulos en A y M, datos del gráfico en M (país), N (%) y O (año), nota, cita y fecha."""
    book = Workbook()
    sheet = book.active
    sheet.title = "Figure PH4.2.1"
    sheet["A1"] = "Figure PH4.2.1 Relative size of the social rental housing stock"
    sheet["M1"] = "Data for Figure PH4.2.1 Relative size of the social rental housing stock"
    sheet["A3"] = "Share of social rental dwellings to total number of dwellings, 2022 or latest year available"
    sheet["M3"] = ("Number of social rental dwellings as a share of the total number of dwellings, 2022 or latest "
                   "year available")
    sheet["N5"] = "% of total housing stock"
    for row, (name, value, year) in enumerate(rows, start=6):
        sheet.cell(row, 13, name)
        sheet.cell(row, 14, value)
        sheet.cell(row, 15, year)
    sheet["A8"] = "Notes: 1. For the Netherlands, the social dwelling stock is..."
    sheet["A30"] = ("Please cite this as: OECD (2024), OECD Affordable Housing Database - indicator PH4.2. Social "
                    "rental housing stock, https://oe.cd/ahd.")
    sheet["A33"] = "Last updated"
    sheet["B33"] = datetime(2025, 11, 24)
    book.create_sheet("Figure PH4.2.2")
    book.save(path)
    return path


if __name__ == "__main__":
    municipalities_book(FIXTURES / "ine_codmun.xlsx")
