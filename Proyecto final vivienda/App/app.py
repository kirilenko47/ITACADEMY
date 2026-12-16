"""Punto de entrada: configura la app y registra la navegación (`docs/PLAN-APP.md`, sección 2)."""
import streamlit as st

from src import recarga

recarga.reload_if_changed()  # tras un push a `main`, el código y los datos nuevos sin reiniciar (`src/recarga.py`)

# Después de la recarga y no arriba: importado antes, `ui` sería el módulo de antes del push, sin lo que el push
# añade (`tests/test_actualizacion.py`).
from src import ui  # noqa: E402

st.set_page_config(page_title="Vivienda en España", page_icon=":material/home:", layout="wide")

# Estilo de toda la app (revisión del 2026-11-09). Streamlit no da una opción para nada de esto, y las reglas usan
# nombres internos de Streamlit y de Plotly: al subir de versión hay que volver a mirarlas (`tests/test_estilo_app.py`
# dice qué tiene que seguir cumpliéndose). Con solo un bloque de estilo, `st.html` no ocupa sitio en la página.
STYLE = """
<style>
/* X2: en una pantalla táctil la barra de Plotly no se esconde sola y tapa leyendas, títulos y notas. */
@media (hover: none) {
  .js-plotly-plot .modebar { display: none !important; }
}
/* X6: pies y avisos con el gris de los ejes de los gráficos, `MUTED` (5,4:1 sobre blanco; por defecto, 4,0:1). */
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p { color: #5F6B7A !important; opacity: 1 !important; }
/* X8: tope de ancho. En una pantalla de 1920 px las líneas pasaban de 190 caracteres. */
[data-testid="stMainBlockContainer"] { max-width: 1280px; margin-left: auto; margin-right: auto; }
[data-testid="stMarkdownContainer"] > p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stCaptionContainer"] > p { max-width: 95ch; }
</style>
"""
st.html(STYLE)

PAGES = [
    st.Page("views/portada.py", title="Portada", icon=":material/home:", url_path="portada", default=True),
    st.Page("views/situacion.py", title="1. Situación", icon=":material/monitoring:", url_path="situacion"),
    st.Page("views/causas.py", title="2. Causas", icon=":material/account_tree:", url_path="causas"),
    st.Page("views/proyecciones.py", title="3. Proyecciones", icon=":material/trending_up:", url_path="proyecciones"),
    st.Page("views/conclusiones.py", title="4. Conclusiones", icon=":material/fact_check:", url_path="conclusiones"),
    st.Page("views/fuentes.py", title="5. Fuentes y método", icon=":material/source:", url_path="fuentes"),
]

st.navigation(PAGES).run()

# X7: quien llega desde un enlace «Ver SIT-09» baja hasta ese gráfico. Va al final, como el idioma: su elemento no
# pinta nada.
ui.scroll_to_chart()

# X9: Streamlit declara la página en inglés (`<html lang="en">`), y un lector de pantalla la leería con esa voz. Va
# al final para que el hueco de este elemento, que no pinta nada, quede bajo la página y no sobre el título.
st.html("<script>document.documentElement.lang = 'es';</script>", unsafe_allow_javascript=True)
