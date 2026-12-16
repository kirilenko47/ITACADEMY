"""Gráficos de la sección Hogares y brecha de la página Proyecciones (T08 y T08c; `docs/PLAN-APP.md`, 7.1, 7.2 y 7.4):
PRO-01 a PRO-04 y el panel de construcción PRO-09.

Como en `demanda_oferta.py`: una función por gráfico (`pro_01()` … `pro_04()`, `pro_09()`) que devuelve un `Chart` con
el subtítulo calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. Regla 4: el dato observado
va en línea continua y la proyección en discontinua; las barras proyectadas, con relleno claro; una banda une las dos
sendas de demanda. El color sigue a la serie en los cinco gráficos: tinta para lo observado, azul para la proyección del
INE (senda A de 7.2), bermellón, de puntos, para el ritmo de 2021–2025 (senda B) y gris para las viviendas terminadas.
La brecha entre hogares nuevos y viviendas terminadas no es un número de viviendas que faltan (regla 13). Los
escenarios están en `src/models/escenarios.py`; sus insumos, en `src/data/indicadores.py`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.charts.comun import (BUILT_NOTE, PANEL_TOP, area_height, bar_figure, date_of, date_range, line_figure,
                              more_less, panel_layout, period_text, projection_divider, rows_of, tables_of,
                              update_order)
from src.charts.estilo import (AXIS, BLUE, GRID, INK, REFERENCE, SEQUENTIAL, VERMILLION, Chart, EndLabel,
                               end_labels, formatter, line, marker, number, padded_range, percent, style)
from src.charts.oferta import (PERMITS_CHECKED, PERMITS_LAST_SEEN, PERMITS_METHOD, PERMITS_PAGE, PERMITS_POSTPONED,
                               YEAR_BAR)
from src.data import indicadores as ind
from src.data import loaders
from src.models import escenarios as esc

TITLES = {
    "PRO-01": "¿Cuántos hogares habrá en 2041?",
    "PRO-02": "¿Se formarán tantos hogares como ahora?",
    "PRO-03": "¿Cuánto puede crecer la brecha?",
    "PRO-04": "¿Cuántas viviendas habría que terminar cada año?",
    "PRO-09": "¿Cuándo se cierra la brecha si se construye más?",
}
OBSERVED, PATH_A, PATH_B = INK, BLUE, VERMILLION  # lo observado y las dos sendas de demanda (7.2)
DASH_A, DASH_B = "dash", "dot"  # la proyección del INE y el escenario propio
LIGHT_A = SEQUENTIAL[1]  # relleno claro de las barras proyectadas (regla 4)
BAND = "rgba(123, 135, 148, 0.16)"  # banda entre las dos sendas: gris de las referencias, muy claro
INE_LABEL = "Proyección del INE: continuidad de tendencias, no es una previsión."
OWN_LABEL = "Escenario propio, no es una previsión."
GAP_NAME = "brecha entre hogares nuevos y viviendas terminadas"  # regla 13: nunca "viviendas que faltan"
GAP_READING = ("La brecha no es un número de viviendas que faltan. El Banco de España la llama déficit (Informe Anual "
               "2025, p. 157), y parte de los hogares nuevos ocupa viviendas ya construidas (p. 153).")
LIMITS = ("El modelo no tiene demolición, cambio de uso, vivienda vacía ni segunda residencia, y el precio no cambia "
          "la demanda. Como en CAU-02, no descuenta las viviendas terminadas que van a segundas residencias, a uso "
          "turístico o a compradores no residentes, y un dato nacional no mide la tensión de cada ciudad.")
MILLION = 1_000_000
DAY = "%-d de %B de %Y"  # "1 de enero de 2026" en la etiqueta del cursor
YEAR = "%Y"
CLOSE_ENOUGH = 0.01  # dos referencias que difieren menos de un 1 % van en una sola raya (PRO-02)


@st.cache_data(show_spinner=False)
def _inputs() -> ind.GapInputs:
    """Insumos de los escenarios (7.2): brecha inicial, sendas A y B y construcción de 2021–2025."""
    return ind.gap_inputs(loaders.load_d01(), loaders.load_y01(), loaders.load_o03())


def _span(inputs: ind.GapInputs) -> str:
    """Los años recientes, para leer: "2021–2025"."""
    first, last = inputs.recent
    return f"{first}–{last}"


def recent_span() -> str:
    """Los años de la senda B y de la construcción por defecto ("2021–2025"), para el texto de los controles."""
    return _span(_inputs())


def _end(inputs: ind.GapInputs) -> str:
    """Año del último 1 de enero de la proyección ("2041")."""
    return str(int(inputs.path_a.index[-1]) + 1)


def _day(year: str) -> str:
    return period_text(f"{year}{ind.JANUARY}")  # "1 de enero de 2026"


def _limits() -> str:
    """Límites del modelo (7.2), con el supuesto de partida de CAU-02: de él dependen la brecha inicial y la
    construcción necesaria."""
    return (f"La brecha de partida es la de CAU-02, que empieza el {_day(ind.GAP_FIRST)} sin brecha: supone que ese "
            "día había tantas viviendas como hogares que las necesitaban. Cerrar la brecha es volver a ese punto, no "
            f"cubrir una necesidad medida. {LIMITS}")


def _millions(value: float) -> str:
    return f"{number(value / MILLION, 2)} millones"


def _d01_rows() -> pd.DataFrame:
    return rows_of(loaders.load_d01(), nivel="nacional", tamano_hogar=ind.D01_TOTAL)


def _y01_rows() -> pd.DataFrame:
    return rows_of(loaders.load_y01(), nivel="nacional", tamano_hogar=ind.Y01_TOTAL)


def _o03_tables(periods: list[str]) -> set[str]:
    o03 = loaders.load_o03()
    return tables_of(o03[(o03["nivel"] == "nacional") & o03["periodo"].isin(periods)])


def _note(*, d01: bool = True, o03_periods: list[str] | None = None, o05: bool = False) -> str:
    """Pie de los gráficos de la sección: D01, Y01, O03 y O05, solo con las tablas que usan."""
    series, tables = ["Y01"], {"Y01": tables_of(_y01_rows())}
    if d01:
        series.insert(0, "D01")
        tables["D01"] = tables_of(_d01_rows())
    if o03_periods:
        series.append("O03")
        tables["O03"] = _o03_tables(o03_periods)
    if o05:
        series.append("O05")
        tables["O05"] = tables_of(rows_of(loaders.load_o05(), nivel="nacional"))
    return loaders.source_note(*series, treated=True, links=True, tables=tables)


# --- PRO-01: hogares observados y proyectados ---------------------------------------------------

PRO_01_HEIGHT, PRO_01_RIGHT = 440, 112
PAST_NAME, INE_NAME = "Observados (ECP)", "Proyección del INE"
WITH_INE = "Con la proyección del INE"  # la brecha de la senda A es un escenario propio, no una proyección del INE


def _pace_name(inputs: ind.GapInputs) -> str:
    return f"Ritmo de {_span(inputs)}"


def _with_pace(inputs: ind.GapInputs) -> str:
    """La senda B en la brecha y la construcción necesaria (PRO-03 y PRO-04): "Al ritmo de 2021–2025"."""
    return f"Al ritmo de {_span(inputs)}"


@st.cache_data(show_spinner=False)
def _households() -> dict[str, pd.Series]:
    """Hogares de España: observados el día 1 de cada trimestre (D01), proyectados a 1 de enero (Y01) y al ritmo de
    2021–2025 desde el dato observado del 1 de enero de partida (senda B)."""
    inputs = _inputs()
    observed = ind.dated_series(loaders.load_d01(), nivel="nacional", tamano_hogar=ind.D01_TOTAL)
    projected = ind.projected_households(loaders.load_y01())
    start = observed[f"{inputs.start}{ind.JANUARY}"]
    return {"observados": observed, "proyectados": projected, "ritmo": esc.accumulate(start, inputs.path_b)}


def _join_text(data: dict[str, pd.Series], start: str) -> str:
    """La diferencia del contraste 9 en la unión: "el INE parte de 19.759.349, 2.710 menos que la ECP"."""
    observed, projected = data["observados"][f"{start}{ind.JANUARY}"], data["proyectados"][start]
    gap = projected - observed
    if round(gap) == 0:
        return f"la proyección del INE parte del mismo dato que la ECP ({number(observed)})"
    return (f"la ECP da {number(observed)} hogares y la proyección del INE parte de {number(projected)}, "
            f"{number(abs(gap))} {'más' if gap > 0 else 'menos'}")


def _pro_01_subtitle(data: dict[str, pd.Series], inputs: ind.GapInputs) -> str:
    projected, pace = data["proyectados"], data["ritmo"]
    first, last = projected.index[0], projected.index[-1]
    rise = projected[last] - projected[first]
    text = (f"Según la proyección del INE, España pasaría de {number(projected[first])} hogares el {_day(first)} a "
            f"{number(projected[last])} el {_day(last)}: {number(rise)} más "
            f"({percent((projected[last] / projected[first] - 1) * 100, signed=True)}).")
    gap = pace[last] - projected[last]
    text += (f" Al ritmo de {_span(inputs)} ({number(inputs.path_b.iloc[0])} hogares más al año) serían "
             f"{number(pace[last])}, {number(abs(gap))} {'más' if gap > 0 else 'menos'}.")
    observed = data["observados"]
    later = observed[observed.index > f"{first}{ind.JANUARY}"]
    if len(later):
        day = later.index[-1]
        growth = later.iloc[-1] - observed[f"{first}{ind.JANUARY}"]
        year = projected[str(int(first) + 1)] - projected[first]
        text += (f" Del {_day(first).removesuffix(f' de {first}')} al {period_text(day)}, la ECP da "
                 f"{number(growth)} hogares más; la proyección da {number(year)} en todo {first}.")
    return text


def _pro_01_figure(data: dict[str, pd.Series], inputs: ind.GapInputs) -> go.Figure:
    observed, projected, pace = data["observados"], data["proyectados"], data["ritmo"]
    values = [*observed, *projected, *pace]
    y_range = padded_range([v / MILLION for v in values], low=0.08, high=0.08)
    fig = line_figure(PRO_01_HEIGHT, y_title="Millones de hogares", y_format=",.0f", y_range=y_range,
                      right=PRO_01_RIGHT, hover_period=DAY)
    observed_days = [date_of(day) for day in observed.index]
    line(fig, observed_days, observed / MILLION, name=PAST_NAME, color=OBSERVED, value_format="",
         hover_text=[number(v) for v in observed])
    for series, name, color, dash in ((projected, INE_NAME, PATH_A, DASH_A),
                                      (pace, _pace_name(inputs), PATH_B, DASH_B)):
        days = [date_of(f"{year}{ind.JANUARY}") for year in series.index]
        line(fig, days, series / MILLION, name=name, color=color, value_format="", dash=dash,
             hover_text=[number(v) for v in series])
    start = date_of(f"{inputs.start}{ind.JANUARY}")
    projection_divider(fig, start)
    marker(fig, start, observed[f"{inputs.start}{ind.JANUARY}"] / MILLION, color=OBSERVED, size=8)
    last = date_of(f"{projected.index[-1]}{ind.JANUARY}")
    end_labels(fig, [EndLabel(last, projected.iloc[-1] / MILLION, _millions(projected.iloc[-1]), PATH_A),
                     EndLabel(last, pace.iloc[-1] / MILLION, _millions(pace.iloc[-1]), PATH_B)],
               y_range=y_range, plot_height=area_height(PRO_01_HEIGHT))
    span = last - observed_days[0]
    fig.update_xaxes(range=[observed_days[0] - span * 0.01, last + span * 0.012])
    fig.update_yaxes(tickformat=",.1f")
    return fig


def _pro_01_table(data: dict[str, pd.Series], inputs: ind.GapInputs) -> pd.DataFrame:
    rows = pd.DataFrame({"observados": data["observados"]})
    for column in ("proyectados", "ritmo"):
        series = data[column]
        rows = rows.join(pd.Series(series.to_numpy(), index=[f"{y}{ind.JANUARY}" for y in series.index],
                                   name=column), how="outer")
    rows = rows.sort_index()
    table = pd.DataFrame({"Fecha": [period_text(day) for day in rows.index],
                          PAST_NAME: rows["observados"].to_numpy(), INE_NAME: rows["proyectados"].to_numpy(),
                          _pace_name(inputs): rows["ritmo"].to_numpy()})
    return table


def _table_on(rows: pd.DataFrame, period: str) -> str:
    """La tabla de la que sale el dato de `period` (columna `tabla`)."""
    return str(rows.loc[rows["periodo"] == period, "tabla"].iloc[0])


def _pro_01_warnings(data: dict[str, pd.Series], inputs: ind.GapInputs) -> tuple[str, ...]:
    order = update_order(("D01", _table_on(_d01_rows(), f"{inputs.start}{ind.JANUARY}")),
                         ("Y01", _table_on(_y01_rows(), inputs.start)))
    return (
        INE_LABEL,
        f"Unión de las dos fuentes, el {_day(inputs.start)}: {_join_text(data, inputs.start)}. {order}La causa de "
        "la diferencia no está verificada (contraste 9).",
        f"La línea de puntos suma cada año el aumento medio de los hogares de {_span(inputs)} según la ECP (D01) "
        f"desde el dato observado del {_day(inputs.start)}: es un escenario propio, no una proyección del INE.",
    )


def pro_01() -> Chart:
    """Hogares de España observados (D01) y proyectados por el INE (Y01) hasta 2041, con la unión de las dos
    fuentes (contraste 9) y la referencia del ritmo de 2021–2025 (senda B de 7.2)."""
    data, inputs = _households(), _inputs()
    formats = {column: formatter(0) for column in (PAST_NAME, INE_NAME, _pace_name(inputs))}
    return Chart(
        chart_id="PRO-01",
        subtitle=_pro_01_subtitle(data, inputs),
        figures=(_pro_01_figure(data, inputs),),
        table=_pro_01_table(data, inputs),
        note=_note(),
        warnings=_pro_01_warnings(data, inputs),
        formats=formats,
    )


# --- PRO-02: aumento de hogares de cada año, observado y proyectado -----------------------------

PRO_02_HEIGHT = 440
SPANS = 5  # años de cada tramo de la proyección (PROH p. 1): 2026–2030, 2031–2035 y 2036–2040


def _tramos(path: pd.Series) -> list[tuple[str, str, float]]:
    """Tramos de `SPANS` años de la senda del INE, con el aumento medio al año: ("2026", "2030", 204.831,2)."""
    years = list(path.index)
    return [(years[i], years[min(i + SPANS, len(years)) - 1], float(path.iloc[i:i + SPANS].mean()))
            for i in range(0, len(years), SPANS)]


def _first_below(path: pd.Series, value: float) -> str | None:
    """Primer año en que el aumento de hogares queda por debajo de `value` y ya no vuelve a superarlo."""
    above = [year for year, growth in path.items() if growth >= value]
    rest = path.index[path.index > above[-1]] if above else path.index
    return str(rest[0]) if len(rest) else None


def _pro_02_subtitle(inputs: ind.GapInputs) -> str:
    recent, path = inputs.path_b.iloc[0], inputs.path_a
    tramos = _tramos(path)
    (first, last, mean) = tramos[0]
    text = (f"En {_span(inputs)} los hogares aumentaron en {number(recent)} al año de media. El INE proyecta "
            f"{number(mean)} al año en {first}–{last}, {_less_more(mean / recent * 100 - 100)}")
    if len(tramos) > 1:
        first, last, mean = tramos[-1]
        text += f", y {number(mean)} al año en {first}–{last}"
    text += "."
    below = _first_below(path, inputs.built)
    if below is not None:
        text += (f" Desde {below}, el aumento anual de hogares del INE queda por debajo de las viviendas terminadas "
                 f"al año en {_span(inputs)} ({number(inputs.built)}).")
    else:
        text += (f" El aumento anual de hogares del INE no baja de las viviendas terminadas al año en "
                 f"{_span(inputs)} ({number(inputs.built)}).")
    return text


def _less_more(change: float) -> str:
    """"un 16,2 % menos" / "un 3,0 % más" / "lo mismo"."""
    if round(change, 1) < 0:
        return f"un {percent(-change)} menos"
    if round(change, 1) > 0:
        return f"un {percent(change)} más"
    return "lo mismo"


def _references(inputs: ind.GapInputs) -> list[tuple[float, str, str]]:
    """Rayas de referencia de PRO-02, con su texto en la leyenda y su trazo: viviendas terminadas en el último año
    reciente y de media. Si difieren menos de un `CLOSE_ENOUGH`, van en una sola raya con las dos cifras."""
    first, last = inputs.recent
    latest, mean = float(inputs.recent_built[last]), inputs.built
    if abs(latest - mean) <= CLOSE_ENOUGH * mean:  # en dos líneas: en un móvil, una sola no cabe
        return [(mean, f"Viviendas terminadas: {number(mean)} al año<br>en {first}–{last} ({number(latest)} en {last})",
                 "solid")]
    return [(mean, f"Viviendas terminadas: {number(mean)} al año<br>en {first}–{last}", "solid"),
            (latest, f"Viviendas terminadas en {last}: {number(latest)}", "dashdot")]


def _pro_02_figure(inputs: ind.GapInputs) -> go.Figure:
    observed, projected = inputs.recent_growth, inputs.path_a
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=PRO_02_HEIGHT, y_title="Hogares más en el año", y_format=",.0f", hover_period=YEAR)
    fig.add_bar(x=list(observed.index), y=list(observed), name=PAST_NAME,
                marker={"color": OBSERVED, "line": {"width": 0}},
                hovertemplate="%{y:,.0f} hogares más<extra></extra>")
    fig.add_bar(x=list(projected.index), y=list(projected), name=INE_NAME,
                marker={"color": LIGHT_A, "line": {"color": PATH_A, "width": 1.5}},
                hovertemplate="%{y:,.0f} hogares más<extra></extra>")
    years = [*observed.index, *projected.index]
    pace = inputs.path_b.iloc[0]
    fig.add_scatter(x=[projected.index[0], projected.index[-1]], y=[pace, pace], mode="lines",
                    name=f"{_pace_name(inputs)}: {number(pace)}", line={"color": PATH_B, "width": 2, "dash": DASH_B},
                    hoverinfo="skip")
    for value, text, dash in _references(inputs):  # en la leyenda: un texto sobre las barras no se leería
        fig.add_scatter(x=[years[0], years[-1]], y=[value, value], mode="lines", name=text, hoverinfo="skip",
                        line={"color": REFERENCE, "width": 1.5, "dash": dash})
    projection_divider(fig, len(observed) - 0.5, labels=("", ""))
    top = max(float(observed.max()), float(projected.max()), pace)
    fig.update_layout(bargap=0.22, hovermode="x unified")
    ticks = [years[0], *(year for year in years[1:] if int(year) % 5 == 0)]  # cada 5 años: caben en un móvil
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=years, tickangle=0, tickvals=ticks,
                     showspikes=False, automargin=True)
    fig.update_yaxes(range=[0, top * 1.1], automargin=True)
    return fig


def _pro_02_table(inputs: ind.GapInputs) -> pd.DataFrame:
    observed, projected = inputs.recent_growth, inputs.path_a
    rows = [(year, value, "Observado (ECP, D01)", inputs.recent_built[year]) for year, value in observed.items()]
    rows += [(year, value, "Proyección del INE (Y01)", None) for year, value in projected.items()]
    table = pd.DataFrame(rows, columns=["Año", "Aumento de hogares", "Fuente", "Viviendas terminadas"])
    table["Viviendas terminadas"] = table["Viviendas terminadas"].astype(float)
    return table


def _pro_02_warnings(inputs: ind.GapInputs) -> tuple[str, ...]:
    return (
        INE_LABEL,
        f"Aumento de hogares de cada año: del 1 de enero al 1 de enero siguiente, con la ECP (D01) en {_span(inputs)} "
        f"y con la proyección del INE (Y01) desde {inputs.start}. La línea de puntos es el aumento medio de "
        f"{_span(inputs)}: la senda del escenario propio de PRO-03.",
        "Un hogar nuevo no pide siempre una vivienda nueva: parte de los hogares nuevos ocupa viviendas ya "
        "construidas (Banco de España, Informe Anual 2025, p. 153). " + BUILT_NOTE,
    )


def pro_02() -> Chart:
    """Aumento de hogares de cada año: observado (D01, 2021–2025) y proyectado por el INE (Y01, 2026–2040), frente
    a las viviendas terminadas (O03) y al ritmo de 2021–2025 (`docs/PLAN-APP.md`, 7.3)."""
    inputs = _inputs()
    return Chart(
        chart_id="PRO-02",
        subtitle=_pro_02_subtitle(inputs),
        figures=(_pro_02_figure(inputs),),
        table=_pro_02_table(inputs),
        note=_note(o03_periods=list(inputs.recent_built.index)),
        warnings=_pro_02_warnings(inputs),
        formats={"Aumento de hogares": formatter(0), "Viviendas terminadas": formatter(0)},
    )


# --- PRO-03: brecha acumulada hasta 2041 con las dos sendas -------------------------------------

PRO_03_HEIGHT, PRO_03_RIGHT = 460, 112
BUILT_STEP = 5_000  # paso del control de las viviendas terminadas al año
BUILT_ROUND = 50_000  # el control llega al máximo de la serie redondeado a este múltiplo hacia arriba
GAP_PAST = "Brecha observada"


@st.cache_data(show_spinner=False)
def _observed_gap() -> pd.DataFrame:
    """Brecha acumulada observada desde el 1 de enero de 2021 (CAU-02), en cada 1 de enero y en el último día con
    datos del año en curso. Columnas: fecha, brecha y completo."""
    gap = ind.housing_gap(loaders.load_d01(), loaders.load_o03(), ind.GAP_FIRST)
    rows = [(f"{ind.GAP_FIRST}{ind.JANUARY}", 0.0, True)]
    rows += [(row.fin, float(row.acumulada), bool(row.completo)) for row in gap.itertuples()]
    return pd.DataFrame(rows, columns=["fecha", "brecha", "completo"])


def built_options() -> tuple[list[float], float]:
    """Valores del control de PRO-03: de 0 al máximo anual de viviendas terminadas de la serie (O03) redondeado hacia
    arriba, de `BUILT_STEP` en `BUILT_STEP`, con la media exacta de 2021–2025 (el valor por defecto) entre ellos:
    así las cifras por defecto son las de PRO-04 y las de `docs/PLAN-APP.md` (7.3)."""
    annual, _ = ind.built_homes(loaders.load_o03())
    top = -(-int(annual.max()) // BUILT_ROUND) * BUILT_ROUND
    default = _inputs().built
    return sorted({*(float(v) for v in range(0, top + 1, BUILT_STEP)), default}), default


def built_record() -> tuple[str, float]:
    """Año y cifra del máximo anual de viviendas terminadas (O03): el tope del control de PRO-03."""
    annual, _ = ind.built_homes(loaders.load_o03())
    return str(annual.idxmax()), float(annual.max())


def _paths(built: float) -> tuple[pd.Series, pd.Series]:
    inputs = _inputs()
    return (esc.gap_path(inputs.initial, inputs.path_a, built), esc.gap_path(inputs.initial, inputs.path_b, built))


def _course(path: pd.Series) -> str:
    """Lo que hace la brecha de una senda hasta el final: "se cerraría durante 2035", "llega a su máximo el 1 de enero
    de 2038 (1.562.370) y después baja" o "sigue creciendo hasta el 1 de enero de 2041"."""
    closed = esc.closing_year(path)
    if closed is not None:
        return "ya está cerrada al principio" if closed == path.index[0] else f"se cerraría durante {closed}"
    top = str(path.idxmax())
    if top == path.index[-1]:
        return f"sigue creciendo hasta el {_day(top)}"
    if top == path.index[0]:
        return f"baja desde el principio sin llegar a cero antes del {_day(path.index[-1])}"
    return f"llega a su máximo el {_day(top)} ({number(path[top])}) y después baja"


