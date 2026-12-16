"""La app en un móvil emulado, con un navegador de verdad (revisión completa del 2026-11-09, N11).

`tests/test_estilo_app.py` mira lo que la app manda a la página. Esto comprueba lo que pasa después, en el navegador,
con lo que T13a arregló (X1, X2, X6 y X9): el dedo sobre un gráfico desplaza la página y no amplía el gráfico, la barra
de Plotly no se ve en una pantalla táctil, la página dice que está en español, cada página tiene su título y los pies
van en el gris de los ejes. Una versión nueva de Streamlit o de Plotly puede romperlo sin que falle ningún otro test:
el estilo se agarra a nombres internos, y el gesto depende de cómo Plotly trate el arrastre. Y lo que arregló T13g
(X7): un enlace a un gráfico abre su pestaña y baja hasta él.

No está en `tests/`: `python -m pytest -q` no lo recoge, y la suite de siempre no necesita navegador. Corre en el flujo
`.github/workflows/navegador.yml`. Para lanzarlo a mano:

    pip install -r requirements-navegador.txt
    python -m playwright install chromium
    python -m pytest -q tests_navegador

Arranca la app en un puerto libre; con `NAVEGADOR_URL` usa una que ya esté abierta. `NAVEGADOR_CHROMIUM` da la ruta de
otro Chromium, si no se quiere el que instala Playwright.
"""
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import quote, urlsplit

import pytest
from playwright.sync_api import Browser, CDPSession, Page, sync_playwright

from src import ui
from src.charts import estilo

ROOT = Path(__file__).resolve().parents[1]
PHONE = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True, "locale": "es-ES"}
DESKTOP = {"viewport": {"width": 1280, "height": 800}, "locale": "es-ES"}
WITH_TABS = ("situacion", "causas", "proyecciones")  # las páginas con pestañas de gráficos
TITLES = {  # dirección de cada página y título que lleva a la pestaña del navegador
    "": ui.APP_TITLE,
    "situacion": f"Situación · {ui.APP_TITLE}",
    "causas": f"Causas · {ui.APP_TITLE}",
    "proyecciones": f"Proyecciones · {ui.APP_TITLE}",
    "conclusiones": f"Conclusiones · {ui.APP_TITLE}",
    "fuentes": f"Fuentes y método · {ui.APP_TITLE}",
}
START, LOAD = 90.0, 90.0  # segundos que se espera a que arranque la app y a que cargue una página
MIN_SCROLL = 50  # píxeles que tiene que bajar o subir la página con un gesto de 200 o más; sin el arreglo, 0
# Página de salida, texto del enlace y gráfico al que lleva: uno de la portada y uno de Conclusiones, los dos a una
# pestaña que no es la primera y a un gráfico que no es el primero de su pestaña.
LINKS = (("", "Ver SIT-09", "SIT-09"), ("conclusiones", "SIT-15", "SIT-15"))
CHART_TOP, CHART_MARGIN = 108, 10  # píxeles de la pantalla a los que queda el título del gráfico, y lo que se tolera

# Cuántas figuras hay, si el guion de Streamlit ha terminado, no quedan huecos de carga y están todas dibujadas; si
# no, −1.
DRAWN = """() => {
  const app = document.querySelector('.stApp');
  const charts = [...document.querySelectorAll('[data-testid="stPlotlyChart"]')];
  const done = app && app.getAttribute('data-test-script-state') === 'notRunning'
    && document.querySelectorAll('[data-testid="stSkeleton"]').length === 0
    && charts.every((chart) => chart.querySelector('.main-svg'));
  return done ? charts.length : -1;
}"""

# Lleva una figura al centro de la pantalla.
CENTRE = """(index) => {
  document.querySelectorAll('[data-testid="stPlotlyChart"]')[index].scrollIntoView({ block: 'center' });
}"""

