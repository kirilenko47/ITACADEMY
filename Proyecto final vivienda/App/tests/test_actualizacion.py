"""Test de actualización (mejora de la auditoría del 2026-10-28): la versión nueva de la app funciona en el proceso
que ya ejecutó la anterior.

Streamlit Community Cloud trae cada push a `main` a la app en marcha, sin reiniciar Python (`src/recarga.py`). Los
demás tests arrancan la app desde cero, así que no ven un fallo que solo sale al pasar de una versión a la siguiente,
como el `AttributeError` de Situación tras el PR #9. Este test saca de git la versión anterior a una carpeta temporal,
abre con AppTest cada página y cada pestaña, pone encima la versión del disco y las vuelve a abrir en el mismo
proceso. Ese proceso va aparte, para no mezclar sus módulos de `src` ni su caché con los de los demás tests: es este
mismo fichero, ejecutado como programa.

La versión anterior es el commit de `VIVIENDA_ANTERIOR`, que pone `tests.yml` (la base del PR o, en un push a `main`,
el commit de antes del push), o, si no está, `origin/main`: la versión desplegada.
"""
import ast
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Lo que lee la app al ejecutarse. De `data/` solo lee `processed/` (`src/data/loaders.py`, `src/recarga.py`): `raw/`
# no se copia, porque en `datos.yml`, que también pasa esta suite, guarda todos los ficheros descargados.
APP_FILES = ("app.py", ".streamlit", "data/processed", "src", "views")
TABS = "seccion"  # la clave de las pestañas de cada página (`st.tabs(SECTIONS, key="seccion")`)
PREVIOUS = "VIVIENDA_ANTERIOR"


def _git(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=False)


def previous_version() -> str | None:
    """El commit de la versión anterior, o None si no está en git (un clon sin `origin/main`)."""
    name = os.environ.get(PREVIOUS) or "origin/main"
    return _git("rev-parse", "--verify", "--quiet", f"{name}^{{commit}}").stdout.decode().strip() or None


def export(commit: str, folder: Path) -> None:
    """Los ficheros de la app en `commit`, en `folder`."""
    present = set(_git("ls-tree", "--name-only", commit, "--", *APP_FILES).stdout.decode().splitlines())
    archive = _git("archive", "--format=tar", commit, *[name for name in APP_FILES if name in present])
    assert archive.returncode == 0, archive.stderr.decode()
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        tar.extractall(folder, filter="data")


def replace(folder: Path, source: Path) -> None:
    """Pone en `folder` los ficheros de la app de `source`, con la fecha de ahora, como un push; los de la versión
    anterior que ya no están desaparecen."""
    for name in APP_FILES:
        old, new = folder / name, source / name
        if old.is_dir():
            shutil.rmtree(old)
        elif old.exists():
            old.unlink()
        if new.is_dir():
            shutil.copytree(new, old, ignore=shutil.ignore_patterns("__pycache__"), copy_function=shutil.copy)
        elif new.exists():
            shutil.copy(new, old)


def views(folder: Path) -> list[tuple[str, str | None]]:
    """Cada página de la navegación de `app.py` y, si la página tiene pestañas (`SECTIONS`), cada pestaña."""
    found: list[tuple[str, str | None]] = []
    for page in re.findall(r'st\.Page\("(views/\w+\.py)"', (folder / "app.py").read_text(encoding="utf-8")):
        sections: list[str | None] = [None]
        for node in ast.parse((folder / page).read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "SECTIONS" for t in node.targets):
                sections = ast.literal_eval(node.value)
        found += [(page, section) for section in sections]
    return found


def open_every_view(folder: Path) -> dict[str, list[str]]:
    """Abre con AppTest la portada y después cada página y cada pestaña, en el orden de la navegación; da las
    excepciones de cada vista, con las últimas líneas de su traza."""
    from streamlit.testing.v1 import AppTest

    def errors(at: AppTest) -> list[str]:
        return [" | ".join([e.message, *e.stack_trace[-3:]]) for e in at.exception]

    at = AppTest.from_file(str(folder / "app.py"), default_timeout=180).run()
    found = {"app.py": errors(at)}
    for page, section in views(folder):
        at.switch_page(page)
        if section is not None:
            at.session_state[TABS] = section
        found[f"{page} · {section}" if section else page] = errors(at.run())
    return found


def update(folder: Path, source: Path, report: Path) -> None:
    """Lo que hace el proceso aparte: la versión de `folder` y después, en el mismo proceso, la de `source` encima."""
    os.chdir(folder)
    sys.path.insert(0, str(folder))  # como `streamlit run`, que pone delante la carpeta de la app
    before = open_every_view(folder)
    replace(folder, source)
    after = open_every_view(folder)
    report.write_text(json.dumps({"antes": before, "despues": after}, ensure_ascii=False, indent=1), encoding="utf-8")


def test_every_page_and_tab_is_a_view() -> None:
    """La portada, las 14 pestañas de Situación, Causas y Proyecciones, Conclusiones y Fuentes (la pestaña
    «Accesibilidad» de Proyecciones salió en T16c; el usuario aprobó el cambio de este test el 2026-12-14)."""
    found = views(ROOT)
    assert len(found) == 17
    assert ("views/situacion.py", "Propiedad") in found and ("views/fuentes.py", None) in found


def test_the_new_version_runs_where_the_previous_one_ran(tmp_path: Path) -> None:
    commit = previous_version()
    if commit is None:
        if os.environ.get(PREVIOUS):
            pytest.fail(f"{PREVIOUS}={os.environ[PREVIOUS]} no está en git")
        pytest.skip("sin la versión anterior en git: hace falta origin/main o la variable VIVIENDA_ANTERIOR")
    folder, report = tmp_path / "app", tmp_path / "informe.json"
    export(commit, folder)
    env = {name: value for name, value in os.environ.items() if name != "PYTHONPATH"} | {"PYTHONDONTWRITEBYTECODE": "1"}
    run = subprocess.run([sys.executable, __file__, str(folder), str(ROOT), str(report)], capture_output=True, text=True,
                         env=env, timeout=1500, check=False)
    assert run.returncode == 0, run.stderr[-4000:]
    after = json.loads(report.read_text(encoding="utf-8"))["despues"]
    assert len(after) == 1 + len(views(ROOT))  # la portada al arrancar y cada vista de la versión nueva
    assert {view: found for view, found in after.items() if found} == {}, f"de la versión {commit[:7]}"


if __name__ == "__main__":
    update(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
