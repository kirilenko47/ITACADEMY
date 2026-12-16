"""Prueba el lector de los XLS del Boletín online del MIVAU y del MITMS (`src/data/boletin.py`, T05d): sin red.

Los ficheros de ejemplo los crea `tests/fixtures/crear_xls.py` con la forma de cada perfil de la descarga.
"""
from pathlib import Path

import pandas as pd
import pytest

from src.data import boletin, process
from src.data.mivau import PlaceIndex

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
NAMES = process.g01_names(pd.read_csv(ROOT / "data" / "processed" / "g01.csv", dtype=str, keep_default_na=False))
INDEX = PlaceIndex(NAMES)
TOWNS = pd.DataFrame({"codigo": ["04013", "04902", "11027", "14021", "28079", "28161"],
                      "territorio": ["Almería", "Ejido, El", "Puerto de Santa María, El", "Córdoba", "Madrid",
                                     "Villanueva de la Cañada"]})


def read(name: str, **options: object) -> pd.DataFrame:
    return boletin.read_xls(FIXTURES / name, names=NAMES, **options)


def at(data: pd.DataFrame, **where: str) -> pd.DataFrame:
    mask = pd.Series(True, index=data.index)
    for column, wanted in where.items():
        mask &= data[column] == wanted
    return data[mask]


def one(data: pd.DataFrame, **where: str) -> float:
    found = at(data, **where)
    assert len(found) == 1, found
    return float(found["valor"].iloc[0])


def test_monthly_sheet_reads_a_month_per_column() -> None:
    data = read("bol_32101000.xls")
    assert data.attrs["detalle"] == {"forma": "ancha", "hojas": 1}
    assert list(data.columns) == ["periodo", "nivel", "codigo", "territorio", "bandera", "valor"]
    national = at(data, nivel="nacional")
    assert national["periodo"].iloc[0] == "2008M01" and national["periodo"].iloc[-1] == "2026M06"
    assert len(national) == 222 and set(data["bandera"]) == {""}
    assert one(data, nivel="nacional", periodo="2008M01") == 1133  # columna C, fila 13
    assert at(data, codigo="11")["periodo"].max() == "2026M04"  # Cádiz: dos meses menos
    assert one(data, nivel="ccaa", codigo="13", periodo="2026M06") == one(data, nivel="provincia", codigo="28",
                                                                          periodo="2026M06")
    assert set(at(data, codigo="13")["territorio"]) == {"Madrid, Comunidad de"}
    assert data.attrs["comprobaciones"] == ["222 filas de comunidades de una sola provincia copiadas al otro nivel."]


def test_quarterly_sheet_reads_quarters_and_skips_variations() -> None:
    data = read("bol_35101000.xls")
    assert data.attrs["detalle"] == {"forma": "ancha", "hojas": 2}
    assert one(data, nivel="nacional", periodo="2026T2") == 2355
    assert set(data["bandera"]) == {""}  # 35101000 no marca el dato provisional
    assert not data["valor"].isin([1.7, 12.5]).any()  # columnas de "Variación"
    assert at(data, codigo="52", periodo="2023T1").empty  # "n.r"
    assert set(data["periodo"]) == {f"{y}T{q}" for y in (2023, 2024, 2025) for q in range(1, 5)} | {"2026T1", "2026T2"}
    assert set(at(data, codigo="03")["nivel"]) == {"ccaa"} and set(at(data, codigo="33")["nivel"]) == {"provincia"}
    assert data.attrs["sin_codigo"] == ["Ceuta y Melilla (6 filas)"]


def test_annual_sheets_and_two_row_headers() -> None:
    finished = read("bol_32201000.xls")
    assert at(finished, nivel="nacional")["valor"].tolist() == [84091, 80545, 80473, 86609, 80792]
    assert at(finished, nivel="nacional")["periodo"].tolist() == ["2021", "2022", "2023", "2024", "2025"]
    stock = read("bol_33102000.xls")  # XLSX con extensión .xls
    assert set(stock["categoria"]) == {"Total", "Principales", "No principales"}
    assert one(stock, nivel="nacional", categoria="No principales", periodo="2025") == 7528128
    assert one(stock, nivel="provincia", codigo="33", categoria="Total", periodo="2024") == 683732
    assert stock.attrs["sin_codigo"] == ["Ceuta y Melilla (6 filas)"]
    assert len(read("bol_33102000.xls", keep={"categoria": ("Total",)})) == len(stock) // 3