# Dónde poner el dedo (la zona de arrastre de Plotly, o la figura si no la hay, recortada a la pantalla), cuánto ha
# bajado la página (la suma de todo lo que se desplaza por encima de la figura) y los rangos de sus ejes.
FIGURE = """(index) => {
  const chart = document.querySelectorAll('[data-testid="stPlotlyChart"]')[index];
  const layout = chart.querySelector('.js-plotly-plot')._fullLayout;
  const box = (chart.querySelector('.nsewdrag') || chart).getBoundingClientRect();
  let scrolled = window.scrollY;
  for (let node = chart.parentElement; node; node = node.parentElement) scrolled += node.scrollTop;
  const axes = Object.keys(layout).filter((key) => /^[xy]axis\\d*$/.test(key));
  return { x: box.x + box.width / 2, top: Math.max(box.y, 0), bottom: Math.min(box.y + box.height, window.innerHeight),
           scrolled: Math.round(scrolled), dragmode: String(layout.dragmode),
           ranges: axes.map((key) => (layout[key].range || []).join('~')).join('|') };
}"""

# Dónde queda en la pantalla el título de un gráfico, cuánto ha bajado la página y qué pestaña está abierta.
HEADING = """(id) => {
  const heading = document.getElementById(id);
  if (!heading) return null;
  let scrolled = window.scrollY;
  for (let node = heading.parentElement; node; node = node.parentElement) scrolled += node.scrollTop;
  const tab = document.querySelector('[role="tab"][aria-selected="true"]');
  return { top: Math.round(heading.getBoundingClientRect().top), scrolled: Math.round(scrolled),
           tab: tab ? tab.textContent.trim() : null };
}"""

# El estilo de la barra de Plotly de cada figura.
TOOLBARS = """() => {
  return [...document.querySelectorAll('.js-plotly-plot .modebar')].map((bar) => getComputedStyle(bar).display);
}"""

# El color y la opacidad de cada pie y de cada aviso.
CAPTIONS = """() => [...document.querySelectorAll('[data-testid="stCaptionContainer"] p')].map((text) => {
  const style = getComputedStyle(text);
  return `${style.color} ${style.opacity}`;
})"""


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_the_app(url: str, process: subprocess.Popen, log: Path) -> None:
    """Espera a que la app conteste. Si se para o no contesta a tiempo, falla con lo que haya escrito."""
    deadline = time.monotonic() + START
    while time.monotonic() < deadline:
        if process.poll() is not None:
            break
        try:
            with urllib.request.urlopen(f"{url}/_stcore/health", timeout=2) as answer:
                if answer.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(0.5)
    raise RuntimeError(f"La app no arrancó en {url}:\n{log.read_text(encoding='utf-8', errors='replace')[-2000:]}")


@pytest.fixture(scope="session")
def app_url() -> Iterator[str]:
    """La dirección de la app: la de `NAVEGADOR_URL` o una que se arranca aquí y se para al acabar."""
    given = os.environ.get("NAVEGADOR_URL")
    if given:
        yield given.rstrip("/")
        return
    url = f"http://127.0.0.1:{_free_port()}"
    with tempfile.TemporaryDirectory() as folder:
        log = Path(folder) / "app.log"
        with log.open("w", encoding="utf-8") as output:
            process = subprocess.Popen(
                [sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", url.rsplit(":", 1)[1],
                 "--server.address", "127.0.0.1", "--server.headless", "true", "--browser.gatherUsageStats", "false"],
                cwd=ROOT, stdout=output, stderr=subprocess.STDOUT)
            try:
                _wait_for_the_app(url, process, log)
                yield url
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(executable_path=os.environ.get("NAVEGADOR_CHROMIUM") or None)
        yield chromium
        chromium.close()


@pytest.fixture()
def phone(browser: Browser) -> Iterator[Page]:
    """Una pestaña del navegador con la pantalla, el tacto y la ausencia de ratón de un móvil."""
    context = browser.new_context(**PHONE)
    yield context.new_page()
    context.close()


