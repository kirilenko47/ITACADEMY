"""Estilo común de los gráficos (`docs/PLAN-APP.md`, sección 3): paleta, formato español y piezas de Plotly.

Paleta (regla 11): Okabe-Ito, apta para daltonismo, en un orden fijo comprobado con el validador de paletas del
skill de visualización sobre fondo blanco (separación entre vecinos con daltonismo ≥ 9,6 y con visión normal ≥ 20,0).
El naranja y el azul cielo no llegan a 3:1 de contraste sobre blanco: por eso cada línea lleva etiqueta directa y
cada gráfico, su tabla de datos. El color sigue a la serie, no a su puesto: una serie conserva su color en todas las
vistas. Las líneas discontinuas quedan para las proyecciones (regla 4): las referencias son líneas finas continuas.
Formato (regla 10): coma decimal, punto de miles, porcentajes con un decimal y periodos en español; los números se
redondean a la mitad hacia arriba. Plotly recibe el idioma por su configuración (`PLOTLY_CONFIG`).
"""
from __future__ import annotations

import copy
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache

import pandas as pd
import plotly.graph_objects as go

# --- Paleta -------------------------------------------------------------------------------------
BLUE, VERMILLION, GREEN, ORANGE, PURPLE, SKY = "#0072B2", "#D55E00", "#009E73", "#E69F00", "#CC79A7", "#56B4E9"
COLORS = (BLUE, VERMILLION, GREEN, ORANGE, PURPLE, SKY)  # orden fijo: no cambia de un gráfico a otro
INK = "#1F2933"  # el color del texto de la app (`.streamlit/config.toml`)
MUTED = "#5F6B7A"  # ejes y notas: 5,4:1 sobre blanco
GRID = "#E3E6EA"
AXIS = "#C3C8CF"
REFERENCE = "#7B8794"  # líneas de referencia (máximos, medias)
CONTEXT = "#A9B1BB"  # series de contexto, en gris
SEQUENTIAL = ("#E6F0FB", "#B7D3F6", "#86B6EF", "#5598E7", "#2A78D6", "#1C5CAB", "#104281", "#0D366B")  # claro → oscuro
DIVERGING_LOW, DIVERGING_HIGH, DIVERGING_MID = "#2A78D6", "#D55E00", "#F0EFEC"
FONT = '"Source Sans", "Source Sans Pro", system-ui, sans-serif'  # la letra de Streamlit

MINUS, NBSP = "−", " "

# --- Formato español (regla 10) -----------------------------------------------------------------


def _rounded(value: float, decimals: int) -> Decimal:
    return Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def number(value: float, decimals: int = 0) -> str:
    """1234.5 → "1.234,5": coma decimal y punto de miles. El signo menos es el tipográfico (−)."""
    rounded = _rounded(value, decimals)
    text = f"{abs(rounded):,.{decimals}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return (MINUS if rounded < 0 else "") + text


def percent(value: float, decimals: int = 1, *, signed: bool = False) -> str:
    """12.21 → "12,2 %" (o "+12,2 %" con `signed`). El espacio antes de % no se parte."""
    text = number(value, decimals)
    if signed and _rounded(value, decimals) > 0:
        text = "+" + text
    return f"{text}{NBSP}%"


def euros(value: float, unit: str = "€/m²", decimals: int = 0) -> str:
    return f"{number(value, decimals)}{NBSP}{unit}"


def display_name(name: str) -> str:
    """Nombre del INE para leer: "Coruña, A" → "A Coruña"; "Madrid, Comunidad de" → "Comunidad de Madrid".

    Da la vuelta al artículo o al título que el INE pone detrás de la coma, en cada parte de un nombre bilingüe
    ("Vila Joiosa, la/Villajoyosa" → "La Vila Joiosa/Villajoyosa"), escribe "Castilla-La Mancha" sin espacios y
    empieza con mayúscula ("Campello, el" → "El Campello").
    """
    parts = []
    for part in name.split("/"):
        if ", " in part:
            base, article = part.rsplit(", ", 1)
            part = f"{article}{'' if article.endswith(chr(39)) else ' '}{base}"
        parts.append(part)
    shown = "/".join(parts).replace(" - ", "-")
    return shown[:1].upper() + shown[1:]


