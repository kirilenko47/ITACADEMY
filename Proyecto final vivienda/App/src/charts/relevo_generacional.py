"""Gráficos de la sección Relevo generacional de la página Proyecciones (T08b; `docs/PLAN-APP.md`, 7.1 y 7.5): PRO-10
y PRO-11.

Como en `hogares_brecha.py`: una función por gráfico (`pro_10()` y `pro_11()`) que devuelve un `Chart` con el subtítulo
calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. El modelo de cohortes está en
`src/models/relevo.py`; sus insumos, en `src/data/indicadores.py`. Regla 4: lo observado va en línea continua, la
proyección del INE en discontinua y el escenario propio de puntos; las barras de la estimación propia, con relleno
claro y borde. Los dos gráficos pasan de 2041 con la proyección nacional del INE, que llega a 2076: el eje y los avisos
lo dicen. Una vivienda que queda libre no es una vivienda en venta, y nada aquí predice precios.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.charts.comun import (MAP_HEIGHT, MAP_TABLE, RANKING_ENDS, SPAIN, area_height, bar_figure, date_of,
                              line_figure, panel_layout, period_text, projection_divider, province_map, rows_of,
                              tables_of, update_order, year_spans)
from src.charts.estilo import (BLUE, INK, REFERENCE, SEQUENTIAL, VERMILLION, Chart, EndLabel, class_map, display_name,
                               end_labels, formatter, line, marker, number, padded_range, percent)
from src.charts.hogares_brecha import GAP_NAME, GAP_READING, INE_LABEL, OWN_LABEL, WITH_INE
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import fold
from src.models import relevo as modelo

TITLES = {
    "PRO-10": "¿Cuántas viviendas pueden quedar libres por fallecimiento?",
    "PRO-11": "¿Cuándo dejará de crecer el número de hogares?",
}
OWN_ESTIMATE = "Estimación propia, no es una previsión."
OBSERVED, INE, OWN = INK, BLUE, VERMILLION  # lo observado, la proyección del INE y el escenario propio (como en PRO-01)
THOUSAND, MILLION = 1_000, 1_000_000
DAY = "%-d de %B de %Y"  # "1 de enero de 2026" en la etiqueta del cursor


def _lower(text: str) -> str:
    """Primera letra en minúscula: "Con la proyección del INE" → "con la proyección del INE"."""
    return text[:1].lower() + text[1:]


def _day(year: str) -> str:
    return period_text(f"{year}{ind.JANUARY}")  # "1 de enero de 2026"


@st.cache_data(show_spinner=False)
def _gap_inputs() -> ind.GapInputs:
    """Insumos de la brecha de 7.2 (los de PRO-03): brecha inicial, sendas A y B y construcción de 2021–2025."""
    return ind.gap_inputs(loaders.load_d01(), loaders.load_y01(), loaders.load_o03())


def _span() -> str:
    first, last = _gap_inputs().recent
    return f"{first}–{last}"


@st.cache_data(show_spinner=False)
def _people() -> pd.DataFrame:
    """Personas del Censo 2021 por sexo, edad y tamaño del hogar o en establecimientos colectivos (D08)."""
    return ind.census_people(loaders.load_d08())


@st.cache_data(show_spinner=False)
def _boom() -> tuple[int, int]:
    """Generaciones del baby boom: el tramo de años seguidos con más de 650.000 nacimientos (D09)."""
    return ind.baby_boom(loaders.load_d09())


@st.cache_data(show_spinner=False)
def _by_size() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Hogares por tamaño (columnas) y año: los del método del INE con las propensiones del Censo 2021, sin ajuste
    (hasta el último año de Y02), los del INE (Y01) y el factor de cada tamaño que cuadra el último año del INE."""
    d08 = loaders.load_d08()
    people = modelo.age_groups(_people())
    population = modelo.age_groups(ind.population_by_age(loaders.load_y02()))
    sizes = dict(zip(ind.Y01_SIZES, (1.0, 2.0, 3.0, ind.large_household_size(d08))))
    model = modelo.households_by_size(population, modelo.propensities(people, ind.Y01_SIZES),
                                      modelo.collective_share(people), sizes)
    y01 = loaders.load_y01()
    ine = pd.DataFrame({size: ind.projected_households(y01, size) for size in ind.Y01_SIZES})
    return model, ine, modelo.calibration(model, ine, str(ine.index[-1]))


def _alone_factor() -> pd.Series:
    """Propensión a vivir solo de la proyección de hogares del INE frente a la del Censo 2021, en cada año de Y01: los
    hogares de una persona del INE entre los del método sin ajuste (1 = la del censo)."""
    model, ine, _ = _by_size()
    alone = ind.Y01_SIZES[0]
    return (ine[alone] / model[alone].reindex(ine.index)).astype(float)


# --- PRO-10: hogares de una persona que se disuelven por fallecimiento ----------------------------

PRO_10_HEIGHT, PRO_10_GAP, PRO_10_RIGHT, PRO_10_TOP = 700, 0.1, 64, 40
PRO_10_PANELS = ("Hogares que se disuelven (miles al año)", "Defunciones proyectadas (miles al año)")  # caben en un
# móvil de 360 px: el subtítulo y la tabla dicen que son hogares de una persona y que proyecta el INE
BOOM_FILL, REST_FILL = SEQUENTIAL[2], SEQUENTIAL[0]  # dos tonos claros del azul (regla 4), con borde azul
SHARE_STEP = 5  # paso del control de la cuota, en %
TICK_EVERY = 10  # el eje marca cada 10 años: 50 barras no dejan sitio para más etiquetas en un móvil


