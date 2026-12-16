"""Página 4, Conclusiones (`docs/PLAN-APP.md`, sección 8.1): siete frases que cruzan los gráficos de la app.

Cada conclusión lleva su tipo de evidencia (dato, cruce o escenario), las cifras que la apoyan, sus límites, enlaces a
la pestaña de cada gráfico que cita y su pie. Todo sale de `src/charts/conclusiones.py`, calculado con los datos; la
página solo llama a `src/charts/` y a `src/ui.py`.
"""
import streamlit as st

from src.charts import conclusiones
from src.ui import chart_link, page_header

BADGES = {"dato": "blue", "cruce": "orange", "escenario": "violet"}  # color de la etiqueta de cada tipo de evidencia

page_header("Conclusiones", "¿Qué dicen los datos en conjunto?")
st.markdown("Siete conclusiones que cruzan los gráficos de la app. Las cifras salen de los datos con los mismos "
            "cálculos que cada gráfico, y cada conclusión dice qué no prueba: que dos cosas vayan juntas no quiere "
            "decir que una cause la otra.")
st.markdown("  \n".join(f":{BADGES[kind]}-badge[{name}] {meaning}." for kind, (name, meaning)
                        in conclusiones.KINDS.items()))

for position, item in enumerate(conclusiones.conclusions(), start=1):
    with st.container(border=True):
        kinds = " ".join(f":{BADGES[kind]}-badge[{conclusiones.KINDS[kind][0]}]" for kind in item.kinds)
        st.caption(f"{position} · {item.topic}")
        st.subheader(item.claim, anchor=item.key)
        st.markdown(f"{kinds} {item.evidence}")
        st.markdown(f"**Límites.** {item.limits}")
        st.markdown("**Gráficos**")
        for chart_id in item.charts:  # el enlace, corto; la pregunta, al lado, puede ocupar dos líneas en el móvil
            with st.container(horizontal=True, vertical_alignment="center", wrap=False):
                chart_link(chart_id, chart_id)
                st.markdown(conclusiones.CHART_TITLES[chart_id], width="stretch")
        st.caption(item.note)