# Primera palabra del nombre -> su artículo. "Ciudad" no lleva: "Ciudad Real" va sin él, y Ceuta y Melilla salen en los
# datos sin "Ciudad Autónoma".
ARTICLES = {"Comunidad": "la", "Comunitat": "la", "Región": "la", "Principado": "el", "País": "el", "Illes": "las"}


def in_place(name: str) -> str:
    """"en España", "en la Comunidad de Madrid", "en las Illes Balears": el lugar con su artículo, para una frase."""
    article = ARTICLES.get(name.split(" ", 1)[0])
    return f"en {article} {name}" if article else f"en {name}"


def of_place(name: str) -> str:
    """"de España", "de la Comunidad de Madrid", "del País Vasco": el lugar detrás de "de", con su artículo."""
    article = ARTICLES.get(name.split(" ", 1)[0])
    if article == "el":
        return f"del {name}"
    return f"de {article} {name}" if article else f"de {name}"


def sentence(text: str) -> str:
    """Primera letra en mayúscula: "en España, ..." → "En España, ..."."""
    return text[:1].upper() + text[1:]


# --- Plotly -------------------------------------------------------------------------------------

LOCALE = {
    "es": {
        # Textos de la barra de Plotly y de sus avisos; los que no están aquí salen en inglés.
        "dictionary": {
            "Download plot as a PNG": "Descargar el gráfico como PNG",
            "Zoom": "Ampliar una zona",
            "Reset axes": "Volver a la vista completa",
            "Double-click to zoom back out": "Doble clic para volver a la vista completa",
            "Double-click on legend to isolate one trace": "Doble clic en la leyenda para dejar solo una serie",
        },
        "format": {
            "days": ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"],
            "shortDays": ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"],
            "months": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                       "octubre", "noviembre", "diciembre"],
            "shortMonths": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
            "date": "%d/%m/%Y",
            "decimal": ",",
            "thousands": ".",
        },
    }
}
# Arrastrar sobre una figura no hace nada: `no_drag()` lo quita en todas al mostrarlas, para que en un móvil el dedo
# desplace la página (revisión del 2026-11-09, X1). Quien quiera ampliar tiene el botón de zoom de la barra y, para
# volver, el de la vista completa o un doble clic; los demás botones de zoom y de selección sobran. En las pantallas
# táctiles la barra no se ve (`app.py`).
PLOTLY_CONFIG = {
    "locale": "es",
    "locales": LOCALE,
    "displaylogo": False,
    "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d", "pan2d", "zoomIn2d", "zoomOut2d"],
}
QUARTER = "%qT %Y"  # "2T 2026" en la etiqueta del cursor
MONTH = "%B de %Y"  # "junio de 2026"


def plotly_config(chart_id: str) -> dict:
    """Configuración de Plotly: idioma español, sin logo y descarga de la imagen con el ID del gráfico."""
    return {**PLOTLY_CONFIG, "toImageButtonOptions": {"filename": chart_id, "scale": 2}}


def no_drag(fig: go.Figure) -> go.Figure:
    """Quita el arrastre de una figura (`dragmode=False`) y la devuelve.

    Con el modo por defecto de Plotly, la figura se queda con el gesto: en un móvil, el dedo sobre ella no desplaza la
    página, tenga los ejes libres (y entonces además la amplía) o fijos (`fixedrange`). Medido en un móvil emulado con
    la app del 2026-11-10: la página solo bajaba sobre los mapas, que ya lo tenían quitado."""
    return fig.update_layout(dragmode=False)


