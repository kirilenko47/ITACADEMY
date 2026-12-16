"""Prueba la portada (`src/charts/portada.py` y `views/portada.py`, T09; `docs/PLAN-APP.md`, 2.1 y 4) y los enlaces a
la pestaña de un gráfico (`src/ui.py`).

Con los datos de `data/processed/`: cada cifra sale de su serie y dice lo mismo que el gráfico al que enlaza (POR-01 y
SIT-01, POR-02 y SIT-13, POR-03 y SIT-09, POR-04 y CAU-02), lleva su fuente y su fecha, y la portada enseña las cuatro
cifras, los nueve pasos del recorrido de 2.1 y sus enlaces. Cada gráfico de `CHART_TABS` sale en la pestaña a la que
lleva su enlace.
"""
import re
from pathlib import Path
from urllib.parse import parse_qs

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.charts import acceso, alquiler, demanda_oferta, portada, situacion
from src.charts import conclusiones as con
from src.charts.comun import period_text, rows_of
from src.charts.estilo import number, percent
from src.data import indicadores as ind
from src.data import loaders
from src.ui import CHART_TABS, PAGE_NAMES, chart_place
from tests.graficos import ENGLISH_DECIMAL, LINK, needs_data
from tests.test_plan_app import PLAN, read, section

APP = Path(__file__).resolve().parents[1] / "app.py"
CHART_ID = re.compile(r"(?:SIT|CAU|PRO)-\d\d")


@pytest.fixture(scope="module")
def figures() -> dict[str, portada.KeyFigure]:
    return {figure.figure_id: figure for figure in (portada.por_01(), portada.por_02(), portada.por_03(),
                                                    portada.por_04())}


def _page(page: str, tab: str | None = None) -> AppTest:
    """Una página, pasando por la navegación, con una pestaña abierta (la primera si no se dice)."""
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.switch_page(page)
    if tab is not None:
        at.session_state["seccion"] = tab
    return at.run()


# --- Las cuatro cifras --------------------------------------------------------------------------

@needs_data
def test_por_01_is_the_last_annual_rate_of_the_ipv(figures: dict[str, portada.KeyFigure]) -> None:
    rows = rows_of(loaders.load_p01(), nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_ANNUAL)
    rates = rows.set_index("periodo")["valor"].dropna()
    order = sorted(rates.index, key=ind.period_number)
    last, before = order[-1], order[-2]
    assert ind.period_number(last) - ind.period_number(before) == 1
    figure = figures["POR-01"]
    assert figure.value == percent(rates[last], signed=True)
    change = round(rates[last] - rates[before], 1)
    assert figure.arrow == ("up" if change > 0 else "down" if change < 0 else "off")
    assert figure.delta == f"{'+' if change > 0 else ''}{number(rates[last] - rates[before], 1)} puntos"
    assert figure.delta_text == f"Un trimestre antes ({period_text(before)}): {percent(rates[before], signed=True)}."
    assert f"al {period_text(last)}, según el índice de precios de vivienda (IPV) del INE." in figure.text
    sit_01 = situacion.sit_01().subtitle  # el gráfico al que enlaza da la misma tasa
    assert f"en el {period_text(last)}" in sit_01 and percent(abs(rates[last])) in sit_01


@needs_data
def test_por_02_is_the_years_of_income_of_sit_13(figures: dict[str, portada.KeyFigure]) -> None:
    years = ind.series_of(loaders.load_r01(), medida=acceso.R01_YEARS).dropna()
    order = sorted(years.index, key=ind.period_number)
    last, before = order[-1], order[-5]
    assert before == f"{int(last[:4]) - 1}{last[4:]}"  # el mismo trimestre, un año antes
    figure = figures["POR-02"]
    assert figure.value == f"{number(years[last], 1)} años"
    change = years[last] - years[before]  # con dos decimales, como los publica el Banco de España
    assert figure.delta == f"{'+' if round(change, 2) > 0 else ''}{number(change, 2)} años"
    assert figure.delta_text == f"Un año antes ({period_text(before)}): {number(years[before], 1)} años."
    sit_13 = acceso.sit_13().subtitle
    assert f"En el {period_text(last)}, una vivienda cuesta {number(years[last], 1)} años" in sit_13
    assert f"Un año antes, {number(years[before], 1)} años" in sit_13
    peak = ind.extreme(years, *acceso.PEAK)
    assert f"El máximo de 2007–2013 fue de {number(peak.value, 1)} años, en el {period_text(peak.period)}." in figure.text
    assert f"frente a {number(peak.value, 1)} en el {period_text(peak.period)}, el máximo de 2007–2013" in sit_13
    assert "Tinsa" in figure.warnings[0] and acceso.R01_NOTE in figure.warnings[0]


