"""Prueba los loaders de la app (`src/data/loaders.py`) sobre la salida del tratamiento de `tests/conftest.py`."""
from pathlib import Path

import pandas as pd
import pytest

from src.data import loaders


def test_series_keep_codes_as_text_and_add_date_and_frequency(processed_folder: Path) -> None:
    d01 = loaders.read_series("D01", processed_folder)
    assert d01["codigo"].iloc[0] == "00" and pd.api.types.is_string_dtype(d01["tabla"])
    assert pd.api.types.is_float_dtype(d01["valor"])
    last = d01[(d01["codigo"] == "00") & (d01["tamano_hogar"] == "Total")].iloc[-1]
    assert (last["fecha"], last["frecuencia"], last["valor"]) == (pd.Timestamp("2026-07-01"), "F", 19884367.0)
    o07 = loaders.read_series("o07", processed_folder)
    assert set(o07["fecha"]) == {pd.Timestamp("2021-01-01")} and set(o07["frecuencia"]) == {"A"}
    p01 = loaders.read_series("P01", processed_folder)
    assert p01.loc[p01["periodo"] == "2026T2", "fecha"].iloc[0] == pd.Timestamp("2026-04-01")


def test_units_by_value(processed_folder: Path) -> None:
    meta = loaders.read_metadata(processed_folder)
    assert loaders.unit("P01", "Índice", meta["P01"]) == "Índice, base 2025 = 100"
    assert loaders.unit("P01", "Variación anual", meta["P01"]) == "%"
    assert loaders.unit("D01", "Tamaño medio", meta["D01"]) == "Personas por hogar"
    assert loaders.unit("D01", "1 persona", meta["D01"]) == "Hogares"
    assert loaders.unit("O07", meta=meta["O07"]) == "Viviendas"


def test_source_note_names_tables_last_period_and_consult_date(processed_folder: Path) -> None:
    meta = loaders.read_metadata(processed_folder)
    assert loaders.source_note("P01", meta=meta) == (
        "Fuente: Sitio web del INE: www.ine.es. INE, tabla 79563 (P01), último periodo: 2T 2026. "
        "Consulta: 12 de octubre de 2026."
    )
    note = loaders.source_note("R06", "d01", treated=True, meta=meta)
    assert note.startswith("Elaboración propia con datos extraídos del sitio web del INE: www.ine.es. INE, tablas 9994, 9997 (R06)")
    assert "60135, 60131, 60133, 60136, 60132, 60134 (D01), último periodo: 1 de julio de 2026" in note


def test_missing_metadata_gives_an_empty_dict(tmp_path: Path) -> None:
    assert loaders.read_metadata(tmp_path) == {}


def test_source_note_with_other_agencies_experimental_data_and_projections(processed_folder: Path) -> None:
    meta = loaders.read_metadata(processed_folder)
    meta["F06"] = {"fuente": "Eurostat", "tablas": [{"tabla": "irt_st_m", "fecha_consulta": "2026-10-12"}],
                   "ultimo_periodo": "2026M08", "experimental": True, "proyeccion": True}
    assert loaders.source_note("O07", "F06", meta=meta) == (
        "Fuente: Sitio web del INE: www.ine.es, y otras fuentes: INE, tabla 59531 (O07), último periodo: 2021; "
        "Eurostat, tabla irt_st_m (F06), último periodo: agosto de 2026. Estadística experimental. Proyección, no dato "
        "observado. Consulta: 12 de octubre de 2026."
    )
    assert loaders.source_note("O07", "F06", treated=True, meta=meta).startswith(
        "Elaboración propia con datos extraídos del sitio web del INE: www.ine.es, y de otras fuentes: INE, tabla 59531")
    assert loaders.source_note("F06", treated=True, meta=meta).startswith("Elaboración propia a partir de: Eurostat")


def test_source_note_fails_without_metadata(processed_folder: Path) -> None:
    meta = loaders.read_metadata(processed_folder)
    with pytest.raises(KeyError, match="X99"):
        loaders.source_note("P01", "X99", meta=meta)
    with pytest.raises(KeyError):
        loaders.source_note(meta=meta)


def test_source_note_names_files_outside_the_ine(processed_folder: Path) -> None:
    """Banco de España, Eurostat y OCDE no tienen tablas numeradas: el pie da el nombre de cada fichero."""
    meta = loaders.read_metadata(processed_folder)
    assert loaders.source_note("R01", "R08", "P07", meta=meta) == (
        "Fuente: Banco de España, tabla 1.5 de la Síntesis de indicadores (R01), último periodo: 2T 2026; Eurostat, "
        "dataset ilc_lvho07a, dataset ilc_lvho07c (R08), último periodo: 2025; OCDE, flujo "
        "DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES (P07), último periodo: 2T 2026. Consulta: 12 de octubre de 2026."
    )


def test_international_series_keep_codes_and_flags_as_text(processed_folder: Path) -> None:
    r08 = loaders.read_series("R08", processed_folder)
    assert set(r08["codigo"]) == {"ES", "EU27_2020"} and set(r08["frecuencia"]) == {"A"}
    assert set(r08["bandera"]) == {"", "b", "e"}
    assert loaders.unit("P07", "Precio real", loaders.read_metadata(processed_folder)["P07"]).startswith("Índice")


