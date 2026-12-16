"""Portada (`docs/PLAN-APP.md`, secciones 2.1 y 4): las cuatro cifras, POR-01 a POR-04, y el recorrido rápido.

Bajo la cabecera, la fecha de la última consulta de las fuentes y cada cuánto se repite (mejora M10 del 2026-11-02).
Cada cifra lleva su ID (para citarla), su periodo, sus avisos, su fuente y un enlace a la pestaña del gráfico que la
explica. El recorrido da la pregunta y la respuesta de nueve gráficos, en orden, con un enlace a cada uno. La página
solo llama a `src/charts/` y a `src/ui.py`.
"""
import streamlit as st

from src.charts import portada
from src.ui import CHART_TABS, PAGE_NAMES, PROJECTIONS, chart_link, chart_place, page_header

page_header("Vivienda en España", "¿Qué pasa con la vivienda, en cuatro cifras?")
st.caption("Datos oficiales cruzados para entender el mercado actual de la vivienda.")
st.caption(f":material/update: {portada.consultation()}")  # de cuándo son los datos (mejora M10)

figures = portada.figures()
pairs = [figures[i:i + 2] for i in range(0, len(figures), 2)]  # dos por fila: el texto de cada cifra cabe a lo ancho
for pair in pairs:
    for column, figure in zip(st.columns(2), pair):
        with column, st.container(border=True, height="stretch"):
            st.caption(figure.figure_id)
            st.markdown(f"**{figure.label}**")  # fuera de `st.metric`, que corta las etiquetas largas
            st.metric(figure.label, figure.value, figure.delta or None, delta_color="off", delta_arrow=figure.arrow,
                      label_visibility="collapsed")
            if figure.delta_text:
                st.caption(figure.delta_text)
            st.markdown(figure.text)
            for warning in figure.warnings:
                st.caption(f":material/info: {warning}")
            st.caption(figure.note)
            chart_link(figure.chart, f"Ver {figure.chart}")

st.header("Recorrido rápido")
st.markdown("Nueve gráficos, en orden, para leer la app en pocos minutos. Cada respuesta sale de los datos, como en la "
            "página del gráfico.")
page = None
for position, step in enumerate(portada.tour(), start=1):
    if CHART_TABS[step.chart_id][0] != page:  # los pasos van por página: Situación, Causas y Proyecciones
        page = CHART_TABS[step.chart_id][0]
        st.subheader(PAGE_NAMES[page])
        if page == PROJECTIONS:  # historia frente a proyección
            st.caption(f":material/info: {portada.projections_note()}")
    with st.container(border=True):
        st.caption(f"Paso {position} · {step.chart_id} · {chart_place(step.chart_id)}")
        st.markdown(f"**{step.title}**")
        st.markdown(step.answer)
        chart_link(step.chart_id, f"Ver {step.chart_id}")

st.page_link("views/conclusiones.py", label="¿Qué dicen los datos en conjunto? Ver las conclusiones",
             icon=":material/fact_check:")