def style(fig: go.Figure, *, height: int, y_title: str = "", y_format: str = ",.0f", hover_period: str = QUARTER,
          legend: bool = True, right: int = 16) -> go.Figure:
    """Aspecto común de una figura de líneas o barras: fondo blanco, rejilla fina, leyenda arriba y cursor que
    recorre el eje x con todas las series (`hovermode` unificado). Unidades en el título del eje y (regla 10)."""
    fig.update_layout(
        height=height, separators=",.", font={"family": FONT, "size": 13, "color": INK},
        paper_bgcolor="white", plot_bgcolor="white", showlegend=legend,
        margin={"l": 8, "r": right, "t": 40 if legend else 12, "b": 8},
        hovermode="x unified",
        hoverlabel={"bgcolor": "white", "bordercolor": AXIS, "font": {"family": FONT, "size": 13, "color": INK}},
        legend={"orientation": "h", "x": 0, "xanchor": "left", "y": 1.02, "yanchor": "bottom", "title": {"text": ""},
                "font": {"size": 13, "color": INK}, "itemclick": "toggle", "itemdoubleclick": "toggleothers"},
    )
    fig.update_xaxes(showgrid=False, showline=True, linecolor=AXIS, ticks="outside", tickcolor=AXIS, ticklen=4,
                     tickfont={"color": MUTED}, hoverformat=hover_period, showspikes=True, spikemode="across",
                     spikethickness=1, spikecolor=AXIS, spikedash="solid", spikesnap="cursor")
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, zeroline=False, showline=False, tickformat=y_format,
                     tickfont={"color": MUTED}, title={"text": y_title, "font": {"size": 12, "color": MUTED}})
    return fig


def _cell(row: int | None, col: int | None) -> dict:
    """`row` y `col` para las figuras con paneles (`make_subplots`); nada en una figura de un solo panel."""
    return {} if row is None else {"row": row, "col": col}


def line(fig: go.Figure, x: Sequence, y: Sequence, *, name: str, color: str, value_format: str,
         width: float = 2, hover_text: Sequence[str] | None = None, legend: bool = True, dash: str = "solid",
         row: int | None = None, col: int | None = None) -> go.Figure:
    """Una línea de 2 px. `value_format` es el formato del valor en la etiqueta del cursor ("%{y:,.1f}").

    `hover_text` añade un texto por punto detrás del valor (el periodo de una suma, por ejemplo). `dash="dash"` es la
    línea de una proyección (regla 4)."""
    template = f"{value_format}{'%{customdata}' if hover_text is not None else ''}<extra></extra>"
    fig.add_scatter(x=list(x), y=list(y), name=name, legendgroup=name, showlegend=legend, mode="lines",
                    line={"color": color, "width": width, "dash": dash}, hovertemplate=template,
                    customdata=None if hover_text is None else list(hover_text), **_cell(row, col))
    return fig


def marker(fig: go.Figure, x: object, y: float, *, color: str, text: str = "", position: str = "top center",
           size: int = 9, row: int | None = None, col: int | None = None) -> go.Figure:
    """Un punto destacado (un máximo, el último dato) con anillo blanco y una etiqueta opcional."""
    fig.add_scatter(x=[x], y=[y], mode="markers+text" if text else "markers", text=[text] if text else None,
                    textposition=position, textfont={"size": 12, "color": INK}, showlegend=False, hoverinfo="skip",
                    cliponaxis=False, marker={"color": color, "size": size, "line": {"color": "white", "width": 2}},
                    **_cell(row, col))
    return fig


def reference_line(fig: go.Figure, y: float, x0: object, x1: object, *, text: str = "", text_position: str = "top left",
                   row: int | None = None, col: int | None = None) -> go.Figure:
    """Referencia horizontal fina y continua (un máximo anterior, la media de España), con su texto."""
    refs = {"xref": "x", "yref": "y"} if row is None else {}
    fig.add_shape(type="line", x0=x0, x1=x1, y0=y, y1=y, line={"color": REFERENCE, "width": 1}, layer="below",
                  **refs, **_cell(row, col))
    if text:
        fig.add_annotation(x=x0 if "left" in text_position else x1, y=y, text=text, showarrow=False,
                           xanchor="left" if "left" in text_position else "right",
                           yanchor="bottom" if "top" in text_position else "top",
                           font={"size": 12, "color": MUTED}, **_cell(row, col))
    return fig