def _negative_gap() -> str:
    """Qué es una brecha negativa (PRO-03 y PRO-09)."""
    return (f" Una brecha negativa quiere decir que desde {ind.GAP_FIRST} se habrían terminado más viviendas que "
            "hogares nuevos.")


def _pro_03_subtitle(built: float) -> str:
    inputs = _inputs()
    path_a, path_b = _paths(built)
    end = _end(inputs)
    default = round(built) == round(inputs.built)
    text = (f"Con {number(built)} viviendas terminadas al año{f', la media de {_span(inputs)}' if default else ''}, "
            f"la {GAP_NAME} pasaría de {number(inputs.initial)} el {_day(inputs.start)} a {number(path_a[end])} el "
            f"{_day(end)} con la proyección del INE, y a {number(path_b[end])} al ritmo de {_span(inputs)}.")
    if min(path_a[end], path_b[end]) < 0:
        text += _negative_gap()
    course_a, course_b = _course(path_a), _course(path_b)
    if course_a == course_b:
        return text + f" Con las dos sendas, la brecha {course_a}."
    return text + f" Con la proyección del INE, la brecha {course_a}; al ritmo de {_span(inputs)}, {course_b}."


def _pro_03_figure(built: float) -> go.Figure:
    inputs = _inputs()
    observed = _observed_gap()
    path_a, path_b = _paths(built)
    days = [date_of(f"{year}{ind.JANUARY}") for year in path_a.index]
    values = [*observed["brecha"], *path_a, *path_b, 0.0]
    y_range = padded_range([v / MILLION for v in values], low=0.06, high=0.08)
    fig = line_figure(PRO_03_HEIGHT, y_title="Millones", y_format=",.1f", y_range=y_range, right=PRO_03_RIGHT,
                      hover_period=DAY)
    low = [min(a, b) / MILLION for a, b in zip(path_a, path_b)]
    high = [max(a, b) / MILLION for a, b in zip(path_a, path_b)]
    fig.add_scatter(x=[*days, *days[::-1]], y=[*high, *low[::-1]], fill="toself", fillcolor=BAND, mode="lines",
                    line={"width": 0}, name="Entre las dos sendas", hoverinfo="skip", legendrank=1001)  # la última
    line(fig, [date_of(day) for day in observed["fecha"]], observed["brecha"] / MILLION, name=GAP_PAST,
         color=OBSERVED, value_format="", hover_text=[number(v) for v in observed["brecha"]])
    for path, name, color, dash in ((path_a, WITH_INE, PATH_A, DASH_A),
                                    (path_b, _with_pace(inputs), PATH_B, DASH_B)):
        line(fig, days, path / MILLION, name=name, color=color, value_format="", dash=dash,
             hover_text=[number(v) for v in path])
    projection_divider(fig, days[0], labels=("Observado", "Escenario"))
    end_labels(fig, [EndLabel(days[-1], path_a.iloc[-1] / MILLION, _millions(path_a.iloc[-1]), PATH_A),
                     EndLabel(days[-1], path_b.iloc[-1] / MILLION, _millions(path_b.iloc[-1]), PATH_B)],
               y_range=y_range, plot_height=area_height(PRO_03_HEIGHT))
    first = date_of(observed["fecha"].iloc[0])
    span = days[-1] - first
    fig.update_xaxes(range=[first - span * 0.01, days[-1] + span * 0.012])
    fig.update_yaxes(zeroline=True, zerolinecolor=AXIS, zerolinewidth=1)
    return fig