def test_source_note_keeps_only_the_tables_a_chart_uses_and_their_dates(processed_folder: Path) -> None:
    meta = loaders.read_metadata(processed_folder)
    meta["R06"]["tablas"][1]["fecha_consulta"] = "2026-10-01"  # la 9997, consultada otro día
    note = loaders.source_note("R06", meta=meta, tables={"R06": {"9994"}})
    assert "INE, tabla 9994 (R06)" in note and "9997" not in note and "1 de octubre" not in note
    both = loaders.source_note("R06", meta=meta, tables={"r06": ["9994", "9997"]})
    assert both == loaders.source_note("R06", meta=meta) and "Consulta: 1 de octubre de 2026, 12 de octubre" in both
    with pytest.raises(KeyError, match="1234"):
        loaders.source_note("R06", meta=meta, tables={"R06": {"1234"}})


def test_source_note_links_each_table_to_its_file(processed_folder: Path) -> None:
    meta = loaders.read_metadata(processed_folder)
    note = loaders.source_note("P01", "R08", meta=meta, links=True)
    p01, r08 = meta["P01"]["tablas"][0], meta["R08"]["tablas"][0]
    assert f"INE, tabla [79563]({p01['url']}) (P01)" in note and p01["url"].startswith("https://www.ine.es/")
    assert f"Eurostat, [dataset ilc_lvho07a]({r08['url']})" in note
    assert loaders.source_note("P01", meta=meta) == loaders.source_note("P01", meta=meta, links=False)
    assert "](" not in loaders.source_note("P01", meta=meta)


def test_source_note_gives_the_last_update_of_each_ine_file(processed_folder: Path) -> None:
    """La licencia del INE pide la fecha de la última actualización: la del fichero (cabecera `Last-Modified`)."""
    meta = loaders.read_metadata(processed_folder)
    nine, seven = meta["R06"]["tablas"]
    nine["last_modified"], seven["last_modified"] = "Tue, 29 Sep 2026 07:00:37 GMT", "Thu, 01 Oct 2026 14:48:47 GMT"
    assert loaders.source_note("R06", meta=meta) == (
        "Fuente: Sitio web del INE: www.ine.es. INE, tablas 9994, 9997 (R06), último periodo: 2025, últimas "
        "actualizaciones: 29 de septiembre de 2026 y 1 de octubre de 2026. Consulta: 12 de octubre de 2026.")
    assert "última actualización: 29 de septiembre de 2026." in loaders.source_note("R06", meta=meta,
                                                                                  tables={"R06": {"9994"}})
    seven["last_modified"] = nine["last_modified"] = "sin fecha"
    assert "actualizaci" not in loaders.source_note("R06", meta=meta)
    meta["R08"]["tablas"][0]["last_modified"] = "Tue, 29 Sep 2026 07:00:37 GMT"  # Eurostat: su licencia no la pide
    assert "actualizaci" not in loaders.source_note("R08", meta=meta)


def test_source_note_warns_that_the_mivau_may_revise_the_last_period(processed_folder: Path) -> None:
    meta = loaders.read_metadata(processed_folder)
    meta["P03"] = {"fuente": "Ministerio de Vivienda y Agenda Urbana", "ultimo_periodo": "2026T2",
                   "tablas": [{"tabla": "vdp006_01", "nombre": "fichero VDP006_01", "fecha_consulta": "2026-10-12"}]}
    assert loaders.source_note("P03", meta=meta) == (
        "Fuente: Ministerio de Vivienda y Agenda Urbana, fichero VDP006_01 (P03), último periodo: 2T 2026 (puede "
        "cambiar). Consulta: 12 de octubre de 2026.")
    assert "puede cambiar" not in loaders.source_note("P01", meta=meta)


def test_spanish_list() -> None:
    assert [loaders.spanish_list(items) for items in ([], ["a"], ["a", "b"], ["a", "b", "c"])] == [
        "", "a", "a y b", "a, b y c"]


def test_source_note_gives_the_last_update_of_each_ministry_file(processed_folder: Path) -> None:
    """Los avisos legales del MIVAU y del MITMS piden la fecha de la última actualización, como la licencia del INE."""
    meta = loaders.read_metadata(processed_folder)
    for source in ("Ministerio de Vivienda y Agenda Urbana", "Ministerio de Transportes y Movilidad Sostenible"):
        meta["X01"] = {"fuente": source, "ultimo_periodo": "2026T2",
                       "tablas": [{"tabla": "vdp006_01", "nombre": "fichero VDP006_01", "fecha_consulta": "2026-10-12",
                                   "last_modified": "Thu, 17 Sep 2026 14:46:28 GMT"}]}
        assert loaders.source_note("X01", meta=meta) == (
            f"Fuente: {source}, fichero VDP006_01 (X01), último periodo: 2T 2026, última actualización: 17 de "
            "septiembre de 2026. Consulta: 12 de octubre de 2026.")
