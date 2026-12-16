"""Prueba el lector del libro de SERPAVI del MIVAU (`src/data/serpavi.py`, A04, T05e): sin red.

El libro de ejemplo sale de `tests/books.py` (la forma del perfil `data/raw/perfiles/mivau_serpavi.md`) y los nombres
de G01, de la tabla 6150 de ejemplo.
"""
from pathlib import Path

import pandas as pd
import pytest

from src.data import process, serpavi
from tests.books import SERPAVI_FIELDS, serpavi_book

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def names() -> dict:
    raw = FIXTURES.parent / "fixtures"
    regions = process.build_regions(raw)  # lee ine_6150.csv por su nombre del registro
    return process.g01_names(regions)


def test_fields_give_measure_type_statistic_and_year() -> None:
    assert serpavi.parse_field("ALQM2_LV_M_VC_24") == (serpavi.RENT_M2, "Vivienda colectiva", "Mediana", "2024")
    assert serpavi.parse_field("BI_ALVHEPCO_TVU_11") == (serpavi.COUNT, "Vivienda unifamiliar", "Total", "2011")
    assert serpavi.parse_field("SLVM2_75_VC_15") == (serpavi.AREA, "Vivienda colectiva", "Percentil 75", "2015")
    assert serpavi.parse_field("LITCCAA") is None and serpavi.parse_field("ALQM2_LV_M_VC") is None


def test_book_gives_regions_provinces_and_the_national_counts(tmp_path: Path, names: dict) -> None:
    data = serpavi.read_book(serpavi_book(tmp_path / "serpavi.xlsx"), names)
    assert list(data.columns) == ["nivel", "codigo", "territorio", "valor", "medida", "tipologia", "estadistico",
                                  "periodo"]
    assert set(data["nivel"]) == {"nacional", "ccaa", "provincia"}
    national = data[data["nivel"] == "nacional"]
    assert set(national["medida"]) == {serpavi.COUNT} and set(national["periodo"]) == {"2023", "2024"}
    spain_2024 = national[(national["periodo"] == "2024") & (national["tipologia"] == "Vivienda colectiva")]
    # Andalucía, País Vasco, Ceuta y Melilla: 1024, 2024, 3024 y 4024 viviendas.
    assert spain_2024["valor"].tolist() == [10096.0]
    almeria = data[(data["nivel"] == "provincia") & (data["codigo"] == "04") & (data["medida"] == serpavi.RENT_M2)]
    assert almeria[["periodo", "estadistico", "valor"]].values.tolist() == [["2023", "Mediana", 5.73],
                                                                           ["2024", "Mediana", 5.74]]
    basque = data[(data["nivel"] == "ccaa") & (data["codigo"] == "16")]
    assert basque[["medida", "tipologia", "periodo", "territorio"]].values.tolist() == [
        [serpavi.COUNT, "Vivienda colectiva", "2024", "País Vasco"]]  # el nombre de G01, no el del libro
    checks = data.attrs["comprobaciones"]
    assert "Hoja CCAA: la última fila, sin etiqueta, es el total de España (solo recuentos, 4 celdas)" in checks[0]
    assert any("1 nombres distintos de G01 (manda el código): País Vasco/Euskadi (País Vasco)" in c for c in checks)
    assert any(c.endswith("vivienda colectiva) en algún año: País Vasco: ningún año.") for c in checks)
    assert checks[-1] == "Total de España frente a la suma de las comunidades: 4 de 4 iguales."
    assert data.attrs["detalle"]["hojas_leidas"] == ["CCAA", "Provincias"]


def test_an_unknown_field_or_code_or_description_fails(tmp_path: Path, names: dict) -> None:
    with pytest.raises(ValueError, match="campos que el lector no reconoce: \\['ALQM2_LV_M_VX_24'\\]"):
        serpavi.read_book(serpavi_book(tmp_path / "a.xlsx", extra_field="ALQM2_LV_M_VX_24"), names)
    madrid = [("13", "Comunidad de Madrid")]
    with pytest.raises(ValueError, match="códigos que no están en G01: \\['13'\\]"):
        serpavi.read_book(serpavi_book(tmp_path / "b.xlsx", ccaa=madrid), names)
    with pytest.raises(ValueError, match="Metadatos y hojas no casan"):
        serpavi.read_book(serpavi_book(tmp_path / "c.xlsx", described=SERPAVI_FIELDS[:-1]), names)
    with pytest.raises(ValueError, match="necesita G01"):
        serpavi.read_book(tmp_path / "c.xlsx", None)


def test_total_check_reports_the_first_difference() -> None:
    data = pd.DataFrame({
        "nivel": ["nacional", "ccaa", "ccaa"], "medida": [serpavi.COUNT] * 3, "periodo": ["2024"] * 3,
        "tipologia": ["Vivienda colectiva"] * 3, "valor": [100.0, 60.0, 30.0],
    })
    assert serpavi.total_check(data) == ("Total de España frente a la suma de las comunidades: 0 de 1 iguales; "
                                         "difiere en 2024 Vivienda colectiva (por ejemplo, 2024 Vivienda colectiva: "
                                         "100 y 90).")
