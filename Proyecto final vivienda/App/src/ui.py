"""Piezas de interfaz comunes a todas las páginas: cabecera, marcador de página en construcción, bloque de gráfico (con
su recuadro, que aísla sus errores) y enlace a un gráfico, que abre su pestaña y baja hasta él."""
from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from contextlib import contextmanager

import plotly.graph_objects as go
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from src.charts.estilo import Chart, no_drag, plotly_config

LOGGER = logging.getLogger(__name__)
APP_TITLE = "Vivienda en España"  # el título de la portada y el de la pestaña del navegador (`app.py`)
SITUATION, CAUSES, PROJECTIONS = "views/situacion.py", "views/causas.py", "views/proyecciones.py"
PAGE_NAMES = {SITUATION: "Situación", CAUSES: "Causas", PROJECTIONS: "Proyecciones"}  # como en la navegación
# Página y pestaña de los gráficos que enlazan la portada y las conclusiones (T09), y de los de propiedad (T06d). La
# pestaña es la de `SECTIONS` en la página, que la lee de la URL (`?seccion=Alquiler`); un test comprueba que cada
# gráfico sale en la suya.
CHART_TABS = {
    "SIT-01": (SITUATION, "Precio de compra"),
    "SIT-03": (SITUATION, "Precio de compra"),
    "SIT-05": (SITUATION, "Precio de compra"),
    "SIT-08": (SITUATION, "Alquiler"),
    "SIT-09": (SITUATION, "Alquiler"),
    "SIT-13": (SITUATION, "Acceso a la vivienda"),
    "SIT-14": (SITUATION, "Acceso a la vivienda"),
    "SIT-15": (SITUATION, "Acceso a la vivienda"),
    "SIT-17": (SITUATION, "Consecuencias"),
    "SIT-19": (SITUATION, "Consecuencias"),
    "SIT-20": (SITUATION, "Consecuencias"),
    "SIT-24": (SITUATION, "Propiedad"),
    "CAU-01": (CAUSES, "Demanda frente a oferta"),
    "CAU-02": (CAUSES, "Demanda frente a oferta"),
    "CAU-03": (CAUSES, "Demanda frente a oferta"),
    "CAU-04": (CAUSES, "Demanda"),
    "CAU-14": (CAUSES, "Financiación"),
    "CAU-15": (CAUSES, "Financiación"),
    "CAU-16": (CAUSES, "Financiación"),
    "CAU-17": (CAUSES, "Precio frente a renta"),
    "PRO-02": (PROJECTIONS, "Hogares y brecha"),
    "PRO-03": (PROJECTIONS, "Hogares y brecha"),
    "PRO-04": (PROJECTIONS, "Hogares y brecha"),
    "PRO-09": (PROJECTIONS, "Hogares y brecha"),
}
# El gráfico al que baja la página cuando se llega por un enlace (`chart_link()`): `?seccion=Alquiler&grafico=sit-09`,
# y la clave con la que la sesión recuerda que ya bajó (`scroll_to_chart()`).
CHART_PARAM, SCROLLED = "grafico", "_grafico_visto"
# Baja hasta el título del gráfico, que lleva su ID de ancla (`chart_header()`), y deja a la vista la línea del ID, que
# va 38 px por encima, bajo la cabecera de Streamlit (60 px). La página crece mientras se pintan los gráficos de
# arriba: por eso vuelve a colocarse hasta que lleva 1,5 segundos quieta, 10 como mucho, y lo deja en cuanto el lector
# toca la rueda, la pantalla, el teclado o el ratón. `stMain` es el nombre interno de Streamlit del bloque que se
# desplaza; si cambia, sirve el de la página.
SCROLL = """<script>
(() => {
  const id = ANCLA;
  const start = Date.now();
  const events = ["wheel", "touchstart", "keydown", "mousedown"];
  let stopped = false, still = 0, last = -1;
  const stop = () => {
    stopped = true;
    events.forEach((type) => window.removeEventListener(type, stop, true));
  };
  events.forEach((type) => window.addEventListener(type, stop, { capture: true, passive: true }));
  const step = () => {
    if (stopped || Date.now() - start > 10000) return stop();
    const heading = document.getElementById(id);
    if (heading) {
      heading.style.scrollMarginTop = "6.75rem";
      heading.scrollIntoView();
      const scroller = heading.closest('[data-testid="stMain"]') || document.scrollingElement;
      still = scroller.scrollTop === last ? still + 1 : 0;
      last = scroller.scrollTop;
      if (still >= 15) return stop();
    }
    setTimeout(step, 100);
  };
  step();
})();
</script>"""


def page_header(title: str, question: str) -> None:
    """Muestra el título de la página y la pregunta que responde (`docs/PLAN-APP.md`, sección 2), y lleva el título a
    la pestaña del navegador: "Situación · Vivienda en España". La portada se queda con el nombre de la app, que
    `app.py` vuelve a poner en cada ejecución."""
    if title != APP_TITLE:
        st.set_page_config(page_title=f"{title} · {APP_TITLE}")  # se suma a la configuración de `app.py`
    st.title(title)
    st.markdown(f"**{question}**")


def under_construction(tasks: str) -> None:
    """Marca un bloque vacío e indica la tarea del ROADMAP que lo completa."""
    st.info(f"En construcción. Se completa en {tasks}. Ver `docs/ROADMAP.md`.")