@dataclass(frozen=True)
class EndLabel:
    """Etiqueta directa al final de una línea: el valor (o el nombre) junto al último punto."""

    x: object
    y: float
    text: str
    color: str


def label_heights(values: Sequence[float], *, y_range: tuple[float, float], plot_height: float,
                  gap: float = 17) -> list[float]:
    """Altura en píxeles de cada etiqueta, en el orden de `values`, sin que dos queden a menos de `gap`.

    Las sube de abajo arriba lo justo para separarlas; si la de arriba se sale del área, baja el grupo entero.
    """
    scale = plot_height / (y_range[1] - y_range[0])
    order = sorted(range(len(values)), key=lambda i: values[i])
    heights = [(values[i] - y_range[0]) * scale for i in order]
    for k in range(1, len(heights)):
        heights[k] = max(heights[k], heights[k - 1] + gap)
    overflow = heights[-1] - plot_height + gap / 2 if heights else 0
    if overflow > 0:
        heights = [h - overflow for h in heights]
    placed = [0.0] * len(values)
    for k, i in enumerate(order):
        placed[i] = float(heights[k])
    return placed


def end_labels(fig: go.Figure, labels: Sequence[EndLabel], *, y_range: tuple[float, float], plot_height: float,
               gap: float = 17, row: int | None = None, col: int | None = None) -> go.Figure:
    """Pone cada etiqueta a la derecha del último punto de su línea, con un punto del color de la serie.

    Si dos etiquetas quedan a menos de `gap` píxeles, las separa en vertical y una raya fina une la etiqueta con su
    punto. `y_range` y `plot_height` (píxeles del área del gráfico) dan la escala. El texto va en tinta, no en el
    color de la serie: el punto de color lleva la identidad.
    """
    scale = plot_height / (y_range[1] - y_range[0])
    heights = label_heights([label.y for label in labels], y_range=y_range, plot_height=plot_height, gap=gap)
    for label, height in zip(labels, heights):
        shift = height - (label.y - y_range[0]) * scale
        moved = bool(abs(shift) > 3)  # un bool de Python: Plotly rechaza el de NumPy
        fig.add_scatter(x=[label.x], y=[label.y], mode="markers", showlegend=False, hoverinfo="skip", cliponaxis=False,
                        marker={"color": label.color, "size": 8, "line": {"color": "white", "width": 2}},
                        **_cell(row, col))
        fig.add_annotation(x=label.x, y=label.y, text=label.text, xanchor="left", yanchor="middle",
                           showarrow=moved, ax=14, ay=-shift, axref="pixel", ayref="pixel",
                           arrowhead=0, arrowwidth=1, arrowcolor=AXIS, standoff=5,
                           xshift=0 if moved else 9, font={"size": 12, "color": INK}, **_cell(row, col))
    return fig


def padded_range(values: Sequence[float], *, low: float = 0.06, high: float = 0.1,
                 include: Sequence[float] = ()) -> tuple[float, float]:
    """Rango del eje y con aire arriba y abajo (fracción del recorrido); `include` obliga a ver un valor (el 0)."""
    clean = [float(v) for v in [*values, *include] if v is not None and not pd.isna(v)]
    lo, hi = min(clean), max(clean)
    span = (hi - lo) or abs(hi) or 1.0
    return lo - span * low, hi + span * high


# --- Mapas --------------------------------------------------------------------------------------
# El mapa se dibuja con polígonos en un eje cartesiano, no con `go.Choropleth`: los mapas `geo` de Plotly bajan siempre
# un mapa del mundo de cdn.plot.ly, aunque no se vea, y sin él no se dibujan. Así el mapa no depende de esa web.