@st.cache_data(show_spinner=False)
def _dissolved() -> pd.DataFrame:
    """Por año (índice, "2026"): defunciones proyectadas (Y06), hogares de una persona que se disuelven, la parte del
    baby boom (hogares y defunciones), las defunciones estimadas de generaciones anteriores dentro del grupo abierto y
    la variante con la proporción que vive sola de la proyección de hogares del INE (fija desde su último año)."""
    shares = modelo.share_alone(modelo.cap_ages(_people(), modelo.OLDEST_DEATH_AGE), ind.Y01_SIZES[0])
    y06 = loaders.load_y06()
    deaths = ind.deaths_by_age(y06)
    households = modelo.dissolved_households(deaths, shares)
    boom = modelo.boom_part(ind.deaths_by_generation(y06), shares, _boom(), ind.population_by_age(loaders.load_y02()))
    factor = _alone_factor().reindex(households.index).ffill()
    return pd.DataFrame({"defunciones": deaths.sum(), "hogares": households, "boom": boom.households,
                         "boom_defunciones": boom.deaths, "anteriores": boom.earlier, "variante": households * factor})


@st.cache_data(show_spinner=False)
def _main_share() -> tuple[float, str]:
    """% del parque de viviendas que es vivienda principal (O06) en su último año, y el año."""
    year, main, total = ind.main_residences(loaders.load_o06())
    return main / total * 100, year


def share_options() -> tuple[list[float], float, float, str]:
    """Valores del control de PRO-10 (% de las viviendas que vuelve a ser vivienda principal): de 0 a 100, de
    `SHARE_STEP` en `SHARE_STEP`, con la marca entre ellos (el % del parque que es vivienda principal, O06, con un
    decimal). Devuelve los valores, el de por defecto (100: el supuesto de la brecha de PRO-03), la marca y su año."""
    share, year = _main_share()
    mark = round(share, 1)
    return sorted({*(float(v) for v in range(0, 101, SHARE_STEP)), mark}), 100.0, mark, year


def share_label(share: float) -> str:
    """La cuota para leer: "100 %", "72,2 %"."""
    return percent(share, 0 if float(share).is_integer() else 1)


def _gaps(share: float) -> tuple[pd.Series, pd.Series]:
    """Brecha a 1 de enero con las dos sendas de 7.2 si vuelve a ser vivienda principal el `share` % de las viviendas
    de los hogares disueltos."""
    inputs = _gap_inputs()
    dissolved = _dissolved()["hogares"]
    return (modelo.adjusted_gap(inputs.initial, inputs.path_a, inputs.built, dissolved, share / 100),
            modelo.adjusted_gap(inputs.initial, inputs.path_b, inputs.built, dissolved, share / 100))


def _inherited() -> tuple[str, float]:
    return ind.inherited_homes(loaders.load_f10())


def _pro_10_subtitle(data: pd.DataFrame, share: float) -> str:
    inputs = _gap_inputs()
    households = data["hogares"]
    first, last, top = households.index[0], households.index[-1], str(households.idxmax())
    text = ("Con las defunciones que proyecta el INE y la proporción de cada edad que vivía sola en el Censo 2021, se "
            f"disolverían {number(households[first])} hogares de una persona en {first}")
    if top not in (first, last):
        text += f", un máximo de {number(households[top])} en {top} y {number(households[last])} en {last}"
    else:
        text += f" y {number(households[last])} en {last}"
    above = households[households > inputs.built]
    if len(above) == len(households):
        text += f": cada año, más que las {number(inputs.built)} viviendas terminadas al año en {_span()}."
    else:
        text += (f": más que las {number(inputs.built)} viviendas terminadas al año en {_span()} en "
                 f"{number(len(above))} de los {number(len(households))} años.")
    boom = data["boom"] / households * 100
    first_boom, last_boom = _boom()
    text += (f" Las generaciones del baby boom ({first_boom}–{last_boom}) serían el {percent(boom[first])} de esos "
             f"hogares en {first}")
    half = boom[boom > 50]
    peak = str(boom.idxmax())
    if len(half):
        text += f" y más de la mitad en {year_spans(half.index)}, con un máximo del {percent(boom[peak])} en {peak}."
    else:
        text += f", con un máximo del {percent(boom[peak])} en {peak}."
    return f"{text} {_share_text(share)}"


def _share_text(share: float) -> str:
    """Lo que la cuota hace con la brecha de PRO-03 el último 1 de enero de la proyección de hogares."""
    gap_a, gap_b = _gaps(share)
    end = gap_a.index[-1]
    if share >= 100:
        return (f"Si todas esas viviendas vuelven a ser vivienda principal, la {GAP_NAME} de PRO-03 no cambia: el "
                f"{_day(end)}, {number(gap_a[end])} {_lower(WITH_INE)} y {number(gap_b[end])} al ritmo de "
                f"{_span()}.")
    effect = gap_a[end] - _gaps(100.0)[0][end]
    who = "ninguna" if share <= 0 else f"solo el {share_label(share)}"
    return (f"Si {who} de esas viviendas vuelve a ser vivienda principal, la {GAP_NAME} del {_day(end)} sube en "
            f"{number(effect)} con las dos sendas: a {number(gap_a[end])} {_lower(WITH_INE)} y a "
            f"{number(gap_b[end])} al ritmo de {_span()}.")


def _end_label(fig: go.Figure, years: list[str], value: float, text: str, color: str, *, row: int) -> None:
    """Etiqueta final de una línea en un eje de categorías: el punto va en el último año, y el texto, en su número de
    orden. Una anotación de un eje de categorías se coloca por número de orden, no por nombre: en "2075" alargaría el
    eje hasta la posición 2075."""
    fig.add_scatter(x=[years[-1]], y=[value], mode="markers", showlegend=False, hoverinfo="skip", cliponaxis=False,
                    marker={"color": color, "size": 8, "line": {"color": "white", "width": 2}}, row=row, col=1)
    fig.add_annotation(x=len(years) - 1, y=value, text=text, xanchor="left", yanchor="middle", showarrow=False,
                       xshift=9, font={"size": 12, "color": INK}, row=row, col=1)