@needs_data
def test_por_03_is_the_rent_rate_of_sit_09(figures: dict[str, portada.KeyFigure]) -> None:
    rows = rows_of(loaders.load_a05(), nivel="nacional", medida=ind.ANNUAL)
    rent = rows.set_index("periodo")["valor"].dropna()
    last = max(rent.index, key=ind.period_number)
    figure = figures["POR-03"]
    assert figure.value == percent(rent[last], signed=True)
    assert (figure.delta, figure.arrow, figure.delta_text) == ("", "off", "")  # el plan no pide flecha
    assert f"a {period_text(last)}, según el IPC del INE." in figure.text
    sit_09 = alquiler.sit_09().subtitle
    assert sit_09.startswith(f"En {period_text(last)}, en un año, ") and percent(abs(rent[last])) in sit_09


@needs_data
def test_por_04_is_the_gap_of_cau_02_up_to_the_last_full_year(figures: dict[str, portada.KeyFigure]) -> None:
    gap = ind.housing_gap(loaders.load_d01(), loaders.load_o03(), ind.GAP_FIRST)
    complete = gap[gap["completo"]]
    last = complete.iloc[-1]
    figure = figures["POR-04"]
    assert figure.value == number(last["acumulada"])
    assert figure.label.endswith(f", {ind.GAP_FIRST}–{last['periodo']}")
    households, built = complete["hogares"].sum(), complete["terminadas"].sum()
    assert round(households - built) == round(last["acumulada"])  # la brecha empieza en cero el 1 de enero de 2021
    assert (f"los hogares aumentaron en {number(households)} y se terminaron {number(built)} viviendas."
            in figure.text)
    cau_02 = demanda_oferta.cau_02().subtitle
    assert figure.value in cau_02
    if last["periodo"] == demanda_oferta.BDE_GAP_YEARS[1]:
        assert f"unas {number(demanda_oferta.BDE_GAP)} para 2021–2025 (Informe Anual 2025, p. 157)" in figure.text
    if not gap["completo"].iloc[-1]:  # el año en curso, como en CAU-02
        assert number(gap["acumulada"].iloc[-1]) in figure.text and number(gap["acumulada"].iloc[-1]) in cau_02
    assert figure.warnings[0].startswith("No es un número de viviendas que faltan")  # regla 13


@needs_data
def test_each_figure_has_its_source_date_and_chart(figures: dict[str, portada.KeyFigure]) -> None:
    assert [figure.figure_id for figure in portada.figures()] == ["POR-01", "POR-02", "POR-03", "POR-04"]
    for figure in figures.values():
        for text in (figure.text, *figure.warnings, *([figure.delta_text] if figure.delta_text else [])):
            assert text.endswith(".") and "  " not in text, text
            assert not re.search(r"\b(nan|NaN|None|inf)\b", text), text
            assert not ENGLISH_DECIMAL.search(LINK.sub(r"\1", text)), text
        assert figure.arrow in {"up", "down", "off"} and bool(figure.delta) == bool(figure.delta_text)
        assert figure.note.startswith(("Fuente:", "Elaboración propia")) and "último periodo" in figure.note
        assert re.search(r"Consulta: \d{1,2} de \w+ de \d{4}", figure.note), figure.note
        assert figure.chart in CHART_TABS
    assert figures["POR-04"].note.startswith("Elaboración propia")  # cálculo propio


# --- El recorrido rápido ------------------------------------------------------------------------

def test_the_tour_is_the_list_of_plan_2_1() -> None:
    listed = re.findall(r"^\d+\. ((?:SIT|CAU|PRO)-\d{2}):", section(read(PLAN), "2.1"), flags=re.M)
    assert [chart_id for chart_id, _ in portada.TOUR] == listed and len(listed) == 9
    assert all(chart_id in CHART_TABS for chart_id in listed)


@needs_data
def test_each_step_answers_with_its_chart_question() -> None:
    steps = portada.tour()
    assert [step.chart_id for step in steps] == [chart_id for chart_id, _ in portada.TOUR]
    for step in steps:
        assert step.title == con.CHART_TITLES[step.chart_id] and step.answer.endswith(".")


# --- La página ----------------------------------------------------------------------------------

