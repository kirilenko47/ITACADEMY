"""Crea los XLS de ejemplo de `tests/fixtures/` (se ejecuta a mano, una vez).

Imitan la forma de los ficheros del Boletín online vista en sus perfiles (`data/raw/perfiles/`): hojas anchas con un
mes, un trimestre o un año por columna, un libro con una hoja por trimestre (340101d0), uno con una hoja por trimestre
y municipio (35103500), un XLSX con extensión .xls (33102000) y una hoja del MITMS con años y meses en filas
(09010600). Las cifras son inventadas, salvo las que el test compara con un valor de control.
Necesita LibreOffice (`soffice`) para pasar de XLSX a XLS; los tests solo leen el XLS ya creado.
Uso: `python tests/fixtures/crear_xls.py`.
"""
import subprocess
import tempfile
from pathlib import Path

from openpyxl import Workbook

HERE = Path(__file__).parent
MONTHS = ["Ene.", "Feb.", "Mar.", "Abr.", "May.", "Jun.", "Jul.", "Ago.", "Sep.", "Oct.", "Nov.", "Dic."]
SHORT_MONTHS = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def monthly_book(title: str = "Número de viviendas libres terminadas. Series mensuales.", months: int = 222,
                 start: int = 2008) -> Workbook:
    """Hoja ancha como 32101000: títulos en B7 y B8, años en la fila 11 ("2008 por meses"), meses en la 12 y
    datos desde la 13, un mes por columna desde C. Cádiz tiene dos meses menos. Notas al pie."""
    book = Workbook()
    sheet = book.active
    sheet.title = "Tabla 3.2"
    sheet.cell(7, 2, "Tabla 3.2. Vivienda libre.")
    sheet.cell(8, 2, title)
    sheet.cell(10, 2, "Unidad: vivienda")
    for column, index in enumerate(range(months), start=3):
        year, month = divmod(index, 12)
        if month == 0:
            sheet.cell(11, column, f"{start + year} por meses")
        sheet.cell(12, column, MONTHS[month])
    rows = {"TOTAL NACIONAL": months, "Andalucía": months, "Almería": months, "Cádiz": months - 2,
            "Madrid (Comunidad de)": months}
    for row, (label, filled) in enumerate(rows.items(), start=13):
        sheet.cell(row, 2, label)
        for column in range(3, 3 + filled):
            sheet.cell(row, column, 1000 + row * 10 + column)
    sheet.cell(19, 2, "NOTA.- Datos estimados de viviendas libres terminadas.")
    sheet.cell(20, 2, "Fuente: Ministerio de Vivienda y Agenda Urbana.")
    return book


def quarterly_book() -> Workbook:
    """Una hoja por trimestre. `3t 2025` no tiene la columna "No consta" (otra forma, como 35103500,
    que pasa de 6 a 10 columnas). `4t 2025` tiene una fila de datos menos (la misma forma)."""
    book = Workbook()
    book.remove(book.active)
    quarters = [("1t 2025", "Primer"), ("2t 2025", "Segundo"), ("3t 2025", "Tercer"), ("4t 2025", "Cuarto"), ("1t 2026", "Primer")]
    for name, ordinal in quarters:
        sheet = book.create_sheet(name)
        sheet.cell(7, 2, "Tabla 1.6. Número de transacciones inmobiliarias según residencia del comprador y nacionalidad")
        prefix = "(**) " if name == "1t 2026" else ""
        sheet.cell(10, 2, f"{prefix}{ordinal} trimestre de {name[-4:]}")
        header = ["TOTAL", "Residentes en España", "", "", "No residentes en España", "", "", "No consta"]
        last_column = 11 if name != "3t 2025" else 10
        for column, text in enumerate(header[: last_column - 3], start=4):
            sheet.cell(12, column, text or None)
        for column, text in enumerate(["Total", "Españoles", "Extranjeros", "Total", "Españoles", "Extranjeros"], start=5):
            sheet.cell(13, column, text)
        labels = ["TOTAL NACIONAL", "Andalucía", "Almería"] if name != "4t 2025" else ["TOTAL NACIONAL", "Andalucía"]
        for row, label in enumerate(labels, start=14):
            sheet.cell(row, 2, label)
            for column in range(4, last_column + 1):
                sheet.cell(row, column, float(row * 100 + column))
    return book


