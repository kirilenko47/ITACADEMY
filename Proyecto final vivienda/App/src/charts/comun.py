"""Piezas comunes de los gráficos de las páginas (desde T06b): periodos, filas, textos, tablas, figuras y ranking.

Las usan los módulos de cada sección (`situacion.py`, `alquiler.py`, `acceso.py`, `consecuencias.py`). Los textos dan
las cifras en español (regla 10 del plan) y con un solo verbo para varias tasas; las figuras de líneas acaban en el
último dato, con el margen derecho para las etiquetas finales (`estilo.end_labels`); el ranking de provincias acompaña
a los mapas, y las barras horizontales dan cada valor sin eje. Las marcas de Eurostat (columna `bandera`) van en un
aviso, con sus años. El estilo de base (paleta, formato de números, mapa y el objeto `Chart`) está en
`src/charts/estilo.py`.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.charts.estilo import (AXIS, BLUE, FONT, INK, MUTED, QUARTER, REFERENCE, display_name, formatter, number,
                               percent, style, with_canarias_inset)
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import frequency, period_start, spanish_period

NATIONAL = "00"
SPAIN = "España"
LEGEND_TOP, LEGEND_BOTTOM = 40, 8  # márgenes de `style()`: la escala de las etiquetas finales los descuenta
X_TICKS = 30  # píxeles de las etiquetas del eje x
RANKING_ENDS = 10  # el ranking de provincias muestra las 10 primeras y las 10 últimas; la tabla, todas
MAP_TABLE = Path(loaders.MAPS["provincia"]).stem  # tabla de G02 en los metadatos: la capa de provincias
REGION_MAP_TABLE = Path(loaders.MAPS["ccaa"]).stem  # y la de comunidades autónomas
MAP_HEIGHT = 560
EU = "EU27_2020"  # la UE de 27 países en Eurostat
EU_NAME = "UE"
EUROSTAT_FLAGS = {"p": "provisional", "e": "estimado", "b": "ruptura de la serie", "n": "no significativo"}
# Qué son las viviendas terminadas de la app (O03): va en el aviso de cada gráfico que las usa.
BUILT_NOTE = ("Viviendas terminadas (O03): viviendas libres terminadas (O01, que el MIVAU estima) más calificaciones "
              "definitivas de vivienda protegida (O02), como en el Boletín 57 del MIVAU (p. 10).")
EPA_PRESS = "https://www.ine.es/dyngs/Prensa/cbEPA2021.htm"  # la EPA pasa a la base del Censo 2021 (19/04/2024)


def built_gaps_note(years: Iterable[str], months: bool = False) -> str | None:
    """Aviso de los años de `years` en que O03 no tiene alguna comunidad. En 2024, Canarias: la tabla anual de
    calificaciones definitivas del MIVAU (31306000) la da como «ND», y el total de España de O02 y O03 no cuenta esa
    vivienda protegida, aunque sí su vivienda libre (revisión independiente del 2026-10-21, H12; revisión de código
    del 2026-10-22). Con `months`, también lo dice de las sumas de 12 meses que tienen algún mes de ese año (CAU-07).
    Sin años así, None."""
    return _built_gaps_note(tuple(sorted(set(years))), months)


@st.cache_data(show_spinner=False)
def _built_gaps_note(years: tuple[str, ...], months: bool) -> str | None:
    """`built_gaps_note` con los años como tupla, para la caché: la llaman tres gráficos en cada página."""
    regions = loaders.load_o03().pipe(lambda o03: o03[(o03["nivel"] == "ccaa")
                                                      & o03["periodo"].str.fullmatch(r"\d{4}")])
    final = loaders.load_o02().pipe(lambda o02: o02[(o02["nivel"] == "ccaa") & (o02["calificacion"] == ind.O02_FINAL)])
    names = regions.drop_duplicates("codigo").set_index("codigo")["territorio"].map(display_name)
    parts = []
    for year in sorted(set(years) & set(regions["periodo"])):
        missing = sorted(set(names.index) - set(regions.loc[regions["periodo"] == year, "codigo"]))
        with_final = set(final.loc[final["periodo"] == year, "codigo"])
        # La causa, comunidad a comunidad: sin calificaciones definitivas de O02 («ND»), o sin dato en O03.
        for protected in (True, False):
            group = [code for code in missing if (code not in with_final) == protected]
            if not group:
                continue
            where = loaders.spanish_list([names[code] for code in group])
            if not protected:
                parts.append(f"{where} no tiene dato de viviendas terminadas en {year} (O03)")
                continue
            sums = (f"; tampoco la cuentan las sumas de 12 meses que acaban de {period_text(f'{year}M01')} a "
                    f"{period_text(f'{int(year) + 1}M11')}" if months else "")
            parts.append(f"{where} no tiene dato de viviendas terminadas en {year} (O03): el MIVAU no da sus "
                         "calificaciones definitivas de vivienda protegida de ese año («ND», sin dato), y el total de "
                         f"España cuenta su vivienda libre, pero no esa vivienda protegida{sums}")
    text = "; ".join(parts)
    return f"{text[:1].upper()}{text[1:]}." if parts else None


# --- Periodos y filas ---------------------------------------------------------------------------

def date_of(period: str) -> pd.Timestamp:
    """Primer día del periodo, para el eje x."""
    return pd.Timestamp(period_start(period))


def period_text(period: str) -> str:
    """Periodo para leer: "2T 2026", "agosto de 2026", "2024"."""
    return spanish_period(period)


def between(values: pd.Series, first: str, last: str) -> pd.Series:
    """Los periodos de `values` (indexada por periodo) entre `first` y `last`, incluidos."""
    numbers = [ind.period_number(p) for p in values.index]
    low, high = ind.period_number(first), ind.period_number(last)
    return values[[low <= n <= high for n in numbers]]


PERIOD_UNITS = {"M": "meses", "T": "trimestres", "S": "semestres", "A": "años"}


def when_text(values: pd.Series, value: float) -> str:
    """Los periodos en que una serie vale `value` (su máximo o su mínimo), para leer: "julio de 2006", "junio y julio
    de 2014", "5 meses entre julio de 2006 y octubre de 2007". Una tasa publicada con un decimal repite valores."""
    periods = sorted(values.index[values == value], key=ind.period_number)
    if not periods:
        raise ValueError(f"La serie no vale {value}")
    texts = [period_text(p) for p in periods]
    if len(periods) == 1:
        return texts[0]
    if len(periods) == 2:
        year = f" de {periods[0][:4]}"
        same_year = frequency(periods[0]) == "M" and periods[1].startswith(periods[0][:4])
        return f"{texts[0].removesuffix(year) if same_year else texts[0]} y {texts[1]}"
    return f"{len(periods)} {PERIOD_UNITS.get(frequency(periods[0]), 'periodos')} entre {texts[0]} y {texts[-1]}"


