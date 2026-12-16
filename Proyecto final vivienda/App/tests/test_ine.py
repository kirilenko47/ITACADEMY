"""Prueba el lector de los CSV del INE (`src/data/ine.py`) con los ficheros de `tests/fixtures/`, y el de los microdatos
del Censo 2021 con un Parquet de ejemplo (`tests/censo.py`): sin red."""
import io
import math
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from src.data import ine

FIXTURES = Path(__file__).parent / "fixtures"
NAMES = {
    ("ccaa", "andalucia"): ("01", "Andalucía"),
    ("ccaa", "ceuta"): ("18", "Ceuta"),
    ("provincia", "almeria"): ("04", "Almería"),
    ("provincia", "bizkaia"): ("48", "Bizkaia"),
}


def test_numbers_use_thousands_dots_and_decimal_commas() -> None:
    values = pd.Series(["19.874.860", "111,095", "-0,8", "100", "", '""', "52.972.994,190025"])
    numbers = ine.parse_numbers(values).tolist()
    assert numbers[:4] == [19874860.0, 111.095, -0.8, 100.0]
    assert math.isnan(numbers[4]) and math.isnan(numbers[5])
    assert numbers[6] == pytest.approx(52972994.190025)


@pytest.mark.parametrize("bad", ["1.5", "0.123", "abc", "12,3,4", "1.23,4"])
def test_numbers_in_another_format_fail(bad: str) -> None:
    """"1.5" y "0.123" no son números del INE: leerlos como 15 y 123 sería un error silencioso."""
    with pytest.raises(ValueError, match="no son números del INE"):
        ine.parse_numbers(pd.Series(["1,0", bad]))


@pytest.mark.parametrize(
    ("label", "period", "kind", "start", "spanish"),
    [
        ("2026T2", "2026T2", "T", date(2026, 4, 1), "2T 2026"),
        ("2026M08", "2026M08", "M", date(2026, 8, 1), "agosto de 2026"),
        ("2026S2", "2026S2", "S", date(2026, 7, 1), "2S 2026"),
        ("2025", "2025", "A", date(2025, 1, 1), "2025"),
        ("1 de julio de 2026", "2026-07-01", "F", date(2026, 7, 1), "1 de julio de 2026"),
        ("1 de Enero de 2021", "2021-01-01", "F", date(2021, 1, 1), "1 de enero de 2021"),
    ],
)
def test_periods(label: str, period: str, kind: str, start: date, spanish: str) -> None:
    assert ine.normalize_period(label) == period
    assert ine.frequency(period) == kind
    assert ine.period_start(period) == start
    assert ine.spanish_period(period) == spanish


def test_unknown_period_fails() -> None:
    with pytest.raises(ValueError, match="formato desconocido"):
        ine.normalize_period("2026Q2")


def test_table_gives_places_and_drops_empty_values() -> None:
    """El INE publica vacío el periodo siguiente: no es un dato."""
    data = ine.read_table(FIXTURES / "ine_79563.csv")
    assert list(data.columns) == [
        "General, vivienda nueva y de segunda mano", "Índices y tasas", "periodo", "nivel", "codigo", "territorio", "valor"
    ]
    assert len(data) == 7 and "2026T3" not in set(data["periodo"])
    national = data[data["nivel"] == "nacional"]
    assert set(national["codigo"]) == {"00"} and set(national["territorio"]) == {"España"}
    andalucia = data[data["codigo"] == "01"]
    assert andalucia[["nivel", "territorio", "periodo", "valor"]].values.tolist() == [["ccaa", "Andalucía", "2026T2", 113.2]]


def test_most_precise_place_wins_and_levels_filter() -> None:
    data = ine.read_table(FIXTURES / "ine_6150.csv")
    almeria = data[data["codigo"] == "04"]
    assert almeria["nivel"].tolist() == ["provincia"] and almeria["territorio"].tolist() == ["Almería"]
    assert set(data["nivel"]) == {"nacional", "ccaa", "provincia"}
    upper = ine.read_table(FIXTURES / "ine_6150.csv", levels=("nacional", "ccaa"))
    assert set(upper["nivel"]) == {"nacional", "ccaa"}