def _pro_03_table(built: float) -> pd.DataFrame:
    inputs = _inputs()
    observed = _observed_gap().set_index("fecha")["brecha"]
    path_a, path_b = _paths(built)
    rows = pd.DataFrame({GAP_PAST: observed})
    for path, name in ((path_a, WITH_INE), (path_b, _with_pace(inputs))):
        rows = rows.join(pd.Series(path.to_numpy(), index=[f"{y}{ind.JANUARY}" for y in path.index], name=name),
                         how="outer")
    rows = rows.sort_index()
    return pd.DataFrame({"Fecha": [period_text(day) for day in rows.index], **{c: rows[c].to_numpy() for c in rows}})


def _pro_03_warnings(built: float) -> tuple[str, ...]:
    inputs = _inputs()
    warnings = [
        f"{OWN_LABEL} Parte de la brecha del {_day(inputs.start)} (CAU-02, desde el {_day(ind.GAP_FIRST)}) y suma "
        f"cada año el aumento de hogares menos {number(built)} viviendas terminadas. Demanda: la proyección del INE "
        f"(Y01) o el aumento medio de {_span(inputs)} (D01), {number(inputs.path_b.iloc[0])} al año. La banda va de "
        "una senda a otra: no es un intervalo de probabilidad.",
        GAP_READING,
        _limits(),
    ]
    observed = _observed_gap()
    last = observed.iloc[-1]
    if not last["completo"]:
        warnings.append(f"La brecha observada llega al {period_text(last['fecha'])} ({number(last['brecha'])}): "
                        "ese tramo no es un año completo, y los hogares y las viviendas terminadas no se reparten "
                        "igual en todos los meses.")
    return tuple(warnings)