def area_height(height: int, top: int = LEGEND_TOP) -> float:
    """Píxeles del área de dibujo de una figura de `height` píxeles con la leyenda arriba."""
    return height - top - LEGEND_BOTTOM - X_TICKS


def level_of(territory: str) -> str:
    """`nivel` de un código de territorio de las páginas: España o una comunidad autónoma."""
    return "nacional" if territory == NATIONAL else "ccaa"


def tables_of(data: pd.DataFrame) -> set[str]:
    """Tablas de origen (columna `tabla`) de las filas que usa un gráfico: el pie solo cita esas. Una serie calculada
    con dos tablas las da juntas ("32201000+31306000" en O03): salen las dos."""
    return {table for tables in data["tabla"] for table in tables.split("+")}


def rows_of(data: pd.DataFrame, **filters: str) -> pd.DataFrame:
    """Filas con un valor fijo en cada columna de `filters`."""
    rows = data
    for column, value in filters.items():
        rows = rows[rows[column] == value]
    return rows


def epa_break() -> tuple[float, float] | None:
    """Cuánto bajan los hogares de la EPA (D02) del 4T del año anterior a su cambio de base al 1T del cambio: en
    hogares y en % de los del 4T (`EPA_PRESS`). None si falta uno de los dos trimestres."""
    epa = ind.series_of(rows_of(loaders.load_d02(), nivel="nacional"), personas_hogar=ind.D02_TOTAL)
    new = ind.EPA_NEW_BASE
    if f"{new}T1" not in epa.index or f"{new - 1}T4" not in epa.index:
        return None
    before, after = epa[f"{new - 1}T4"], epa[f"{new}T1"]
    return (before - after) * ind.D02_UNIT, (before - after) / before * 100


def epa_drop() -> float | None:
    """Los hogares que pierde la EPA al cambiar de base (`epa_break`). None si falta uno de los dos trimestres."""
    found = epa_break()
    return None if found is None else found[0]