def chart_header(chart_id: str, title: str) -> DeltaGenerator:
    """ID del gráfico (para citarlo), su pregunta y el hueco de la respuesta, que se llena al final con
    `show_chart()`: así la respuesta queda encima de los selectores aunque dependa de ellos."""
    st.caption(chart_id)
    st.subheader(title, anchor=chart_id.lower())
    return st.empty()


@contextmanager
def chart_box(chart_id: str, title: str) -> Iterator[DeltaGenerator]:
    """El recuadro de un gráfico: su cabecera (`chart_header()`) y lo que dibuje dentro el bloque `with`, que recibe el
    hueco de la respuesta. Si algo falla dentro, el recuadro lo dice (`chart_failed()`) y la página sigue con los
    demás gráficos (revisión exhaustiva del 2026-11-05, E6): Streamlit para la página en el primer error, también
    cuando salta dentro de un fragmento, y los gráficos de debajo no salían. `st.rerun()` y `st.stop()` no son
    `Exception`: siguen su camino."""
    with st.container(border=True):
        answer = chart_header(chart_id, title)
        try:
            yield answer
        except Exception as error:  # cualquier fallo de un gráfico se queda en su recuadro
            chart_failed(chart_id, error)


def chart_failed(chart_id: str, error: Exception) -> None:
    """Lo que enseña un gráfico que no se ha podido dibujar: un aviso con su ID y, plegado, el error, como lo enseñaría
    Streamlit (los tests lo ven en `AppTest.exception`, como antes). El error va también al registro de la app, que
    en Streamlit Community Cloud se lee en "Manage app"."""
    LOGGER.error("No se ha podido mostrar %s", chart_id, exc_info=error)
    st.error(f"No se ha podido mostrar {chart_id} por un error. Los demás gráficos de la página no se ven afectados.",
             icon=":material/error:")
    with st.expander("Detalle del error"):
        st.exception(error)


def _plot(chart: Chart, figure: go.Figure, index: int) -> None:
    """Dibuja una figura. Todas pasan por aquí: por eso el arrastre se quita aquí y no en cada gráfico."""
    st.plotly_chart(no_drag(figure), width="stretch", theme=None, config=plotly_config(chart.chart_id),
                    key=f"{chart.chart_id.lower()}-{index}", alt=chart.subtitle)


def show_chart(chart: Chart, answer: DeltaGenerator | None = None) -> None:
    """Muestra un gráfico de `src/charts/`: la respuesta, las figuras, los avisos, la fuente y la tabla de datos.

    La respuesta (el subtítulo con cifras) es también el texto alternativo de cada figura (regla 11). La tabla es la
    vista accesible del gráfico, con los números en formato español (regla 10).
    """
    (answer if answer is not None else st).markdown(chart.subtitle)
    if chart.columns:
        for index, (column, figure) in enumerate(zip(st.columns(list(chart.columns), gap="medium"), chart.figures)):
            with column:
                _plot(chart, figure, index)
    else:
        for index, figure in enumerate(chart.figures):
            _plot(chart, figure, index)
    for warning in chart.warnings:
        st.caption(f":material/info: {warning}")
    st.caption(chart.note)
    with st.expander("Datos del gráfico", icon=":material/table:"):
        st.dataframe(chart.table.style.format(chart.formats, na_rep=""), hide_index=True)


def chart_place(chart_id: str) -> str:
    """Dónde está un gráfico, para leer: "Situación, pestaña Alquiler"."""
    page, tab = CHART_TABS[chart_id]
    return f"{PAGE_NAMES[page]}, pestaña {tab}"


def chart_link(chart_id: str, label: str) -> None:
    """Enlace a un gráfico: abre su página con la pestaña elegida y le dice a qué gráfico bajar (`scroll_to_chart()`).
    `st.page_link` no admite un ancla; por eso el gráfico va como parámetro (revisión del 2026-11-09, X7)."""
    page, tab = CHART_TABS[chart_id]
    st.page_link(page, label=label, icon=":material/arrow_forward:",
                 query_params={"seccion": tab, CHART_PARAM: chart_id.lower()})


def _linked_chart() -> str | None:
    """El ancla del gráfico que pide la URL, si es uno de `CHART_TABS`. Lo que llega en la URL solo sirve para elegir
    entre los ID conocidos: no se escribe en la página."""
    anchor = st.query_params.get(CHART_PARAM, "")
    return anchor if anchor == anchor.lower() and anchor.upper() in CHART_TABS else None


def scroll_to_chart() -> None:
    """Si la página se abrió desde un enlace a un gráfico, baja hasta él. `app.py` lo llama al final de cada página: el
    hueco del elemento, que no pinta nada, queda debajo. Baja una sola vez por visita: la sesión recuerda el gráfico
    (`SCROLLED`) para que la página no vuelva a él cuando el lector mueva un control, y lo olvida al pasar por una
    página sin el parámetro (el menú y el botón de volver lo quitan de la URL). El parámetro se queda en la URL:
    quitarlo desde aquí añade una entrada al historial del navegador y el botón de volver deja de salir de la página.
    Si el gráfico no está en la página (una URL escrita a mano), el código no encuentra su título y termina solo."""
    anchor = _linked_chart()
    if anchor is None:
        st.session_state.pop(SCROLLED, None)
    elif st.session_state.get(SCROLLED) != anchor:
        st.session_state[SCROLLED] = anchor
        st.html(SCROLL.replace("ANCLA", json.dumps(anchor)), unsafe_allow_javascript=True)