def pro_03(built: float | None = None) -> Chart:
    """Brecha acumulada desde el 1 de enero de 2026 hasta 2041 con las dos sendas de demanda (7.2) y `built`
    viviendas terminadas al año (por defecto, la media de 2021–2025), con la brecha observada desde 2021 y la banda
    entre las sendas."""
    inputs = _inputs()
    built = inputs.built if built is None else float(built)
    observed = _observed_gap()
    months = [f"{day[:4]}M{month:02d}" for day in observed.loc[~observed["completo"], "fecha"]
              for month in range(1, int(day[5:7]))]
    table = _pro_03_table(built)
    return Chart(
        chart_id="PRO-03",
        subtitle=_pro_03_subtitle(built),
        figures=(_pro_03_figure(built),),
        table=table,
        note=_note(o03_periods=[*inputs.recent_built.index, *months]),
        warnings=_pro_03_warnings(built),
        formats={column: formatter(0) for column in table.columns if column != "Fecha"},
    )


# --- PRO-04: construcción necesaria para cerrar la brecha ---------------------------------------

PRO_04_HEIGHT = 230
LIGHT_B = "#F3C4A6"  # relleno claro del bermellón para la barra del escenario propio


def target_years() -> list[str]:
    """Años del control de PRO-04: cada 1 de enero en que se puede cerrar la brecha, del siguiente al de partida al
    último de la proyección."""
    return list(esc.needed_construction(0, _inputs().path_a).index)