def _settle(page: Page) -> int:
    """Espera a que la página termine de dibujarse (lo mismo en tres lecturas seguidas) y da su número de figuras."""
    deadline = time.monotonic() + LOAD
    last, same = -2, 0
    while time.monotonic() < deadline:
        try:
            state = int(page.evaluate(DRAWN))
        except Exception:  # la página navega mientras se pregunta: se vuelve a preguntar
            state = -1
        same = same + 1 if state == last and state >= 0 else 0
        if same >= 3:
            return state
        last = state
        page.wait_for_timeout(300)
    raise AssertionError(f"La página no terminó de cargar en {LOAD:.0f} s: {page.url}")


def _open(page: Page, url: str) -> int:
    page.goto(url, wait_until="domcontentloaded")
    return _settle(page)


def _swipe(page: Page, touch: CDPSession, x: float, y: float, distance: float) -> None:
    """Un dedo que se apoya en (x, y), se mueve `distance` píxeles hacia abajo (hacia arriba si es negativo) y se
    levanta: eventos táctiles de verdad, los que recibe la página en un móvil."""
    touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for step in range(1, 13):
        touch.send("Input.dispatchTouchEvent",
                   {"type": "touchMove", "touchPoints": [{"x": x, "y": y + distance * step / 12}]})
        page.wait_for_timeout(16)
    touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(800)


def _finger_over(page: Page, touch: CDPSession, index: int) -> tuple[int, bool, str]:
    """Desliza el dedo sobre una figura. Da cuánto se ha movido la página, si los ejes han cambiado y su `dragmode`."""
    page.evaluate(CENTRE, index)
    page.wait_for_timeout(450)
    before = page.evaluate(FIGURE, index)
    start = min(before["bottom"] - 20, 700)
    _swipe(page, touch, before["x"], start, -min(300, start - max(before["top"], 60) + 200))  # hacia arriba
    after = page.evaluate(FIGURE, index)
    if after["scrolled"] == before["scrolled"]:  # al final de la página no se puede bajar más: se prueba a subir
        _swipe(page, touch, before["x"], max(before["top"] + 20, 200), 300)
        after = page.evaluate(FIGURE, index)
    return abs(after["scrolled"] - before["scrolled"]), after["ranges"] != before["ranges"], before["dragmode"]


def _arrive(page: Page, anchor: str) -> dict:
    """Espera a que la página se quede quieta tras un enlace (se recoloca mientras se pintan los gráficos de arriba) y
    da dónde queda el título del gráfico, cuánto ha bajado la página y la pestaña abierta."""
    _settle(page)
    deadline = time.monotonic() + LOAD
    last, same = None, 0
    while time.monotonic() < deadline:
        place = page.evaluate(HEADING, anchor)
        same = same + 1 if place is not None and place == last else 0
        if same >= 6:  # casi dos segundos igual: el código de la página lo deja al segundo y medio
            return place
        last = place
        page.wait_for_timeout(300)
    raise AssertionError(f"La página no se quedó quieta en el gráfico {anchor} en {LOAD:.0f} s: {last}")


def _rgb(colour: str) -> str:
    """"#5F6B7A" → "rgb(95, 107, 122)", como lo da el navegador."""
    return f"rgb({int(colour[1:3], 16)}, {int(colour[3:5], 16)}, {int(colour[5:7], 16)})"


# --- X1: el dedo sobre un gráfico desplaza la página -----------------------------------------------

