"""Tests de humo: la app arranca y cada página se ejecuta sin excepciones, pasando por la navegación."""
import importlib
import json
import re
from functools import partial
from pathlib import Path
from typing import NoReturn

import pytest
from streamlit.testing.v1 import AppTest

from src.charts import financiacion, portada
from src.charts import situacion as charts
from src.charts.estilo import number
from src.data import loaders
from tests import oraculo
from tests import test_hogares_brecha as brecha

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
PAGE_FILES = sorted((ROOT / "views").glob("*.py"))

# Título de cada página, en el orden de la navegación (`docs/PLAN-APP.md`, sección 2).
EXPECTED_TITLES = {
    "portada.py": "Vivienda en España",
    "situacion.py": "Situación",
    "causas.py": "Causas",
    "proyecciones.py": "Proyecciones",
    "conclusiones.py": "Conclusiones",
    "fuentes.py": "Fuentes y método",
}


def _run_page(page_file: str) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    return at.switch_page(f"views/{page_file}").run()


def test_entrypoint_runs_and_shows_front_page() -> None:
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    assert at.title[0].value == EXPECTED_TITLES["portada.py"]


def test_every_page_file_has_an_expected_title() -> None:
    """Una página nueva en `views/` obliga a registrarla aquí y en `app.py`."""
    assert {p.name for p in PAGE_FILES} == set(EXPECTED_TITLES)


def test_there_is_no_pages_folder() -> None:
    """Con `pages/`, la primera visita por el enlace de una página enseña los nombres de los ficheros en la barra
    lateral: Streamlit la lee como carpeta antigua hasta que `app.py` llama a `st.navigation`."""
    assert not (ROOT / "pages").exists()


def test_navigation_registers_every_page_file() -> None:
    registered = set(re.findall(r'st\.Page\("views/(\w+\.py)"', APP.read_text(encoding="utf-8")))
    assert registered == {p.name for p in PAGE_FILES}


@pytest.mark.parametrize("page_file", EXPECTED_TITLES)
def test_page_runs_without_exception(page_file: str) -> None:
    at = _run_page(page_file)
    assert not at.exception
    assert at.title[0].value == EXPECTED_TITLES[page_file]


def test_front_page_has_four_figure_slots() -> None:
    at = _run_page("portada.py")
    ids = [c.value for c in at.caption if re.fullmatch(r"POR-0\d", c.value)]
    assert ids == ["POR-01", "POR-02", "POR-03", "POR-04"]


# --- Situación (T06a) ---------------------------------------------------------------------------

def _situation(section: str | None = None) -> AppTest:
    """La página Situación con una pestaña abierta (la primera si no se dice): solo corre la abierta."""
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.switch_page("views/situacion.py")
    if section is not None:
        at.session_state["seccion"] = section
    return at.run()


def _chart_ids(at: AppTest) -> list[str]:
    return [c.value for c in at.caption if re.fullmatch(r"SIT-\d\d", c.value)]


def test_situation_opens_on_the_purchase_price_charts() -> None:
    at = _situation()
    assert not at.exception
    assert _chart_ids(at) == ["SIT-01", "SIT-03", "SIT-04", "SIT-05", "SIT-06"]  # SIT-02, retirado en T16a
    notes = [c.value for c in at.caption if c.value.startswith(("Fuente:", "Elaboración propia"))]
    assert len(notes) == 5 and all("Consulta: " in note for note in notes)  # fuente y fecha bajo cada gráfico
    assert len(at.get("plotly_chart")) == 6  # SIT-03 lleva el mapa y el ranking


def test_situation_sales_tab_shows_sit_07() -> None:
    at = _situation("Compraventas")
    assert not at.exception and _chart_ids(at) == ["SIT-07"]