@needs_data
def test_the_front_page_shows_the_figures_the_tour_and_their_links() -> None:
    at = _page("views/portada.py")
    assert not at.exception
    notes = [c.value for c in at.caption if "Consulta: " in c.value]
    assert notes == [figure.note for figure in portada.figures()]
    steps = [c.value for c in at.caption if c.value.startswith("Paso ")]
    assert steps == [f"Paso {n} · {chart_id} · {chart_place(chart_id)}"
                     for n, (chart_id, _) in enumerate(portada.TOUR, start=1)]
    assert [header.value for header in at.subheader] == ["Situación", "Causas", "Proyecciones"]
    assert len(at.metric) == 4
    links = [link.proto for link in at.get("page_link")]
    charts = [figure.chart for figure in portada.figures()] + [chart_id for chart_id, _ in portada.TOUR]
    assert [link.label for link in links[:-1]] == [f"Ver {chart_id}" for chart_id in charts]
    for link, chart_id in zip(links, charts):
        page, tab = CHART_TABS[chart_id]
        assert page == f"views/{link.page}.py"
        assert parse_qs(link.query_string) == {"seccion": [tab], "grafico": [chart_id.lower()]}
    assert links[-1].page == "conclusiones" and not links[-1].query_string


def test_chart_place_names_the_page_and_the_tab() -> None:
    assert chart_place("SIT-13") == "Situación, pestaña Acceso a la vivienda"
    assert set(PAGE_NAMES) == {page for page, _ in CHART_TABS.values()}


@needs_data
@pytest.mark.parametrize(("page", "tab"), sorted({place for place in CHART_TABS.values()}))
def test_each_linked_chart_is_in_the_tab_its_link_opens(page: str, tab: str) -> None:
    at = _page(page, tab)
    assert not at.exception
    shown = {c.value for c in at.caption if CHART_ID.fullmatch(c.value)}
    expected = {chart_id for chart_id, place in CHART_TABS.items() if place == (page, tab)}
    assert expected <= shown, (page, tab, expected - shown)


def test_delta_has_its_sign_and_arrow() -> None:
    assert portada._delta(0.83, 2, "años") == ("+0,83 años", "up")
    assert portada._delta(-0.7, 1, "puntos") == ("−0,7 puntos", "down")
    assert portada._delta(0.004, 2, "años") == ("0,00 años", "off")


def test_back_finds_the_period_before() -> None:
    values = pd.Series([1.0, 2.0, 3.0], index=["2025T4", "2026T1", "2026T2"])
    assert portada._back(values, "2026T2", 1) == "2026T1"
    with pytest.raises(ValueError):
        portada._back(values, "2026T2", 4)


# --- Después de la revisión de T09 --------------------------------------------------------------

@needs_data
def test_por_02_gives_the_two_decimals_of_its_change(figures: dict[str, portada.KeyFigure]) -> None:
    """La flecha va con dos decimales: el texto da las dos cifras con dos decimales, que restadas dan la flecha."""
    years = ind.series_of(loaders.load_r01(), medida=acceso.R01_YEARS).dropna()
    order = sorted(years.index, key=ind.period_number)
    last, before = order[-1], order[-5]
    figure = figures["POR-02"]
    assert f"con dos decimales: {number(years[last], 2)} años, frente a {number(years[before], 2)} un año antes." \
        in figure.text
    assert figure.delta.removeprefix("+").startswith(number(round(years[last], 2) - round(years[before], 2), 2))


@needs_data
def test_por_04_names_the_bank_deficit_and_the_limits_of_cau_02(figures: dict[str, portada.KeyFigure]) -> None:
    figure = figures["POR-04"]
    assert "El Banco de España la llama déficit (Informe Anual 2025, p. 157)" in figure.warnings[0]  # regla 13
    assert "(p. 153)" in figure.warnings[0]
    assert "segundas residencias" in figure.warnings[1] and "tensión de cada ciudad" in figure.warnings[1]
    gap = ind.housing_gap(loaders.load_d01(), loaders.load_o03(), ind.GAP_FIRST)
    if not gap["completo"].iloc[-1]:
        assert f", la brecha suma {number(gap['acumulada'].iloc[-1])}." in figure.text


@needs_data
def test_the_projection_steps_say_they_are_not_forecasts() -> None:
    note = portada.projections_note()
    assert "no es una previsión" in note and "tampoco es una previsión" in note
    at = _page("views/portada.py")
    captions = [c.value for c in at.caption]
    shown = captions.index(f":material/info: {note}")
    first = next(i for i, text in enumerate(captions) if text.startswith("Paso ") and "Proyecciones" in text)
    assert shown < first and all("Proyecciones" not in text for text in captions[shown:first] if text.startswith("Paso "))
    assert captions[shown - 1].startswith("Paso ") and "Causas" in captions[shown - 1]