def _pro_10_figure(data: pd.DataFrame, share: float) -> go.Figure:
    inputs = _gap_inputs()
    years = [str(year) for year in data.index]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=PRO_10_GAP, row_heights=[0.64, 0.36],
                        subplot_titles=PRO_10_PANELS)
    panel_layout(fig, PRO_10_HEIGHT)
    # La leyenda va debajo, como en PRO-07: arriba, en un móvil, sus entradas pisan el título del primer panel.
    fig.update_layout(margin={"r": PRO_10_RIGHT, "t": PRO_10_TOP}, barmode="stack", bargap=0.15,
                      hovermode="x unified", legend={"yref": "paper", "y": -0.06, "yanchor": "top",
                                                     "traceorder": "normal"})  # el baby boom, primero
    # Panel 1: hogares disueltos, con la parte del baby boom abajo, y las referencias.
    first_boom, last_boom = _boom()
    for values, name, short, fill in ((data["boom"], f"Generaciones del baby boom ({first_boom}–{last_boom})",
                                       "Baby boom", BOOM_FILL),
                                      (data["hogares"] - data["boom"], "Otras generaciones", "Otras", REST_FILL)):
        fig.add_bar(x=years, y=values / THOUSAND, name=name, marker={"color": fill, "line": {"color": BLUE,
                                                                                            "width": 0.8}},
                    customdata=[number(v) for v in values], hovertemplate=f"{short}: %{{customdata}}<extra></extra>",
                    row=1, col=1)
    year, inherited = _inherited()
    # Las referencias, en la leyenda (un texto sobre las barras no se leería) y en femenino: son viviendas.
    references = ((inputs.built, f"Terminadas al año en {_span()}: {number(inputs.built)}", "solid"),
                  (inherited, f"Heredadas en {year}: {number(inherited)}", "dashdot"))
    for value, text, dash in references:
        fig.add_scatter(x=[years[0], years[-1]], y=[value / THOUSAND] * 2, mode="lines", name=text,
                        hoverinfo="skip", line={"color": REFERENCE, "width": 1.5, "dash": dash}, row=1, col=1)
    if share < 100:
        lost = data["hogares"] * (1 - share / 100)
        fig.add_scatter(x=years, y=lost / THOUSAND, mode="lines", name=f"No vuelven a ser vivienda principal "
                                                                        f"({share_label(100 - share)})",
                        line={"color": OWN, "width": 2, "dash": "dot"}, customdata=[number(v) for v in lost],
                        hovertemplate="No vuelven: %{customdata}<extra></extra>", row=1, col=1)
    top = max(float(data["hogares"].max()), inherited, inputs.built) / THOUSAND
    fig.update_yaxes(range=[0, top * 1.1], tickformat=",.0f", row=1, col=1)
    # Panel 2: defunciones proyectadas, con su máximo.
    deaths = data["defunciones"] / THOUSAND
    line(fig, years, deaths, name="Defunciones", color=INE, value_format="", dash="dash", legend=False,
         hover_text=[f"Defunciones: {number(v)}" for v in data["defunciones"]], row=2, col=1)
    low_range = padded_range(list(deaths), low=0.12, high=0.3)
    peak = str(deaths.idxmax())
    if peak not in (years[0], years[-1]):
        marker(fig, peak, deaths[peak], color=INE, text=f"Máximo: {number(deaths[peak])} mil ({peak})", row=2, col=1)
    _end_label(fig, years, deaths.iloc[-1], f"{number(deaths.iloc[-1])} mil", INE, row=2)
    fig.update_yaxes(range=list(low_range), tickformat=",.0f", row=2, col=1)
    ticks = [year for year in years if int(year) % TICK_EVERY == 0]
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=years, tickvals=ticks, tickangle=0,
                     showspikes=False, automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _pro_10_table(data: pd.DataFrame, share: float) -> pd.DataFrame:
    gap_a, gap_b = _gaps(share)
    return pd.DataFrame({
        "Año": list(data.index),
        "Defunciones": data["defunciones"].to_numpy(),
        "Hogares de una persona que se disuelven": data["hogares"].to_numpy(),
        "De las generaciones del baby boom": data["boom"].to_numpy(),
        "Variante: proporción que vive sola del INE": data["variante"].to_numpy(),
        "No vuelven a ser vivienda principal": (data["hogares"] * (1 - share / 100)).to_numpy(),
        f"Brecha a 1 de enero, {_lower(WITH_INE)}": gap_a.reindex(data.index).to_numpy(),
        f"Brecha a 1 de enero, al ritmo de {_span()}": gap_b.reindex(data.index).to_numpy(),
    })