def test_one_sheet_per_quarter_gives_residence_and_nationality() -> None:
    data = read("bol_340101d0.xls")
    assert data.attrs["detalle"] == {"forma": "trimestres", "hojas": 5}
    groups = set(zip(data["residencia"], data["nacionalidad"]))
    assert groups == {("Total", "Total"), ("Residentes en España", "Total"), ("Residentes en España", "Españoles"),
                      ("Residentes en España", "Extranjeros"), ("No residentes en España", "Total"),
                      ("No residentes en España", "Españoles"), ("No residentes en España", "Extranjeros"),
                      ("No consta", "Total")}
    assert at(data, periodo="2025T3", residencia="No consta").empty  # hoja sin esa columna
    assert at(data, periodo="2025T4", codigo="04").empty  # fila que falta
    assert set(at(data, bandera="p")["periodo"]) == {"2026T1"}  # "(**) Primer trimestre de 2026"
    assert one(data, nivel="nacional", periodo="2025T1", residencia="Total") == 1404


def test_mitms_sheet_reads_years_and_months_from_rows() -> None:
    data = read("bolc_09010600.xls")
    assert data.attrs["detalle"] == {"forma": "construccion", "hojas": 1}
    new = at(data, columna="E")
    assert one(new, periodo="2025") == 139016 and one(new, periodo="2026M04") == 10901
    assert new["periodo"].tolist() == ["2025", "2024", "2026M04", "2026M03", "2026M02", "2026M01", "2025M12",
                                       "2025M11"]
    assert at(data, columna="K", periodo="2026M04").empty  # "-"
    assert set(data["nivel"]) == {"nacional"}
    assert len(read("bolc_09010600.xls", keep={"columna": ("E",)})) == 8


def test_mitms_months_must_follow_each_other() -> None:
    rows = [["", "TOTAL NACIONAL"], [2026, "", "Abr", 1, 2], ["", "", "Feb", 3, 4]]
    with pytest.raises(ValueError, match="no sigue"):
        boletin.read_bolc(rows)
    assert len(boletin.read_bolc(rows[:2])) == 2


def test_a_marked_quarter_is_provisional() -> None:
    """Las tablas de F02 (34010110...) marcan el último trimestre: "2º (**)"."""
    rows = [["", "Tabla"], ["", "", "Año 2026", ""], ["", "", "1º", "2º (**)"], ["", "TOTAL NACIONAL", 10, 11]]
    records, _ = boletin.read_wide(rows)
    assert [(r["periodo"], r["bandera"]) for r in records] == [("2026T1", ""), ("2026T2", "p")]


def test_numbers_outside_the_period_columns_fail() -> None:
    rows = [["", "Tabla"], ["", "", "Año 2025", "", "Media"], ["", "", "1º", "2º"],
            ["", "TOTAL NACIONAL", 10, 11, 12], ["", "Andalucía", 5, 6, None, 7]]
    records, _ = boletin.read_wide(rows[:4])
    assert [r["periodo"] for r in records] == ["2025T1", "2025T2"]
    with pytest.raises(ValueError, match=r"fila 5 \(Andalucía\): números en columnas sin periodo: \['F'\]"):
        boletin.read_wide(rows)
    with pytest.raises(ValueError, match="columna C: Celda que no es un número"):
        boletin.read_wide([*rows[:3], ["", "TOTAL NACIONAL", "diez"]])


def test_unknown_labels_fail_unless_dropped() -> None:
    records = [{"etiqueta": label, "periodo": "2025", "bandera": "", "valor": 1.0}
               for label in ("TOTAL NACIONAL", "Andalucía", "Región inventada", "Ceuta y Melilla")]
    with pytest.raises(ValueError, match="Región inventada"):
        boletin.add_places(records, INDEX, "x.xls", drop_uncoded=False)
    data = boletin.add_places(records, INDEX, "x.xls", drop_uncoded=True)
    assert data["codigo"].tolist() == ["00", "01"]
    assert data.attrs["sin_codigo"] == ["Ceuta y Melilla (1 filas)", "Región inventada (1 filas)"]