# --- Textos -------------------------------------------------------------------------------------

def versus_peak(gap: float) -> str:
    """"supera en un 31,7 % su máximo" / "queda un 10,6 % por debajo de su máximo"."""
    if round(gap, 1) > 0:
        return f"supera en un {percent(gap)} su máximo"
    if round(gap, 1) < 0:
        return f"queda un {percent(-gap)} por debajo de su máximo"
    return "iguala su máximo"


def above_below(gap: float) -> str:
    """"un 35,0 % por encima" / "un 8,2 % por debajo" / "en el mismo nivel"."""
    if round(gap, 1) > 0:
        return f"un {percent(gap)} por encima"
    if round(gap, 1) < 0:
        return f"un {percent(-gap)} por debajo"
    return "en el mismo nivel"


def rise(rate: float) -> str:
    """"sube un 12,2 %" / "baja un 2,0 %" / "no cambia"."""
    if round(rate, 1) > 0:
        return f"sube un {percent(rate)}"
    if round(rate, 1) < 0:
        return f"baja un {percent(-rate)}"
    return "no cambia"


def real_aside(nominal: float, real: float) -> str:
    """El inciso del precio real junto al nominal: "un 8,9 % descontada la inflación" si van en el mismo sentido;
    si no, "descontada la inflación, baja un 1,0 %"."""
    same = (round(nominal, 1) > 0 and round(real, 1) > 0) or (round(nominal, 1) < 0 and round(real, 1) < 0)
    return f"un {percent(abs(real))} descontada la inflación" if same else f"descontada la inflación, {rise(real)}"


def more_less(gap: float) -> str:
    """"un 12,1 % más que" / "un 3,0 % menos que" / "lo mismo que"."""
    if round(gap, 1) > 0:
        return f"un {percent(gap)} más que"
    if round(gap, 1) < 0:
        return f"un {percent(-gap)} menos que"
    return "lo mismo que"


PRESENT, PERFECT = ("sube", "baja", "varía"), ("ha subido", "ha bajado", "ha variado")
PAST = ("subió", "bajó", "varió")  # para un periodo cerrado (CAU-15 y CAU-17)


def rates_text(parts: Sequence[tuple[float, str]], span: str = "", verbs: tuple[str, str, str] = PRESENT) -> str:
    """Varias tasas con un solo verbo: "sube un 12,1 % en España, un 4,7 % en la UE y un 4,0 % en la zona del euro".

    Si no van todas en el mismo sentido, el verbo es "varía" y cada tasa lleva su signo ("un +12,2 %", "un −1,0 %").
    Cada parte es (tasa, lo que la sigue); `span` va detrás del verbo ("en un año"); `verbs`, subir, bajar y variar.
    """
    rounded = [round(rate, 1) for rate, _ in parts]
    up, down, mixed = verbs
    verb = up if all(r > 0 for r in rounded) else down if all(r < 0 for r in rounded) else mixed
    signed = verb == mixed
    texts = [f"un {percent(rate if signed else abs(rate), signed=signed)} {where}" for rate, where in parts]
    return f"{verb}{' ' + span if span else ''} {loaders.spanish_list(texts)}"


def ends_text(top: pd.Series, bottom: pd.Series, *, down: int | None = None) -> str:
    """Los territorios de los extremos (`nombre` y `variacion`): "Sube más en A (+18,1 %) y menos en B (+5,6 %)";
    si B baja, "y baja más en B (−2,0 %)" ("y baja en B" si `down`, los que bajan, es 1); si bajan todos, "Baja
    menos en A (−0,5 %) y más en B (−3,0 %)"."""
    high, low = round(top["variacion"], 1), round(bottom["variacion"], 1)
    first = f"{top['nombre']} ({percent(top['variacion'], signed=True)})"
    last = f"{bottom['nombre']} ({percent(bottom['variacion'], signed=True)})"
    if high > 0:
        falls = f"baja en {last}" if down == 1 else f"baja más en {last}"
        rest = f"menos en {last}" if low > 0 else falls if low < 0 else f"no cambia en {last}"
        return f"Sube más en {first} y {rest}"
    if high < 0:
        return f"Baja menos en {first} y más en {last}"
    return f"No cambia en {first} y baja más en {last}" if low < 0 else f"No cambia en {first} ni en {last}"