def _pro_10_warnings(data: pd.DataFrame) -> tuple[str, ...]:
    inputs = _gap_inputs()
    collective = modelo.collective_share(modelo.age_groups(_people())) * 100
    oldest = modelo.group_label(*modelo.AGE_GROUPS[-1])  # el último grupo de edad, "80 y más"
    first_boom, last_boom = _boom()
    earlier = data["anteriores"][data["anteriores"] > 0]
    year, _ = _inherited()
    main, main_year = _main_share()
    factor = _alone_factor()
    window = data.loc[inputs.path_a.index]
    extra = (window["variante"].sum() / window["hogares"].sum() - 1) * 100
    warnings = [
        f"{OWN_ESTIMATE} Hogares disueltos de cada año = defunciones proyectadas por el INE de cada sexo y edad "
        "(Y06) × la proporción de esa edad que vivía sola en el Censo 2021 (D08), con la población de los "
        "establecimientos colectivos (residencias y otros) en el denominador, como en las defunciones. Solo cuenta la "
        "muerte de quien vive solo: la de un miembro de una pareja no deja libre la vivienda. Una vivienda que queda "
        f"libre no es una vivienda en venta, y el cálculo no predice precios. Pasa de {_y01_end()} y llega a "
        f"{data.index[-1]} con la proyección nacional de defunciones del INE (Y06): continuidad de tendencias, no es "
        "una previsión.",
        "Sesgos que el catálogo no permite medir: las defunciones se concentran en las personas más frágiles, que "
        "viven más a menudo en residencias o con familia, y aplicarles la proporción de toda su edad da una cifra algo "
        "alta; en sentido contrario, el cálculo no cuenta las viviendas que quedan libres cuando una persona mayor se "
        f"muda a una residencia o con sus hijos. Con {modelo.AGE_GROUPS[-1][0]} años o más vive en un establecimiento "
        f"colectivo el {percent(collective[('Hombres', oldest)])} de los hombres y el "
        f"{percent(collective[('Mujeres', oldest)])} de las mujeres (Censo 2021). La proporción que vive sola sale "
        f"de la muestra del {percent(10, 0)} de los microdatos del Censo 2021 (D08), no del censo completo: tiene "
        "error de muestreo, pequeño en el total (contraste 13: la muestra, por 10, da las personas por tamaño del hogar "
        f"del censo completo a menos de un {percent(0.5)}) y mayor en las celdas con menos personas: en los hombres de 65 años o "
        f"más que viven solos (tabla 59535), un {percent(-0.5, 2)}.",
    ]
    boom = (f"Generaciones del baby boom: las nacidas de {first_boom} a {last_boom}, los años seguidos con más de "
            f"{number(ind.BOOM_BIRTHS)} nacimientos (D09). Sus defunciones salen de la proyección por generación "
            "(Y06), con la proporción que vive sola de su edad.")
    if len(earlier):
        start = earlier.index[0]
        boom += (" En esa proyección, la generación más antigua de cada año suma también las anteriores, y desde "
                 f"{start} cae dentro del tramo: la parte de las nacidas antes de {first_boom} se estima con la "
                 f"población de {int(start) - first_boom} años o más del {_day(start)} (Y02) y la mortalidad de toda "
                 "la generación abierta (sus defunciones entre la población de "
                 f"{modelo.OLDEST_DEATH_AGE} años o más), {number(earlier[start])} defunciones en {start} y "
                 f"{number(earlier.iloc[-1])} en {earlier.index[-1]}. Esa mortalidad media es algo más baja que la de "
                 "los más viejos: la estimación retrasa algunas de esas defunciones, y la parte del baby boom de "
                 f"{start} y los años siguientes puede salir algo alta.")
    warnings.append(boom)
    warnings.append(
        f"Referencias: viviendas terminadas (O03), media de {_span()}, y viviendas transmitidas por herencia en {year} "
        "(F10). Las heredadas no son la misma medida: cuentan también las que hereda el cónyuge que sigue en la "
        "vivienda y las segundas residencias. La cuota que vuelve a ser vivienda principal es un supuesto: por "
        f"defecto, el {share_label(100)}, el de la brecha de PRO-03. El {percent(main)} del parque es vivienda "
        f"principal (O06, {main_year}): es el uso medio de una vivienda, no una estimación de la cuota. Brecha con la "
        f"cuota = brecha de PRO-03 + (1 − cuota) × hogares disueltos acumulados desde el {_day(inputs.start)}. "
        f"{GAP_READING}")
    warnings.append(
        f"Variante (tabla de datos): si la proporción que vive sola de cada edad sube como en la proyección de "
        f"hogares del INE (Y01), un {percent((factor.iloc[0] - 1) * 100)} más que en el Censo 2021 en "
        f"{factor.index[0]} y un {percent((factor.iloc[-1] - 1) * 100)} más en {factor.index[-1]}, y queda fija "
        f"después, se disolverían {number(window['variante'].sum())} hogares de {window.index[0]} a "
        f"{window.index[-1]}, un {percent(extra)} más que con la del censo ({number(window['hogares'].sum())}).")
    return tuple(warnings)


def _pro_10_note() -> str:
    inputs = _gap_inputs()
    d01 = rows_of(loaders.load_d01(), nivel="nacional", tamano_hogar=ind.D01_TOTAL)
    o03 = loaders.load_o03()
    d09 = loaders.load_d09()
    births = d09[(d09["nivel"] == "nacional") & (d09["sexo"] == "Total") & d09["periodo"].str.contains("M")]
    year, _ = _inherited()
    f10 = loaders.load_f10()
    o06 = loaders.load_o06()
    _, main_year = _main_share()
    y01 = loaders.load_y01()
    tables = {
        "Y06": {ind.Y06_BY_AGE, ind.Y06_BY_GENERATION},
        "D08": {ind.D08_SAMPLE, ind.D08_COLLECTIVE, ind.D08_HOUSEHOLDS, ind.D08_PERSONS},
        "D09": tables_of(births),
        "Y02": {ind.Y02_BY_AGE},
        "Y01": tables_of(y01[y01["nivel"] == "nacional"]),
        "D01": tables_of(d01),
        "O03": tables_of(o03[(o03["nivel"] == "nacional") & o03["periodo"].isin(inputs.recent_built.index)]),
        "F10": tables_of(f10[(f10["nivel"] == "nacional") & (f10["titulo"] == ind.F10_INHERITANCE)
                             & (f10["periodo"] == year)]),
        "O06": tables_of(o06[(o06["nivel"] == "nacional") & (o06["periodo"] == main_year)]),
    }
    return loaders.source_note("Y06", "D08", "D09", "Y02", "Y01", "D01", "O03", "F10", "O06", treated=True,
                               links=True, tables=tables)


def pro_10(share: float | None = None) -> Chart:
    """Hogares de una persona que se disuelven por fallecimiento cada año de 2026 a 2075 (7.5), con la parte del baby
    boom, las defunciones proyectadas y su efecto en la brecha de PRO-03 si solo vuelve a ser vivienda principal el
    `share` % de esas viviendas (por defecto, todas)."""
    share = 100.0 if share is None else float(share)
    if not 0 <= share <= 100:
        raise ValueError(f"PRO-10: la cuota debe ir de 0 a 100: {share}")
    data = _dissolved()
    table = _pro_10_table(data, share)
    return Chart(
        chart_id="PRO-10",
        subtitle=_pro_10_subtitle(data, share),
        figures=(_pro_10_figure(data, share),),
        table=table,
        note=_pro_10_note(),
        warnings=_pro_10_warnings(data),
        formats={column: formatter(0) for column in table.columns if column != "Año"},
    )


# --- PRO-11: hogares hasta 2076 y año de cruce por provincia ---------------------------------------

PRO_11_VIEWS = {"espana": "España", "provincias": "Provincias"}
PRO_11_HEIGHT, PRO_11_RIGHT = 460, 112
PAST_NAME, INE_NAME, OWN_NAME = "Observados (ECP)", "Proyección del INE", "Escenario propio (método del INE)"
UNADJUSTED = "Método del INE sin ajuste"
CLASS_COLORS = (SEQUENTIAL[1], SEQUENTIAL[3], SEQUENTIAL[4], SEQUENTIAL[5], SEQUENTIAL[7])  # más tarde, más oscuro
CLASS_SPAN = 5  # años de cada clase del mapa: los tramos de PRO-02
RANKING_FILL = SEQUENTIAL[1]  # una proyección: relleno claro y borde azul (regla 4)
MAP_LEGEND = "Año desde el que los hogares crecen<br>menos que las viviendas terminadas"  # dos líneas: cabe en un móvil