def test_places_without_code_need_g01() -> None:
    with pytest.raises(ValueError, match="sin código"):
        ine.read_table(FIXTURES / "ine_60132.csv")
    data = ine.read_table(FIXTURES / "ine_60132.csv", names=NAMES)
    assert dict(zip(data["territorio"], data["codigo"])) == {"España": "00", "Andalucía": "01", "Ceuta": "18"}


def test_coded_places_take_the_g01_name_and_unknown_codes_fail() -> None:
    names = {**NAMES, ("ccaa", "andalucia"): ("01", "Andalucía (G01)")}
    data = ine.read_table(FIXTURES / "ine_79563.csv", names=names)
    assert "Andalucía (G01)" in set(data["territorio"])
    with pytest.raises(ValueError, match="no está en G01"):
        ine.read_table(FIXTURES / "ine_79563.csv", names={("ccaa", "ceuta"): ("18", "Ceuta")})


def test_table_without_period_column_takes_a_fixed_period() -> None:
    with pytest.raises(ValueError, match="no tiene columna 'Periodo'"):
        ine.read_table(FIXTURES / "ine_59531.csv")
    data = ine.read_table(FIXTURES / "ine_59531.csv", period="2021", levels=("nacional", "ccaa", "provincia"))
    assert set(data["periodo"]) == {"2021"}
    assert "municipio" not in set(data["nivel"])
    assert data.loc[data["codigo"] == "04", "valor"].tolist() == [80000.0]


def test_keep_filters_rows_and_fails_on_unknown_values() -> None:
    keep = {"Consumo eléctrico": ("Viviendas totales", "Viviendas vacías")}
    data = ine.read_table(FIXTURES / "ine_59531.csv", keep=keep, period="2021")
    assert set(data["Consumo eléctrico"]) == set(keep["Consumo eléctrico"])
    with pytest.raises(ValueError, match="no salen en la tabla"):
        ine.read_table(FIXTURES / "ine_59531.csv", keep={"Consumo eléctrico": ("Viviendas vaciás",)}, period="2021")
    with pytest.raises(ValueError, match="Columnas que no están"):
        ine.read_table(FIXTURES / "ine_59531.csv", keep={"Consumo": ("Viviendas vacías",)}, period="2021")


def test_reading_by_chunks_gives_the_same_table(monkeypatch: pytest.MonkeyPatch) -> None:
    whole = ine.read_table(FIXTURES / "ine_6150.csv")
    monkeypatch.setattr(ine, "CHUNK_ROWS", 2)
    pd.testing.assert_frame_equal(ine.read_table(FIXTURES / "ine_6150.csv"), whole)


def test_value_column_must_be_total(tmp_path: Path) -> None:
    path = tmp_path / "t.csv"
    path.write_text("﻿Periodo;Valor\n2026M01;1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no es 'Total'"):
        ine.read_table(path)


def write(path: Path, text: str) -> Path:
    path.write_text("﻿" + text, encoding="utf-8")
    return path


def test_labels_and_columns_get_single_spaces(tmp_path: Path) -> None:
    """La 76127 escribe "Clases  ECOICOP ver.2" con dos espacios; el perfil lo pinta con uno."""
    path = write(tmp_path / "t.csv", "Clases  ECOICOP ver.2;Tipo de dato;Periodo;Total\n"
                                     "04.1.1  Alquiler de vivienda principal ;Índice;2026M08;101,2\n")
    data = ine.read_table(path, keep={"Clases ECOICOP ver.2": ("04.1.1 Alquiler de vivienda principal",)})
    assert data["Clases ECOICOP ver.2"].tolist() == ["04.1.1 Alquiler de vivienda principal"]


