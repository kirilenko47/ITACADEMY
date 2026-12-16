"""Prueba los lectores de Eurostat (JSON-stat) y de la OCDE (SDMX-JSON) de `src/data/internacional.py` sin red."""
import json
from pathlib import Path

import pytest

from src.data import internacional

FIXTURES = Path(__file__).parent / "fixtures"
TOTALS = {"unit": ("PC",), "rskpovth": ("TOTAL",), "age": ("TOTAL",), "sex": ("T",)}


def test_jsonstat_gives_a_long_table_with_flags() -> None:
    data = internacional.read_jsonstat(FIXTURES / "eurostat_ilc_lvho07a.json", TOTALS)
    assert list(data.columns) == ["freq", "unit", "rskpovth", "age", "sex", "periodo", "nivel", "codigo", "territorio",
                                  "bandera", "valor"]
    rows = data[["codigo", "periodo", "bandera", "valor"]].values.tolist()
    assert rows == [["ES", "2024", "", 7.5], ["ES", "2025", "", 7.2], ["EU27_2020", "2024", "", 8.2],
                    ["EU27_2020", "2025", "e", 8.0]]
    assert data.loc[data["codigo"] == "EU27_2020", "nivel"].unique().tolist() == ["agregado"]
    assert data.loc[data["codigo"] == "ES", "territorio"].unique().tolist() == ["España"]
    assert data.attrs["detalle"]["actualizado"] == "2026-09-30T23:00:00+0200"


def test_jsonstat_values_as_a_list_skip_empty_cells() -> None:
    data = internacional.read_jsonstat(FIXTURES / "eurostat_ilc_lvho07c.json")
    assert len(data) == 10  # 20 celdas, 10 con dato
    flagged = data[data["bandera"] != ""]
    assert flagged[["tenure", "codigo", "periodo", "bandera"]].values.tolist() == [["RENT_MKT", "ES", "2025", "b"]]


def test_keep_fails_on_unknown_codes_and_places_report_missing_ones() -> None:
    path = FIXTURES / "eurostat_ilc_lvho07c.json"
    with pytest.raises(ValueError, match=r"Códigos que no están en el fichero: \{'tenure': \['RENT'\]\}"):
        internacional.read_jsonstat(path, {"tenure": ("RENT_MKT", "RENT")})
    with pytest.raises(ValueError, match="Dimensiones que no están en el fichero"):
        internacional.read_jsonstat(path, {"age": ("TOTAL",)})
    data = internacional.read_jsonstat(path, {"tenure": ("RENT_MKT",)}, places=("ES", "EL"))
    assert set(data["codigo"]) == {"ES"} and data.attrs["sin_dato"] == ["EL"]


def test_unknown_places_fail_unless_they_are_filtered_out(tmp_path: Path) -> None:
    doc = json.loads((FIXTURES / "eurostat_ilc_lvho07c.json").read_text(encoding="utf-8"))
    doc["dimension"]["geo"]["category"]["index"] = ["XX", "ES"]
    path = tmp_path / "x.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="Territorio sin nombre en español: 'XX'"):
        internacional.read_jsonstat(path)
    assert set(internacional.read_jsonstat(path, places=("ES",))["codigo"]) == {"ES"}


def test_jsonstat_shape_errors(tmp_path: Path) -> None:
    doc = json.loads((FIXTURES / "eurostat_ilc_lvho07c.json").read_text(encoding="utf-8"))
    path = tmp_path / "x.json"
    path.write_text(json.dumps({**doc, "size": [1, 1, 5, 2, 3]}), encoding="utf-8")
    with pytest.raises(ValueError, match="El tamaño no cuadra"):
        internacional.read_jsonstat(path)
    path.write_text(json.dumps({**doc, "id": ["freq", "unit", "tenure", "country", "time"],
                                "dimension": {**doc["dimension"], "country": doc["dimension"]["geo"]}}), encoding="utf-8")
    with pytest.raises(ValueError, match="no tiene las dimensiones geo y time"):
        internacional.read_jsonstat(path)
    path.write_text(json.dumps({**doc, "value": {"25": 1.0}}), encoding="utf-8")
    with pytest.raises(ValueError, match="fuera de la tabla"):
        internacional.read_jsonstat(path)


def test_sdmx_maps_iso3_codes_to_eurostat_codes() -> None:
    data = internacional.read_sdmx(FIXTURES / "ocde_house_prices.json", {"MEASURE": ("RHP",)}, places=("ESP", "DEU", "EA"))
    assert list(data.columns) == ["FREQ", "MEASURE", "UNIT_MEASURE", "periodo", "nivel", "codigo", "territorio",
                                  "bandera", "valor"]
    rows = sorted(data[["codigo", "territorio", "periodo", "valor"]].values.tolist())
    assert rows == [["DE", "Alemania", "2026T2", 101.2], ["EA", "Zona del euro (agregado de la OCDE)", "2026T1", 110.0],
                    ["ES", "España", "2026T1", 151.0], ["ES", "España", "2026T2", 153.9]]
    assert data.attrs["sin_dato"] == []
    assert data.attrs["detalle"]["atributos"] == [{"id": "OBS_STATUS", "nombre": "Observation status",
                                                   "valores": ["A", "E"]}]


def test_sdmx_status_becomes_a_lowercase_flag() -> None:
    """OBS_STATUS `A` (dato normal) deja la bandera vacía; `E` (estimado) da `e`, como en Eurostat."""
    data = internacional.read_sdmx(FIXTURES / "ocde_house_prices.json", places=("ESP",))
    flags = {(m, p): f for m, p, f in data[["MEASURE", "periodo", "bandera"]].values.tolist()}
    assert flags[("HPI_YDH_AVG", "2026T2")] == "e" and flags[("RHP", "2026T2")] == ""


