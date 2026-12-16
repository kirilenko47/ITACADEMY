"""La app en marcha toma el código y los datos de cada push a `main` sin reiniciarse (arreglo del 2026-10-28).

Streamlit Community Cloud trae cada push a `main` a la carpeta de la app sin reiniciar Python. Streamlit vuelve a leer
las páginas de `views/`, pero los módulos de `src/` que ya importó siguen en memoria (solo los quita si una sesión
abierta ve el cambio y vuelve a ejecutarse), y `st.cache_data` sigue dando las tablas de antes. Tras el PR #9,
Situación falló así: la página nueva importó `src/charts/propiedad.py`, que no estaba en memoria, y este encontró el
`src/data/indicadores.py` de antes del PR, sin `R14_PERSONS` (`AttributeError`).

`app.py` llama a `reload_if_changed()` antes de ejecutar la página: si algún fichero de `src/` o de `data/processed/`
cambió desde que se cargaron, quita de memoria los módulos de `src` (la página los vuelve a importar del disco) y vacía
`st.cache_data`, como al reiniciar la app.

La referencia de lo que había en el disco no vive en este módulo (hallazgo A2 de la auditoría del 2026-10-28). Cuando
un push cambia un `.py`, el vigilante de ficheros de una sesión abierta quita de memoria todos los módulos vigilados,
este incluido, al empezar su siguiente ejecución; `app.py` lo importa otra vez, y una referencia tomada al importar
sería ya el disco nuevo: la caché de datos no se vaciaba. Vive en un módulo sin fichero, que el vigilante no ve.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from stat import S_ISREG
from types import ModuleType

import streamlit as st

PACKAGE = __name__.partition(".")[0]  # "src"
ROOT = Path(__file__).resolve().parents[1]  # la raíz del repositorio, con `src/` y `data/`
WATCHED = ((PACKAGE, "*.py"), ("data/processed", "*"))  # carpeta y patrón de los ficheros que carga la app
HOLDER = "recarga_referencia"  # el módulo sin fichero que guarda la referencia

Stamp = tuple[str, int, int]  # ruta desde la raíz, fecha de modificación (ns) y tamaño


def fingerprint(root: Path = ROOT) -> tuple[Stamp, ...]:
    """Ruta, fecha de modificación y tamaño de cada fichero vigilado: cambia en cuanto un push cambia uno."""
    stamps = []
    for folder, pattern in WATCHED:
        for path in (root / folder).rglob(pattern):
            try:
                info = path.stat()
            except OSError:  # borrado mientras llega un push: la siguiente ejecución verá lo que quede
                continue
            if S_ISREG(info.st_mode):
                stamps.append((path.relative_to(root).as_posix(), info.st_mtime_ns, info.st_size))
    return tuple(sorted(stamps))


def loaded() -> dict[str, tuple[Stamp, ...]]:
    """Lo que había en el disco en la última carga, por raíz de la app (los tests usan otras). Vive en `HOLDER`, un
    módulo sin fichero: el vigilante de Streamlit solo quita de memoria los módulos que leyó de un fichero de la app,
    y `drop_modules()` solo los del paquete."""
    holder = sys.modules.setdefault(HOLDER, ModuleType(HOLDER))
    return holder.__dict__.setdefault("stamps", {})


loaded().setdefault(str(ROOT), fingerprint())  # la primera carga del proceso; al reimportarlo sigue la de antes


def drop_modules(package: str = PACKAGE) -> None:
    """Quita de `sys.modules` el paquete y sus módulos: el siguiente `import` los lee otra vez del disco."""
    for name in [name for name in sys.modules if name == package or name.startswith(f"{package}.")]:
        del sys.modules[name]


def reload_if_changed() -> bool:
    """Si el código o los datos cambiaron desde la carga, hace lo mismo que reiniciar la app y devuelve True."""
    now = fingerprint()
    if loaded().get(str(ROOT)) == now:
        return False
    loaded()[str(ROOT)] = now  # la referencia pasa a ser lo que hay ahora en el disco
    drop_modules()
    st.cache_data.clear()
    importlib.invalidate_caches()  # para que `import` encuentre los ficheros que el push añadió
    importlib.import_module(__name__)  # este módulo otra vez, del disco nuevo
    return True