def wide_quarterly_book() -> Workbook:
    """Hojas anchas trimestrales como 35101000: "Año 2025" sobre "1º", "2º" (sin marca de provisional, como la real) y
    columnas de "Variación" en la última hoja; "n.r" y una fila de Ceuta y Melilla sin datos en la primera."""
    book = Workbook()
    book.remove(book.active)
    labels = ["TOTAL NACIONAL", "Andalucía", "Almería", "Asturias (Principado de )", "Madrid (Comunidad de)",
              "Ceuta y Melilla", "Ceuta", "Melilla"]
    for name, years, last in (("2023, 2024", (2023, 2024), 4), ("2025, 2026", (2025, 2026), 2)):
        sheet = book.create_sheet(name)
        sheet.cell(7, 2, "Tabla 1")
        sheet.cell(8, 2, "Valor tasado medio de vivienda libre")
        sheet.cell(11, 2, "Unidad: euros / m2")
        column = 3
        periods = []
        for year in years:
            sheet.cell(12, column, f"Año {year}")
            sheet.cell(13, column, "(trimestre)")
            for quarter in range(1, (last if year == years[-1] else 4) + 1):
                sheet.cell(14, column, f"{quarter}º")
                periods.append(column)
                column += 1
        if name == "2025, 2026":
            sheet.cell(12, column, "Variación")
            sheet.cell(14, column, "Trimestral")
            sheet.cell(14, column + 1, "Anual")
        for row, label in enumerate(labels, start=15):
            sheet.cell(row, 2, label)
            if name == "2023, 2024" and label == "Ceuta y Melilla":
                continue
            for column in periods:
                sheet.cell(row, column, "n.r" if (label == "Melilla" and column == periods[0]) else row * 100 + column + 0.5)
            if name == "2025, 2026":
                sheet.cell(row, periods[-1] + 1, 1.7)
                sheet.cell(row, periods[-1] + 2, 12.5)
        sheet.cell(15 + len(labels) + 1, 2, "n.r: el dato no es representativo o no existen observaciones")
    sheet = book["2025, 2026"]
    sheet.cell(15, 8, 2355.0)  # TOTAL NACIONAL, 2T 2026 (columna H)
    return book


def annual_book(title: str, values: dict[str, list[float]], first: int = 2021) -> Workbook:
    """Hoja ancha anual como 32201000: años como números en la fila 11 y datos desde la 12."""
    book = Workbook()
    sheet = book.active
    sheet.title = "Tabla 3.2."
    sheet.cell(7, 2, "Tabla 3.2. Vivienda libre.")
    sheet.cell(8, 2, title)
    sheet.cell(10, 2, "Unidad: vivienda")
    width = len(next(iter(values.values())))
    for column in range(width):
        sheet.cell(11, 3 + column, first + column)
    for row, (label, numbers) in enumerate(values.items(), start=12):
        sheet.cell(row, 2, label)
        for column, number in enumerate(numbers):
            sheet.cell(row, 3 + column, number)
    sheet.cell(12 + len(values), 2, "NOTA.- Datos estimados.")
    return book


def stock_book() -> Workbook:
    """XLSX como 33102000: cada año abarca tres columnas (Total, Principales y "No" sobre "principales")."""
    book = Workbook()
    sheet = book.active
    sheet.title = "Tabla 2"
    sheet.cell(7, 2, "Tabla 2.")
    sheet.cell(9, 2, "Viviendas principales y no principales por comunidades autónomas y provincias.")
    sheet.cell(11, 2, "Unidad: vivienda")
    for index, year in enumerate((2024, 2025)):
        column = 3 + 3 * index
        sheet.cell(12, column, year)
        for offset, (top, bottom) in enumerate((("Total", None), ("Principales", None), ("No", "principales"))):
            sheet.cell(13, column + offset, top)
            if bottom:
                sheet.cell(14, column + offset, bottom)
    rows = {"TOTAL NACIONAL": (27004765, 19400000, 7604765, 27099556, 19571428, 7528128),
            "Andalucía": (4743909, 3400000, 1343909, 4763651, 3415344, 1348307),
            "Asturias (Ppdo. de )": (683732, 450000, 233732, 685892, 453709, 232183),
            "Ceuta y Melilla": (58634, 49000, 9634, 58650, 49656, 8994)}
    for row, (label, numbers) in enumerate(rows.items(), start=15):
        sheet.cell(row, 2, label)
        for column, number in enumerate(numbers, start=3):
            sheet.cell(row, column, number)
    sheet.cell(20, 2, "(*) Datos provisionales.")
    return book


def construction_book() -> Workbook:
    """Hoja APAREJA_6 del MITMS (09010600): años en A, meses en C (del más reciente al más antiguo) y valores
    sin nombre de columna desde D. La columna E es la obra nueva."""
    book = Workbook()
    sheet = book.active
    sheet.title = "APAREJA_6"
    sheet.cell(2, 1, "6.- VISADOS DE DIRECCIÓN DE OBRA. OBRA NUEVA, AMPLIACIÓN Y/O REFORMA DE EDIFICIOS")
    sheet.cell(4, 1, "N.º de viviendas y superficie media según tipo de obra y destino principal")
    sheet.cell(6, 1, "TOTAL NACIONAL")
    for row, (year, total, new) in enumerate(((2025, 166426, 139016), (2024, 154357, 127721)), start=8):
        sheet.cell(row, 1, year)
        for column, number in enumerate((total, new, 26430, 112533, 53, 3026, 24384, 190.0069996), start=4):
            sheet.cell(row, column, number)
    months = [(2026, 3), (2026, 2), (2026, 1), (2026, 0), (2025, 11), (2025, 10)]
    for row, (year, month) in enumerate(months, start=11):
        if row == 11 or month == 11:
            sheet.cell(row, 1, year)
        sheet.cell(row, 3, SHORT_MONTHS[month])
        new = 10901 if (year, month) == (2026, 3) else 10000 + row
        for column, number in enumerate((new + 2214, new, 2195, 8704, 2, 263, 1951, "-"), start=4):
            sheet.cell(row, column, number)
    sheet.cell(18, 2, "Fuente: M. Transportes y Movilidad Sostenible Fecha: 28/09/2026")
    return book


