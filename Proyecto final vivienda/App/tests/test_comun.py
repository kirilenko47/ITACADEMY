"""Prueba las piezas comunes de los gráficos (`src/charts/comun.py`): textos de tasas, extremos, puntos y marcas de
Eurostat, las barras, el ranking, las tablas citadas y las figuras con paneles."""
import pandas as pd
import plotly.graph_objects as go
import pytest
from plotly.subplots import make_subplots

from src.charts import comun
from src.charts.estilo import display_name, percent
from tests import oraculo
from tests.graficos import needs_data


def test_rates_share_one_verb_and_sign_the_rates_when_they_disagree() -> None:
    assert comun.rates_text([(12.14, "en España"), (4.7, "en la UE")], "en un año") == (
        f"sube en un año un {percent(12.14)} en España y un {percent(4.7)} en la UE")
    assert comun.rates_text([(-1.0, "en A"), (2.0, "en B"), (3.0, "en C")]) == (
        f"varía un {percent(-1.0, signed=True)} en A, un {percent(2.0, signed=True)} en B y un "
        f"{percent(3.0, signed=True)} en C")
    assert comun.rates_text([(-1.0, "en A"), (-2.0, "en B")], verbs=comun.PERFECT) == (
        f"ha bajado un {percent(1.0)} en A y un {percent(2.0)} en B")


def test_when_names_every_period_with_the_extreme_value() -> None:
    def series(values: dict[str, float]) -> pd.Series:
        return pd.Series(values)

    rent = series({"2006M07": 4.5, "2006M08": 4.4, "2006M12": 4.5, "2007M10": 4.5, "2014M06": -0.8, "2014M07": -0.8})
    assert comun.when_text(rent, 4.5) == "3 meses entre julio de 2006 y octubre de 2007"
    assert comun.when_text(rent, -0.8) == "junio y julio de 2014"
    assert comun.when_text(rent, 4.4) == "agosto de 2006"
    assert comun.when_text(series({"2006M12": 1.0, "2007M01": 1.0}), 1.0) == "diciembre de 2006 y enero de 2007"
    assert comun.when_text(series({"2015": 3.0, "2014": 3.0}), 3.0) == "2014 y 2015"
    assert comun.when_text(series({"2007T3": 9.5, "2008T1": 9.5, "2008T2": 9.5}), 9.5) == (
        "3 trimestres entre 3T 2007 y 2T 2008")


def test_ends_name_the_places_at_both_ends() -> None:
    def place(name: str, rate: float) -> pd.Series:
        return pd.Series({"nombre": name, "variacion": rate})

    def shown(rate: float) -> str:
        return percent(rate, signed=True)

    assert comun.ends_text(place("A", 18.1), place("B", 5.6)) == (
        f"Sube más en A ({shown(18.1)}) y menos en B ({shown(5.6)})")
    assert comun.ends_text(place("A", 18.1), place("B", -2.0)) == (
        f"Sube más en A ({shown(18.1)}) y baja más en B ({shown(-2.0)})")
    assert comun.ends_text(place("A", -0.5), place("B", -3.0)) == (
        f"Baja menos en A ({shown(-0.5)}) y más en B ({shown(-3.0)})")
    assert comun.ends_text(place("A", 0.0), place("B", -1.0)) == (
        f"No cambia en A ({shown(0.0)}) y baja más en B ({shown(-1.0)})")
    assert comun.ends_text(place("A", 18.1), place("B", -2.0), down=1) == (  # solo baja B: no "baja más"
        f"Sube más en A ({shown(18.1)}) y baja en B ({shown(-2.0)})")


def test_ranking_shows_both_ends_with_a_gap_and_names_its_reference() -> None:
    table = pd.DataFrame({"nombre": [f"P{i}" for i in range(30)], "valor": [float(30 - i) for i in range(30)]})
    table["puesto"] = range(1, 31)
    figure = comun.ranking_figure(table, "valor", lambda v: f"{v:.0f}", 12.0, "Mediana")
    labels = list(figure.data[0].y)
    assert len(labels) == 2 * comun.RANKING_ENDS + 1 and labels[comun.RANKING_ENDS] == " "  # el hueco
    assert labels[0] == "1. P0" and labels[-1] == "30. P29"
    assert figure.layout.annotations[0].text == "Mediana: 12"
    assert figure.layout.xaxis.range[0] == 0  # sin negativos, las barras empiezan en el borde


def test_ranking_without_a_reference_draws_no_line() -> None:
    table = pd.DataFrame({"nombre": ["A", "B"], "valor": [4.0, 2.0], "puesto": [1, 2]})
    for reference in (None, float("nan")):  # España sin dato
        figure = comun.ranking_figure(table, "valor", lambda v: f"{v:.0f}", reference, "España")
        assert not figure.layout.shapes and not figure.layout.annotations
        assert list(figure.data[0].y) == ["1. A", "2. B"]