def test_municipal_names_match_the_ine_list() -> None:
    towns = boletin.MunicipalityIndex(pd.concat([TOWNS, pd.DataFrame({"codigo": ["07040", "04013", "28106"],
                                                                      "territorio": ["Palma", "Almería ", "Madrid"]})]))
    assert towns.find("Ejido (El)", "04") == ("04902", "Ejido, El")
    assert towns.find("Puerto de Santa María", "11") == ("11027", "Puerto de Santa María, El")
    assert towns.find("Madrid", "28") is None  # dos códigos con ese nombre en la provincia
    assert towns.find("Ejido (El)", "14") == ("04902", "Ejido, El")  # bajo otra provincia: único en España
    assert towns.find("Almería", "04") == ("04013", "Almería")  # el primer nombre de un código
    assert towns.find("Palma de Mallorca", "07") == ("07040", "Palma")  # `MUNICIPALITY_ALIASES`
    assert boletin.name_keys("Hospitalet de Llobregat (L')") >= {"l hospitalet de llobregat", "hospitalet de llobregat"}
    assert "elche" in boletin.name_keys("Elche/Elx")


def test_municipal_sheets_in_both_forms(tmp_path: Path) -> None:
    census, rents = tmp_path / "ine_59531.csv", tmp_path / "ine_59060.csv"
    census.write_text("Municipios;Total\n" + "".join(f"{code} {name};1\n" for code, name in TOWNS.values[:4]),
                      encoding="utf-8-sig")
    rents.write_text("Municipio;Periodo;Total\n28079 Madrid;2024;1\n28079 Madrid;2023;1\nResto Madrid;2024;1\n"
                     "28999 Resto de Madrid;2024;1\n28161 Villanueva de la Cañada;2024;1\n"
                     "04902 Ejido (El);2024;1\n", encoding="utf-8-sig")
    towns = [census, rents]
    found = boletin.municipality_list(towns)
    assert found["codigo"].tolist() == ["04013", "04902", "11027", "14021", "28079", "28161", "04902"]
    assert found.attrs["listas"] == ["4 de ine_59531", "2 de ine_59060"]
    data = read("bol_35103500.xls", municipalities=towns, drop_uncoded=True)
    assert data.attrs["detalle"] == {"forma": "municipios", "hojas": 2}
    assert one(data, codigo="04902", periodo="2009T1", medida="Valor tasado", antiguedad="Total") == 1145.8
    assert one(data, codigo="14021", periodo="2009T1", medida="Número de tasaciones", antiguedad="Total") == 1738
    assert at(data, codigo="28079", periodo="2009T1")["medida"].tolist() == ["Número de tasaciones"]  # valor "n.r"
    assert set(at(data, periodo="2009T1")["antiguedad"]) == {"Total"}
    assert one(data, codigo="11027", periodo="2026T2", medida="Número de tasaciones", antiguedad="Total") == 336
    assert set(at(data, periodo="2026T2")["antiguedad"]) == {"Hasta 5 años", "Más de 5 años", "Total"}
    assert at(data, codigo="04902", periodo="2026T2", antiguedad="Hasta 5 años", medida="Valor tasado").empty
    assert set(data["nivel"]) == {"municipio"} and set(data["bandera"]) == {""}
    assert data.attrs["sin_codigo"] == ["Villanueva Inventada (Madrid; candidatos: 28161 Villanueva de la Cañada) (1 filas)"]
    assert at(data, codigo="14021", periodo="2026T2")["valor"].tolist() == [1600, 1610, 50, 52]
    assert data.attrs["comprobaciones"] == [
        "5 municipios con código del INE (lista: 4 de ine_59531, 2 de ine_59060).",
        "2 celdas de valor con un texto que no es un número, leídas como vacías: T2A2026!D23 = '.'; T2A2026!H23 = 'º'."]
    with pytest.raises(ValueError, match="municipios sin código del INE: Villanueva Inventada \\(Madrid; candidatos"):
        read("bol_35103500.xls", municipalities=towns)
    with pytest.raises(ValueError, match="necesitan las tablas ine_59531, ine_59060"):
        read("bol_35103500.xls")
