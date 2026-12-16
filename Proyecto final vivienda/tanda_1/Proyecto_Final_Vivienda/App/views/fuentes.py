"""Página 5, Fuentes y método (`docs/PLAN-APP.md`, sección 8.2): de dónde sale cada dato y cómo se calcula lo propio.

El contenido sale de `src/charts/fuentes.py`; la página solo lo muestra.
"""
import streamlit as st

from src.charts import fuentes
from src.ui import page_header

page_header("Fuentes y método", "¿De dónde sale cada dato?")
st.markdown("Esta página dice qué datos usa la app, de quién son, qué cálculos propios se hacen con ellos y qué se ha "
            "dejado fuera.")

st.subheader("Solo fuentes oficiales", anchor="regla")
st.markdown(fuentes.RULE)
for name, text in fuentes.BORDER_CASES:
    st.markdown(f"- **{name}.** {text}")

st.subheader("Fuentes que se han dejado fuera", anchor="excluidas")
st.markdown("Estas series se estudiaron y no entran, porque su fuente no es un organismo público. Ninguna cifra suya "
            "aparece en la app.")
for series_id, name, reason in fuentes.EXCLUDED:
    st.markdown(f"- **{series_id}, {name}.** {reason}")
for text in fuentes.EXCLUDED_OTHER:
    st.markdown(f"- {text}")

st.subheader("Método de los cálculos propios", anchor="metodo")
st.markdown("Los gráficos con cálculo propio llevan en el pie \"Elaboración propia a partir de\" y las series que usan. "
            "Cada cálculo dice qué no prueba: dos cosas que van juntas no quieren decir que una cause la otra.")
for method in fuentes.METHODS:
    with st.expander(f"{method.name} · {method.charts}"):
        st.markdown(f"**Series.** {method.series}.")
        st.markdown(f"**Cómo.** {method.how}")
        st.markdown(f"**Límites.** {method.limits}")

st.subheader("Series", anchor="series")
table = fuentes.series_table()
st.markdown(f"{len(table)} series, cada una con su ID del catálogo. La fecha de consulta es la de la última descarga "
            "automática; el último dato es el más reciente que publica el organismo. Los enlaces llevan al fichero que "
            "se descargó.")
with st.container(height=560):  # una fila por serie (65 en octubre de 2026): la tabla se desplaza en su recuadro
    st.markdown(fuentes.markdown_table(table))