def municipal_book() -> Workbook:
    """Una hoja por trimestre como 35103500: forma antigua (6 columnas, solo total) y nueva (10 columnas, por
    antigüedad). La provincia sale en el primer municipio; "Córdaba" es una errata del fichero real."""
    book = Workbook()
    book.remove(book.active)
    old = book.create_sheet("T1A2009 ")
    old.cell(8, 2, "Tabla 5.")
    old.cell(13, 2, "Primer trimestre de 2009")
    for column, text in enumerate(("Provincia", "Municipio", "Valor medio", None, "Tasaciones"), start=2):
        old.cell(17, column, text)
    old.cell(18, 4, "Total")
    old.cell(18, 6, "Total")
    rows = [("Almería", "Almería", 1477.4, 867), (None, "Ejido (El)", 1145.8, 513),
            ("Cádiz", "Puerto de Santa María", 1651.7, 499), ("Córdaba", "Córdoba", 1534, 1738),
            ("Madrid", "Madrid", "n.r", 4)]
    for row, (province, town, mean, count) in enumerate(rows, start=20):
        for column, cell in enumerate((province, town, mean, None, count), start=2):
            old.cell(row, column, cell)
    old.cell(26, 2, "n.r: el dato no es representativo o no existen observaciones")
    new = book.create_sheet("T2A2026")
    new.cell(12, 2, "Segundo trimestre de 2026 (*)")
    new.cell(13, 2, "(*) Para acceder a la información de años anteriores consulte las pestañas")
    for column, text in enumerate(("Provincia", "Municipio", "Valor tasado de vivienda", None, None, None,
                                   "Número de tasaciones"), start=2):
        new.cell(15, column, text)
    for start in (4, 8):
        for offset, text in enumerate(("Hasta cinco años", "Con más de cinco años", "Total")):
            new.cell(16, start + offset, text)
        new.cell(17, start, "de antigüedad")
        new.cell(17, start + 1, "de antigüedad")
    rows = [("Almería", "Almería", 2397.6, 1769.2, 1796.4, 88, 635, 723),
            (None, "Ejido (El)", "n.r", 1360.8, 1371.6, 20, 352, 372),
            ("Cádiz", "Puerto de Santa María", 2722.1, 2555, 2559.3, 26, 310, 336),
            ("Madrid", "Madrid", 5000.1, 4500.2, 4600.3, 900, 9000, 9900),
            (None, "Villanueva Inventada", 1000.0, 1000.0, 1000.0, 1, 1, 2),
            ("Córdaba", "Córdoba", ".", 1600.0, 1610.0, "º", 50, 52)]
    for row, values in enumerate(rows, start=18):
        for column, cell in enumerate((*values[:5], None, *values[5:]), start=2):
            new.cell(row, column, cell)
    return book


def save_as_xls(book: Workbook, name: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / f"{Path(name).stem}.xlsx"
        book.save(source)
        subprocess.run(["soffice", "--headless", "--convert-to", "xls", "--outdir", tmp, str(source)], check=True)
        (HERE / name).write_bytes((Path(tmp) / f"{Path(name).stem}.xls").read_bytes())


def save_as_xlsx(book: Workbook, name: str) -> None:
    """El MIVAU sirve 33100500 y 33102000 como XLSX con extensión .xls."""
    book.save(HERE / name)


if __name__ == "__main__":
    save_as_xls(monthly_book(), "bol_32101000.xls")
    save_as_xls(quarterly_book(), "bol_340101d0.xls")
    save_as_xls(wide_quarterly_book(), "bol_35101000.xls")
    save_as_xls(monthly_book("Número de calificaciones definitivas.", months=18, start=2025), "bol_31205000.xls")
    save_as_xls(annual_book("Número de viviendas libres terminadas.", {
        "TOTAL NACIONAL": [84091, 80545, 80473, 86609, 80792], "Andalucía": [17000, 16500, 16936, 18985, 17633],
        "Madrid (Comunidad de)": [15000, 14000, 13000, 12000, 11000], "Ceuta": [22, 30, 22, 71, 16],
        "Melilla": [148, 120, 148, 182, 0]}), "bol_32201000.xls")
    save_as_xls(annual_book("Número de calificaciones definitivas.", {
        "TOTAL NACIONAL": [10637, 9000, 8847, 14371, 12858], "Andalucía": [2000, 1900, 1800, 2500, 2100],
        "Madrid (Comunidad de)": [3000, 2800, 2600, 4000, 3500], "Ceuta": [0, 0, 0, 0, 0]}), "bol_31306000.xls")
    save_as_xlsx(stock_book(), "bol_33102000.xls")
    save_as_xls(construction_book(), "bolc_09010600.xls")
    save_as_xls(municipal_book(), "bol_35103500.xls")
