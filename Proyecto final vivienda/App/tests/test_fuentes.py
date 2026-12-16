"""Prueba la página Fuentes y método (`src/charts/fuentes.py` y `views/fuentes.py`, T10a; `docs/PLAN-APP.md`, 8.2).

La tabla sale de los metadatos de `data/processed/`: una fila por serie, con sus tablas enlazadas, y las series
excluidas del catálogo no entran. Las excluidas, las condiciones de uso y los métodos se comparan con el catálogo y con
el plan.
"""
import re
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.charts import fuentes
from src.data import loaders, process
from tests.graficos import LINK, needs_data
from tests.test_datasets_catalog import series_rows
from tests.test_plan_app import CHART_REF, PLAN, read

APP = Path(__file__).resolve().parents[1] / "app.py"
SERIES_REF = re.compile(r"\b[A-Z]\d{2}\b")


def catalog_excluded() -> set[str]:
    return {row[0] for row in series_rows() if row[6].endswith("excluida")}


def fake_meta() -> dict[str, dict]:
    table = {"tabla": "1", "url": "https://www.ine.es/1.csv", "fecha_consulta": "2026-10-18"}
    return {"X01": {"titulo": "Serie | con barra", "fuente": "INE", "tablas": [table],
                    "periodos": {"anual": ["2011", "2024"], "mensual": ["2024M01", "2024M01"]},
                    "ultimo_periodo": "2024M01"},
            "X02": {"titulo": "Sin periodos", "fuente": "Eurostat", "tablas": [{**table, "fecha_consulta": ""}],
                    "periodos": {}, "ultimo_periodo": ""}}


def test_table_has_one_row_per_series_with_readable_cells() -> None:
    table = fuentes.series_table(fake_meta())
    assert list(table.columns) == fuentes.TABLE_COLUMNS and list(table["ID"]) == ["X01", "X02"]
    first, second = table.iloc[0], table.iloc[1]
    assert first["Serie"] == "Serie / con barra"  # una barra rompería la fila de la tabla Markdown
    assert first["Tabla o fichero"] == "tabla [1](https://www.ine.es/1.csv)"
    assert first["Periodo"] == "anual 2011 – 2024; mensual enero de 2024"
    assert (first["Último dato"], first["Consulta"]) == ("enero de 2024", "18 de octubre de 2026")
    assert (second["Periodo"], second["Último dato"], second["Consulta"]) == ("—", "—", "—")
    assert first["Condiciones"] == fuentes.LICENSES["INE"]


def test_markdown_table_has_a_header_and_a_row_per_series() -> None:
    lines = fuentes.markdown_table(fuentes.series_table(fake_meta())).splitlines()
    assert len(lines) == 4 and lines[1] == "|" + "---|" * len(fuentes.TABLE_COLUMNS)
    assert all(line.count("|") == len(fuentes.TABLE_COLUMNS) + 1 for line in lines)


@needs_data
def test_table_lists_every_processed_series_and_no_excluded_one() -> None:
    meta = loaders.load_metadata()
    table = fuentes.series_table()
    assert list(table["ID"]) == sorted(meta)
    assert not set(table["ID"]) & catalog_excluded()
    assert not table.isna().any().any() and (table != "").all().all()
    for row in table.itertuples():
        assert all(url.startswith("https://") for _, url in LINK.findall(row[4])), row.ID
        assert LINK.search(row[4]), f"{row.ID}: sin enlace a su tabla"


@needs_data
def test_every_organism_has_its_conditions_and_none_is_left_over() -> None:
    """Cada organismo de los datos tratados tiene sus condiciones, y cada organismo de la lista es el de una serie del
    tratamiento: las condiciones de una fuente nueva entran antes de que el flujo trate su serie (R14, T05i; cambio
    aprobado por el usuario el 2026-10-26)."""
    organisms = {entry["fuente"] for entry in loaders.load_metadata().values()}
    assert organisms <= set(fuentes.LICENSES)
    assert set(fuentes.LICENSES) <= {series.agency for series in process.SERIES}


def test_excluded_series_are_the_catalog_ones() -> None:
    assert {series_id for series_id, _, _ in fuentes.EXCLUDED} == catalog_excluded()


@needs_data
def test_methods_cite_series_and_charts_that_exist() -> None:
    known = set(loaders.load_metadata())
    plan = set(CHART_REF.findall(read(PLAN)))
    for method in fuentes.METHODS:
        cited = set(SERIES_REF.findall(method.series))
        assert cited and cited <= known, (method.name, cited - known)
        charts = {chart for chart in CHART_REF.findall(method.charts)}
        assert charts <= plan, (method.name, charts - plan)
        assert all(text.strip() and text.endswith(".") for text in (method.how, method.limits)), method.name
    assert len({method.name for method in fuentes.METHODS}) == len(fuentes.METHODS)


@needs_data
def test_page_shows_rule_exclusions_methods_and_the_series_table() -> None:
    at = AppTest.from_file(str(APP), default_timeout=60).run().switch_page("views/fuentes.py").run()
    assert not at.exception
    assert [h.value for h in at.subheader] == ["Solo fuentes oficiales", "Fuentes que se han dejado fuera",
                                               "Método de los cálculos propios", "Series"]
    assert len(at.expander) == len(fuentes.METHODS)
    text = "\n".join(m.value for m in at.markdown)
    assert fuentes.RULE in text
    for series_id in catalog_excluded():
        assert f"**{series_id}," in text
    table = [line for line in text.splitlines() if line.startswith("| ")]
    assert len(table) == len(loaders.load_metadata()) + 1


def test_euribor_has_the_conditions_of_emmi() -> None:
    """F06 lo calcula EMMI y Eurostat lo difunde: las condiciones de Eurostat más las de EMMI (uso no comercial y marca
    registrada). Revisión de código del 2026-10-22, aprobado por el usuario."""
    meta = fake_meta()
    meta["F06"] = {**meta["X02"], "titulo": "Euríbor a 12 meses"}
    table = fuentes.series_table(meta).set_index("ID")
    assert table.loc["X02", "Condiciones"] == fuentes.LICENSES["Eurostat"]
    assert table.loc["F06", "Condiciones"].startswith(fuentes.LICENSES["Eurostat"])
    assert "no comercial" in table.loc["F06", "Condiciones"] and "Euribor®" in table.loc["F06", "Condiciones"]


@needs_data
def test_series_conditions_are_for_processed_series() -> None:
    assert set(fuentes.SERIES_LICENSES) <= set(loaders.load_metadata())