def _needed(year: str) -> tuple[float, float]:
    inputs = _inputs()
    return (float(esc.needed_construction(inputs.initial, inputs.path_a)[year]),
            float(esc.needed_construction(inputs.initial, inputs.path_b)[year]))


def _last_above(value: float) -> str:
    """"España terminó más de 195.911 viviendas por última vez en 2010" o, si nunca, el máximo de la serie (O03)."""
    annual, _ = ind.built_homes(loaders.load_o03())
    above = annual[annual >= value]
    if above.empty:
        return (f"Ningún año desde {annual.index[0]} llegó a tantas viviendas terminadas: el máximo es de "
                f"{number(annual.max())}, en {annual.idxmax()} (O03)")
    return f"España terminó {number(value)} viviendas o más en un año por última vez en {above.index[-1]} (O03)"


def _pro_04_subtitle(year: str) -> str:
    inputs = _inputs()
    need_a, need_b = _needed(year)
    built = inputs.built
    return (f"Para cerrar la {GAP_NAME} el {_day(year)} habría que terminar {number(need_a)} viviendas al año con la "
            f"proyección del INE y {number(need_b)} al ritmo de {_span(inputs)}: {number(need_a / built, 1)} y "
            f"{number(need_b / built, 1)} veces las {number(built)} al año de {_span(inputs)}. "
            f"{_last_above(min(need_a, need_b))}.")


def _pro_04_figure(year: str) -> go.Figure:
    inputs = _inputs()
    need_a, need_b = _needed(year)
    labels = [WITH_INE, _with_pace(inputs)]
    return bar_figure(labels, [need_a, need_b], [number(need_a), number(need_b)], height=PRO_04_HEIGHT,
                      reference=inputs.built,
                      reference_text=f"Viviendas terminadas al año en {_span(inputs)}: {number(inputs.built)}",
                      color=[LIGHT_A, LIGHT_B], outline=[PATH_A, PATH_B])


def _pro_04_table() -> pd.DataFrame:
    inputs = _inputs()
    need_a = esc.needed_construction(inputs.initial, inputs.path_a)
    need_b = esc.needed_construction(inputs.initial, inputs.path_b)
    return pd.DataFrame({"Cerrar la brecha el": [_day(year) for year in need_a.index],
                         "Años": range(1, len(need_a) + 1),
                         WITH_INE: need_a.to_numpy(), _with_pace(inputs): need_b.to_numpy()})


def _pro_04_warnings(year: str) -> tuple[str, ...]:
    inputs = _inputs()
    years = int(year) - int(inputs.start)
    return (
        f"{OWN_LABEL} Construcción necesaria = (brecha del {_day(inputs.start)}, {number(inputs.initial)}, más el "
        f"aumento de hogares hasta el {_day(year)}) / {years} {'año' if years == 1 else 'años'}: las mismas viviendas "
        "terminadas cada año.",
        GAP_READING,
        _limits(),
    )


def pro_04(year: str | None = None) -> Chart:
    """Viviendas terminadas al año que cierran la brecha el 1 de enero de `year` (por defecto, el último de la
    proyección), con las dos sendas de demanda, frente a la media de 2021–2025 (7.2)."""
    inputs = _inputs()
    year = year or _end(inputs)
    if year not in target_years():
        raise ValueError(f"PRO-04: el año {year} no está entre {target_years()[0]} y {target_years()[-1]}")
    table = _pro_04_table()
    return Chart(
        chart_id="PRO-04",
        subtitle=_pro_04_subtitle(year),
        figures=(_pro_04_figure(year),),
        table=table,
        note=_note(o03_periods=list(ind.built_homes(loaders.load_o03())[0].index)),
        warnings=_pro_04_warnings(year),
        formats={WITH_INE: formatter(0), _with_pace(inputs): formatter(0)},
    )


# --- PRO-09: panel de construcción con los visados (7.4) ----------------------------------------

PRO_09_HEIGHT, PRO_09_RIGHT, PRO_09_GAP, PRO_09_TOP, PRO_09_LEGEND = 720, 112, 0.12, 40, 50
PRO_09_PANELS = ("Hogares nuevos y terminadas (miles)", "Brecha a 1 de enero (millones)")  # caben en un móvil
THOUSAND = 1_000
PERMITS_STEP = 5_000  # paso del control de las viviendas visadas al año
SHARE_OPTIONS = tuple(range(50, 101))  # paso de visado a vivienda terminada, en %
LAG_OPTIONS = tuple(range(0, 5))  # retardo, en años
BUILT_PAST = REFERENCE  # las viviendas terminadas van en gris, como en PRO-02 y PRO-04
BUILT_LINE = {"color": REFERENCE, "width": 1}  # borde de las barras del escenario (regla 4)
PIPELINE_PATTERN = {"shape": "/", "fgcolor": REFERENCE, "bgcolor": GRID, "size": 5, "solidity": 0.3}
PAST_BUILT_NAME = "Terminadas observadas"
PIPELINE_NAME, NEW_NAME = "Terminadas de visados ya concedidos", "Terminadas de los visados del escenario"
OBSERVED_NAME = "Hogares y brecha observados"