def test_ranking_puts_the_figure_of_a_negative_bar_right_of_zero() -> None:
    """La cifra va fuera de la barra; la de una barra negativa, a la derecha del cero: a la izquierda de la barra
    pisaría su nombre ("−3,1 %" sobre "52. Palencia" en PRO-06, con el ranking en una columna estrecha)."""
    table = pd.DataFrame({"nombre": ["A", "B", "C"], "valor": [40.4, 12.0, -3.1], "puesto": [1, 2, 3]})
    figure = comun.ranking_figure(table, "valor", lambda v: f"{v:+.1f} %", 22.9, "España")
    assert list(figure.data[0].text) == ["+40.4 %", "+12.0 %", ""]
    reference, negative = figure.layout.annotations
    assert reference.text == "España: +22.9 %"
    assert (negative.text, negative.x, negative.y, negative.xanchor) == ("-3.1 %", 0, "3. C", "left")
    low, high = figure.layout.xaxis.range
    assert -3.1 - 2 < low < -3.1 and high > 40.4  # a la izquierda del cero, solo la barra y algo de aire


def test_ranking_of_a_projection_has_a_light_fill_and_an_outline() -> None:
    """Regla 4: las barras proyectadas llevan relleno claro (PRO-06)."""
    table = pd.DataFrame({"nombre": ["A", "B"], "valor": [4.0, 2.0], "puesto": [1, 2]})
    plain = comun.ranking_figure(table, "valor", lambda v: f"{v:.0f}", None, "España").data[0].marker
    assert plain.color == comun.BLUE and plain.line.color is None
    light = comun.ranking_figure(table, "valor", lambda v: f"{v:.0f}", None, "España", color="#B7D3F6",
                                 outline=comun.BLUE).data[0].marker
    assert light.color == "#B7D3F6" and light.line.color == comun.BLUE and light.line.width == 1.5


def test_update_order_says_when_the_ecp_table_changed_after_the_projection(monkeypatch: pytest.MonkeyPatch) -> None:
    days = {"D01": "Thu, 06 Aug 2026 07:04:03 GMT", "Y01": "Wed, 17 Jun 2026 09:00:02 GMT"}
    monkeypatch.setattr(comun.loaders, "metadata",
                        lambda series: {"tablas": [{"tabla": "1", "last_modified": days[series]}]})
    assert comun.update_order(("D01", "1"), ("Y01", "1")) == (
        "La tabla de la ECP se actualizó el 6 de agosto de 2026, después que la proyección (17 de junio de 2026). ")
    assert comun.update_order(("Y01", "1"), ("D01", "1")) == ""  # la ECP es anterior: nada que decir
    assert comun.update_order(("D01", "2"), ("Y01", "1")) == ""  # sin fecha de esa tabla


def test_counts_read_well_in_every_case() -> None:
    assert comun.how_many(52, 0, 52) == "sube en las 52 provincias"
    assert comun.how_many(0, 52, 52) == "baja en las 52 provincias"
    assert comun.how_many(0, 0, 52) == "no cambia en las 52 provincias"
    assert comun.how_many(40, 12, 52) == "sube en 40 provincias y baja en 12"
    assert comun.how_many(1, 51, 52) == "sube en 1 provincia y baja en 51"
    assert comun.how_many(50, 1, 52) == "sube en 50 provincias, baja en 1 y no cambia en 1"
    assert comun.how_many(51, 0, 52) == "sube en 51 de 52 provincias"
    assert comun.how_many(0, 3, 52) == "baja en 3 de 52 provincias"
    assert comun.how_many(48, 0, 48, scope=" con dato") == "sube en las 48 provincias con dato"
    assert comun.how_many(700, 1, 701, "municipio") == "sube en 700 municipios y baja en 1"
    assert comun.how_many(700, 0, 701, "municipio", " con dato") == "sube en 700 de 701 municipios con dato"
    assert comun.how_many(1200, 1, 1201, "municipio") == "sube en 1.200 municipios y baja en 1"  # punto de miles
    assert comun.how_many(0, 1000, 1000, "municipio") == "baja en los 1.000 municipios"
    assert comun.how_many(1, 0, 1, scope=" con dato") == "sube en la única provincia con dato"
    assert comun.how_many(0, 1, 1, "municipio") == "baja en el único municipio"


def test_between_keeps_the_periods_of_a_range() -> None:
    values = pd.Series({"2006T4": 1.0, "2007T1": 2.0, "2013T4": 3.0, "2014T1": 4.0})
    assert list(comun.between(values, "2007T1", "2013T4").index) == ["2007T1", "2013T4"]
    months = pd.Series({"2024M10": 1.0, "2024M11": 2.0, "2025M01": 3.0})
    assert list(comun.between(months, "2024M11", "2026M01")) == [2.0, 3.0]


def test_points_name_the_gap_between_two_percentages() -> None:
    assert comun.points_text(28.04) == "28,0 puntos más"
    assert comun.points_text(-3.0) == "3,0 puntos menos"
    assert comun.points_text(0.04) == "lo mismo"