CANARIAS = {"provincia": ("35", "38"), "ccaa": ("05",)}
CANARIAS_SHIFT = (7.16, 6.0)  # grados de longitud y latitud: las islas, abajo a la izquierda de la península
CANARIAS_BOX = ((-11.25, 33.45), (-5.95, 35.65))  # recuadro de las islas desplazadas (oeste-sur, este-norte)
SMALL_PLACES = {"provincia": ("51", "52"), "ccaa": ("18", "19")}  # Ceuta y Melilla: un punto, porque no se ven
X_SCALE = math.cos(math.radians(40))  # x = longitud × cos(40°), y = latitud: España sin estirar a la vista
NO_DATA = "#ECEEF1"


def _shift(coordinates: list, dx: float, dy: float) -> list:
    if isinstance(coordinates[0], (int, float)):
        return [round(coordinates[0] + dx, 4), round(coordinates[1] + dy, 4)]
    return [_shift(part, dx, dy) for part in coordinates]


def with_canarias_inset(geojson: dict, level: str) -> dict:
    """Copia del GeoJSON con Canarias desplazada junto a la península, como en los mapas del INE. Solo cambia
    la posición en el dibujo: el recuadro de `CANARIAS_BOX` lo marca."""
    moved = copy.deepcopy(geojson)
    for feature in moved["features"]:
        if feature["id"] in CANARIAS[level]:
            geometry = feature["geometry"]
            geometry["coordinates"] = _shift(geometry["coordinates"], *CANARIAS_SHIFT)
    return moved


def _rings(geometry: dict) -> list:
    if geometry["type"] == "Polygon":
        return geometry["coordinates"]
    if geometry["type"] == "MultiPolygon":
        return [ring for polygon in geometry["coordinates"] for ring in polygon]
    raise ValueError(f"Geometría sin polígonos: {geometry['type']}")


def outline(feature: dict) -> tuple[list, list]:
    """x e y del contorno de un recinto, con un hueco (None) entre anillos para `fill="toself"`. Plotly une los
    anillos en un solo trazo: los huecos del GeoJSON (los enclaves) quedan sin rellenar."""
    xs: list = []
    ys: list = []
    for ring in _rings(feature["geometry"]):
        if xs:
            xs.append(None)
            ys.append(None)
        previous = None
        for lon, lat in ring:  # tres decimales (unos 100 m) bastan para dibujar; fuera los puntos repetidos
            point = (round(lon * X_SCALE, 3), round(lat, 3))
            if point != previous:
                xs.append(point[0])
                ys.append(point[1])
                previous = point
    return xs, ys


def centroid(feature: dict) -> tuple[float, float]:
    """Centro de la caja de un recinto, en las coordenadas del dibujo (sirve para los puntos de Ceuta y Melilla)."""
    xs, ys = outline(feature)
    xs = [x for x in xs if x is not None]
    ys = [y for y in ys if y is not None]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


@lru_cache(maxsize=4)
def _scale(kind: str) -> tuple[tuple[float, str], ...]:
    if kind == "diverging":
        return ((0.0, DIVERGING_LOW), (0.5, DIVERGING_MID), (1.0, DIVERGING_HIGH))
    steps = len(SEQUENTIAL) - 1
    return tuple((i / steps, color) for i, color in enumerate(SEQUENTIAL))


def color_scale(values: pd.Series) -> tuple[list, dict]:
    """Escala de color de un mapa: secuencial de un solo tono (más oscuro = más) y divergente, con el gris en el
    cero, si hay valores a los dos lados del cero. Devuelve la escala y los límites (`cmin`, `cmax`)."""
    low, high = float(values.min()), float(values.max())
    if low < 0 < high:
        bound = max(-low, high)
        return [list(stop) for stop in _scale("diverging")], {"cmin": -bound, "cmax": bound}
    return [list(stop) for stop in _scale("sequential")], {"cmin": low, "cmax": high}