def _y01_end() -> str:
    """Último año de la proyección de hogares del INE (Y01): "2041"."""
    return str(ind.projected_households(loaders.load_y01()).index[-1])


def _d01_rows() -> pd.DataFrame:
    return rows_of(loaders.load_d01(), nivel="nacional", tamano_hogar=ind.D01_TOTAL)


def _y01_rows() -> pd.DataFrame:
    return rows_of(loaders.load_y01(), nivel="nacional", tamano_hogar=ind.Y01_TOTAL)


def _table_on(rows: pd.DataFrame, period: str) -> str:
    """La tabla de la que sale el dato de `period` (columna `tabla`)."""
    return str(rows.loc[rows["periodo"] == period, "tabla"].iloc[0])


@st.cache_data(show_spinner=False)
def _households() -> dict[str, pd.Series]:
    """Hogares de España: observados el día 1 de cada trimestre (D01), proyectados por el INE a 1 de enero (Y01), la
    extensión propia desde el último año del INE (propensiones ajustadas y fijas) y, en los años del INE, el método del
    INE sin ajuste (la prueba de 7.5)."""
    model, ine, factors = _by_size()
    last = str(ine.index[-1])
    return {"observados": ind.dated_series(loaders.load_d01(), nivel="nacional", tamano_hogar=ind.D01_TOTAL),
            "ine": ind.projected_households(loaders.load_y01()),
            "extension": (model[model.index >= last] * factors).sum(axis=1),
            "sin_ajuste": model.sum(axis=1).reindex(ine.index)}


def _pro_11_spain_subtitle(data: dict[str, pd.Series]) -> str:
    inputs = _gap_inputs()
    ine, extension = data["ine"], data["extension"]
    first, last, end = ine.index[0], ine.index[-1], extension.index[-1]
    stop = modelo.stops_growing(inputs.path_a)
    if (inputs.path_a > 0).all():
        text = (f"Según el INE, los hogares de España crecerían cada año hasta el {_day(last)}: de "
                f"{number(ine[first])} el {_day(first)} a {number(ine[last])}.")
    elif stop is None:  # bajan algún año, pero vuelven a crecer al final
        text = (f"Según el INE, los hogares de España pasarían de {number(ine[first])} el {_day(first)} a "
                f"{number(ine[last])} el {_day(last)}.")
    else:
        text = (f"Según el INE, los hogares de España pasarían de {number(ine[first])} el {_day(first)} a "
                f"{number(ine[last])} el {_day(last)}, y dejarían de crecer desde {stop}.")
    text += (f" Con la extensión propia, que aplica el método del INE a su proyección de población hasta {end} con "
             f"las propensiones a vivir en cada tamaño de hogar fijas desde {last},")
    top = modelo.peak_year(extension)
    if top is None:
        text += f" seguirían creciendo hasta {number(extension[end])} el {_day(end)}."
    elif top == last:
        text += f" bajarían desde ese día, hasta {number(extension[end])} el {_day(end)}."
    else:
        text += (f" llegarían a un máximo de {number(extension[top])} el {_day(top)} y bajarían a "
                 f"{number(extension[end])} el {_day(end)}.")
    cross = modelo.first_below(inputs.path_a, inputs.built)
    built = f"las viviendas terminadas al año en {_span()} ({number(inputs.built)})"
    if cross is None:
        return text + f" El aumento anual de hogares del INE no bajaría de {built} antes de {last}."
    return text + f" El aumento anual de hogares del INE quedaría por debajo de {built} desde {cross}."


def _pro_11_spain_figure(data: dict[str, pd.Series]) -> go.Figure:
    observed, ine, extension = data["observados"], data["ine"], data["extension"]
    y_range = padded_range([v / MILLION for v in (*observed, *ine, *extension)], low=0.08, high=0.2)
    fig = line_figure(PRO_11_HEIGHT, y_title="Millones de hogares", y_format=",.1f", y_range=y_range,
                      right=PRO_11_RIGHT, hover_period=DAY)
    observed_days = [date_of(day) for day in observed.index]
    line(fig, observed_days, observed / MILLION, name=PAST_NAME, color=OBSERVED, value_format="",
         hover_text=[number(v) for v in observed])
    for series, name, color, dash in ((ine, INE_NAME, INE, "dash"), (extension, OWN_NAME, OWN, "dot")):
        line(fig, [date_of(f"{year}{ind.JANUARY}") for year in series.index], series / MILLION, name=name,
             color=color, value_format="", dash=dash, hover_text=[number(v) for v in series])
    # Sin textos en la unión de 2026: lo observado son 5 años, y en un móvil "Observado" y "Proyección" no caben.
    projection_divider(fig, date_of(f"{ine.index[0]}{ind.JANUARY}"), labels=("", ""))
    projection_divider(fig, date_of(f"{ine.index[-1]}{ind.JANUARY}"), labels=("", "Escenario propio"))
    top = modelo.peak_year(extension)
    if top not in (None, extension.index[0]):
        marker(fig, date_of(f"{top}{ind.JANUARY}"), extension[top] / MILLION, color=OWN,
               text=f"Máximo: {number(extension[top] / MILLION, 2)} millones ({top})")
    last = date_of(f"{extension.index[-1]}{ind.JANUARY}")
    end_labels(fig, [EndLabel(last, extension.iloc[-1] / MILLION,
                              f"{number(extension.iloc[-1] / MILLION, 2)} millones", OWN)],
               y_range=y_range, plot_height=area_height(PRO_11_HEIGHT))
    span = last - observed_days[0]
    fig.update_xaxes(range=[observed_days[0] - span * 0.01, last + span * 0.012])
    return fig