def test_flags_join_consecutive_years_and_keep_the_order_of_the_rows() -> None:
    assert comun.year_spans(["2017", "2014", "2015", "2015"]) == "2014–2015, 2017"
    assert comun.year_spans(["2021"]) == "2021"
    rows = pd.DataFrame({"codigo": ["ES", "ES", "EU", "EU", "ES", "ES"], "bandera": ["b", "b", "e", "e", "", None],
                         "periodo": ["2005", "2021", "2010", "2011", "2022", "2023"]})
    names = {"ES": "España", "EU": "UE"}
    assert comun.flags_text(rows, ["codigo"], names.get) == (
        "ruptura de la serie (España, 2005, 2021); estimado (UE, 2010–2011)")
    assert comun.flags_text(rows[rows["codigo"] == "ES"].tail(2), ["codigo"], names.get) == ""  # sin marcas


def test_bars_keep_their_order_and_name_their_reference() -> None:
    figure = comun.bar_figure(["A", "B"], [10.0, -2.0], ["10", "−2"], height=200, reference=4.0,
                              reference_text="Media: 4", title="Título")
    assert list(figure.data[0].y) == ["A", "B"] and figure.layout.yaxis.autorange == "reversed"  # A arriba
    assert figure.layout.annotations[0].text == "Media: 4" and figure.layout.title.text == "Título"
    low, high = figure.layout.xaxis.range
    assert low < -2.0 and high > 10.0  # sitio para la cifra de cada barra, fuera de ella
    plain = comun.bar_figure(["A"], [1.0], ["1"], height=100)
    assert not plain.layout.annotations and plain.layout.xaxis.range[0] == 0
    assert plain.layout.margin.t < figure.layout.margin.t  # sin referencia ni título, menos margen arriba


def test_cited_tables_split_the_series_made_with_two_tables() -> None:
    rows = pd.DataFrame({"tabla": ["32201000+31306000", "32201000", "60135"]})
    assert comun.tables_of(rows) == {"32201000", "31306000", "60135"}


def test_panels_leave_room_for_the_legend_and_their_titles() -> None:
    figure = make_subplots(rows=2, cols=1, subplot_titles=("Uno", "Dos"))
    plot_height = comun.panel_layout(figure, 600)
    assert plot_height == 600 - comun.PANEL_TOP - comun.LEGEND_BOTTOM - comun.X_TICKS
    assert figure.layout.margin.t == comun.PANEL_TOP and figure.layout.showlegend
    assert all(title.font.size == 14 for title in figure.layout.annotations)
    hidden = make_subplots(rows=2, cols=1)
    comun.panel_layout(hidden, 600, legend=False)
    assert hidden.layout.showlegend is False


def test_the_x_axis_fits_the_lines_and_skips_the_bars() -> None:
    figure = go.Figure()
    figure.add_scatter(x=["2021-01-01", "2026-01-01"], y=[1, 2], mode="lines")
    figure.add_bar(x=["2030-07-01"], y=[3])  # una barra fuera de las líneas no alarga el eje
    low, high = (pd.Timestamp(day) for day in comun.fit_x(figure).layout.xaxis.range)
    assert low < pd.Timestamp("2021-01-01") and pd.Timestamp("2026-01-01") < high < pd.Timestamp("2026-03-01")


@needs_data
def test_built_gaps_note_names_the_regions_missing_from_o03() -> None:
    """H12 de la revisión independiente: un año de O03 sin alguna comunidad lo avisa (en 2024, Canarias, que el MIVAU
    da como «ND» en las calificaciones definitivas); un año con todas, no."""
    o03 = oraculo.read("O03")
    regions = o03[(o03["nivel"] == "ccaa") & o03["periodo"].str.fullmatch(r"\d{4}")]
    codes = regions.groupby("periodo")["codigo"].apply(set)
    names = regions.drop_duplicates("codigo").set_index("codigo")["territorio"].map(display_name)
    every = set().union(*codes)
    for year, present in codes.items():
        note = comun.built_gaps_note([year])
        missing = every - present
        if not missing:
            assert note is None, year
            continue
        assert f"no tiene dato de viviendas terminadas en {year} (O03)" in note
        assert "no sale" not in note  # el total de España sí cuenta su vivienda libre (revisión de código del 2026-10-22)
        assert all(names[code] in note for code in missing)
    years = sorted(year for year, present in codes.items() if present != every)
    if years:  # los avisos de CAU-07 y CAU-02 lo dicen
        from src.charts import demanda_oferta, oferta
        assert comun.built_gaps_note(years, months=True) in oferta.cau_07().warnings  # y las sumas de 12 meses
        recent = [year for year in years if int(year) >= oraculo.GAP_FIRST]
        if recent:
            assert comun.built_gaps_note(recent) in demanda_oferta.cau_02().warnings
