"""Qué descarga cada ejecución de `datos.yml` (revisión del 2026-11-09, X5).

El paso «Elegir qué se descarga» decide el modo con un guion de shell. Aquí se ejecuta ese mismo guion, sacado del
fichero del flujo, con cada tipo de ejecución: los calendarios, un push y a mano. Sin red y sin tocar `data/raw/`: corre
en una carpeta temporal, con un `python` de pega que da una clave pendiente cuando el guion pregunta qué falta.
"""
import os
import re
import shutil
import subprocess
from itertools import takewhile
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "datos.yml"
STEP = "Elegir qué se descarga"
EVERYTHING = {"modo": "todas", "claves": ""}
MISSING = {"modo": "faltan", "claves": "ine_1"}  # la clave que da el `python` de pega

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="el guion del paso es de bash")


def _crons() -> list[str]:
    """Los calendarios del flujo (`on.schedule`), con el texto que GitHub da en `github.event.schedule`."""
    return re.findall(r'^ +- cron: "([^"]+)"', WORKFLOW.read_text(encoding="utf-8"), re.M)


def _script(step: str) -> str:
    """El guion (`run: |`) de un paso del flujo, sin su sangría."""
    lines = WORKFLOW.read_text(encoding="utf-8").split(f"- name: {step}\n", 1)[1].split("run: |\n", 1)[1].split("\n")
    indent = len(lines[0]) - len(lines[0].lstrip())
    body = takewhile(lambda line: not line.strip() or line.startswith(" " * indent), lines)
    return "\n".join(line[indent:] for line in body)


def _plan(folder: Path, event: str, calendar: str = "", mode: str = "", keys: str = "") -> dict[str, str]:
    """Lo que el paso deja en `GITHUB_OUTPUT` para una ejecución: el modo y las claves."""
    (folder / "data" / "raw").mkdir(parents=True)  # el guion anota el plan en `data/raw/ejecucion.log`
    fake = folder / "bin" / "python"
    fake.parent.mkdir()
    fake.write_text("#!/bin/sh\necho ine_1\n", encoding="utf-8")  # `python -m src.data.fetch --faltan`
    fake.chmod(0o755)
    output = folder / "salida"
    env = {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}", "GITHUB_EVENT_NAME": event, "CALENDARIO": calendar,
           "MODO": mode, "CLAVES": keys, "GITHUB_OUTPUT": str(output)}
    run = subprocess.run(["bash", "-eo", "pipefail", "-c", _script(STEP)], cwd=folder, env=env, capture_output=True,
                         text=True, check=False)
    assert run.returncode == 0, run.stderr
    return dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())


def test_script_is_the_one_of_the_step() -> None:
    script = _script(STEP)
    assert script.startswith("set -f\n") and 'echo "claves=$CLAVES" >> "$GITHUB_OUTPUT"' in script
    assert "- name:" not in script and "uses:" not in script  # no se cuela el paso siguiente


def test_there_is_a_weekly_run_and_every_scheduled_run_downloads_everything(tmp_path: Path) -> None:
    """Cada lunes y los días 3 y 18: un dato nuevo tarda 7 días como mucho en llegar a la app (antes, hasta 16)."""
    crons = _crons()
    weekly = [cron for cron in crons if cron.split()[2:4] == ["*", "*"] and cron.split()[4] != "*"]
    assert len(crons) >= 2 and weekly, crons
    for number, cron in enumerate(crons):
        assert _plan(tmp_path / str(number), "schedule", cron) == EVERYTHING, cron


def test_a_schedule_the_step_does_not_know_downloads_only_what_is_missing(tmp_path: Path) -> None:
    """Por eso un calendario nuevo tiene que ir también al paso: el test de arriba lo exige."""
    assert _plan(tmp_path, "schedule", "0 0 1 1 *") == MISSING


def test_push_and_manual_runs_keep_their_modes(tmp_path: Path) -> None:
    assert _plan(tmp_path / "push", "push") == MISSING
    assert _plan(tmp_path / "mano", "workflow_dispatch") == MISSING  # sin elegir modo
    assert _plan(tmp_path / "todas", "workflow_dispatch", mode="todas") == EVERYTHING
    assert _plan(tmp_path / "ninguna", "workflow_dispatch", mode="ninguna") == {"modo": "ninguna", "claves": ""}
    assert _plan(tmp_path / "claves", "workflow_dispatch", mode="todas", keys="bde_1 ine_2") == {
        "modo": "claves", "claves": "bde_1 ine_2"}