def color_at(value: float, scale: Sequence[Sequence], cmin: float, cmax: float) -> str:
    """Color de `value` en la escala: interpola entre las dos paradas vecinas, como hace Plotly."""
    if value is None or pd.isna(value):
        return NO_DATA
    position = 0.0 if cmax == cmin else min(max((float(value) - cmin) / (cmax - cmin), 0.0), 1.0)
    for (left, low), (right, high) in zip(scale, scale[1:]):
        if position <= right:
            share = 0.0 if right == left else (position - left) / (right - left)
            a = [int(low[i:i + 2], 16) for i in (1, 3, 5)]
            b = [int(high[i:i + 2], 16) for i in (1, 3, 5)]
            return "#" + "".join(f"{round(x + (y - x) * share):02X}" for x, y in zip(a, b))
    return scale[-1][1]


MAP_LABEL = {"bgcolor": "white", "bordercolor": AXIS, "font": {"family": FONT, "size": 13, "color": INK}}


def _draw_places(fig: go.Figure, geojson: dict, level: str, values: pd.DataFrame,
                 color_of: Callable[[str], str]) -> tuple[pd.DataFrame, list[tuple[float, float]]]:
    """Un polígono por recinto, del color que da `color_of` a su código (gris sin fila en `values`, indexada por
    código y con `texto`). Devuelve las filas de Ceuta y Melilla que se dibujan y su centro: van en un punto aparte."""
    features = sorted(geojson["features"], key=lambda feature: feature["id"])  # los enclaves, después de su entorno
    for feature in features:
        code = feature["id"]
        xs, ys = outline(feature)
        known = code in values.index
        fig.add_scatter(x=xs, y=ys, mode="lines", fill="toself", line={"color": "white", "width": 0.6},
                        fillcolor=color_of(code) if known else NO_DATA, hoveron="fills", hoverinfo="text",
                        text=values.loc[code, "texto"] if known else "Sin dato", hoverlabel=MAP_LABEL,
                        showlegend=False, name=code)
    shown = {feature["id"]: feature for feature in features}
    small = values[values.index.isin(SMALL_PLACES[level]) & values.index.isin(list(shown))]
    return small, [centroid(shown[code]) for code in small.index]


def _map_frame(fig: go.Figure, height: int, *, legend: bool = False) -> go.Figure:
    """El recuadro de Canarias y el aspecto común de los mapas: sin ejes, sin zoom y con la misma escala en x e y."""
    (west, south), (east, north) = CANARIAS_BOX
    fig.add_scatter(x=[west * X_SCALE, east * X_SCALE, east * X_SCALE, west * X_SCALE, west * X_SCALE],
                    y=[south, south, north, north, south], mode="lines", line={"color": AXIS, "width": 1},
                    hoverinfo="skip", showlegend=False)
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x", scaleratio=1)
    fig.update_layout(height=height, margin={"l": 0, "r": 0, "t": 0, "b": 70}, separators=",.",
                      paper_bgcolor="white", plot_bgcolor="white", font={"family": FONT, "size": 13, "color": INK},
                      dragmode=False, hovermode="closest", showlegend=legend)
    return fig


def choropleth(geojson: dict, level: str, data: pd.DataFrame, *, colorbar_title: str, tick_format: str,
               tick_suffix: str = "", height: int = 560) -> go.Figure:
    """Mapa de provincias o comunidades. `geojson` ya lleva Canarias desplazada (`with_canarias_inset`); `data` trae
    `codigo`, `valor` y `texto` (lo que dice el cursor, en HTML). Ceuta y Melilla llevan un punto del color de su
    valor, y ese trazo lleva también la barra de color."""
    scale, limits = color_scale(data["valor"])
    values = data.set_index("codigo")
    fig = go.Figure(layout={"template": "none"})
    small, points = _draw_places(fig, geojson, level, values,
                                 lambda code: color_at(values.loc[code, "valor"], scale, **limits))
    fig.add_scatter(
        x=[p[0] for p in points], y=[p[1] for p in points], mode="markers", showlegend=False, hoverlabel=MAP_LABEL,
        text=list(small["texto"]), hovertemplate="%{text}<extra></extra>",
        marker={"size": 11, "color": list(small["valor"]), "colorscale": scale, **limits, "showscale": True,
                "line": {"color": INK, "width": 1},
                "colorbar": {"title": {"text": colorbar_title, "side": "top", "font": {"size": 12, "color": MUTED}},
                             "orientation": "h", "x": 0.5, "xanchor": "center", "y": 0, "yanchor": "top",
                             "len": 0.62, "thickness": 12, "tickformat": tick_format, "ticksuffix": tick_suffix,
                             "outlinewidth": 0, "tickfont": {"color": MUTED}}},
    )
    return _map_frame(fig, height)


