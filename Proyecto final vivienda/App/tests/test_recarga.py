"""Prueba `src/recarga.py`: la app en marcha toma el código y los datos de un push a `main` sin reiniciarse.

El fallo de Situación del 2026-10-28 se reproduce con un paquete de juguete en una carpeta temporal, con una copia de
`src/recarga.py`: el módulo de antes del push sigue en memoria, el push le añade un nombre y trae un módulo nuevo que lo
usa, y el import falla con el mismo `AttributeError` hasta que `reload_if_changed()` quita los módulos viejos. Los
módulos de `src` que usan los demás tests no se tocan.
"""
import importlib
import os
import shutil
import sys
from pathlib import Path
from types import ModuleType

import pytest
import streamlit as st

from src import recarga

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
TOY = "juguete_recarga"  # el paquete de juguete, en el lugar de `src`
MOMENT = 1_800_000_000  # una fecha de modificación fija (2027-01-15), para no depender del reloj


def _write(path: Path, text: str, step: int) -> None:
    """Escribe un fichero con fecha de modificación `MOMENT + step` segundos: cada paso de la prueba, una fecha."""
    path.write_text(text, encoding="utf-8")
    os.utime(path, (MOMENT + step, MOMENT + step))


@pytest.fixture
def toy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, list[bool]]:
    """Un repositorio en pequeño: el paquete `TOY` con `recarga.py` e `indicadores.py`, y `data/processed/r14.csv`.
    Devuelve la carpeta del paquete y la lista de llamadas a `st.cache_data.clear()`, que no vacía la caché de verdad."""
    package = tmp_path / TOY
    package.mkdir()
    shutil.copy(ROOT / "src" / "recarga.py", package / "recarga.py")
    _write(package / "indicadores.py", 'D08_PERSONS = "Personas"\n', 0)
    (tmp_path / "data" / "processed").mkdir(parents=True)
    _write(tmp_path / "data" / "processed" / "r14.csv", "valor\n1\n", 0)
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    cleared: list[bool] = []
    monkeypatch.setattr(st.cache_data, "clear", lambda: cleared.append(True))
    yield package, cleared
    recarga.drop_modules(TOY)


def test_a_push_under_the_running_app_reloads_the_old_modules(toy: tuple[Path, list[bool]]) -> None:
    """El caso de Situación tras el PR #9: `propiedad`, nuevo, importa `indicadores`, que sigue en memoria sin
    `R14_PERSONS`. En la siguiente ejecución, `reload_if_changed()` lo quita y todo se importa del disco."""
    package, cleared = toy
    guard = importlib.import_module(f"{TOY}.recarga")  # lo primero que hace `app.py`
    importlib.import_module(f"{TOY}.indicadores")  # una página carga el módulo de antes del push
    _write(package / "indicadores.py", 'D08_PERSONS = "Personas"\nR14_PERSONS = "Persona física"\n', 1)
    _write(package / "propiedad.py", f"from {TOY} import indicadores as ind\n\nTYPE = ind.R14_PERSONS\n", 1)
    importlib.invalidate_caches()
    with pytest.raises(AttributeError, match="has no attribute 'R14_PERSONS'"):  # sin recargar: el fallo
        importlib.import_module(f"{TOY}.propiedad")

    assert guard.reload_if_changed()
    assert importlib.import_module(f"{TOY}.propiedad").TYPE == "Persona física"
    assert cleared == [True]
    assert not sys.modules[f"{TOY}.recarga"].reload_if_changed()  # el módulo nuevo parte de lo que hay en el disco


def test_without_a_push_nothing_is_reloaded(toy: tuple[Path, list[bool]]) -> None:
    _, cleared = toy
    guard = importlib.import_module(f"{TOY}.recarga")
    loaded = importlib.import_module(f"{TOY}.indicadores")
    assert not guard.reload_if_changed()
    assert sys.modules[f"{TOY}.indicadores"] is loaded
    assert cleared == []


def test_new_data_empty_the_data_cache(toy: tuple[Path, list[bool]]) -> None:
    """Un push de `datos.yml` solo cambia `data/processed/`; aquí, con el mismo tamaño: basta la fecha."""
    package, cleared = toy
    guard = importlib.import_module(f"{TOY}.recarga")
    _write(package.parent / "data" / "processed" / "r14.csv", "valor\n2\n", 1)
    assert guard.reload_if_changed()
    assert cleared == [True]