@dataclass(frozen=True)
class PermitsDefaults:
    """Valores por defecto de PRO-09, de los datos (7.4). year y permits: el último año completo de viviendas visadas
    (O05) y sus visadas. lag: el retardo de `LAG_OPTIONS` con el que las viviendas terminadas (O03) siguen mejor a las
    visadas (la correlación más alta, `fit`, en los años `span`). share: el paso con ese retardo, viviendas terminadas
    entre visadas en la suma de esos años, en %; recent_share, el de los años recientes (2021–2025)."""

    year: str
    permits: float
    lag: int
    fit: float
    span: tuple[str, str]
    share: int
    recent_share: int


def _whole_percent(ratio: float) -> int:
    """Un cociente en % entero, redondeado como `number()`: 0,9485 → 95."""
    return math.floor(ratio * 100 + 0.5)


@st.cache_data(show_spinner=False)
def _annual_permits() -> pd.Series:
    """Viviendas visadas de obra nueva de cada año completo (O05), indexadas por año."""
    return ind.annual_permits(loaders.load_o05())


@st.cache_data(show_spinner=False)
def permits_defaults() -> PermitsDefaults:
    """Visados, retardo y paso por defecto de PRO-09 (`docs/PLAN-APP.md`, 7.4): 139.016 (2025), 2 años y 95 %."""
    o03, o05, inputs = loaders.load_o03(), loaders.load_o05(), _inputs()
    permits = _annual_permits()
    fits = {lag: ind.permits_lag_fit(o03, o05, lag) for lag in LAG_OPTIONS}
    lag = max(LAG_OPTIONS, key=lambda value: fits[value][0])
    ratio, first, last = ind.completion_ratio(o03, o05, lag=lag)
    recent, _, _ = ind.completion_ratio(o03, o05, lag=lag, first=inputs.recent[0], last=inputs.recent[1])
    share = _whole_percent(ratio)
    if not 0 < share <= 100:
        raise ValueError(f"PRO-09: el paso por defecto ({ratio}) no va de más de 0 a 1")
    return PermitsDefaults(str(permits.index[-1]), float(permits.iloc[-1]), lag, fits[lag][0], (first, last), share,
                           _whole_percent(recent))


def permits_mean() -> float:
    """Viviendas visadas al año en los años recientes (2021–2025), de media: el mínimo del control de PRO-09."""
    return float(_annual_permits()[list(_inputs().recent_built.index)].mean())


def permits_record() -> tuple[str, float]:
    """Año y cifra del máximo anual de viviendas visadas (O05): el tope del control de PRO-09."""
    permits = _annual_permits()
    return str(permits.idxmax()), float(permits.max())