def how_many(up: int, down: int, count: int, noun: str = "provincia", scope: str = "") -> str:
    """"sube en las 52 provincias", "sube en 40 provincias y baja en 12", "baja en 3 de 52 provincias"...

    `noun` va en singular ("municipio"); `scope` sigue al total cuando la frase lo da (" con dato")."""
    same = count - up - down
    female = noun.endswith("a")

    def places(n: int) -> str:
        return f"{number(n)} {noun}{'' if n == 1 else 's'}"

    for verb, n in (("sube", up), ("baja", down), ("no cambia", same)):
        if n == count:
            if count == 1:
                return f"{verb} en {'la única' if female else 'el único'} {noun}{scope}"
            return f"{verb} en {'las' if female else 'los'} {places(count)}{scope}"
    if up and down:
        first = f"sube en {places(up)}"
        return (f"{first}, baja en {number(down)} y no cambia en {number(same)}" if same else
                f"{first} y baja en {number(down)}")
    return (f"sube en {number(up)} de {places(count)}{scope}" if up else
            f"baja en {number(down)} de {places(count)}{scope}")


def points_text(gap: float) -> str:
    """Diferencia entre dos porcentajes: "28,0 puntos más" / "3,0 puntos menos" / "lo mismo"."""
    if round(gap, 1) > 0:
        return f"{number(gap, 1)} puntos más"
    if round(gap, 1) < 0:
        return f"{number(-gap, 1)} puntos menos"
    return "lo mismo"


def year_spans(periods: Iterable[str]) -> str:
    """Años con los seguidos juntos: ["2014", "2015", "2017"] → "2014–2015, 2017"."""
    years = sorted({int(period) for period in periods})
    spans, start = [], years[0]
    for previous, current in zip(years, [*years[1:], None]):
        if current != previous + 1:
            spans.append(str(start) if start == previous else f"{start}–{previous}")
            start = current
    return ", ".join(spans)


def flags_text(rows: pd.DataFrame, by: Sequence[str], label: Callable[..., str]) -> str:
    """Marcas de Eurostat de las filas (columna `bandera`), con los años seguidos juntos: "estimado (UE, 2010–2018);
    ruptura de la serie (España, 2005, 2021)". `by` son las columnas que separan las series y `label` da el nombre de
    cada una con sus valores en esas columnas. Vacío si no hay marcas."""
    parts = []
    flagged = rows[rows["bandera"].isin(EUROSTAT_FLAGS)]
    for key, group in flagged.groupby([*by, "bandera"], sort=False):
        *series, flag = key
        parts.append(f"{EUROSTAT_FLAGS[flag]} ({label(*series)}, {year_spans(group['periodo'])})")
    return "; ".join(parts)


# --- Tablas de datos ----------------------------------------------------------------------------

def newest_first(table: pd.DataFrame, period_column: str = "periodo") -> pd.DataFrame:
    """La tabla del último periodo al primero."""
    order = table[period_column].map(ind.period_number).sort_values(ascending=False).index
    return table.loc[order].reset_index(drop=True)


def spanish_periods(table: pd.DataFrame, column: str = "periodo", label: str = "Periodo") -> pd.DataFrame:
    """La columna de periodos escrita en español ("2T 2026") y con su nombre para leer."""
    return table.assign(**{column: table[column].map(period_text)}).rename(columns={column: label})


def decimal_formats(table: pd.DataFrame, decimals: int = 1, *, signed: bool = False) -> dict:
    """Formato español de todas las columnas menos la del periodo."""
    return {column: formatter(decimals, signed=signed) for column in table.columns if column != "periodo"}


# --- Figuras de líneas --------------------------------------------------------------------------

def date_range(first: pd.Timestamp, last: pd.Timestamp, *, before: float = 0.01, after: float = 0.012) -> list:
    """Rango de un eje de fechas del primer al último dato, con un poco de aire (como `fit_x`, para un panel)."""
    span = last - first
    return [first - span * before, last + span * after]


def fit_x(fig: go.Figure) -> go.Figure:
    """Eje x del primer al último dato de las líneas. Sin rango fijo, Plotly lo alarga para que quepan las etiquetas
    finales y enseña años sin datos; así las etiquetas van en el margen derecho."""
    dates = [pd.Timestamp(x) for trace in fig.data if getattr(trace, "mode", None) == "lines" and trace.x is not None
             for x in trace.x if x is not None]  # las barras no tienen `mode`
    first, last = min(dates), max(dates)
    fig.update_xaxes(range=[first - (last - first) * 0.01, last + (last - first) * 0.012])
    return fig