def test_uncoded_places_fail_with_the_whole_list_or_are_dropped(tmp_path: Path) -> None:
    path = write(tmp_path / "t.csv", "Municipio;Periodo;Total\nTotal Nacional;2024;122,92\n39075 Santander;2024;130,1\n"
                                     "Resto Cantabria;2024;110,0\nResto Asturias;2024;108,0\n")
    with pytest.raises(ine.UncodedPlace, match=r"Etiquetas sin resolver: \['Resto Asturias', 'Resto Cantabria'\]"):
        ine.read_table(path, names=NAMES)
    data = ine.read_table(path, names=NAMES, drop_uncoded=True)
    assert data["codigo"].tolist() == ["00", "39075"]
    assert data.attrs["sin_codigo"] == ["Resto Asturias", "Resto Cantabria"]


G01_NAMES = {**NAMES, ("ccaa", "balears, illes"): ("04", "Balears, Illes"),
             ("provincia", "balears, illes"): ("07", "Balears, Illes"), ("provincia", "ceuta"): ("51", "Ceuta"),
             ("ccaa", "castilla - la mancha"): ("08", "Castilla - La Mancha"),
             ("provincia", "gipuzkoa"): ("20", "Gipuzkoa")}


def test_a_column_with_communities_and_provinces_takes_the_level_from_g01(tmp_path: Path) -> None:
    """La 59524 (T05f) da comunidades y provincias en una columna: "04 Almería" es provincia y "04 Balears, Illes",
    comunidad. El nivel es el que G01 da a ese código con ese nombre, sin contar espacios ni signos."""
    path = write(tmp_path / "t.csv", "Comunidad Autónoma y Provincia;Tamaño del hogar;Total\n"
                                     "Total Nacional;Total;100\n01 Andalucía;Total;40\n04 Almería;Total;5\n"
                                     "04 Balears, Illes;Total;3\n07 Balears, Illes;Total;3\n18 Ceuta;Total;1\n"
                                     "51 Ceuta;Total;1\n08 Castilla-La Mancha;Total;7\n")
    data = ine.read_table(path, names=G01_NAMES, period="2021")
    assert data[["nivel", "codigo", "territorio"]].values.tolist() == [
        ["nacional", "00", "España"], ["ccaa", "01", "Andalucía"], ["provincia", "04", "Almería"],
        ["ccaa", "04", "Balears, Illes"], ["provincia", "07", "Balears, Illes"], ["ccaa", "18", "Ceuta"],
        ["provincia", "51", "Ceuta"], ["ccaa", "08", "Castilla - La Mancha"]]
    provinces = ine.read_table(path, names=G01_NAMES, period="2021", levels=("provincia",))
    assert provinces["codigo"].tolist() == ["04", "07", "51"]
    with pytest.raises(ine.UncodedPlace, match="sin G01"):
        ine.read_table(path, period="2021")


def test_a_name_g01_does_not_have_fails_instead_of_guessing_the_level(tmp_path: Path) -> None:
    """Sin el nombre en G01, "04 Balears, Illes" no pasa a ser la provincia 04 (Almería)."""
    path = write(tmp_path / "t.csv", "Comunidad Autónoma y Provincia;Total\n04 Balears, Illes;3\n20 Guipúzcoa;2\n")
    names = {key: value for key, value in G01_NAMES.items() if key[1] != "balears, illes"}
    with pytest.raises(ine.UncodedPlace, match=r"Etiquetas sin resolver: \['04 Balears, Illes', '20 Guipúzcoa'\]"):
        ine.read_table(path, names=names, period="2021")