def _pro_11_spain_table(data: dict[str, pd.Series]) -> pd.DataFrame:
    rows = pd.DataFrame({"observados": data["observados"]})
    for column in ("ine", "extension", "sin_ajuste"):
        series = data[column]
        rows = rows.join(pd.Series(series.to_numpy(), index=[f"{year}{ind.JANUARY}" for year in series.index],
                                   name=column), how="outer")
    rows = rows.sort_index()
    return pd.DataFrame({"Fecha": [period_text(day) for day in rows.index],
                         PAST_NAME: rows["observados"].to_numpy(), INE_NAME: rows["ine"].to_numpy(),
                         OWN_NAME: rows["extension"].to_numpy(), UNADJUSTED: rows["sin_ajuste"].to_numpy(),
                         f"{UNADJUSTED} frente al INE (%)": ((rows["sin_ajuste"] / rows["ine"] - 1) * 100).to_numpy()})


def _pro_11_spain_warnings(data: dict[str, pd.Series]) -> tuple[str, ...]:
    _, ine, factors = _by_size()
    first, last = str(ine.index[0]), str(ine.index[-1])
    test = data["sin_ajuste"] - data["ine"]
    large = ind.large_household_size(loaders.load_d08())
    observed = data["observados"][f"{first}{ind.JANUARY}"]
    join = data["ine"][first] - observed
    order = update_order(("D01", _table_on(_d01_rows(), f"{first}{ind.JANUARY}")),
                         ("Y01", _table_on(_y01_rows(), first)))

    def versus(year: str, *, lead: bool = False) -> str:  # "188.161 hogares menos que el INE el 1 de enero..."
        gap = test[year]
        return (f"{number(abs(gap))}{' hogares' if lead else ''} {'menos' if gap < 0 else 'más'}"
                f"{' que el INE' if lead else ''} el {_day(year)} "
                f"({percent(gap / data['ine'][year] * 100, 2, signed=True)})")

    return (
        f"Hasta el {_day(last)} (línea discontinua), proyección del INE: continuidad de tendencias, no es una "
        f"previsión. Desde ese día (línea de puntos), {_lower(OWN_LABEL[:-1])}: el INE proyecta los hogares hasta "
        f"{last} y la población hasta {data['extension'].index[-1]}, y la extensión deja fijas las propensiones de "
        f"{last}, que el INE extrapola con límites hasta {last} (metodología de la Proyección de hogares, sección 5).",
        "Extensión propia con el método del INE (Proyección de hogares, metodología de junio de 2026, secciones 3 y "
        "5): hogares de cada tamaño = población en viviendas familiares de cada sexo y grupo de edad (Y02, sin la "
        "parte que vivía en establecimientos colectivos en el Censo 2021, D08) × su propensión a vivir en un hogar de "
        f"ese tamaño (Censo 2021) / las personas del hogar ({number(large, 2)} en el de 4 o más). Un factor por "
        f"tamaño ajusta las propensiones para que {last} cuadre con el INE: de {number(factors.min(), 3)} a "
        f"{number(factors.max(), 3)}.",
        f"Prueba del método: sin el ajuste, da {versus(first, lead=True)} y {versus(last)}. La tabla de "
        "datos da la diferencia de cada año.",
        f"Unión de las dos fuentes, el {_day(first)}: la ECP da {number(observed)} hogares y la proyección del INE "
        f"parte de {number(data['ine'][first])}, {number(abs(join))} {'más' if join > 0 else 'menos'}. {order}La "
        "causa de la diferencia no está verificada (contraste 9).",
        *_crossing_reading(),
    )


def _crossing_reading() -> tuple[str, ...]:
    """Lo que dice el año de cruce de España de la brecha de PRO-03 (regla 13): deja de crecer, no se cierra."""
    inputs = _gap_inputs()
    cross = modelo.first_below(inputs.path_a, inputs.built)
    if cross is None:
        return ()
    gap = _gaps(100.0)[0]
    end = gap.index[-1]
    close = (f"No se cierra: el {_day(end)} sería de {number(gap[end])}." if gap[end] > 0 else
             f"Con esa construcción se cerraría antes del {_day(end)}.")
    return (f"Cruce: desde {cross}, el aumento de hogares del INE queda por debajo de las viviendas terminadas al año "
            f"en {_span()}, y con esa construcción la {GAP_NAME} de PRO-03 deja de crecer. {close}",)


@st.cache_data(show_spinner=False)
def _provinces() -> pd.DataFrame:
    """Una fila por provincia, con Ceuta y Melilla (índice, código): nombre, hogares del primer año de Y01, viviendas
    terminadas al año en 2021–2025 (media y años sin dato), aumento de hogares del primer y del último año, año de
    cruce, año desde el que los hogares dejan de crecer (vacíos si no pasa antes del último año de Y01) y puesto
    (1 = la primera en cruzar; las que no cruzan, empatadas al final)."""
    first, last = _gap_inputs().recent
    y01 = loaders.load_y01()
    increases, names = ind.province_increases(y01)
    built = ind.province_built(loaders.load_o03(), first, last).reindex(increases.index)
    years = modelo.crossing_years(increases, built["media"])
    households = ind.household_change(y01, "provincia", increases.columns[0], _y01_end()).set_index("codigo")
    table = pd.DataFrame({"nombre": names.map(display_name), "hogares": households["inicio"].reindex(increases.index),
                          "terminadas": built["media"], "anos": built["anos"], "faltan": built["faltan"],
                          "aumento_inicio": increases.iloc[:, 0], "aumento_fin": increases.iloc[:, -1],
                          "cruce": years["cruce"], "sin_crecer": years["sin_crecer"]})
    table["puesto"] = ind.ranks(table["cruce"].fillna(_y01_end()).astype(int), descending=False)
    return table


def _classes() -> list[tuple[str, int | None, int | None]]:
    """Clases del mapa: (etiqueta, primer y último año). "Ya en 2026", el resto del primer tramo de `CLASS_SPAN` años
    ("2027–2030"), los tramos siguientes hasta el año anterior al último de Y01 y "No antes de 2041", sin años."""
    first, end = int(_gap_inputs().start), int(_y01_end())
    spans = [(low, min(low + CLASS_SPAN - 1, end - 1)) for low in range(first, end, CLASS_SPAN)]
    if spans[0][1] > first:
        spans = [(first, first), (first + 1, spans[0][1]), *spans[1:]]
    labels = [(f"Ya en {low}" if low == first else str(low) if high == low else f"{low}–{high}", low, high)
              for low, high in spans]
    return [*labels, (f"No antes de {end}", None, None)]