def test_a_chart_module_that_fails_to_import_only_breaks_its_tab(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mejora de la auditoría del 2026-10-28: tras el PR #9, `propiedad.py` falló al importarse en la app desplegada y
    tumbó las seis pestañas de Situación, porque la página importaba al cargarse los módulos de todas. Ahora cada
    pestaña importa el suyo al abrirse."""
    import sys

    import src.charts

    monkeypatch.delattr(src.charts, "propiedad", raising=False)
    monkeypatch.setitem(sys.modules, "src.charts.propiedad", None)  # así, importarlo da `ModuleNotFoundError`
    for section in ("Precio de compra", "Compraventas", "Alquiler", "Acceso a la vivienda", "Consecuencias"):
        assert not _situation(section).exception, section
    broken = _situation("Propiedad").exception
    assert len(broken) == 1 and "src.charts.propiedad" in broken[0].message


# --- Situación: alquiler y acceso (T06b) --------------------------------------------------------

@pytest.mark.parametrize(("section", "ids", "figures"), [
    ("Alquiler", ["SIT-08", "SIT-09", "SIT-10", "SIT-11", "SIT-12"], 6),  # SIT-10 lleva el mapa y el ranking
    ("Acceso a la vivienda", ["SIT-13", "SIT-14", "SIT-15", "SIT-16"], 4),
    # T06c: SIT-21 lleva el mapa y el ranking (SIT-22, con dos figuras de barras, salió en T16b)
    ("Consecuencias", ["SIT-17", "SIT-19", "SIT-20", "SIT-21", "SIT-23", "SIT-18"], 7),
    # T17a: la tarta de SIT-24, las barras de SIT-26 y el mapa y el ranking de SIT-27 (aprobado por el usuario)
    ("Propiedad", ["SIT-24", "SIT-26", "SIT-27"], 4),
])
def test_situation_tabs_show_their_charts(section: str, ids: list[str], figures: int) -> None:
    at = _situation(section)
    assert not at.exception and _chart_ids(at) == ids
    notes = [c.value for c in at.caption if c.value.startswith(("Fuente:", "Elaboración propia"))]
    assert len(notes) == len(ids) and all("Consulta: " in note for note in notes)  # fuente y fecha bajo cada gráfico
    assert len(at.get("plotly_chart")) == figures and not at.info


def test_situation_rent_selectors_redraw_their_charts() -> None:
    at = _situation("Alquiler")
    at.selectbox(key="sit08_territorio").set_value("13").run()
    assert not at.exception and any(text.value.startswith("De 2015 a ") and "en la Comunidad de Madrid" in text.value
                                    for text in at.markdown)
    at.segmented_control(key="sit10_vista").set_value("esfuerzo").run()
    assert not at.exception and any("de la renta neta media por hogar" in text.value for text in at.markdown)
    at.segmented_control(key="sit11_vista").set_value("municipios").run()
    assert not at.exception and any("municipios de más de 10.000 habitantes con dato" in text.value
                                    for text in at.markdown)


def test_situation_access_selector_redraws_sit_14() -> None:
    at = _situation("Acceso a la vivienda")
    at.segmented_control(key="sit14_edad").set_value("65 y más años").run()
    assert not at.exception
    assert any("de los hogares con persona de referencia de 65 años o más" in text.value for text in at.markdown)


def test_situation_selectors_redraw_their_charts() -> None:
    at = _situation()
    at.segmented_control(key="sit01_tipo").set_value(charts.COMPARE).run()
    assert not at.exception and any("la vivienda nueva" in text.value for text in at.markdown)
    at.selectbox(key="sit01_territorio").set_value("18").run()  # Ceuta: solo el índice general
    assert not at.exception and at.segmented_control(key="sit01_tipo").options == ["General"]
    assert at.segmented_control(key="sit01_tipo").value == "General"
    code, country = next(iter(charts.sit_05_countries().items()))
    at.multiselect(key="sit05_paises").set_value([code])
    at.selectbox(key="sit06_comunidad").set_value("17").run()  # La Rioja: cabe en el ranking, sin selector de orden
    assert not at.exception
    traces = {trace.get("name") for chart in at.get("plotly_chart") for trace in json.loads(chart.proto.spec)["data"]}
    assert country in traces  # el país añadido tiene su línea en SIT-05
    keys = {element.key for element in at.segmented_control}
    assert "sit06_orden" not in keys and {"sit01_tipo", "sit03_vista"} <= keys


# --- Situación: consecuencias (T06c) ------------------------------------------------------------

def test_situation_consequences_selectors_redraw_their_charts() -> None:
    at = _situation("Consecuencias")

    def says(text: str) -> bool:
        return any(text in element.value for element in at.markdown)

    at.segmented_control(key="sit19_edad").set_value("De 18 a 24 años").run()
    assert not at.exception and says("de las personas de 18 a 24 años de España vive con sus padres")
    at.segmented_control(key="sit20_vista").set_value("jovenes").run()
    assert not at.exception and says("de los jóvenes de 15 a 29 años de España vive en una vivienda hacinada")
    at.segmented_control(key="sit21_vista").set_value("tamano").run()
    assert not at.exception and says("de los hogares de cinco o más personas de España")
    at.segmented_control(key="sit23_vista").set_value("comunidades").run()
    assert not at.exception and says("La ocupación va del")
    at.selectbox(key="sit18_territorio").set_value("28").run()
    assert not at.exception and says("lanzamientos en Madrid")


# --- Situación: propiedad (T06d) ----------------------------------------------------------------

def test_situation_ownership_selectors_redraw_their_charts() -> None:
    at = _situation("Propiedad")

    def says(text: str) -> bool:
        return any(text in element.value for element in at.markdown)

    years = oraculo.owner_years()  # T16d: un solo gráfico, con un selector de año que abre en el último
    assert len(at.selectbox) == 0 and at.segmented_control(key="sit24_ano").value == years[-1]
    assert says(f"En {years[-1]}, el Catastro cuenta {number(oraculo.residential_homes(years[-1]))} viviendas")
    at.segmented_control(key="sit24_ano").set_value(years[0]).run()
    assert not at.exception and says(f"En {years[0]}, el Catastro cuenta")
    assert len(at.get("plotly_chart")) == 4  # T17a: la tarta, SIT-26 y el mapa y el ranking de SIT-27


# --- Causas (T07a) ------------------------------------------------------------------------------

def _causes(section: str | None = None) -> AppTest:
    """La página Causas con una pestaña abierta (la primera si no se dice): solo corre la abierta."""
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.switch_page("views/causas.py")
    if section is not None:
        at.session_state["seccion"] = section
    return at.run()


def _cause_ids(at: AppTest) -> list[str]:
    return [c.value for c in at.caption if re.fullmatch(r"CAU-\d\d", c.value)]


@pytest.mark.parametrize(("section", "ids", "figures"), [
    (None, ["CAU-01", "CAU-02", "CAU-03"], 3),  # se abre en Demanda frente a oferta
    ("Demanda", ["CAU-04", "CAU-05", "CAU-06"], 3),
    # T07b: CAU-10 lleva el mapa y el ranking
    ("Oferta", ["CAU-07", "CAU-08", "CAU-09", "CAU-10", "CAU-11", "CAU-12", "CAU-13"], 8),
    ("Financiación", ["CAU-14", "CAU-15", "CAU-16"], 3),  # T07c
    ("Precio frente a renta", ["CAU-17", "CAU-18"], 3),  # CAU-18 lleva dos rankings
])
def test_causes_tabs_show_their_charts(section: str | None, ids: list[str], figures: int) -> None:
    at = _causes(section)
    assert not at.exception and _cause_ids(at) == ids
    notes = [c.value for c in at.caption if c.value.startswith(("Fuente:", "Elaboración propia"))]
    assert len(notes) == len(ids) and all("Consulta: " in note for note in notes)  # fuente y fecha bajo cada gráfico
    assert len(at.get("plotly_chart")) == figures and not at.info


def test_causes_supply_selector_redraws_cau_10() -> None:
    at = _causes("Oferta")
    assert at.segmented_control(key="cau10_vista").value == "vacias"
    at.segmented_control(key="cau10_vista").set_value("turisticas").run()
    assert not at.exception
    assert any("Por provincia, las viviendas turísticas van del" in text.value for text in at.markdown)
    assert len(at.get("plotly_chart")) == 8


def test_causes_credit_selector_redraws_cau_16() -> None:
    at = _causes("Financiación")
    assert at.segmented_control(key="cau16_vista").value == "saldo"
    at.segmented_control(key="cau16_vista").set_value("ltv").run()
    assert not at.exception and len(at.get("plotly_chart")) == 3
    ltv = financiacion.CREDIT_LINES["ltv"]
    assert any(f"{ltv.name} ({ltv.unit})" in frame.value.columns for frame in at.dataframe)


# --- Proyecciones (T08) ------------------------------------------------------------------------

def _projections(section: str | None = None) -> AppTest:
    """La página Proyecciones con una pestaña abierta (la primera si no se dice): solo corre la abierta."""
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.switch_page("views/proyecciones.py")
    if section is not None:
        at.session_state["seccion"] = section
    return at.run()


def _projection_ids(at: AppTest) -> list[str]:
    return [c.value for c in at.caption if re.fullmatch(r"PRO-\d\d", c.value)]


@pytest.mark.parametrize(("section", "ids", "figures", "projected"), [
    (None, ["PRO-01", "PRO-02", "PRO-03", "PRO-04", "PRO-09"], 5, True),  # se abre en Hogares y brecha
    ("Demografía", ["PRO-05", "PRO-06", "PRO-07"], 4, True),  # PRO-06: mapa y ranking
])
def test_projections_tabs_show_their_charts(section: str | None, ids: list[str], figures: int,
                                            projected: bool) -> None:
    at = _projections(section)
    assert not at.exception and _projection_ids(at) == ids
    notes = [c.value for c in at.caption if c.value.startswith(("Fuente:", "Elaboración propia"))]
    assert len(notes) == len(ids) and all("Consulta: " in note for note in notes)  # fuente y fecha bajo cada gráfico
    assert all(("Proyección, no dato observado." in note) == projected for note in notes)
    assert len(at.get("plotly_chart")) == figures and not at.info  # ninguna pestaña "En construcción"


def test_projections_controls_redraw_the_scenarios() -> None:
    """Los valores salen de `tests/oraculo.py`: con los datos de T08, 93.644,6 terminadas al año por defecto, y con
    250.000 la brecha se cerraba durante 2035."""
    at = _projections()
    assert at.select_slider(key="pro03_terminadas").value == pytest.approx(oraculo.gap().mean_built)
    at.select_slider(key="pro03_terminadas").set_value(250_000.0).run()
    assert not at.exception
    path_a, path_b = brecha._gap_paths(250_000)
    expected = brecha._both(brecha._course(path_a), brecha._course(path_b))
    assert any(text.value.endswith(expected) for text in at.markdown)
    assert at.select_slider(key="pro04_cierre").value == "2041"
    at.select_slider(key="pro04_cierre").set_value("2030").run()
    assert not at.exception
    assert any("el 1 de enero de 2030 habría que terminar" in text.value for text in at.markdown)
    assert len(at.get("plotly_chart")) == 5


def test_projections_construction_panel_redraws_with_its_controls() -> None:
    """T08c: PRO-09 en Hogares y brecha, con los visados, el paso y el retardo por defecto que salen de los datos."""
    defaults = oraculo.permits_defaults()  # con los datos de T08c: 139.016 visadas en 2025, el 95 % y 2 años
    at = _projections()
    assert at.select_slider(key="pro09_visados").value == pytest.approx(defaults.permits)
    assert at.select_slider(key="pro09_paso").value == defaults.share
    assert at.select_slider(key="pro09_retardo").value == defaults.lag
    shown = [text.value for text in at.markdown]
    assert brecha._pro_09_subtitle(defaults.permits, defaults.share, defaults.lag) in shown
    at.select_slider(key="pro09_visados").set_value(400_000.0).run()
    assert not at.exception
    assert brecha._pro_09_subtitle(400_000, defaults.share, defaults.lag) in [text.value for text in at.markdown]
    at.select_slider(key="pro09_paso").set_value(100).run()
    at.select_slider(key="pro09_retardo").set_value(0).run()
    assert not at.exception and len(at.get("plotly_chart")) == 5
    assert any("y el 100\u00a0% se termina el mismo año" in text.value for text in at.markdown)


def test_projections_construction_controls_explain_their_defaults() -> None:
    """T08c: la ayuda de los controles de PRO-09 da el tope del control y de dónde salen los valores por defecto."""
    defaults, permits = oraculo.permits_defaults(), oraculo.permits_by_year()
    first, last = (int(year) for year in oraculo.gap().recent)
    at = _projections()
    assert at.select_slider(key="pro09_visados").help.endswith(
        f"El control va de la media de {first}–{last} ({number(permits.loc[first:last].mean())}) a "
        f"{number(-(-int(permits.max()) // brecha.hb.BUILT_ROUND) * brecha.hb.BUILT_ROUND)}; el máximo de la serie es "
        f"de {number(permits.max())}, en {permits.idxmax()}.")  # el máximo, redondeado hacia arriba
    years = f"{defaults.span[0]}–{defaults.span[1]}"
    lag = "el mismo año" if defaults.lag == 0 else f"{defaults.lag} {'año' if defaults.lag == 1 else 'años'} antes"
    assert f"viviendas visadas {lag}, en {years}." in at.select_slider(key="pro09_paso").help
    assert f"(correlación de {number(defaults.fit, 2)})" in at.select_slider(key="pro09_retardo").help


def test_projections_demography_selectors_redraw_their_charts() -> None:
    at = _projections("Demografía")
    at.segmented_control(key="pro05_vista").set_value("porcentaje").run()
    at.segmented_control(key="pro06_nivel").set_value("ccaa").run()
    at.segmented_control(key="pro07_horizonte").set_value("largo").run()
    assert not at.exception and len(at.get("plotly_chart")) == 4
    assert any("Por comunidad autónoma (con Ceuta y Melilla)" in text.value for text in at.markdown)
    assert any("a un máximo de" in text.value and "2076" in text.value for text in at.markdown)
    assert any("Comunidad o ciudad autónoma" in frame.value.columns for frame in at.dataframe)


def test_projections_generational_tab_shows_its_charts_and_controls() -> None:
    """T08b: la pestaña del relevo generacional, con la cuota de PRO-10 y las dos vistas de PRO-11."""
    at = _projections("Relevo generacional")
    assert not at.exception and _projection_ids(at) == ["PRO-10", "PRO-11"]
    notes = [c.value for c in at.caption if c.value.startswith(("Fuente:", "Elaboración propia"))]
    assert len(notes) == 2 and all("Proyección, no dato observado." in note for note in notes)
    assert len(at.get("plotly_chart")) == 2 and not at.info
    assert at.select_slider(key="pro10_cuota").value == 100.0
    assert any("de PRO-03 no cambia" in text.value for text in at.markdown)
    at.select_slider(key="pro10_cuota").set_value(50.0).run()
    assert not at.exception and any("Si solo el 50\u00a0% de esas viviendas" in text.value for text in at.markdown)
    at.segmented_control(key="pro11_vista").set_value("provincias").run()
    assert not at.exception and len(at.get("plotly_chart")) == 3  # PRO-11 por provincia: mapa y ranking
    assert any("Hogares sin crecer desde" in frame.value.columns for frame in at.dataframe)


# --- Un gráfico que falla no tapa los demás (revisión exhaustiva del 2026-11-05, E6) -----------

# Cada pestaña de gráficos: su página, el módulo de `src/charts/` que los dibuja y sus ID, en el orden de la página.
TABS = (
    ("views/situacion.py", "Precio de compra", "situacion", ["SIT-01", "SIT-03", "SIT-04", "SIT-05", "SIT-06"]),
    ("views/situacion.py", "Compraventas", "situacion", ["SIT-07"]),
    ("views/situacion.py", "Alquiler", "alquiler", ["SIT-08", "SIT-09", "SIT-10", "SIT-11", "SIT-12"]),
    ("views/situacion.py", "Acceso a la vivienda", "acceso", ["SIT-13", "SIT-14", "SIT-15", "SIT-16"]),
    ("views/situacion.py", "Consecuencias", "consecuencias", ["SIT-17", "SIT-19", "SIT-20", "SIT-21", "SIT-23",
                                                              "SIT-18"]),
    ("views/situacion.py", "Propiedad", "propiedad", ["SIT-24", "SIT-26", "SIT-27"]),
    ("views/causas.py", "Demanda frente a oferta", "demanda_oferta", ["CAU-01", "CAU-02", "CAU-03"]),
    ("views/causas.py", "Demanda", "demanda", ["CAU-04", "CAU-05", "CAU-06"]),
    ("views/causas.py", "Oferta", "oferta", ["CAU-07", "CAU-08", "CAU-09", "CAU-10", "CAU-11", "CAU-12", "CAU-13"]),
    ("views/causas.py", "Financiación", "financiacion", ["CAU-14", "CAU-15", "CAU-16"]),
    ("views/causas.py", "Precio frente a renta", "precio_renta", ["CAU-17", "CAU-18"]),
    ("views/proyecciones.py", "Hogares y brecha", "hogares_brecha", ["PRO-01", "PRO-02", "PRO-03", "PRO-04",
                                                                     "PRO-09"]),
    ("views/proyecciones.py", "Demografía", "demografia", ["PRO-05", "PRO-06", "PRO-07"]),
    ("views/proyecciones.py", "Relevo generacional", "relevo_generacional", ["PRO-10", "PRO-11"]),
)
OPEN = {"views/situacion.py": _situation, "views/causas.py": _causes, "views/proyecciones.py": _projections}
CHART_ID = re.compile(r"(?:SIT|CAU|PRO)-\d\d")


def _ids(at: AppTest) -> list[str]:
    return [c.value for c in at.caption if CHART_ID.fullmatch(c.value)]


def _notes(at: AppTest) -> list[str]:
    return [c.value for c in at.caption if c.value.startswith(("Fuente:", "Elaboración propia"))]


def _fail(chart_id: str, *args: object, **kwargs: object) -> NoReturn:
    raise RuntimeError(f"{chart_id} roto a propósito")


def _break(monkeypatch: pytest.MonkeyPatch, module: str, chart_ids: list[str]) -> None:
    """Hace fallar la función de cada gráfico de la lista (`sit_01()` dibuja SIT-01), como un error en su módulo."""
    found = importlib.import_module(f"src.charts.{module}")
    for chart_id in chart_ids:
        monkeypatch.setattr(found, chart_id.lower().replace("-", "_"), partial(_fail, chart_id))


def _two_fragments() -> None:
    """La prueba del anexo de la revisión, con cada gráfico en su recuadro: dos fragmentos, y el primero falla."""
    import streamlit as st

    from src.ui import chart_box

    @st.fragment
    def first() -> None:
        with chart_box("SIT-01", "Primero") as answer:
            answer.markdown("uno")
            raise ValueError("fallo en el primer gráfico")

    @st.fragment
    def second() -> None:
        with chart_box("SIT-02", "Segundo") as answer:
            answer.markdown("dos")

    for block in (first, second):
        block()
    st.markdown("fin")


def _stopped() -> None:
    import streamlit as st

    from src.ui import chart_box

    with chart_box("SIT-01", "Primero"):
        st.stop()
    st.markdown("fin")


def test_a_chart_box_that_fails_lets_the_page_go_on() -> None:
    """Streamlit para la página en el primer error, también dentro de un fragmento: sin el recuadro, el anexo de la
    revisión solo dibuja «uno». Con él, el error se queda en su recuadro, con el ID, y los tests lo siguen viendo."""
    at = AppTest.from_function(_two_fragments, default_timeout=30).run()
    assert [m.value for m in at.markdown] == ["uno", "dos", "fin"]
    assert [c.value for c in at.caption] == ["SIT-01", "SIT-02"]
    assert len(at.error) == 1 and at.error[0].value.startswith("No se ha podido mostrar SIT-01 ")
    assert [e.message for e in at.exception] == ["fallo en el primer gráfico"]


def test_a_chart_box_lets_streamlit_stop_the_page() -> None:
    """`st.stop()` no es un fallo del gráfico: para la página, como sin el recuadro."""
    at = AppTest.from_function(_stopped, default_timeout=30).run()
    assert [c.value for c in at.caption] == ["SIT-01"]
    assert not at.markdown and not at.error and not at.exception


@pytest.mark.parametrize(("page", "section", "module", "broken"), [
    ("views/situacion.py", "Precio de compra", "situacion", "SIT-01"),  # el primero de la pestaña, en un fragmento
    ("views/causas.py", "Demanda frente a oferta", "demanda_oferta", "CAU-02"),  # sin fragmento (`chart_block()`)
    ("views/proyecciones.py", "Hogares y brecha", "hogares_brecha", "PRO-03"),  # con controles, y dos detrás
])
def test_a_chart_that_fails_leaves_the_rest_of_its_tab_as_it_was(monkeypatch: pytest.MonkeyPatch, page: str,
                                                                  section: str, module: str, broken: str) -> None:
    """Un gráfico que falla (cada uno de estos tiene una figura) solo pierde lo suyo: los demás de la pestaña salen
    con sus figuras y sus pies, como sin el fallo."""
    whole = OPEN[page](section)
    assert not whole.exception and broken in _ids(whole)
    _break(monkeypatch, module, [broken])
    at = OPEN[page](section)
    assert _ids(at) == _ids(whole)
    assert len(at.error) == 1 and at.error[0].value.startswith(f"No se ha podido mostrar {broken} ")
    assert [e.message for e in at.exception] == [f"{broken} roto a propósito"]
    assert len(at.get("plotly_chart")) == len(whole.get("plotly_chart")) - 1
    position = _ids(whole).index(broken)  # un pie por gráfico, en su orden
    assert _notes(at) == _notes(whole)[:position] + _notes(whole)[position + 1:]


@pytest.mark.parametrize(("page", "section", "module", "ids"), TABS)
def test_each_chart_of_a_tab_fails_on_its_own(monkeypatch: pytest.MonkeyPatch, page: str, section: str, module: str,
                                              ids: list[str]) -> None:
    """Todos los gráficos de la pestaña fallan: cada uno lo dice en su recuadro, con su ID, y la página llega hasta el
    último. Sin recuadro, uno solo pararía la página y faltarían los siguientes."""
    _break(monkeypatch, module, ids)
    at = OPEN[page](section)
    assert _ids(at) == ids
    assert [e.value.split(" por un error")[0] for e in at.error] == [f"No se ha podido mostrar {i}" for i in ids]
    assert len(at.exception) == len(ids) and all(e.message.endswith(" roto a propósito") for e in at.exception)
    assert not at.get("plotly_chart")


# --- Portada: fecha de la última consulta de las fuentes (mejora M10 de la lista del 2026-11-02) ---

DATOS_YML = ROOT / ".github" / "workflows" / "datos.yml"
WEEKDAYS = ("domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado")  # de 0 a 6, como en un cron


def test_front_page_says_when_the_sources_were_last_consulted() -> None:
    """Bajo la cabecera y antes de las cifras: la fecha más reciente de `metadatos.json`, la de la última descarga que
    entró en la app."""
    meta = json.loads((ROOT / "data" / "processed" / loaders.METADATA).read_text(encoding="utf-8"))
    days = [table["fecha_consulta"] for entry in meta.values() for table in entry["tablas"]
            if table.get("fecha_consulta")]
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    captions = [c.value for c in at.caption]
    lines = [i for i, text in enumerate(captions) if text.startswith(":material/update: ")]
    assert len(lines) == 1 and lines[0] < captions.index("POR-01")
    assert captions[lines[0]] == f":material/update: {portada.consultation()}"
    assert f"Última consulta de las fuentes oficiales: {loaders.spanish_date(max(days))}. " in captions[lines[0]]


def test_the_consultation_date_is_the_latest_of_all_tables() -> None:
    """Las cifras transcritas guardan la fecha de su informe, más antigua: cuenta la más reciente."""
    meta = {"P05": {"tablas": [{"fecha_consulta": "2026-10-13"}]},
            "A01": {"tablas": [{"fecha_consulta": "2026-12-07"}, {"fecha_consulta": "2026-11-03"}, {}]}}
    assert portada.consultation(meta).startswith("Última consulta de las fuentes oficiales: 7 de diciembre de 2026. ")
    with pytest.raises(ValueError):
        portada.consultation({"A01": {"tablas": [{"fecha_consulta": ""}]}})


def test_the_front_page_gives_the_calendar_of_the_data_flow() -> None:
    """El calendario de la línea es el de `datos.yml` (`on.schedule`): si cambia un `cron`, hay que cambiar el texto
    (`portada.CALENDAR`), y este test lo avisa."""
    crons = [cron.split() for cron in re.findall(r'^ +- cron: "([^"]+)"', DATOS_YML.read_text(encoding="utf-8"), re.M)]
    assert crons and all(len(cron) == 5 and cron[3] == "*" for cron in crons)  # todos los meses
    days = sorted(int(day) for cron in crons if cron[2] != "*" for day in cron[2].split(","))
    weekdays = {WEEKDAYS[int(day) % 7] for cron in crons if cron[4] != "*" for day in cron[4].split(",")}
    daily = any(cron[2] == "*" and cron[4] == "*" for cron in crons)
    assert sorted(int(found) for found in re.findall(r"\d+", portada.CALENDAR)) == days
    assert {name for name in WEEKDAYS if f"cada {name}" in portada.CALENDAR} == weekdays
    assert ("cada día" in portada.CALENDAR) == daily
    assert f" vuelve a consultar {portada.CALENDAR}, " in portada.consultation()
