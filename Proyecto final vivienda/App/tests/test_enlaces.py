"""Los enlaces a un gráfico bajan hasta él (revisión del 2026-11-09, X7).

Sin navegador: se mira lo que la app manda a la página. El enlace lleva la pestaña y el gráfico en la URL
(`?seccion=Alquiler&grafico=sit-09`), el título del gráfico lleva su ID de ancla y la página manda, una vez por
visita, el código que baja hasta él. Que la página baja de verdad se mira con un navegador en
`tests_navegador/test_movil.py`. Los enlaces de la portada y de Conclusiones, uno a uno, están en sus tests.
"""
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import ui
from tests.graficos import needs_data

APP = Path(__file__).resolve().parents[1] / "app.py"
BUNDLE = Path(st.__file__).parent / "static" / "static" / "js"  # el JavaScript que Streamlit sirve al navegador
CHART, PAGE, TAB = "sit-09", "situacion", "Alquiler"  # un gráfico enlazado, con su página y su pestaña
NOT_A_CHART = ("SIT-09", "Sit-09", "sit-99", "sit-09 ", "", "portada", '";alert(1)//', "</script><script>alert(1)")


def _page() -> None:
    """Una página mínima: solo la llamada que `app.py` hace al final de cada una."""
    from src import ui

    ui.scroll_to_chart()


def _heading() -> None:
    from src import ui

    ui.chart_header("SIT-09", "¿Cuánto ha subido el alquiler?")


def _visit(value: str | None = None) -> AppTest:
    at = AppTest.from_function(_page, default_timeout=30)
    if value is not None:
        at.query_params[ui.CHART_PARAM] = value
    return at.run()


def _scripts(at: AppTest) -> list[Any]:
    assert not at.exception
    return [html.proto for html in at.html if "<script>" in html.proto.body]


@lru_cache(maxsize=1)
def _bundle() -> str:
    files = sorted(BUNDLE.glob("*.js"))
    assert files, BUNDLE
    return "\n".join(path.read_text(encoding="utf-8", errors="ignore") for path in files)


def test_page_opened_without_a_chart_sends_nothing() -> None:
    at = _visit()
    assert not _scripts(at) and len(at.html) == 0
    assert ui.SCROLLED not in at.session_state


def test_page_opened_from_a_link_scrolls_to_its_chart() -> None:
    scripts = _scripts(_visit(CHART))
    assert len(scripts) == 1 and scripts[0].unsafe_allow_javascript
    assert f'const id = "{CHART}";' in scripts[0].body and "ANCLA" not in scripts[0].body
    assert "document.getElementById(id)" in scripts[0].body and ".scrollIntoView()" in scripts[0].body


def test_page_scrolls_once_and_not_again_when_the_reader_moves_a_control() -> None:
    at = _visit(CHART)
    assert len(_scripts(at)) == 1
    assert not _scripts(at.run()) and not _scripts(at.run())  # el parámetro sigue en la URL
    assert at.query_params[ui.CHART_PARAM] == CHART


def test_page_scrolls_again_on_a_new_visit_and_for_another_chart() -> None:
    at = _visit(CHART)
    at.query_params[ui.CHART_PARAM] = "sit-13"  # otro enlace, a otro gráfico de la página
    assert 'const id = "sit-13";' in _scripts(at.run())[0].body
    del at.query_params[ui.CHART_PARAM]  # una página sin el parámetro: la sesión olvida el gráfico
    assert not _scripts(at.run()) and ui.SCROLLED not in at.session_state
    at.query_params[ui.CHART_PARAM] = "sit-13"
    assert len(_scripts(at.run())) == 1


@pytest.mark.parametrize("chart_id", sorted(ui.CHART_TABS))
def test_every_linked_chart_has_its_scroll(chart_id: str) -> None:
    scripts = _scripts(_visit(chart_id.lower()))
    assert len(scripts) == 1 and f'const id = "{chart_id.lower()}";' in scripts[0].body


@pytest.mark.parametrize("value", NOT_A_CHART)
def test_only_known_charts_reach_the_page(value: str) -> None:
    """Lo que llega en la URL no se escribe en la página: solo elige entre los ID de `CHART_TABS`."""
    at = _visit(value)
    assert len(at.html) == 0 and ui.SCROLLED not in at.session_state


def test_chart_heading_carries_the_anchor_of_its_link() -> None:
    at = AppTest.from_function(_heading, default_timeout=30).run()
    assert not at.exception
    assert [(header.value, header.anchor) for header in at.subheader] == [("¿Cuánto ha subido el alquiler?", CHART)]
    assert at.caption[0].value == "SIT-09"


def test_script_gives_way_to_the_reader_and_ends() -> None:
    """Se recoloca mientras la página crece, pero lo deja si el lector toca algo, y siempre termina."""
    events = re.search(r"const events = \[(.+?)\];", ui.SCROLL)
    assert events and re.findall(r'"(\w+)"', events.group(1)) == ["wheel", "touchstart", "keydown", "mousedown"]
    assert "events.forEach((type) => window.addEventListener(type, stop," in ui.SCROLL
    assert "if (stopped || Date.now() - start > 10000) return stop();" in ui.SCROLL
    assert "if (still >= 15) return stop();" in ui.SCROLL
    assert ui.SCROLL.count("setTimeout(") == 1 and "setInterval" not in ui.SCROLL


def test_names_the_script_relies_on_are_still_the_ones_streamlit_uses() -> None:
    """Como el estilo (`tests/test_estilo_app.py`): si una versión nueva cambia el nombre del bloque que se desplaza,
    el código usa el de la página y hay que volver a mirar en un móvil dónde queda el gráfico."""
    names = re.findall(r'data-testid="(\w+)"', ui.SCROLL)
    assert names == ["stMain"]
    for name in names:
        assert re.search(f"[`\"']{name}[`\"']", _bundle()), name


# --- Con datos: la app entera -------------------------------------------------------------------------

def _open(chart: str | None) -> AppTest:
    """La app en la página y la pestaña del gráfico, como la deja un enlace de la portada."""
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.switch_page(f"views/{PAGE}.py")
    at.session_state["seccion"] = TAB
    if chart is not None:
        at.query_params[ui.CHART_PARAM] = chart
    return at.run()


@needs_data
def test_app_scrolls_to_the_chart_of_the_link_at_the_end_of_the_page() -> None:
    at = _open(CHART)
    assert CHART in [header.anchor for header in at.subheader]  # el título al que baja está en la pestaña
    scripts = _scripts(at)
    assert [f'const id = "{CHART}";' in script.body for script in scripts] == [True, False]  # antes que el idioma
    assert "document.documentElement.lang" in scripts[1].body
    assert len(_scripts(at.run())) == 1  # al mover un control solo queda el del idioma


@needs_data
def test_app_sends_no_scroll_without_the_link() -> None:
    scripts = _scripts(_open(None))
    assert len(scripts) == 1 and "getElementById" not in scripts[0].body