def test_municipalities_have_five_digit_codes_without_the_check_digit(tmp_path: Path) -> None:
    from tests.books import municipalities_book
    data = ine.read_municipalities(FIXTURES / "ine_codmun.xlsx")
    assert list(data.columns) == ["codigo_ccaa", "provincia", "codigo", "territorio"]
    assert data.iloc[1].tolist() == ["01", "04", "04013", "Almería"]
    numbers = municipalities_book(tmp_path / "numeros.xlsx", [(1, 4, 13, 3, "Almería"), (19, 52, 1, 0, "Melilla")])
    assert ine.read_municipalities(numbers)["codigo"].tolist() == ["04013", "52001"]  # códigos como números
    repeated = municipalities_book(tmp_path / "repetido.xlsx", [(1, 4, 13, 3, "Almería"), (1, 4, 13, 3, "Almería")])
    with pytest.raises(ValueError, match="mal formados o repetidos"):
        ine.read_municipalities(repeated)


# --- Microdatos del Censo 2021 (D08, T05g) ---------------------------------------------------------

def census_zip(path: Path, columns: dict[str, list]) -> Path:
    """ZIP con el Parquet del fichero de personas: una fila por persona."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    buffer = io.BytesIO()
    pq.write_table(pa.table(columns), buffer)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(ine.CENSUS_PARQUET, buffer.getvalue())
    return path


def test_census_microdata_count_people_by_ten_with_zeros_for_empty_cells(tmp_path: Path) -> None:
    import pyarrow as pa

    path = census_zip(tmp_path / "censo.zip", {
        "SEXO": ["1", "6", "6", "6 "], "VAREDAD": ["30", "30", "70", "70"],
        "TAM_HOG": pa.array([1, 2, 2, 2], type=pa.int32()), "NORDEN": ["01", "01", "02", "03"], "CPRO": ["28"] * 4})
    data = ine.read_census_microdata(path, ("SEXO", "VAREDAD", "TAM_HOG"), "2021")
    assert list(data.columns) == ["SEXO", "VAREDAD", "TAM_HOG", "periodo", "nivel", "codigo", "territorio", "valor"]
    assert len(data) == 2 * 2 * 2  # todas las combinaciones de los códigos que salen
    cells = data.set_index(["SEXO", "VAREDAD", "TAM_HOG"])["valor"]
    assert cells[("6", "70", "2")] == 20 and cells[("1", "30", "1")] == 10 and cells[("1", "70", "2")] == 0
    assert set(data["periodo"]) == {"2021"} and set(data["codigo"]) == {"00"}
    assert data.attrs["comprobaciones"] == [
        "Microdatos del Censo 2021: 4 personas de 2 hogares de la muestra (NORDEN 01); cada persona cuenta por 10: "
        "40 personas."]


def test_census_microdata_fail_on_empty_codes_or_without_households(tmp_path: Path) -> None:
    empty = census_zip(tmp_path / "vacio.zip", {"SEXO": ["1", " "], "NORDEN": ["01", "02"]})
    with pytest.raises(ValueError, match="1 personas sin código en SEXO"):
        ine.read_census_microdata(empty, ("SEXO",), "2021")
    alone = census_zip(tmp_path / "sin_hogar.zip", {"SEXO": ["1", "6"], "NORDEN": ["02", "02"]})
    with pytest.raises(ValueError, match="ninguna persona con NORDEN 01"):
        ine.read_census_microdata(alone, ("SEXO",), "2021")
    with pytest.raises(ValueError, match="necesitan las columnas"):
        ine.read_census_microdata(alone, (), "2021")


def test_census_microdata_fail_if_the_file_brings_a_weight(tmp_path: Path) -> None:
    """Con un factor de elevación, contar cada persona por 10 daría cifras falsas sin avisar."""
    weighted = census_zip(tmp_path / "peso.zip", {"SEXO": ["1"], "NORDEN": ["01"], "FACTOR_ELEV": [9.8]})
    with pytest.raises(ValueError, match=r"columnas de peso \(FACTOR_ELEV\)"):
        ine.read_census_microdata(weighted, ("SEXO",), "2021")
