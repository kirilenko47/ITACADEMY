"""Prueba el lector de las series del CGPJ (`src/data/cgpj.py`, F09, T05e): sin red.

Los libros de ejemplo salen de `tests/books.py` con la forma de los perfiles `cgpj_provincias` y `cgpj_tsj`: cabecera
de trimestres en la fila 5 (en la 7 en la hoja del total), tabla hasta TOTAL y, debajo, las tasas de variación.
"""
from pathlib import Path

import pandas as pd
import pytest

from src.data import cgpj, process
from tests.books import cgpj_book, cgpj_rows

FIXTURES = Path(__file__).parent / "fixtures"
# Nombres de G01 para las comunidades de una provincia y las abreviadas del libro por TSJ.
EXTRA = {("ccaa", "madrid, comunidad de"): ("13", "Madrid, Comunidad de"), ("provincia", "madrid"): ("28", "Madrid"),
         ("ccaa", "cantabria"): ("06", "Cantabria"), ("provincia", "cantabria"): ("39", "Cantabria"),
         ("ccaa", "castilla y leon"): ("07", "Castilla y León"), ("ccaa", "castilla - la mancha"): ("08", "Castilla - La Mancha")}


@pytest.fixture(scope="module")
def names() -> dict:
    return {**process.g01_names(process.build_regions(FIXTURES)), **EXTRA}


def values(data: pd.DataFrame, code: str, measure: str) -> list[float]:
    rows = data[(data["codigo"] == code) & (data["medida"] == measure)].sort_values("periodo")
    return rows["valor"].tolist()


def test_sheet_names_are_found_in_both_books() -> None:
    for level in ("provincia", "ccaa"):
        from tests.books import CGPJ_SHEETS
        found = cgpj.find_sheets(CGPJ_SHEETS[level])
        assert list(found) == [cgpj.TOTAL, cgpj.MORTGAGE, cgpj.LEASE, cgpj.OTHER, cgpj.FORECLOSURES]
    with pytest.raises(ValueError, match="Hoja de 'Lanzamientos por la Ley"):
        cgpj.find_sheets(["Lanzamientos pract. Total prov", "Lanzamientos E.hipotecaria prov",
                          "Lanzamientos. Otros prov", " Ej.Hipot por provincias"])


def test_province_book_gives_quarters_until_total_and_skips_the_rates(tmp_path: Path, names: dict) -> None:
    data = cgpj.read_book(cgpj_book(tmp_path / "p.xlsx"), "provincia", names)
    assert set(data["nivel"]) == {"provincia", "nacional"} and set(data["codigo"]) == {"04", "48", "00"}
    assert sorted(data["periodo"].unique()) == ["2025T1", "2025T2", "2025T3", "2025T4", "2026T1"]
    assert values(data, "04", cgpj.TOTAL) == [31, 34, 34, 39, 28]  # la hoja del total: cabecera en la fila 7
    assert values(data, "04", cgpj.FORECLOSURES) == [30, 31, 33, 35]  # "-" en 2025T3: sin dato
    assert values(data, "00", cgpj.LEASE) == [35, 37, 39, 41, 30]
    assert data["valor"].min() >= 0  # las tasas de variación de debajo no entran
    checks = data.attrs["comprobaciones"]
    assert checks[0] == ("Lanzamientos pract. Total prov: 2 territorios y España, 2025T1 … 2026T1; 3 de 3 sumas "
                         "anuales cuadran con sus trimestres.")
    assert "; 2 de 2 sumas anuales" in checks[4]  # Almería no entra: le falta un trimestre de las ejecuciones
    assert checks[-1] == "Los tres tipos de lanzamiento suman el total en 15 de 15 filas con los cuatro datos."


def test_tsj_book_maps_regions_and_matches_the_provinces(tmp_path: Path, names: dict) -> None:
    provinces = cgpj.read_book(cgpj_book(tmp_path / "p.xlsx"), "provincia", names)
    regions = cgpj.read_book(cgpj_book(tmp_path / "t.xlsx", "ccaa"), "ccaa", names)
    assert set(regions["codigo"]) == {"01", "16", "00"}
    both = pd.concat([provinces, regions], ignore_index=True)
    text = cgpj.provinces_vs_regions(both, {"04": "01", "48": "16"})
    assert text == "Suma de las provincias frente al TSJ de su comunidad: 49 de 49 cifras iguales."
    changed = both.copy()
    changed.loc[(changed["codigo"] == "16") & (changed["nivel"] == "ccaa"), "valor"] += 1
    assert cgpj.provinces_vs_regions(changed, {"04": "01", "48": "16"}).endswith("difieren en 16 (25).")


def test_the_national_row_is_compared_with_the_sum_of_the_provinces(tmp_path: Path, names: dict) -> None:
    data = cgpj.read_book(cgpj_book(tmp_path / "p.xlsx"), "provincia", names)
    assert cgpj.national_vs_provinces(data) == "España frente a la suma de las provincias: 25 de 25 cifras iguales."
    data.loc[(data["nivel"] == "nacional") & (data["periodo"] == "2025T1") & (data["medida"] == cgpj.OTHER), "valor"] += 1
    assert cgpj.national_vs_provinces(data).endswith(
        "24 de 25 cifras iguales; no en 1 (por ejemplo, Otros lanzamientos 2025T1: 3 y 4).")