def test_sdmx_skips_values_that_are_not_finite_numbers(tmp_path: Path) -> None:
    doc = json.loads((FIXTURES / "ocde_house_prices.json").read_text(encoding="utf-8"))
    observations = doc["data"]["dataSets"][0]["observations"]
    key = next(iter(observations))
    observations[key] = ["NaN", *observations[key][1:]]
    path = tmp_path / "x.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert len(internacional.read_sdmx(path)) == len(observations) - 1


def test_sdmx_reads_the_older_layout_too(tmp_path: Path) -> None:
    """SDMX-JSON 1.0: `structure` en lugar de `data.structures` y la fecha en `header.prepared`."""
    doc = json.loads((FIXTURES / "ocde_house_prices.json").read_text(encoding="utf-8"))
    old = {"header": {"prepared": "2026-10-12T15:47:34Z"}, "dataSets": doc["data"]["dataSets"],
           "structure": doc["data"]["structures"][0]}
    path = tmp_path / "x.json"
    path.write_text(json.dumps(old), encoding="utf-8")
    data = internacional.read_sdmx(path, {"MEASURE": ("RHP",)}, places=("ESP",))
    assert sorted(data[["periodo", "valor"]].values.tolist()) == [["2026T1", 151.0], ["2026T2", 153.9]]
    assert data.attrs["detalle"]["preparado"] == "2026-10-12T15:47:34Z"


def test_sdmx_needs_all_dimensions_at_observation(tmp_path: Path) -> None:
    doc = json.loads((FIXTURES / "ocde_house_prices.json").read_text(encoding="utf-8"))
    structure = doc["data"]["structures"][0]
    structure["dimensions"]["series"] = [structure["dimensions"]["observation"][0]]
    path = tmp_path / "x.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="dimensionAtObservation=AllDimensions"):
        internacional.read_sdmx(path)
    structure["dimensions"]["series"] = []
    doc["data"]["dataSets"][0]["observations"] = {"0:0:1": [1.0]}
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="con 3 posiciones"):
        internacional.read_sdmx(path)


@pytest.mark.parametrize(("code", "period"), [("2026-Q2", "2026T2"), ("2026-09", "2026M09"), ("2026M09", "2026M09"),
                                              ("2025", "2025"), ("2026-S1", "2026S1")])
def test_periods_are_normalized(code: str, period: str) -> None:
    assert internacional.normalize_period(code) == period


def test_unknown_period_fails() -> None:
    with pytest.raises(ValueError, match="formato desconocido"):
        internacional.normalize_period("2026-W01")


def test_flag_summary_counts_each_letter() -> None:
    assert internacional.flag_summary(["", "p", "bp", "p"]) == "b (ruptura de serie) en 1 valores; p (provisional) en 3 valores"
    assert internacional.flag_summary(["", ""]) == ""


def test_country_tables_are_consistent() -> None:
    assert len(internacional.EU27) == 27 and set(internacional.EU27) <= set(internacional.COUNTRIES)
    assert len(internacional.OECD_MEMBERS) == 38
    assert all(code in internacional.ISO3 for code in internacional.OECD_MEMBERS)
    assert set(internacional.ISO3.values()) <= set(internacional.COUNTRIES)
    assert len(set(internacional.ISO3.values())) == len(internacional.ISO3)  # un código de Eurostat por país
    assert internacional.ISO3["GRC"] == "EL" and internacional.ISO3["GBR"] == "UK"


# --- Affordable Housing Database (O11, T05e) ------------------------------------------------------

def test_ahd_figure_gives_countries_with_their_year_and_the_two_averages(tmp_path: Path) -> None:
    from tests.books import ahd_book
    data = internacional.read_ahd(ahd_book(tmp_path / "ph4_2.xlsx"))
    assert list(data.columns) == ["periodo", "nivel", "codigo", "territorio", "valor"]
    rows = data[["periodo", "nivel", "codigo", "territorio"]].values.tolist()
    assert rows == [["2021", "pais", "NL", "Países Bajos"], ["2022", "agregado", "EU", "Media de la UE (países con dato)"],
                    ["2022", "agregado", "OECD", "Media de la OCDE (países con dato)"],
                    ["2021", "pais", "SK", "Eslovaquia"], ["2019", "pais", "ES", "España"]]
    assert data.loc[data["codigo"] == "ES", "valor"].item() == pytest.approx(1.130820313)
    assert data.attrs["comprobaciones"] == [
        "3 países y 2 medias (EU, OECD). Año del dato de los países: 2019 … 2021 (España: 2019). Las medias no traen "
        "año: van con 2022, el del título del gráfico."]
    detail = data.attrs["detalle"]
    assert detail["actualizado"] == "2025-11-24" and detail["cita"].startswith("OECD (2024), OECD Affordable Housing")
    assert detail["titulo"].startswith("Number of social rental dwellings")


def test_ahd_unknown_countries_and_countries_without_a_year_fail(tmp_path: Path) -> None:
    from tests.books import ahd_book
    with pytest.raises(ValueError, match="País de la OCDE sin código: 'Atlantis'"):
        internacional.read_ahd(ahd_book(tmp_path / "a.xlsx", [("Atlantis", 3.0, 2020)]))
    with pytest.raises(ValueError, match="Spain sin año del dato"):
        internacional.read_ahd(ahd_book(tmp_path / "b.xlsx", [("Spain", 1.1, "-")]))
    with pytest.raises(ValueError, match=r"c.xlsx: Spain: valor que no es una cifra \('\.\.'\)"):
        internacional.read_ahd(ahd_book(tmp_path / "c.xlsx", [("Spain", "..", 2019)]))
    assert set(internacional.ENGLISH.values()) <= set(internacional.COUNTRIES)