def test_only_the_code_and_the_processed_data_count(toy: tuple[Path, list[bool]]) -> None:
    """Las páginas de `views/` las vuelve a leer Streamlit; los `.pyc` y la documentación no cambian la app."""
    package, cleared = toy
    guard = importlib.import_module(f"{TOY}.recarga")
    assert [path for path, _, _ in guard.fingerprint()] == [
        "data/processed/r14.csv", f"{TOY}/indicadores.py", f"{TOY}/recarga.py"]
    (package / "__pycache__").mkdir()
    _write(package / "__pycache__" / "indicadores.cpython-313.pyc", "x", 1)
    _write(package.parent / "progress.md", "x", 1)
    assert not guard.reload_if_changed()
    assert cleared == []


def test_the_app_watches_its_code_and_data() -> None:
    paths = {path for path, _, _ in recarga.fingerprint()}
    assert {"src/data/indicadores.py", "src/charts/propiedad.py", "data/processed/r14.csv",
            "data/processed/metadatos.json"} <= paths


def test_drop_modules_keeps_other_packages(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("pkgx", "pkgx.a", "pkgx.a.b", "pkgx_otro", "pkgxa"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    recarga.drop_modules("pkgx")
    assert {"pkgx", "pkgx.a", "pkgx.a.b"}.isdisjoint(sys.modules)
    assert {"pkgx_otro", "pkgxa"} <= set(sys.modules)


def test_the_app_reloads_before_running_the_page() -> None:
    source = APP.read_text(encoding="utf-8")
    assert source.index("recarga.reload_if_changed()") < source.index("st.navigation(PAGES).run()")


# --- Hallazgo A2 de la auditoría del 2026-10-28 ------------------------------------------------------------------
# Cuando un push cambia un `.py`, el vigilante de ficheros de una sesión abierta quita de memoria todos los módulos
# vigilados, `recarga` incluido, al empezar su siguiente ejecución (`flush_pending_evictions` en
# `streamlit/watcher/local_sources_watcher.py`), y `app.py` lo vuelve a importar del disco nuevo.

def test_the_reference_survives_streamlit_dropping_the_watched_modules(toy: tuple[Path, list[bool]]) -> None:
    """Un push con código y datos, y una sesión abierta que se ejecuta antes que nadie: la referencia sigue siendo la
    de antes del push, así que la caché de datos se vacía. Con la referencia en el propio módulo, no se vaciaba."""
    package, cleared = toy
    importlib.import_module(f"{TOY}.recarga")
    importlib.import_module(f"{TOY}.indicadores")
    _write(package / "indicadores.py", 'D08_PERSONS = "Personas"\nR14_PERSONS = "Persona física"\n', 1)
    _write(package.parent / "data" / "processed" / "r14.csv", "valor\n2\n", 1)
    recarga.drop_modules(TOY)  # lo que hace el vigilante de Streamlit con los módulos vigilados
    assert recarga.HOLDER in sys.modules
    guard = importlib.import_module(f"{TOY}.recarga")  # `app.py` lo vuelve a importar del disco
    assert guard.reload_if_changed()
    assert cleared == [True]
    assert not sys.modules[f"{TOY}.recarga"].reload_if_changed()


def test_streamlit_does_not_watch_the_reference() -> None:
    """El vigilante solo quita de memoria los módulos con un fichero de la app; el de la referencia no tiene."""
    from streamlit.watcher.local_sources_watcher import get_module_paths

    assert get_module_paths(sys.modules[recarga.HOLDER]) == set()
    assert recarga.HOLDER != recarga.PACKAGE and not recarga.HOLDER.startswith(f"{recarga.PACKAGE}.")


def test_each_app_folder_keeps_its_own_reference(toy: tuple[Path, list[bool]]) -> None:
    """La app de verdad y el paquete de juguete de estos tests guardan su referencia por separado."""
    package, _ = toy
    guard = importlib.import_module(f"{TOY}.recarga")
    assert recarga.loaded()[str(recarga.ROOT)] != guard.loaded()[str(package.parent)]
    assert recarga.loaded() is guard.loaded()