def test_tsj_abbreviations_and_single_province_regions_get_their_code(names: dict) -> None:
    index = cgpj.PlaceIndex(names)
    assert cgpj.locate("MADRID, COMUNIDAD", "ccaa", index) == ("ccaa", "13", "Madrid, Comunidad de")
    assert cgpj.locate("CANTABRIA", "ccaa", index) == ("ccaa", "06", "Cantabria")
    assert cgpj.locate("PAÍS VASCO", "ccaa", index) == ("ccaa", "16", "País Vasco")
    assert cgpj.locate("TOTAL", "provincia", index) == ("nacional", "00", "España")
    with pytest.raises(ValueError, match="Territorio sin código en G01"):
        cgpj.locate("GUADALAJARA", "provincia", index)


def test_a_name_with_the_same_words_as_one_g01_name_gets_its_code(names: dict) -> None:
    index = cgpj.PlaceIndex(names)
    assert cgpj.words("CASTILLA - LEÓN") == cgpj.words("Castilla y León") == {"castilla", "leon"}
    assert cgpj.locate("CASTILLA - LEÓN", "ccaa", index) == ("ccaa", "07", "Castilla y León")
    assert cgpj.locate("CASTILLA-LA MANCHA", "ccaa", index) == ("ccaa", "08", "Castilla - La Mancha")
    assert cgpj.by_words("CASTILLA", "ccaa", index) is None  # ninguna comunidad tiene solo esa palabra
    twins = cgpj.PlaceIndex({**names, ("ccaa", "leon y castilla"): ("99", "León y Castilla")})
    assert cgpj.by_words("CASTILLA - LEÓN", "ccaa", twins) is None  # dos comunidades con las mismas palabras


def test_tsj_book_lists_the_names_that_differ_from_g01(tmp_path: Path, names: dict) -> None:
    rows = {("CASTILLA - LEÓN" if name == "PAÍS VASCO" else name): values for name, values in cgpj_rows("ccaa").items()}
    data = cgpj.read_book(cgpj_book(tmp_path / "t.xlsx", "ccaa", rows), "ccaa", names)
    assert set(data["codigo"]) == {"01", "07", "00"}
    assert data.attrs["comprobaciones"][-2] == "1 nombres del libro distintos de los de G01: CASTILLA - LEÓN → Castilla y León."


def test_every_unknown_name_of_every_sheet_is_reported_at_once(tmp_path: Path, names: dict) -> None:
    rows = cgpj_rows("provincia")
    rows = {("GUADALAJARA" if name == "BIZKAIA" else "SORIA" if name == "ALMERIA" else name): values
            for name, values in rows.items()}
    with pytest.raises(ValueError) as error:
        cgpj.read_book(cgpj_book(tmp_path / "p.xlsx", rows=rows), "provincia", names)
    message = str(error.value)
    assert message.startswith("p.xlsx: Hoja 'Lanzamientos pract. Total prov': territorios sin código en G01 "
                              "(provincia): SORIA, GUADALAJARA | Hoja 'Lanzamientos E.hipotecaria prov'")
    assert message.count(" | ") == 4  # las cinco hojas


def test_parts_that_do_not_add_up_and_a_text_cell_are_reported(tmp_path: Path, names: dict) -> None:
    rows = cgpj_rows("provincia")
    rows["BIZKAIA"]["hipotecaria"][0] = 6  # la hoja del total sigue con 5: los tipos ya no suman el total
    data = cgpj.read_book(cgpj_book(tmp_path / "p.xlsx", rows=rows), "provincia", names)
    assert data.attrs["comprobaciones"][-1] == ("Los tres tipos de lanzamiento suman el total en 14 de 15 filas con "
                                                "los cuatro datos; no en 1 (por ejemplo, 48 2025T1: 23 y 22).")
    rows["TOTAL"]["lau"][1] = "n.d."
    with pytest.raises(ValueError, match="Celda que no es una cifra: 'n.d.'"):
        cgpj.read_book(cgpj_book(tmp_path / "q.xlsx", rows=rows), "provincia", names)


def test_numbers_in_text_cells_use_the_spanish_thousands_point() -> None:
    assert cgpj.number("1.234") == 1234.0 and cgpj.number("12.345.678") == 12345678.0
    assert cgpj.number("1.234,5") == 1234.5 and cgpj.number("1.5") == 1.5 and cgpj.number(7) == 7.0
    assert cgpj.number("-") is None and cgpj.number(None) is None


def test_an_annual_total_that_is_not_the_sum_of_its_quarters_is_reported(names: dict) -> None:
    sheet = pd.DataFrame([
        [None, "Título", None, None, None, None, None],
        [None, None, "25-T1", "25-T2", "25-T3", "25-T4", "Total 2025"],
        [None, "ALMERIA", 1, 2, 3, 4, 11],
        [None, "TOTAL", 1, 2, 3, 4, 10],
        [None, None, None, None, None, None, None],
        [None, "ALMERIA", -0.5, 0.1, 0.2, 0.3, 0.4],
    ])
    data, checks = cgpj.read_sheet(sheet, "Hoja", cgpj.TOTAL, "provincia", cgpj.PlaceIndex(names))
    assert len(data) == 8
    assert checks == ["Hoja: 1 territorios y España, 2025T1 … 2025T4; 1 de 2 sumas anuales cuadran con sus "
                      "trimestres (no: Almería 2025)."]
    with pytest.raises(ValueError, match="no acaba en una fila TOTAL"):
        cgpj.read_sheet(sheet.iloc[:3], "Hoja", cgpj.TOTAL, "provincia", cgpj.PlaceIndex(names))