def _class_of(year: str | None) -> str:
    """Clase del mapa de un año de cruce; sin año (no cruza antes del último de Y01), la última."""
    classes = _classes()
    if pd.isna(year):
        return classes[-1][0]
    for label, low, high in classes[:-1]:
        if low <= int(year) <= high:
            return label
    raise ValueError(f"Año de cruce fuera de las clases: {year}")


def _cross_text(year: str | None) -> str:
    """El año de cruce para leer: "2036", "Ya en 2026" o "No antes de 2041"."""
    if pd.isna(year):
        return f"No antes de {_y01_end()}"
    return f"Ya en {year}" if year == _gap_inputs().start else str(year)


def _pro_11_hover(row: pd.Series, increases: tuple[str, str]) -> str:
    first, last = increases
    year, stop = row["cruce"], row["sin_crecer"]
    if pd.isna(year):
        cross = f"El aumento de hogares no queda por debajo de la construcción antes de {_y01_end()}"
    elif year == first:
        cross = f"El aumento de hogares ya queda por debajo de la construcción en {year}"
    else:
        cross = f"El aumento de hogares queda por debajo de la construcción desde {year}"
    stop = f"Los hogares crecen hasta {_y01_end()}" if pd.isna(stop) else f"Los hogares dejan de crecer desde {stop}"
    return (f"<b>{row['nombre']}</b><br>{cross}<br>Viviendas terminadas al año, {_span()}: "
            f"{number(row['terminadas'])}<br>Aumento de hogares: {number(row['aumento_inicio'])} en {first} y "
            f"{number(row['aumento_fin'])} en {last}<br>{stop}")


def _increase_years() -> tuple[str, str]:
    """Primer y último año del aumento de hogares de Y01 por provincia ("2026" y "2040")."""
    increases, _ = ind.province_increases(loaders.load_y01())
    return str(increases.columns[0]), str(increases.columns[-1])


def _by_rank(table: pd.DataFrame) -> pd.DataFrame:
    """Provincias por puesto y, en los empates, por nombre sin acentos ("Ávila" antes de "Gipuzkoa")."""
    return table.assign(clave=table["nombre"].map(fold)).sort_values(["puesto", "clave"]).drop(columns="clave")


def _pro_11_ranking(table: pd.DataFrame) -> go.Figure:
    """Barras de las primeras provincias en cruzar y de las últimas, con todas las empatadas en el último puesto: la
    barra va del primer año de la proyección al de cruce, y la cifra da el año. España, de referencia."""
    first = int(_gap_inputs().start)
    ranked = _by_rank(table.assign(orden=table["cruce"].fillna(_y01_end()).astype(int)))
    count = len(ranked)
    shown = ranked
    if count > 2 * RANKING_ENDS:
        head = ranked[ranked["puesto"] <= ranked["puesto"].iloc[RANKING_ENDS - 1]]
        tail = ranked[ranked["puesto"] >= ranked["puesto"].iloc[count - RANKING_ENDS]]
        if len(head) + len(tail) < count:
            shown = pd.concat([head, ranked.iloc[:0].reindex([""]), tail])  # un hueco en medio
    labels = [" " if pd.isna(row.nombre) else f"{int(row.puesto)}. {row.nombre}" for row in shown.itertuples()]
    values = [None if pd.isna(row.orden) else row.orden - first for row in shown.itertuples()]
    texts = ["" if pd.isna(row.nombre) else _cross_text(row.cruce) for row in shown.itertuples()]
    inputs = _gap_inputs()
    spain = modelo.first_below(inputs.path_a, inputs.built)
    reference = int(spain or _y01_end()) - first
    return bar_figure(labels, values, texts, height=MAP_HEIGHT, reference=reference,
                      reference_text=f"{SPAIN}: {_cross_text(spain)}", color=RANKING_FILL, outline=BLUE)


def _pro_11_provinces_figures(table: pd.DataFrame) -> tuple[go.Figure, go.Figure]:
    increases = _increase_years()
    data = pd.DataFrame({"codigo": table.index, "clase": [_class_of(year) for year in table["cruce"]],
                         "texto": [_pro_11_hover(row, increases) for _, row in table.iterrows()]})
    classes = _classes()
    if len(classes) != len(CLASS_COLORS):
        raise ValueError(f"PRO-11: {len(classes)} clases y {len(CLASS_COLORS)} colores")
    map_fig = class_map(province_map(), "provincia", data,
                        [(label, color) for (label, _, _), color in zip(classes, CLASS_COLORS)],
                        legend_title=MAP_LEGEND, height=MAP_HEIGHT)
    return map_fig, _pro_11_ranking(table)


def _names(rows: pd.DataFrame) -> str:
    return loaders.spanish_list(sorted(rows["nombre"], key=fold))


def _pro_11_provinces_subtitle(table: pd.DataFrame) -> str:
    first, end = _gap_inputs().start, _y01_end()
    crossing = table[table["cruce"].notna()]
    text = (f"Con la proyección del INE, el aumento anual de hogares quedaría por debajo de las viviendas terminadas "
            f"al año en {_span()} antes de {end} en {number(len(crossing))} de {number(len(table))} provincias (con "
            "Ceuta y Melilla)")
    already = crossing[crossing["cruce"] == first]
    if len(already):
        text += f": ya en {first} en {_names(already)}"
    largest = table.sort_values("hogares", ascending=False).head(2)
    years = [_cross_text(year) for year in largest["cruce"]]
    if len(set(years)) == 1 and largest["cruce"].notna().all() and years[0] != f"Ya en {first}":
        text += f", y en {years[0]} en {_names(largest)}, las dos con más hogares"
    else:
        parts = [f"{name}, {_lower(year)}" for name, year in zip(largest["nombre"], years)]
        text += f". En las dos con más hogares: {loaders.spanish_list(parts)}"
    text += "."
    never = table[table["cruce"].isna()]
    if len(never):
        text += f" No pasaría antes de {end} en {number(len(never))}: {_names(never)}."
    stopping = table[table["sin_crecer"].notna()]
    if len(stopping):
        groups = [f"{'ya en' if year == first else 'desde'} {year} en {_names(rows)}"
                  for year, rows in stopping.groupby("sin_crecer", sort=True)]
        listed = groups[0] if len(groups) == 1 else f"{'; '.join(groups[:-1])}, y {groups[-1]}"
        text += f" Los hogares dejarían de crecer antes de {end} en {number(len(stopping))}: {listed}."
    else:
        text += f" En todas, los hogares crecerían hasta {end}."
    return text