@pytest.mark.parametrize("path", WITH_TABS)
def test_a_finger_over_any_chart_scrolls_the_page_and_does_not_zoom(app_url: str, phone: Page, path: str) -> None:
    """Todas las figuras de todas las pestañas de la página, una a una."""
    touch = phone.context.new_cdp_session(phone)
    _open(phone, f"{app_url}/{path}")
    sections = [text.strip() for text in phone.locator('[role="tab"]').all_inner_texts()]
    assert len(sections) >= 3, sections  # Proyecciones tiene 3 desde T16c (aprobado por el usuario, 2026-12-14)
    failures, total = [], 0
    for section in sections:
        figures = _open(phone, f"{app_url}/{path}?seccion={quote(section)}")
        assert figures, section
        for index in range(figures):
            moved, zoomed, dragmode = _finger_over(phone, touch, index)
            total += 1
            if moved < MIN_SCROLL or zoomed:
                failures.append(f"{section}, figura {index + 1}: la página se mueve {moved} px"
                                f"{', y el gráfico cambia de ejes' if zoomed else ''} (dragmode: {dragmode})")
    assert not failures, f"{len(failures)} de {total} figuras:\n" + "\n".join(failures)


# --- X2: la barra de Plotly no se ve en una pantalla táctil ----------------------------------------

def test_the_toolbar_is_hidden_on_a_phone_and_shown_with_a_mouse(app_url: str, browser: Browser, phone: Page) -> None:
    url = f"{app_url}/situacion?seccion={quote('Alquiler')}"
    figures = _open(phone, url)
    on_phone = phone.evaluate(TOOLBARS)
    assert figures and len(on_phone) == figures and set(on_phone) == {"none"}, on_phone
    context = browser.new_context(**DESKTOP)
    try:
        page = context.new_page()
        figures = _open(page, url)
        with_mouse = page.evaluate(TOOLBARS)
        assert len(with_mouse) == figures and "none" not in with_mouse, with_mouse  # la descarga sigue a mano
    finally:
        context.close()


# --- X6 y X9: el gris de los pies, el idioma y el título --------------------------------------------

@pytest.mark.parametrize("path", TITLES)
def test_each_page_is_in_spanish_with_its_title_and_grey_captions(app_url: str, phone: Page, path: str) -> None:
    _open(phone, f"{app_url}/{path}")
    assert phone.evaluate("document.documentElement.lang") == "es"
    assert phone.title() == TITLES[path]
    captions = phone.evaluate(CAPTIONS)
    assert set(captions) <= {f"{_rgb(estilo.MUTED)} 1"}, sorted(set(captions))
    assert captions or path not in WITH_TABS  # cada gráfico lleva su pie; "Fuentes y método" no tiene ninguno


# --- X7: un enlace a un gráfico abre su pestaña y baja hasta él ------------------------------------

@pytest.mark.parametrize(("path", "label", "chart_id"), LINKS)
def test_a_link_to_a_chart_opens_its_tab_and_goes_down_to_it(app_url: str, phone: Page, path: str, label: str,
                                                             chart_id: str) -> None:
    """El título del gráfico queda arriba, bajo la cabecera y con la línea de su ID a la vista. Después la página es
    del lector: si baja con el dedo no vuelve al gráfico, y el botón de volver sale a la página del enlace."""
    page, tab = ui.CHART_TABS[chart_id]
    anchor = chart_id.lower()
    touch = phone.context.new_cdp_session(phone)
    _open(phone, f"{app_url}/{path}")
    phone.get_by_role("link", name=label, exact=True).first.tap()
    phone.wait_for_url(lambda url: f"{ui.CHART_PARAM}={anchor}" in url, timeout=LOAD * 1000)
    place = _arrive(phone, anchor)
    assert urlsplit(phone.url).path.strip("/") == Path(page).stem
    assert place["tab"] == tab, place
    assert abs(place["top"] - CHART_TOP) <= CHART_MARGIN, place
    _swipe(phone, touch, PHONE["viewport"]["width"] / 2, 650, -300)
    phone.wait_for_timeout(2000)
    later = phone.evaluate(HEADING, anchor)
    assert later["scrolled"] - place["scrolled"] >= MIN_SCROLL, (place, later)
    phone.go_back()
    _settle(phone)
    assert urlsplit(phone.url).path.strip("/") == path
