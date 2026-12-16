"""Página 3, Proyecciones (`docs/PLAN-APP.md`, sección 7): hogares y brecha y demografía (T08), relevo generacional
(T08b) y el panel de construcción (T08c). La pestaña de accesibilidad (PRO-08) salió de la app el 2026-12-14 (T16c).

Una pestaña por sección; solo corre la abierta, y la pestaña va en la URL (`?seccion=Demografía`). Los controles de
los escenarios (viviendas terminadas al año en PRO-03, año de cierre en PRO-04, viviendas visadas al año, paso y
retardo en PRO-09, viviendas que vuelven a ser vivienda principal en PRO-10) y los selectores van en el fragmento de
su gráfico: cambiarlos solo rehace ese gráfico. Los cálculos se hacen con los datos ya cargados; no se guarda nada.
Cada gráfico va en su recuadro (`ui.chart_box()`): si falla, el recuadro lo dice y los demás de la pestaña se siguen
dibujando (revisión del 2026-11-05, E6). La página solo llama a `src/charts/` y a `src/ui.py`.
"""
from types import ModuleType

import streamlit as st

from src.charts import demografia, hogares_brecha, relevo_generacional
from src.charts.estilo import number, percent
from src.ui import chart_box, page_header, show_chart

SECTIONS = ["Hogares y brecha", "Demografía", "Relevo generacional"]


def chart_block(charts: ModuleType, chart_id: str) -> None:
    """Un gráfico en su recuadro: ID, pregunta, respuesta, figura, tabla, avisos y pie."""
    with chart_box(chart_id, charts.TITLES[chart_id]) as answer:
        show_chart(getattr(charts, chart_id.lower().replace("-", "_"))(), answer)


@st.fragment
def pro_03() -> None:
    with chart_box("PRO-03", hogares_brecha.TITLES["PRO-03"]) as answer:
        options, default = hogares_brecha.built_options()
        year, record = hogares_brecha.built_record()
        built = st.select_slider("Viviendas terminadas al año", options, value=default, format_func=number,
                                 key="pro03_terminadas",
                                 help=f"Por defecto, la media de {hogares_brecha.recent_span()} ({number(default)}). "
                                      f"El máximo de la serie es de {number(record)}, en {year}.")
        show_chart(hogares_brecha.pro_03(built), answer)


@st.fragment
def pro_04() -> None:
    with chart_box("PRO-04", hogares_brecha.TITLES["PRO-04"]) as answer:
        years = hogares_brecha.target_years()
        year = st.select_slider("Cerrar la brecha el 1 de enero de", years, value=years[-1], key="pro04_cierre")
        show_chart(hogares_brecha.pro_04(year), answer)


def _share(value: int) -> str:
    return percent(value, 0)


@st.fragment
def pro_09() -> None:
    with chart_box("PRO-09", hogares_brecha.TITLES["PRO-09"]) as answer:
        options, default = hogares_brecha.permits_options()
        defaults = hogares_brecha.permits_defaults()
        year, record = hogares_brecha.permits_record()
        span, (first, last) = hogares_brecha.recent_span(), defaults.span
        after, before = hogares_brecha.years_text(defaults.lag), hogares_brecha.years_before(defaults.lag)
        permits = st.select_slider("Viviendas visadas de obra nueva al año", options, value=default,
                                   format_func=number, key="pro09_visados",
                                   help=f"Por defecto, las de {defaults.year} ({number(default)}), el último año "
                                        f"completo. El control va de la media de {span} "
                                        f"({number(hogares_brecha.permits_mean())}) a {number(options[-1])}; el "
                                        f"máximo de la serie es de {number(record)}, en {year}.")
        left, right = st.columns(2, gap="medium")
        share = left.select_slider("Paso de visado a vivienda terminada", hogares_brecha.share_options(),
                                   value=defaults.share, format_func=_share, key="pro09_paso",
                                   help=f"Por defecto, el {_share(defaults.share)}: viviendas terminadas entre "
                                        f"viviendas visadas {before}, en {first}–{last}. En {span}, el "
                                        f"{_share(defaults.recent_share)}. Es un supuesto: ninguna fuente oficial "
                                        "lo publica.")
        lag = right.select_slider("Retardo", hogares_brecha.LAG_OPTIONS, value=defaults.lag,
                                  format_func=hogares_brecha.years_text, key="pro09_retardo",
                                  help=f"Años de la vivienda visada a la terminada. Por defecto, {after}: con ese "
                                       f"retardo, las viviendas terminadas siguen mejor a las visadas en "
                                       f"{first}–{last} (correlación de {number(defaults.fit, 2)}). Es un supuesto.")
        show_chart(hogares_brecha.pro_09(permits, share, lag), answer)


@st.fragment
def pro_05() -> None:
    with chart_box("PRO-05", demografia.TITLES["PRO-05"]) as answer:
        view = st.segmented_control("Qué muestra", list(demografia.PRO_05_VIEWS), default="numero", required=True,
                                    format_func=demografia.PRO_05_VIEWS.get, key="pro05_vista")
        show_chart(demografia.pro_05(view), answer)


@st.fragment
def pro_06() -> None:
    with chart_box("PRO-06", demografia.TITLES["PRO-06"]) as answer:
        level = st.segmented_control("Territorio", list(demografia.PRO_06_LEVELS), default="provincia",
                                     required=True, format_func=demografia.PRO_06_LEVELS.get, key="pro06_nivel")
        show_chart(demografia.pro_06(level), answer)


@st.fragment
def pro_07() -> None:
    with chart_box("PRO-07", demografia.TITLES["PRO-07"]) as answer:
        views = demografia.pro_07_views()
        view = st.segmented_control("Horizonte", list(views), default="corto", required=True, format_func=views.get,
                                    key="pro07_horizonte")
        show_chart(demografia.pro_07(view), answer)


@st.fragment
def pro_10() -> None:
    with chart_box("PRO-10", relevo_generacional.TITLES["PRO-10"]) as answer:
        options, default, mark, year = relevo_generacional.share_options()
        label = relevo_generacional.share_label
        share = st.select_slider("Viviendas que vuelven a ser vivienda principal", options, value=default,
                                 format_func=label, key="pro10_cuota",
                                 help=f"Por defecto, el {label(default)}: el supuesto de la brecha de PRO-03. "
                                      f"Referencia: el {label(mark)} del parque es vivienda principal (MIVAU, {year}); "
                                      "es el uso medio de una vivienda, no una estimación de la cuota.")
        show_chart(relevo_generacional.pro_10(share), answer)


@st.fragment
def pro_11() -> None:
    with chart_box("PRO-11", relevo_generacional.TITLES["PRO-11"]) as answer:
        views = relevo_generacional.pro_11_views()
        view = st.segmented_control("Territorio", list(views), default="espana", required=True, format_func=views.get,
                                    key="pro11_vista")
        show_chart(relevo_generacional.pro_11(view), answer)


page_header("Proyecciones", "¿Qué puede pasar hasta 2041?")
households, demography, relay = st.tabs(SECTIONS, key="seccion", bind="query-params")
if households.open:
    with households:
        for chart_id in ("PRO-01", "PRO-02"):
            chart_block(hogares_brecha, chart_id)
        pro_03()
        pro_04()
        pro_09()
if demography.open:
    with demography:
        pro_05()
        pro_06()
        pro_07()
if relay.open:
    with relay:
        pro_10()
        pro_11()