def permits_options() -> tuple[list[float], float]:
    """Valores del control de visados de PRO-09 (7.4): de la media de 2021–2025 al máximo de la serie (O05) redondeado
    hacia arriba, de `PERMITS_STEP` en `PERMITS_STEP`, con la media y el valor por defecto exactos entre ellos."""
    low, (_, record), default = permits_mean(), permits_record(), permits_defaults().permits
    top = -(-int(record) // BUILT_ROUND) * BUILT_ROUND
    start = -(-int(low) // PERMITS_STEP) * PERMITS_STEP
    return sorted({low, default, *(float(v) for v in range(start, top + 1, PERMITS_STEP))}), default


def share_options() -> list[int]:
    """Valores del control del paso (%): los de `SHARE_OPTIONS`, con el valor por defecto."""
    return sorted({*SHARE_OPTIONS, permits_defaults().share})


def years_text(years: int) -> str:
    """"1 año", "2 años"; también para el control del retardo."""
    return f"{years} {'año' if years == 1 else 'años'}"


def _after(lag: int) -> str:
    """"el mismo año", "1 año después", "2 años después"."""
    return "el mismo año" if lag == 0 else f"{years_text(lag)} después"


def years_before(lag: int) -> str:
    """"el mismo año", "1 año antes", "2 años antes": cuándo se visaron las viviendas terminadas de un año."""
    return "el mismo año" if lag == 0 else f"{years_text(lag)} antes"


def _in_text(name: str) -> str:
    """Un nombre de la leyenda dentro de una frase: "Con la proyección del INE" → "con la proyección del INE"."""
    return name[0].lower() + name[1:]


def _scenario(permits: float, share: int, lag: int) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Viviendas terminadas de cada año del escenario y brecha a 1 de enero con las dos sendas de demanda."""
    inputs = _inputs()
    built = esc.built_from_permits(_annual_permits(), permits, share / 100, lag, inputs.path_a.index)
    return (built, esc.gap_path(inputs.initial, inputs.path_a, built),
            esc.gap_path(inputs.initial, inputs.path_b, built))


def _needed_permits(share: int, lag: int) -> tuple[pd.Series, pd.Series]:
    """Viviendas visadas al año que cierran la brecha a 1 de enero de cada año, con las dos sendas."""
    inputs, observed = _inputs(), _annual_permits()
    return (esc.needed_permits(inputs.initial, inputs.path_a, observed, share / 100, lag),
            esc.needed_permits(inputs.initial, inputs.path_b, observed, share / 100, lag))


def _pipeline(lag: int) -> list[str]:
    """Años del escenario con viviendas terminadas de visados ya concedidos: los `lag` primeros."""
    inputs = _inputs()
    return [year for year in inputs.path_a.index if int(year) - lag < int(inputs.start)]


def _closing(path: pd.Series) -> str:
    """"se cerraría durante 2035" o el aviso de 7.4: "no se cerraría antes del 1 de enero de 2041"."""
    closed = esc.closing_year(path)
    if closed is None:
        return f"no se cerraría antes del {_day(path.index[-1])}"
    return "ya está cerrada al principio" if closed == path.index[0] else f"se cerraría durante {closed}"


def _last_permits_above(value: float) -> str:
    """"Se visaron 217.430 viviendas o más en un año por última vez en 2008" o, si nunca, el máximo (O05)."""
    permits = _annual_permits()
    above = permits[permits >= value]
    if above.empty:
        return (f"Ningún año desde {permits.index[0]} llegó a tantas viviendas visadas: el máximo es de "
                f"{number(permits.max())}, en {permits.idxmax()} (O05)")
    return f"Se visaron {number(value)} viviendas o más en un año por última vez en {above.index[-1]} (O05)"


def _pro_09_subtitle(permits: float, share: int, lag: int) -> str:
    inputs, defaults = _inputs(), permits_defaults()
    _, path_a, path_b = _scenario(permits, share, lag)
    end, yearly = _end(inputs), share / 100 * permits
    usual = f", como en {defaults.year}," if round(permits) == round(defaults.permits) else ""
    since = f" desde {int(inputs.start) + lag}" if lag else ""
    text = (f"Si cada año se visan {number(permits)} viviendas de obra nueva{usual} y el {percent(share, 0)} se termina "
            f"{_after(lag)}, se terminarían {number(yearly)} al año{since}: "
            f"{more_less(yearly / inputs.built * 100 - 100)} las {number(inputs.built)} al año de {_span(inputs)}.")
    text += (f" La {GAP_NAME} pasaría de {number(inputs.initial)} el {_day(inputs.start)} a {number(path_a[end])} el "
             f"{_day(end)} con la proyección del INE, y a {number(path_b[end])} al ritmo de {_span(inputs)}.")
    if min(path_a[end], path_b[end]) < 0:
        text += _negative_gap()
    closing_a, closing_b = _closing(path_a), _closing(path_b)
    if closing_a == closing_b:
        text += f" Con las dos sendas, la brecha {closing_a}."
    else:
        text += f" Con la proyección del INE, la brecha {closing_a}; al ritmo de {_span(inputs)}, {closing_b}."
    need_a, need_b = (max(float(needed[end]), 0.0) for needed in _needed_permits(share, lag))
    text += (f" Cerrarla el {_day(end)} pediría visar {number(need_a)} viviendas al año con la proyección del INE y "
             f"{number(need_b)} al ritmo de {_span(inputs)}.")
    if min(need_a, need_b) > 0:
        text += f" {_last_permits_above(min(need_a, need_b))}."
    return text


def _middle_of(year: str) -> pd.Timestamp:
    """1 de julio: el flujo de todo un año va en el centro del año en el eje de fechas."""
    return pd.Timestamp(f"{year}-07-01")


def _built_bars(fig: go.Figure, built: pd.Series, years: list[str], *, name: str, share: int, lag: int,
                marker_style: dict) -> None:
    """Barras de las viviendas terminadas de `years` del escenario, en miles, con su origen en el cursor."""
    if not years:
        return
    texts = [f"Terminadas: {number(built[year])}, el {percent(share, 0)} de las visadas en {int(year) - lag}"
             for year in years]
    fig.add_bar(x=[_middle_of(year) for year in years], y=[built[year] / THOUSAND for year in years], name=name,
                width=YEAR_BAR, marker=marker_style, customdata=texts, hovertemplate="%{customdata}<extra></extra>",
                row=1, col=1)


def _pro_09_flows(fig: go.Figure, built: pd.Series, share: int, lag: int) -> tuple[float, float]:
    """Panel 1: viviendas terminadas (barras grises) y aumento de hogares de cada año (líneas), en miles. Devuelve
    el rango del eje y."""
    inputs = _inputs()
    past = inputs.recent_built
    fig.add_bar(x=[_middle_of(year) for year in past.index], y=past / THOUSAND, name=PAST_BUILT_NAME, width=YEAR_BAR,
                marker={"color": BUILT_PAST, "line": {"width": 0}},
                customdata=[f"Terminadas: {number(value)}" for value in past],
                hovertemplate="%{customdata}<extra></extra>", row=1, col=1)
    pipeline = _pipeline(lag)
    _built_bars(fig, built, pipeline, name=PIPELINE_NAME, share=share, lag=lag,
                marker_style={"color": GRID, "line": BUILT_LINE, "pattern": PIPELINE_PATTERN})
    _built_bars(fig, built, [year for year in built.index if year not in pipeline], name=NEW_NAME, share=share,
                lag=lag, marker_style={"color": GRID, "line": BUILT_LINE})
    growth = inputs.recent_growth
    line(fig, [_middle_of(year) for year in growth.index], growth / THOUSAND, name=OBSERVED_NAME, color=OBSERVED,
         value_format="", hover_text=[f"Hogares más: {number(value)}" for value in growth], row=1, col=1)
    for path, name, color, dash in ((inputs.path_a, WITH_INE, PATH_A, DASH_A),
                                    (inputs.path_b, _with_pace(inputs), PATH_B, DASH_B)):
        line(fig, [_middle_of(year) for year in path.index], path / THOUSAND, name=name, color=color, value_format="",
             dash=dash, hover_text=[f"Hogares más, {_in_text(name)}: {number(value)}" for value in path],
             row=1, col=1)
    top = max(float(past.max()), float(built.max()), float(growth.max()), float(inputs.path_a.max()),
              float(inputs.path_b.max())) / THOUSAND
    return 0.0, top * 1.1


def _pro_09_gap(fig: go.Figure, path_a: pd.Series, path_b: pd.Series, panel_height: float) -> tuple[float, float]:
    """Panel 2: brecha observada a 1 de enero desde 2021 y brecha del escenario con las dos sendas, en millones, con
    la banda entre las sendas (como PRO-03). Devuelve el rango del eje y."""
    inputs = _inputs()
    observed = _observed_gap()
    observed = observed[observed["completo"]]
    days = [date_of(f"{year}{ind.JANUARY}") for year in path_a.index]
    values = [*observed["brecha"], *path_a, *path_b, 0.0]
    y_range = padded_range([v / MILLION for v in values], low=0.06, high=0.08)
    low = [min(a, b) / MILLION for a, b in zip(path_a, path_b)]
    high = [max(a, b) / MILLION for a, b in zip(path_a, path_b)]
    fig.add_scatter(x=[*days, *days[::-1]], y=[*high, *low[::-1]], fill="toself", fillcolor=BAND, mode="lines",
                    line={"width": 0}, name="Entre las dos sendas", hoverinfo="skip", legendrank=1001, row=2, col=1)
    line(fig, [date_of(day) for day in observed["fecha"]], observed["brecha"] / MILLION, name=OBSERVED_NAME,
         color=OBSERVED, value_format="", legend=False,
         hover_text=[f"Brecha observada: {number(v)}" for v in observed["brecha"]], row=2, col=1)
    for path, name, color, dash in ((path_a, WITH_INE, PATH_A, DASH_A),
                                    (path_b, _with_pace(inputs), PATH_B, DASH_B)):
        line(fig, days, path / MILLION, name=name, color=color, value_format="", dash=dash, legend=False,
             hover_text=[f"Brecha, {_in_text(name)}: {number(v)}" for v in path], row=2, col=1)
    end_labels(fig, [EndLabel(days[-1], path_a.iloc[-1] / MILLION, _millions(path_a.iloc[-1]), PATH_A),
                     EndLabel(days[-1], path_b.iloc[-1] / MILLION, _millions(path_b.iloc[-1]), PATH_B)],
               y_range=y_range, plot_height=panel_height, row=2, col=1)
    return y_range


def _pro_09_figure(permits: float, share: int, lag: int) -> go.Figure:
    inputs = _inputs()
    built, path_a, path_b = _scenario(permits, share, lag)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=PRO_09_GAP, subplot_titles=PRO_09_PANELS)
    plot_height = panel_layout(fig, PRO_09_HEIGHT) + PANEL_TOP - PRO_09_TOP - PRO_09_LEGEND
    # La leyenda va debajo, como en PRO-07: arriba, en un móvil, sus entradas pisan el título del primer panel.
    fig.update_layout(margin={"r": PRO_09_RIGHT, "t": PRO_09_TOP}, barmode="overlay",
                      legend={"yref": "paper", "y": -0.06, "yanchor": "top", "traceorder": "normal"})
    top_range = _pro_09_flows(fig, built, share, lag)
    low_range = _pro_09_gap(fig, path_a, path_b, plot_height * (1 - PRO_09_GAP) / 2)
    fig.update_yaxes(range=list(top_range), tickformat=",.0f", row=1, col=1)
    fig.update_yaxes(range=list(low_range), tickformat=",.1f", zeroline=True, zerolinecolor=AXIS, zerolinewidth=1,
                     row=2, col=1)
    start = date_of(f"{inputs.start}{ind.JANUARY}")
    projection_divider(fig, start, labels=("", "Escenario"), row=1, col=1)  # en un móvil, "Observado" pisa el eje
    projection_divider(fig, start, labels=("", ""), row=2, col=1)
    first, last = date_of(f"{ind.GAP_FIRST}{ind.JANUARY}"), date_of(f"{_end(inputs)}{ind.JANUARY}")
    fig.update_xaxes(range=date_range(first, last), automargin=True)
    fig.update_xaxes(hoverformat=YEAR, row=1, col=1)
    fig.update_xaxes(hoverformat=DAY, row=2, col=1)
    fig.update_yaxes(automargin=True)
    return fig


def _pro_09_table(permits: float, share: int, lag: int) -> pd.DataFrame:
    inputs = _inputs()
    built, path_a, path_b = _scenario(permits, share, lag)
    need_a, need_b = _needed_permits(share, lag)
    observed = _annual_permits()
    pipeline = _pipeline(lag)
    gap = _observed_gap()
    gap = gap[gap["completo"]]
    gap = pd.Series(gap["brecha"].to_numpy(), index=[day[:4] for day in gap["fecha"]])
    years = [str(year) for year in range(int(ind.GAP_FIRST), int(_end(inputs)) + 1)]
    visadas = pd.concat([observed[observed.index < inputs.start], pd.Series(float(permits), index=built.index)])
    origin = {year: "Dato observado (O03)" for year in inputs.recent_built.index}
    origin.update({year: f"{percent(share, 0)} de las visadas en {int(year) - lag}"
                         f"{', ya concedidas' if year in pipeline else ''}" for year in built.index})
    ine, pace = _in_text(WITH_INE), _in_text(_with_pace(inputs))
    return pd.DataFrame({
        "Año": years,
        "Viviendas visadas": visadas.reindex(years).to_numpy(),
        "Viviendas terminadas": pd.concat([inputs.recent_built, built]).reindex(years).to_numpy(),
        "De dónde salen las terminadas": [origin.get(year, "") for year in years],
        "Aumento de hogares (ECP)": inputs.recent_growth.reindex(years).to_numpy(),
        "Aumento de hogares, proyección del INE": inputs.path_a.reindex(years).to_numpy(),
        f"Aumento de hogares, {pace}": inputs.path_b.reindex(years).to_numpy(),
        "Brecha a 1 de enero, observada": gap.reindex(years).to_numpy(),
        f"Brecha a 1 de enero, {ine}": path_a.reindex(years).to_numpy(),
        f"Brecha a 1 de enero, {pace}": path_b.reindex(years).to_numpy(),
        f"Visadas al año para cerrarla ese día, {ine}": need_a.reindex(years).to_numpy(),
        f"Visadas al año para cerrarla ese día, {pace}": need_b.reindex(years).to_numpy(),
    })


def _months_text(monthly: pd.Series) -> str:
    """El último mes de las viviendas visadas (O05) y, si el año no está completo, lo que va de año frente a los
    mismos meses del anterior: "el último dato de visados (O05) es de mayo de 2026: de enero a mayo de 2026 se
    visaron 64.152 viviendas, un 13,0 % más que en los mismos meses de 2025"."""
    last = monthly.index[-1]
    text = f"el último dato de visados (O05) es de {period_text(last)}"
    year, month = last[:4], int(last[5:])
    if month == 12:
        return text
    months = [f"{year}M{m:02d}" for m in range(1, month + 1)]
    before = [f"{int(year) - 1}M{m:02d}" for m in range(1, month + 1)]
    if any(period not in monthly.index for period in [*months, *before]):
        return text
    now, then = float(monthly[months].sum()), float(monthly[before].sum())
    first = period_text(months[0]).removesuffix(f" de {year}")
    span = f"en {period_text(last)}" if month == 1 else f"de {first} a {period_text(last)}"
    return (f"{text}: {span} se visaron {number(now)} viviendas, {more_less((now / then - 1) * 100)} en los mismos "
            f"meses de {int(year) - 1}")


def _pro_09_warnings(share: int, lag: int) -> tuple[str, ...]:
    inputs, defaults = _inputs(), permits_defaults()
    first, last = defaults.span
    before, usual = years_before(lag), years_before(defaults.lag)
    warnings = [
        f"{OWN_LABEL} Las viviendas terminadas de cada año son el {percent(share, 0)} de las visadas {before}: el paso "
        f"y el retardo son supuestos del usuario, no datos oficiales. Por defecto, {years_text(defaults.lag)} de "
        f"retardo, con el que las viviendas terminadas (O03) siguen mejor a las visadas (O05) en {first}–{last} "
        f"(correlación de {number(defaults.fit, 2)}), y un paso del {percent(defaults.share, 0)}: las terminadas entre "
        f"las visadas {usual}, en la suma de esos años. En {_span(inputs)}, ese cociente fue del "
        f"{percent(defaults.recent_share, 0)}.",
        "Una vivienda visada no es una vivienda terminada: el MITMS cuenta las viviendas de obra nueva con visado de "
        "encargo de dirección de obra, en el mes en que se concede, y la obra necesita el visado para ejecutarse "
        f"([nota metodológica]({PERMITS_METHOD})). {BUILT_NOTE}",
    ]
    monthly = ind.national_series(loaders.load_o05(), "M").astype(float)
    pipeline = _pipeline(lag)
    text = ""
    if pipeline:
        sources = [str(int(year) - lag) for year in pipeline]
        counts = [number(_annual_permits()[year]) for year in sources]
        text = (f"Las viviendas terminadas de {loaders.spanish_list(pipeline)} salen de las visadas en "
                f"{loaders.spanish_list(sources)} ({loaders.spanish_list(counts)}), que el escenario no cambia. ")
    text += (f"Las visadas desde {inputs.start} son las del control; {_months_text(monthly)}")
    if monthly.index[-1] == PERMITS_LAST_SEEN:  # el aviso se leyó con los visados hasta ese mes (CAU-08)
        text += (f". El MITMS avisa en la [página de la estadística]({PERMITS_PAGE}) de que "
                 f"«{PERMITS_POSTPONED.rstrip('.')}» (consulta: {period_text(PERMITS_CHECKED)})")
    warnings += [text + ".", GAP_READING, _limits()]
    return tuple(warnings)


def pro_09(permits: float | None = None, share: int | None = None, lag: int | None = None) -> Chart:
    """Panel de construcción (7.4): viviendas terminadas que salen de `permits` viviendas visadas al año (O05) si el
    `share` % acaba en vivienda terminada `lag` años después, y la brecha que dejan hasta 2041 con las dos sendas de
    demanda (7.2), con las visadas al año que la cerrarían. Por defecto, los valores de `permits_defaults()`."""
    defaults = permits_defaults()
    permits = defaults.permits if permits is None else float(permits)
    share = defaults.share if share is None else int(share)
    lag = defaults.lag if lag is None else int(lag)
    table = _pro_09_table(permits, share, lag)
    return Chart(
        chart_id="PRO-09",
        subtitle=_pro_09_subtitle(permits, share, lag),
        figures=(_pro_09_figure(permits, share, lag),),
        table=table,
        note=_note(o03_periods=list(ind.built_homes(loaders.load_o03())[0].index), o05=True),
        warnings=_pro_09_warnings(share, lag),
        formats={column: formatter(0) for column in table.columns
                 if column not in ("Año", "De dónde salen las terminadas")},
    )
