"""El estilo y los gestos de toda la app (revisión del 2026-11-09: X1, X2, X6, X8 y X9).

Sin navegador: se mira lo que la app manda a la página (las figuras, la configuración de Plotly, el bloque de estilo, el
idioma y el título de cada página) y que los nombres internos de Streamlit y de Plotly de los que dependen el estilo y
los textos de la barra siguen en la versión instalada. Si un test de nombres falla al subir de versión, hay que abrir
la app en un móvil y revisar `STYLE` en `app.py` y `LOCALE` en `src/charts/estilo.py`.
"""
import json
import re
import tomllib
from functools import lru_cache
from pathlib import Path

import plotly.graph_objects as go
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import ui
from src.charts import estilo
from tests.graficos import needs_data

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
BUNDLE = Path(st.__file__).parent / "static" / "static" / "js"  # el JavaScript que Streamlit sirve al navegador
PAGES = {  # fichero de `views/` y título que `page_header()` lleva a la pestaña del navegador
    "portada.py": "Vivienda en España",
    "situacion.py": "Situación · Vivienda en España",
    "causas.py": "Causas · Vivienda en España",
    "proyecciones.py": "Proyecciones · Vivienda en España",
    "conclusiones.py": "Conclusiones · Vivienda en España",
    "fuentes.py": "Fuentes y método · Vivienda en España",
}
WITH_SECTIONS = ("situacion.py", "causas.py", "proyecciones.py")  # las páginas con pestañas de gráficos
THEME = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
# Opción del tema que da el color del texto de una etiqueta, y el fondo que Streamlit 1.66 le pone: su propio gris o
# naranja al 10 % sobre el fondo de la app (medido en el navegador).
BADGES = {"grayTextColor": ("#31333F", 0.1), "orangeTextColor": ("#FFA421", 0.1)}
AA = 4.5  # contraste mínimo de WCAG 2, nivel AA, para texto de tamaño normal


def _open(page: str, section: str | None = None) -> AppTest:
    """Una página, con una pestaña abierta si se dice (como `?seccion=` en la URL)."""
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.switch_page(f"views/{page}")
    if section is not None:
        at.session_state["seccion"] = section
    return at.run()


def _style(at: AppTest) -> str:
    """El bloque de estilo que `app.py` manda con cada página."""
    blocks = [html.proto.body for html in at.html if "<style>" in html.proto.body]
    assert len(blocks) == 1
    return blocks[0]


@lru_cache(maxsize=1)
def _bundle() -> str:
    files = sorted(BUNDLE.glob("*.js"))
    assert files, BUNDLE
    return "\n".join(path.read_text(encoding="utf-8", errors="ignore") for path in files)


Rgb = tuple[float, float, float]


def _rgb(colour: str) -> Rgb:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def _over(colour: str, alpha: float, base: Rgb) -> Rgb:
    """Un color translúcido pintado sobre un fondo opaco, con canales enteros, como lo da la pantalla."""
    red, green, blue = (round(alpha * top + (1 - alpha) * bottom) for top, bottom in zip(_rgb(colour), base))
    return red, green, blue


