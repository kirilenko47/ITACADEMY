"""Prueba el estilo común de los gráficos (`src/charts/estilo.py`): formato español, nombres, etiquetas y mapas."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest

from src.charts import estilo
from src.charts.estilo import NBSP


def test_numbers_use_spanish_separators_and_round_half_up() -> None:
    assert estilo.number(1234.5, 1) == "1.234,5" and estilo.number(1234567) == "1.234.567"
    assert estilo.number(-1234.55, 1) == "−1.234,6"  # el signo menos tipográfico
    assert (estilo.number(0.05, 1), estilo.number(2.675, 2), estilo.number(0.5)) == ("0,1", "2,68", "1")
    assert estilo.number(-0.04, 1) == "0,0"  # sin "−0,0"


def test_percent_euros_and_table_formats() -> None:
    assert estilo.percent(12.21) == f"12,2{NBSP}%" and estilo.percent(12.25, signed=True) == f"+12,3{NBSP}%"
    assert estilo.percent(-3.04, signed=True) == f"−3,0{NBSP}%" and estilo.percent(0.04, signed=True) == f"0,0{NBSP}%"
    assert estilo.euros(2355.4) == f"2.355{NBSP}€/m²" and estilo.euros(30000, "€") == f"30.000{NBSP}€"
    assert estilo.formatter(1, "%", signed=True)(3.0) == f"+3,0{NBSP}%"
    assert estilo.formatter(0, "€/m²")(1234.4) == f"1.234{NBSP}€/m²"
    assert estilo.formatter(1, signed=True)(-2.0) == "−2,0" and estilo.formatter(1)(1234.56) == "1.234,6"
    assert estilo.formatter()(np.nan) == "" and estilo.formatter()(None) == ""


@pytest.mark.parametrize(("ine", "shown"), [
    ("Coruña, A", "A Coruña"), ("Madrid, Comunidad de", "Comunidad de Madrid"), ("Rioja, La", "La Rioja"),
    ("Vila Joiosa, la/Villajoyosa", "La Vila Joiosa/Villajoyosa"), ("Castilla - La Mancha", "Castilla-La Mancha"),
    ("Campello, el", "El Campello"), ("Hospitalet de Llobregat, L'", "L'Hospitalet de Llobregat"),
    ("Balears, Illes", "Illes Balears"), ("Alicante/Alacant", "Alicante/Alacant"), ("España", "España"),
])
def test_display_name_turns_the_ine_names_around(ine: str, shown: str) -> None:
    assert estilo.display_name(ine) == shown


def test_places_read_with_their_article() -> None:
    assert estilo.in_place("España") == "en España"
    assert estilo.in_place("Comunidad de Madrid") == "en la Comunidad de Madrid"
    assert estilo.in_place("Comunidad Foral de Navarra") == "en la Comunidad Foral de Navarra"
    assert estilo.in_place("País Vasco") == "en el País Vasco"
    assert estilo.in_place("Principado de Asturias") == "en el Principado de Asturias"
    assert estilo.in_place("Illes Balears") == "en las Illes Balears"
    assert estilo.in_place("La Rioja") == "en La Rioja"
    assert estilo.sentence(estilo.in_place("Región de Murcia")) == "En la Región de Murcia"
    assert [estilo.of_place(name) for name in ("España", "Comunidad de Madrid", "País Vasco", "Illes Balears",
                                               "La Rioja")] == [
        "de España", "de la Comunidad de Madrid", "del País Vasco", "de las Illes Balears", "de La Rioja"]


def test_ciudad_real_reads_without_an_article() -> None:
    assert estilo.in_place("Ciudad Real") == "en Ciudad Real" and estilo.of_place("Ciudad Real") == "de Ciudad Real"
    assert estilo.in_place("Ceuta") == "en Ceuta" and estilo.of_place("Melilla") == "de Melilla"


def test_label_heights_keep_labels_apart_and_inside_the_plot() -> None:
    assert estilo.label_heights([10, 10.1, 50], y_range=(0, 100), plot_height=100) == [10.0, 27.0, 50.0]
    assert estilo.label_heights([50, 10.1, 10], y_range=(0, 100), plot_height=100) == [50.0, 27.0, 10.0]
    high = estilo.label_heights([95, 99], y_range=(0, 100), plot_height=100)  # la de arriba se saldría: bajan las dos
    assert high == [74.5, 91.5]
    assert estilo.label_heights([], y_range=(0, 1), plot_height=100) == []


def test_end_labels_add_a_dot_and_a_label_per_line() -> None:
    fig = go.Figure()
    labels = [estilo.EndLabel(1, 10.0, "10,0", estilo.BLUE), estilo.EndLabel(1, 10.2, "10,2", estilo.VERMILLION),
              estilo.EndLabel(1, 80.0, "80,0", estilo.GREEN)]
    estilo.end_labels(fig, labels, y_range=(0, 100), plot_height=100)
    assert [trace.marker.color for trace in fig.data] == [estilo.BLUE, estilo.VERMILLION, estilo.GREEN]
    texts = {note.text: note for note in fig.layout.annotations}
    assert set(texts) == {"10,0", "10,2", "80,0"}
    assert texts["10,2"].showarrow and not texts["80,0"].showarrow  # la que se separa lleva una raya a su punto
    assert all(note.font.color == estilo.INK for note in fig.layout.annotations)  # el texto, en tinta


def test_padded_range_leaves_room_and_can_include_a_value() -> None:
    assert estilo.padded_range([0, 100]) == pytest.approx((-6.0, 110.0))
    assert estilo.padded_range([50, 100, np.nan], include=[0]) == pytest.approx((-6.0, 110.0))
    assert estilo.padded_range([5, 5]) == pytest.approx((4.7, 5.5))


def test_plotly_config_and_common_style() -> None:
    config = estilo.plotly_config("SIT-01")
    assert config["toImageButtonOptions"]["filename"] == "SIT-01" and config["locale"] == "es"
    assert config["locales"]["es"]["format"]["decimal"] == "," and not config["displaylogo"]
    fig = estilo.style(go.Figure(), height=300, y_title="€/m²")
    assert (fig.layout.separators, fig.layout.hovermode, fig.layout.legend.orientation) == (",.", "x unified", "h")
    assert fig.layout.yaxis.title.text == "€/m²" and fig.layout.height == 300


# --- Mapas --------------------------------------------------------------------------------------

def square(x: float, y: float, side: float = 1.0) -> list:
    return [[x, y], [x + side, y], [x + side, y + side], [x, y + side], [x, y]]


def feature(code: str, rings: list, kind: str = "Polygon") -> dict:
    return {"type": "Feature", "id": code, "properties": {}, "geometry": {"type": kind, "coordinates": rings}}


def test_color_scale_is_sequential_or_diverging_around_zero() -> None:
    scale, limits = estilo.color_scale(pd.Series([1.0, 5.0]))
    assert (scale[0][1], scale[-1][1], limits) == (estilo.SEQUENTIAL[0], estilo.SEQUENTIAL[-1], {"cmin": 1.0,
                                                                                                 "cmax": 5.0})
    scale, limits = estilo.color_scale(pd.Series([-2.0, 5.0]))
    assert limits == {"cmin": -5.0, "cmax": 5.0}  # simétrica: el gris queda en el cero
    assert estilo.color_at(0.0, scale, **limits) == estilo.DIVERGING_MID
    assert estilo.color_at(-5.0, scale, **limits) == estilo.DIVERGING_LOW
    assert estilo.color_at(99.0, scale, **limits) == estilo.DIVERGING_HIGH
    assert estilo.color_at(np.nan, scale, **limits) == estilo.NO_DATA


def test_color_at_interpolates_between_stops() -> None:
    gray = [[0.0, "#000000"], [1.0, "#FFFFFF"]]
    assert estilo.color_at(0.5, gray, 0.0, 1.0) == "#808080"
    assert estilo.color_at(3.0, gray, 3.0, 3.0) == "#000000"  # sin recorrido, el primer color


def test_canarias_inset_moves_only_the_islands_and_keeps_the_original() -> None:
    original = {"type": "FeatureCollection", "features": [feature("35", [square(-15, 28)]),
                                                           feature("28", [square(-4, 40)])]}
    moved = estilo.with_canarias_inset(original, "provincia")
    dx, dy = estilo.CANARIAS_SHIFT
    assert moved["features"][0]["geometry"]["coordinates"][0][0] == [round(-15 + dx, 4), round(28 + dy, 4)]
    assert moved["features"][1]["geometry"]["coordinates"] == [square(-4, 40)]
    assert original["features"][0]["geometry"]["coordinates"] == [square(-15, 28)]


def test_outline_separates_rings_and_drops_repeated_points() -> None:
    ring = [[0, 0], [1, 0], [1, 0], [1, 1], [0, 0]]
    xs, ys = estilo.outline(feature("01", [[ring], [square(5, 5)]], "MultiPolygon"))
    assert xs.count(None) == 1 and ys.index(None) == 4  # el punto repetido no se dibuja dos veces
    assert xs[1] == round(1 * estilo.X_SCALE, 3) and ys[:4] == [0, 0, 1, 0]
    assert estilo.centroid(feature("02", [square(0, 0, 2)])) == pytest.approx((estilo.X_SCALE, 1.0), abs=1e-3)
    with pytest.raises(ValueError, match="sin polígonos"):
        estilo.outline({"id": "03", "geometry": {"type": "Point", "coordinates": [0, 0]}})


def test_choropleth_colors_each_place_and_marks_the_ones_without_data() -> None:
    geojson = {"type": "FeatureCollection", "features": [
        feature("28", [square(-4, 40)]), feature("51", [square(-5.3, 35.9, 0.05)]), feature("35", [square(-8, 34)])]}
    data = pd.DataFrame({"codigo": ["28", "51"], "valor": [4000.0, 2000.0], "texto": ["Madrid", "Ceuta"]})
    fig = estilo.choropleth(geojson, "provincia", data, colorbar_title="€/m²", tick_format=",.0f")
    places = {trace.name: trace for trace in fig.data if trace.fill == "toself"}
    assert set(places) == {"28", "35", "51"}
    assert places["35"].fillcolor == estilo.NO_DATA and places["35"].text == "Sin dato"
    assert places["28"].fillcolor == estilo.SEQUENTIAL[-1] and places["51"].fillcolor == estilo.SEQUENTIAL[0]
    points = [trace for trace in fig.data if trace.mode == "markers"]
    assert len(points) == 1 and list(points[0].text) == ["Ceuta"] and points[0].marker.showscale  # Ceuta, un punto
    assert fig.layout.yaxis.scaleanchor == "x" and fig.layout.dragmode is False


def test_class_map_colors_each_place_by_its_class_and_lists_the_classes_below() -> None:
    geojson = {"type": "FeatureCollection", "features": [
        feature("28", [square(-4, 40)]), feature("51", [square(-5.3, 35.9, 0.05)]), feature("35", [square(-8, 34)])]}
    classes = [("Ya en 2026", estilo.SEQUENTIAL[1]), ("2027–2030", estilo.SEQUENTIAL[3]),
               ("No antes de 2041", estilo.SEQUENTIAL[7])]
    data = pd.DataFrame({"codigo": ["28", "51"], "clase": ["2027–2030", "No antes de 2041"],
                         "texto": ["Madrid", "Ceuta"]})
    fig = estilo.class_map(geojson, "provincia", data, classes, legend_title="Año")
    places = {trace.name: trace for trace in fig.data if trace.fill == "toself"}
    assert places["28"].fillcolor == estilo.SEQUENTIAL[3] and places["51"].fillcolor == estilo.SEQUENTIAL[7]
    assert places["35"].fillcolor == estilo.NO_DATA and places["35"].text == "Sin dato"
    points = [trace for trace in fig.data if trace.mode == "markers" and not trace.showlegend]
    assert len(points) == 1 and list(points[0].marker.color) == [estilo.SEQUENTIAL[7]]  # Ceuta, un punto
    legend = [(trace.name, trace.marker.color) for trace in fig.data if trace.showlegend]
    assert legend == classes  # un cuadrado por clase, en su orden, aunque ninguna provincia la tenga
    assert fig.layout.legend.title.text == "Año" and fig.layout.legend.itemclick is False
    assert fig.layout.yaxis.scaleanchor == "x" and fig.layout.dragmode is False
    with pytest.raises(ValueError, match="Clases sin color"):
        estilo.class_map(geojson, "provincia", data.assign(clase="Otra"), classes, legend_title="Año")


def test_chart_figure_is_the_first_one() -> None:
    first, second = go.Figure(), go.Figure()
    chart = estilo.Chart("SIT-00", "Respuesta.", (first, second), pd.DataFrame(), "Fuente: INE.")
    assert chart.figure is first and chart.warnings == () and chart.columns == ()