PANEL_TOP = LEGEND_TOP + 30  # con títulos de panel, la leyenda va encima de ellos


def panel_layout(fig: go.Figure, height: int, *, legend: bool = True) -> float:
    """Estilo de una figura con paneles (`make_subplots`): leyenda arriba, títulos de panel en tinta. Devuelve los
    píxeles de alto de la zona de dibujo: la de cada panel si van en una fila; la de todos, con sus huecos, si van en
    columna."""
    fig.update_layout(template="none")
    style(fig, height=height, legend=legend)
    fig.update_layout(margin={"t": PANEL_TOP}, legend={"y": 0.99, "yanchor": "top", "yref": "container"})
    fig.update_annotations(font={"size": 14, "color": INK}, yshift=4)
    return height - PANEL_TOP - LEGEND_BOTTOM - X_TICKS


def line_figure(height: int, *, y_title: str, y_format: str, y_range: tuple[float, float], right: int,
                hover_period: str = QUARTER) -> go.Figure:
    """Figura de líneas vacía con el estilo común. `right` es el margen derecho: el sitio de las etiquetas finales."""
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=height, y_title=y_title, y_format=y_format, hover_period=hover_period, right=right)
    fig.update_yaxes(range=list(y_range), automargin=True)
    fig.update_xaxes(automargin=True)
    return fig


DIVIDER_LABELS = ("Observado", "Proyección")


def projection_divider(fig: go.Figure, x: pd.Timestamp | float, *, labels: tuple[str, str] = DIVIDER_LABELS,
                       row: int | None = None, col: int | None = None) -> go.Figure:
    """Raya vertical de puntos donde acaba el dato observado y empieza la proyección (regla 4), con un texto a cada
    lado arriba ("Observado" y "Proyección"). `x` es una fecha o, en un eje de categorías, una posición. Un texto
    vacío no sale."""
    cell = {} if row is None else {"row": row, "col": col}
    fig.add_vline(x=x, line={"color": AXIS, "width": 1, "dash": "dot"}, layer="below", **cell)
    for text, anchor, shift in ((labels[0], "right", -6), (labels[1], "left", 6)):
        if text:
            fig.add_annotation(x=x, y=1, yref="y domain" if row is None else f"y{'' if row == 1 else row} domain",
                               xanchor=anchor, yanchor="top", xshift=shift, showarrow=False, text=text,
                               font={"size": 12, "color": MUTED}, **cell)
    return fig


def update_order(observed: tuple[str, str], projected: tuple[str, str]) -> str:
    """En la unión de un dato observado de la ECP y una proyección del INE, cada uno como (serie, tabla), cuándo
    cambió cada fichero, si la ECP es posterior: "La tabla de la ECP se actualizó el 6 de agosto de 2026, después que
    la proyección (17 de junio de 2026). ". Vacío si no consta alguna fecha o la ECP no es posterior."""
    seen, made = loaders.table_day(*observed), loaders.table_day(*projected)
    if not seen or not made or seen <= made:
        return ""
    return (f"La tabla de la ECP se actualizó el {spanish_period(seen)}, después que la proyección "
            f"({spanish_period(made)}). ")


# --- Mapa y ranking de provincias ---------------------------------------------------------------

@st.cache_data(show_spinner=False)
def province_map() -> dict:
    """Límites de las provincias (G02) con Canarias desplazada a su recuadro."""
    return with_canarias_inset(loaders.load_map("provincia"), "provincia")


@st.cache_data(show_spinner=False)
def region_map() -> dict:
    """Límites de las comunidades autónomas (G02) con Canarias desplazada a su recuadro."""
    return with_canarias_inset(loaders.load_map("ccaa"), "ccaa")