def _luminance(colour: Rgb) -> float:
    """Luminancia relativa de WCAG 2."""
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (v / 255 for v in colour))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(text: Rgb, background: Rgb) -> float:
    """Contraste de WCAG 2 entre un texto y su fondo: de 1 a 21."""
    light, dark = sorted((_luminance(text), _luminance(background)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


# --- X1: el dedo sobre un gráfico desplaza la página -----------------------------------------------

def test_no_drag_turns_dragging_off_and_returns_the_figure() -> None:
    fig = go.Figure(layout={"dragmode": "zoom"})
    assert estilo.no_drag(fig) is fig and fig.layout.dragmode is False
    assert estilo.no_drag(go.Figure()).layout.dragmode is False  # Plotly amplía al arrastrar si no se dice nada


@needs_data
@pytest.mark.parametrize("page", WITH_SECTIONS)
def test_every_figure_of_every_section_is_drawn_without_drag(page: str) -> None:
    """Todas las figuras pasan por `ui._plot()`, que les quita el arrastre: también las de ejes fijos, que no amplían
    pero se quedaban con el gesto."""
    sections = [tab.label for tab in _open(page).tabs]
    assert len(sections) >= 3, sections  # Proyecciones tiene 3 desde T16c (aprobado por el usuario, 2026-12-14)
    for section in sections:
        at = _open(page, section)
        assert not at.exception, section
        figures = [json.loads(chart.proto.spec) for chart in at.get("plotly_chart")]
        assert figures, section
        assert all(figure["layout"].get("dragmode") is False for figure in figures), section


# --- X2: la barra de Plotly ------------------------------------------------------------------------

def test_toolbar_keeps_download_zoom_and_reset_in_spanish() -> None:
    config = estilo.plotly_config("SIT-01")
    removed = set(config["modeBarButtonsToRemove"])
    assert {"select2d", "lasso2d", "autoScale2d", "pan2d", "zoomIn2d", "zoomOut2d"} <= removed
    assert not {"toImage", "zoom2d", "resetScale2d"} & removed  # descarga, zoom con el botón y vuelta a la vista completa
    words = config["locales"]["es"]["dictionary"]
    assert {"Download plot as a PNG", "Zoom", "Reset axes"} <= set(words)
    assert all(text and text != key for key, text in words.items())


def test_toolbar_words_are_still_the_ones_plotly_uses() -> None:
    """Plotly busca cada texto por su versión en inglés: si la cambia, la traducción deja de salir sin dar error."""
    for key in estilo.LOCALE["es"]["dictionary"]:
        assert re.search(f"[`\"']{re.escape(key)}[`\"']", _bundle()), key


def test_style_hides_the_toolbar_on_touch_screens() -> None:
    style = _style(_open("portada.py"))
    rule = re.search(r"@media \(hover: none\) \{(.*?)\}\s*\}", style, re.S)
    assert rule and ".js-plotly-plot .modebar" in rule[1] and "display: none" in rule[1]


# --- X6 y X8: contraste de los pies y tope de ancho ------------------------------------------------

def test_style_gives_captions_the_axis_grey_and_caps_the_width() -> None:
    style = _style(_open("portada.py"))
    captions = re.search(r'\[data-testid="stCaptionContainer"\] p \{([^}]*)\}', style)
    assert captions and f"color: {estilo.MUTED}" in captions[1] and "opacity: 1" in captions[1]
    assert re.search(r'\[data-testid="stMainBlockContainer"\] \{[^}]*max-width: \d+px', style)  # el contenido
    assert re.search(r'\[data-testid="stMarkdownContainer"\] > p,[^{]*\{ max-width: \d+ch; \}', style)  # los párrafos


def test_contrast_gives_the_figures_measured_in_the_browser() -> None:
    """Las etiquetas de Streamlit antes del arreglo, como las midió axe-core: 3,44:1 la gris y 3,19:1 la naranja."""
    white = _rgb(THEME["backgroundColor"])
    grey_badge, orange_badge = (_over(colour, alpha, white) for colour, alpha in BADGES.values())
    assert round(_contrast(_over("#31333F", 0.6, grey_badge), grey_badge), 2) == 3.44  # el texto iba al 60 %
    assert round(_contrast(_rgb("#E2660C"), orange_badge), 2) == 3.19
    assert round(_contrast(_rgb("#000000"), white), 1) == 21.0


@pytest.mark.parametrize("option", BADGES)
def test_theme_gives_badge_texts_the_minimum_contrast(option: str) -> None:
    """La variación de las cifras de la portada (gris) y la etiqueta «Cruce» de Conclusiones (naranja)."""
    colour, alpha = BADGES[option]
    assert _contrast(_rgb(THEME[option]), _over(colour, alpha, _rgb(THEME["backgroundColor"]))) >= AA


def test_captions_and_grey_badges_use_the_axis_grey() -> None:
    assert THEME["grayTextColor"] == estilo.MUTED
    assert _contrast(_rgb(estilo.MUTED), _rgb(THEME["backgroundColor"])) >= AA


def test_style_names_are_still_the_ones_streamlit_and_plotly_use() -> None:
    """El estilo se agarra a nombres internos: si una versión nueva los cambia, deja de aplicarse sin dar error."""
    style = _style(_open("portada.py"))
    names = set(re.findall(r'data-testid="(\w+)"', style)) | set(re.findall(r"\.([a-z][\w-]+) ", style))
    assert {"stCaptionContainer", "js-plotly-plot", "modebar"} <= names
    for name in sorted(names):
        assert name in _bundle(), name


# --- X9: idioma y título de cada página -------------------------------------------------------------

def test_app_declares_spanish_once_per_run() -> None:
    at = _open("portada.py")
    scripts = [html.proto for html in at.html if "<script>" in html.proto.body]
    assert len(scripts) == 1 and scripts[0].unsafe_allow_javascript
    assert "document.documentElement.lang = 'es'" in scripts[0].body


@pytest.mark.parametrize("page", PAGES)
def test_every_page_has_its_own_browser_title(page: str, monkeypatch: pytest.MonkeyPatch) -> None:
    titles: list[str] = []
    real = st.set_page_config

    def record(*args: object, **kwargs: object) -> None:
        if kwargs.get("page_title"):
            titles.append(str(kwargs["page_title"]))
        real(*args, **kwargs)

    monkeypatch.setattr(st, "set_page_config", record)
    at = _open(page)
    assert not at.exception
    assert titles[-1] == PAGES[page]  # la última llamada de la ejecución es la que manda
    if page != "portada.py":
        assert titles[-2] == ui.APP_TITLE  # antes, `app.py` vuelve a poner el nombre de la app