def class_map(geojson: dict, level: str, data: pd.DataFrame, classes: Sequence[tuple[str, str]], *,
              legend_title: str, height: int = 560) -> go.Figure:
    """Mapa de provincias o comunidades por clases (tramos de años, por ejemplo), sin escala continua. `data` trae
    `codigo`, `clase` (una etiqueta de `classes`) y `texto` (lo que dice el cursor, en HTML); `classes` da cada
    etiqueta con su color, en el orden de la leyenda, que va debajo del mapa con un cuadrado por clase. Ceuta y Melilla
    llevan un punto del color de su clase. Falla si una fila trae una clase sin color."""
    colors = dict(classes)
    unknown = sorted(set(data["clase"].dropna()) - set(colors))
    if unknown:
        raise ValueError(f"Clases sin color: {unknown}")
    values = data.set_index("codigo")
    fig = go.Figure(layout={"template": "none"})
    small, points = _draw_places(fig, geojson, level, values,
                                 lambda code: colors.get(values.loc[code, "clase"], NO_DATA))
    fig.add_scatter(x=[p[0] for p in points], y=[p[1] for p in points], mode="markers", showlegend=False,
                    hoverlabel=MAP_LABEL, text=list(small["texto"]), hovertemplate="%{text}<extra></extra>",
                    marker={"size": 11, "color": [colors.get(c, NO_DATA) for c in small["clase"]],
                            "line": {"color": INK, "width": 1}})
    for label, color in classes:  # la leyenda: un cuadrado por clase, que no dibuja nada en el mapa
        fig.add_scatter(x=[None], y=[None], mode="markers", name=label, hoverinfo="skip", showlegend=True,
                        marker={"symbol": "square", "size": 14, "color": color, "line": {"color": AXIS, "width": 1}})
    _map_frame(fig, height, legend=True)
    fig.update_layout(legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": 0, "yanchor": "top",
                              "title": {"text": legend_title, "side": "top", "font": {"size": 12, "color": MUTED}},
                              "font": {"size": 12, "color": INK}, "itemclick": False, "itemdoubleclick": False})
    return fig


# --- Lo que la página muestra de cada gráfico ---------------------------------------------------


@dataclass(frozen=True)
class Chart:
    """Un gráfico listo para la página: la respuesta (subtítulo), la figura, la tabla de datos, el pie y los avisos.

    El subtítulo da la respuesta con cifras calculadas (regla 3) y sirve de texto alternativo (regla 11). La tabla es
    la vista accesible del gráfico: `formats` da el formato español de cada columna numérica. Un gráfico con varias
    figuras (mapa y ranking) las lleva en `figures`, en orden.
    """

    chart_id: str
    subtitle: str
    figures: tuple[go.Figure, ...]
    table: pd.DataFrame
    note: str
    warnings: tuple[str, ...] = ()
    formats: dict[str, Callable[[float], str]] = field(default_factory=dict)
    columns: tuple[float, ...] = ()  # anchos relativos si las figuras van una al lado de otra (mapa y ranking)

    @property
    def figure(self) -> go.Figure:
        return self.figures[0]


def formatter(decimals: int = 0, suffix: str = "", *, signed: bool = False) -> Callable[[float], str]:
    """Formato de una columna de la tabla: número español con su unidad; vacío si no hay dato."""
    def apply(value: float) -> str:
        if value is None or pd.isna(value):
            return ""
        if suffix.strip() == "%":
            return percent(value, decimals, signed=signed)
        text = number(value, decimals)
        if signed and _rounded(value, decimals) > 0:
            text = "+" + text
        return f"{text}{NBSP}{suffix}" if suffix else text
    return apply