def bar_figure(labels: Sequence[str], values: Sequence[float], texts: Sequence[str], *, height: int,
               reference: float | None = None, reference_text: str = "", color: str | Sequence[str] = BLUE,
               title: str = "", outline: str | Sequence[str] | None = None, room: float = 0.3) -> go.Figure:
    """Barras horizontales en el orden de `labels` (de arriba abajo), cada una con su cifra fuera (`texts`), sin eje x,
    y una línea de referencia opcional con su texto encima ("España: 6,4 %"). `title` va arriba a la izquierda (dos
    figuras juntas). Una etiqueta " " deja un hueco. `color` es uno para todas o uno por barra (para destacar una).
    `outline` dibuja el borde de cada barra: con un relleno claro, es una barra de un escenario (regla 4). La cifra de
    una barra negativa va a la derecha del cero: a la izquierda de la barra pisaría su nombre. `room` es el sitio de la
    cifra, en fracción de la barra más larga: una cifra larga ("76,1 % (12.672.788)") pide más en un móvil."""
    fig = go.Figure(layout={"template": "none"})
    colors = color if isinstance(color, str) else list(color)
    marker = {"color": colors}
    if outline is not None:
        marker["line"] = {"color": outline if isinstance(outline, str) else list(outline), "width": 1.5}
    negative = [not pd.isna(v) and v < 0 for v in values]
    fig.add_bar(x=list(values), y=list(labels), orientation="h", marker=marker,
                text=["" if below else text for text, below in zip(texts, negative)], textposition="outside",
                cliponaxis=False, textfont={"size": 12, "color": INK}, hoverinfo="skip", width=0.72)
    shown = [float(v) for v in values if not pd.isna(v)]
    marks = [] if reference is None else [reference]
    high, low = max([*shown, *marks, 0.0]), min([*shown, *marks, 0.0])
    space = room * max(high, -low)  # la cifra va fuera de la barra, o a la derecha del cero si es negativa
    if reference is not None:
        fig.add_vline(x=reference, line={"color": REFERENCE, "width": 1}, layer="below")
        fig.add_annotation(x=reference, y=1, yref="paper", yanchor="bottom", text=reference_text, showarrow=False,
                           font={"size": 12, "color": MUTED})
    for label, text, below in zip(labels, texts, negative):
        if below and text:
            fig.add_annotation(x=0, y=label, xanchor="left", xshift=4, text=text, showarrow=False,
                               font={"size": 12, "color": INK})
    top = 28 if reference is not None else 8
    if title:
        fig.update_layout(title={"text": title, "x": 0, "xanchor": "left", "xref": "container", "y": 0.995,
                                 "yanchor": "top", "yref": "container", "pad": {"l": 8},
                                 "font": {"size": 13, "color": INK}})
        top += 32
    fig.update_layout(height=height, separators=",.", paper_bgcolor="white", plot_bgcolor="white",
                      showlegend=False, margin={"l": 8, "r": 64, "t": top, "b": 8}, bargap=0.25,
                      font={"family": FONT, "size": 13, "color": INK})
    fig.update_yaxes(autorange="reversed", type="category", categoryorder="array", categoryarray=list(labels),
                     tickfont={"size": 12, "color": INK}, ticks="", showgrid=False, automargin=True, fixedrange=True)
    fig.update_xaxes(range=[low - 0.03 * (high - low) if low < 0 else 0.0, high + space], showgrid=False, zeroline=True,
                     zerolinecolor=AXIS, showticklabels=False, fixedrange=True)  # cada barra con su valor: sin eje
    return fig


def ranking_figure(table: pd.DataFrame, column: str, value_text: Callable[[float], str], reference: float | None,
                   reference_label: str, *, height: int = MAP_HEIGHT, color: str = BLUE,
                   outline: str | None = None) -> go.Figure:
    """Barras de las 10 primeras y las 10 últimas provincias por `puesto` (con `nombre` y `column`), y una línea de
    referencia ("España: 2.355 €/m²"). Cada barra lleva su valor (`value_text`). Sin dato, no salen (la referencia
    tampoco). Un ranking de una proyección lleva relleno claro (`color`) y borde (`outline`), como pide la regla 4."""
    if reference is not None and pd.isna(reference):
        reference = None
    ranked = table.dropna(subset=[column]).sort_values(["puesto", "nombre"])
    shown = ranked if len(ranked) <= 2 * RANKING_ENDS else pd.concat(
        [ranked.head(RANKING_ENDS), ranked.iloc[:0].reindex([0]), ranked.tail(RANKING_ENDS)])  # un hueco en medio
    labels = [" " if pd.isna(row.nombre) else f"{int(row.puesto)}. {row.nombre}" for row in shown.itertuples()]
    values = shown[column].tolist()
    texts = ["" if pd.isna(v) else value_text(v) for v in values]
    return bar_figure(labels, values, texts, height=height, reference=reference,
                      reference_text="" if reference is None else f"{reference_label}: {value_text(reference)}",
                      color=color, outline=outline)