def _pro_11_provinces_table(table: pd.DataFrame) -> pd.DataFrame:
    inputs = _gap_inputs()
    first, last = _increase_years()
    spain_rows = pd.DataFrame([{
        "puesto": pd.NA, "nombre": SPAIN, "terminadas": inputs.built, "aumento_inicio": inputs.path_a[first],
        "aumento_fin": inputs.path_a[last], "cruce": modelo.first_below(inputs.path_a, inputs.built),
        "sin_crecer": modelo.stops_growing(inputs.path_a)}])
    rows = pd.concat([spain_rows, _by_rank(table)], ignore_index=True)
    stop = [f"No antes de {_y01_end()}" if pd.isna(year) else str(year) for year in rows["sin_crecer"]]
    return pd.DataFrame({
        "Puesto": rows["puesto"].astype("Int64"), "Provincia": rows["nombre"],
        f"Viviendas terminadas al año, {_span()}": rows["terminadas"].astype(float),
        f"Aumento de hogares, {first}": rows["aumento_inicio"].astype(float),
        f"Aumento de hogares, {last}": rows["aumento_fin"].astype(float),
        "Aumento por debajo de la construcción desde": [_cross_text(year) for year in rows["cruce"]],
        "Hogares sin crecer desde": stop,
    })


def _pro_11_provinces_warnings(table: pd.DataFrame) -> tuple[str, ...]:
    end = _y01_end()
    warnings = [
        f"{INE_LABEL} La proyección de hogares por provincia llega al {_day(end)}.",
        "Cruce: primer año desde el que el aumento de hogares de la provincia (Y01, de 1 de enero a 1 de enero) queda "
        f"por debajo de sus viviendas terminadas al año en {_span()} (media, O03) y ya no vuelve a superarlas. Desde "
        f"el cruce, con la construcción reciente, la {GAP_NAME} de la provincia deja de crecer; no se cierra, porque "
        "la brecha acumulada sigue ahí. Los hogares dejan de crecer desde el año a partir del cual su aumento ya no "
        "vuelve a ser positivo.",
        "Como en CAU-03, las viviendas terminadas en una provincia no sirven siempre a sus hogares nuevos: también van "
        "a segundas residencias, a uso turístico o a compradores de fuera. Con menos viviendas para sus hogares, el "
        "cruce llegaría más tarde que el que se muestra.",
    ]
    partial = table[table["faltan"] != ""]
    for missing, rows in partial.groupby("faltan"):
        warnings.append(f"{_names(rows)}: O03 no tiene {missing}, y la media de viviendas terminadas usa los "
                        f"{number(rows['anos'].iloc[0])} años con dato.")
    return tuple(warnings)


def pro_11_views() -> dict[str, str]:
    return dict(PRO_11_VIEWS)


def pro_11(view: str = "espana") -> Chart:
    """Hogares de España hasta 2076 (observados, del INE y la extensión propia de 7.5) o, por provincia, el año desde
    el que el aumento de hogares del INE queda por debajo de las viviendas terminadas de 2021–2025 y el año desde el
    que los hogares dejan de crecer."""
    if view not in PRO_11_VIEWS:
        raise ValueError(f"PRO-11: vista desconocida {view!r}")
    if view == "espana":
        data = _households()
        table = _pro_11_spain_table(data)
        o03 = loaders.load_o03()
        tables = {"D01": tables_of(_d01_rows()), "Y01": tables_of(_y01_rows()), "Y02": {ind.Y02_BY_AGE},
                  "D08": {ind.D08_SAMPLE, ind.D08_COLLECTIVE, ind.D08_HOUSEHOLDS, ind.D08_PERSONS},
                  "O03": tables_of(o03[(o03["nivel"] == "nacional")
                                       & o03["periodo"].isin(_gap_inputs().recent_built.index)])}
        return Chart(
            chart_id="PRO-11",
            subtitle=_pro_11_spain_subtitle(data),
            figures=(_pro_11_spain_figure(data),),
            table=table,
            note=loaders.source_note("D01", "Y01", "Y02", "D08", "O03", treated=True, links=True, tables=tables),
            warnings=_pro_11_spain_warnings(data),
            formats={column: formatter(2, signed=True) if column.endswith("(%)") else formatter(0)
                     for column in table.columns if column != "Fecha"},
        )
    provinces = _provinces()
    table = _pro_11_provinces_table(provinces)
    y01 = loaders.load_y01()
    o03 = loaders.load_o03()
    first, last = _gap_inputs().recent
    used = o03[o03["nivel"].isin(["nacional", "provincia"]) & o03["periodo"].isin(
        [str(year) for year in range(int(first), int(last) + 1)])]
    tables = {"Y01": tables_of(y01[y01["nivel"].isin(["nacional", "provincia"])]), "O03": tables_of(used),
              "G02": {MAP_TABLE}}
    return Chart(
        chart_id="PRO-11",
        subtitle=_pro_11_provinces_subtitle(provinces),
        figures=_pro_11_provinces_figures(provinces),
        table=table,
        note=loaders.source_note("Y01", "O03", "G02", treated=True, links=True, tables=tables),
        warnings=_pro_11_provinces_warnings(provinces),
        formats={column: formatter(0) for column in table.columns
                 if column not in ("Puesto", "Provincia") and pd.api.types.is_float_dtype(table[column])},
        columns=(3, 2),
    )
