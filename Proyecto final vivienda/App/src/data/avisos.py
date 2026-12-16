"""Avisos del flujo de datos que piden una mano, y la issue de GitHub que los lleva (revisión independiente del
2026-11-02, H1).

El tratamiento deja sus avisos en `data/processed/INDEX.md`, en `metadatos.json` y en el registro de la ejecución, y
nadie los leía: F09 avisaba de que el CGPJ ya debía tener otro trimestre (publicó el 2T 2026 el 16 de octubre) y la
app siguió con el 1T hasta que lo vio una revisión. Este módulo junta los avisos que piden actuar:

- series desfasadas: su último periodo empezó hace más días que su `stale_after` (hoy F09, P05, F03, R13 y R14);
- series sin tratar: el lector falló o faltan sus ficheros, y la app sigue con la salida anterior;
- controles que no dan "ok": la fuente revisó la cifra o cambió el fichero;
- una ejecución que no trató o no subió los datos (fallaron los tests o el tratamiento).

Los avisos fijos que ya recoge `progress.md` (filas repetidas con valores distintos, valores negativos) no entran.

`datos.yml` los calcula tras los tests de la app (`--guardar`), con los metadatos recién escritos, y, como último paso,
abre con ellos una issue, la pone al día o la cierra si ya no queda ninguno (`--issue`). GitHub avisa por correo al
abrirla, cuando cambia lo que avisa y al cerrarla; si solo cambian los días que lleva desfasada una serie, la issue se
edita sin avisar. Al empezar cada chat, Claude mira si hay una abierta (`CLAUDE.md`).

Uso: `python -m src.data.avisos` escribe los avisos de hoy con lo que hay en `data/processed/`.
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any, Protocol

import pandas as pd

from src.data import process
from src.data.ine import period_start
from src.data.specs import Series

TITLE = "Avisos del flujo de datos"
# Tipo de aviso -> título de su sección en la issue, en este orden.
SECTIONS = {
    "desfase": "Series desfasadas",
    "serie": "Series sin tratar",
    "control": "Controles que no coinciden",
    "ejecucion": "Ejecución",
}
# Estado de una serie en `metadatos.json` -> qué le pasa (`process.run`).
SERIES_STATES = {
    "error": "el tratamiento falló y la app sigue con su salida anterior",
    "conservado": "faltan sus ficheros y la app sigue con su salida anterior",
    "sin datos": "faltan sus ficheros y la app no tiene esta serie",
}
# Paso de `datos.yml` que falló -> qué pasa. Entra si el paso da "failure".
RUN_STEPS = {
    "tests_tratamiento": "Los tests del tratamiento fallaron con los ficheros descargados: no se trató ninguna serie y "
                         "la app sigue con los datos de antes (sección «Tests del tratamiento» de "
                         "`data/raw/ejecucion.log`).",
    "tratar": "El tratamiento acabó con error y los datos procesados no se subieron (sección «Tratamiento» de "
              "`data/raw/ejecucion.log`).",
    "tests_app": "La suite de tests falló con los datos recién tratados y los datos procesados no se subieron "
                 "(sección «Tests de la app» de `data/raw/ejecucion.log`).",
}
KEYS = re.compile(r"<!-- avisos: (.*?) -->")
API_VERSION = "2022-11-28"


@dataclass(frozen=True)
class Aviso:
    """Un aviso de la issue. `key` lo distingue sin la fecha ("F09:desfase:2026T1"): si cambian las claves, la issue
    avisa; si solo cambia el texto, no."""

    kind: str  # clave de SECTIONS
    text: str  # Markdown, una línea
    key: str


def one_line(text: object) -> str:
    return " ".join(str(text).split())


def stale(series: Series, entry: Mapping[str, Any], today: date) -> list[Aviso]:
    """La serie, si su último periodo (de cada unidad) empezó hace más días que su `stale_after`. Mismo cálculo y mismo
    texto que el tratamiento (`process.stale_warnings`), con el último periodo de `metadatos.json` y la fecha de hoy."""
    if series.stale_after is None:
        return []
    lasts = dict(entry.get("ultimos_periodos") or {})
    if not lasts and entry.get("ultimo_periodo"):
        lasts = {"": entry["ultimo_periodo"]}
    if not lasts:
        return []
    column = series.unit_column or "unidad"
    frame = pd.DataFrame({"periodo": list(lasts.values()), column: list(lasts)})
    warnings = process.stale_warnings(series, frame, today)
    if not warnings:
        return []
    days = series.stale_after[0]
    periods = sorted({p for p in lasts.values() if (today - period_start(p)).days > days}, key=period_start)
    return [Aviso("desfase", f"**{series.id}**: {' '.join(warnings)}", f"{series.id}:desfase:{','.join(periods)}")]


def series_problem(key: str, entry: Mapping[str, Any]) -> list[Aviso]:
    """La serie que no se trató en la última ejecución (`estado` distinto de "ok")."""
    state = str(entry.get("estado", "ok"))
    if state == "ok":
        return []
    text = f"**{key}**: {SERIES_STATES.get(state, state)}"
    if entry.get("error"):
        text += f" ({one_line(entry['error'])})"
    return [Aviso("serie", text + ".", f"{key}:{state}")]


def control_problems(key: str, entry: Mapping[str, Any]) -> list[Aviso]:
    """Los controles de la serie que no dan "ok": cifra distinta de la de su fuente o sin dato."""
    return [
        Aviso("control", f"**{key}**: {one_line(c.get('control'))}: esperado {c.get('esperado')} "
                         f"({one_line(c.get('fuente', ''))}), obtenido {c.get('obtenido')} ({c.get('estado')}).",
              f"{key}:control:{one_line(c.get('control'))}")
        for c in entry.get("controles", []) if c.get("estado") != "ok"
    ]


def run_problems(outcomes: Mapping[str, str]) -> list[Aviso]:
    """Los pasos de `datos.yml` que fallaron (`RUN_STEPS`)."""
    return [Aviso("ejecucion", text, f"ejecucion:{step}") for step, text in RUN_STEPS.items()
            if outcomes.get(step) == "failure"]


def collect(metadata: Mapping[str, Mapping[str, Any]], today: date,
            outcomes: Mapping[str, str] | None = None) -> list[Aviso]:
    """Los avisos que piden actuar, por tipo y por serie. `outcomes`: resultado de los pasos de `datos.yml`."""
    known = {series.id: series for series in process.SERIES}
    found: list[Aviso] = []
    for key in sorted(metadata):
        entry = metadata[key]
        found += stale(known[key], entry, today) if key in known else []
        found += series_problem(key, entry)
        found += control_problems(key, entry)
    found += run_problems(outcomes or {})
    order = list(SECTIONS)
    return sorted(found, key=lambda aviso: order.index(aviso.kind))


def keys_of(avisos: list[Aviso]) -> list[str]:
    return sorted({aviso.key for aviso in avisos})


def keys_in(body: str) -> list[str]:
    """Las claves que guarda el cuerpo de la issue, en un comentario HTML al final."""
    found = KEYS.search(body or "")
    return sorted(k for k in found.group(1).split(" | ") if k) if found else []


def body(avisos: list[Aviso], where: str, today: date) -> str:
    """Cuerpo de la issue: los avisos por tipo y, oculta, la lista de claves."""
    count = f"{len(avisos)} aviso" + ("" if len(avisos) == 1 else "s")
    lines = [f"{count} del flujo de datos ({where}, {today:%d/%m/%Y}). La app sigue con lo último que se trató bien: "
             "cada aviso pide una mano."]
    for kind, title in SECTIONS.items():
        items = [f"- {aviso.text}" for aviso in avisos if aviso.kind == kind]
        if items:
            lines += ["", f"### {title}", "", *items]
    lines += ["", "Detalle: `data/processed/INDEX.md` y `data/raw/ejecucion.log`. El flujo `datos.yml` pone al día esta "
              "issue en cada ejecución y la cierra cuando ya no queda ningún aviso.", "",
              f"<!-- avisos: {' | '.join(keys_of(avisos))} -->"]
    return "\n".join(lines) + "\n"


# --- La issue en GitHub -------------------------------------------------------------------------------

class Response(Protocol):
    status_code: int
    text: str

    def json(self) -> Any: ...


class Session(Protocol):
    def request(self, method: str, url: str, **kwargs: Any) -> Response: ...


@dataclass(frozen=True)
class Repo:
    """El repositorio y la API de GitHub, desde las variables de Actions."""

    api: str
    name: str  # "propietario/repositorio"
    token: str
    owner: str = ""  # a quien se asigna la issue nueva: GitHub le avisa

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Repo:
        missing = [name for name in ("GITHUB_REPOSITORY", "GITHUB_TOKEN") if not env.get(name)]
        if missing:
            raise RuntimeError(f"Faltan las variables {missing}: la issue solo se escribe desde `datos.yml`")
        return cls(env.get("GITHUB_API_URL", "https://api.github.com"), env["GITHUB_REPOSITORY"],
                   env["GITHUB_TOKEN"], env.get("GITHUB_REPOSITORY_OWNER", ""))


def call(session: Session, repo: Repo, method: str, path: str, **kwargs: Any) -> Any:
    headers = {"Authorization": f"Bearer {repo.token}", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": API_VERSION}
    response = session.request(method, f"{repo.api}/repos/{repo.name}{path}", headers=headers, timeout=30, **kwargs)
    if response.status_code >= 400:
        raise RuntimeError(f"GitHub respondió {response.status_code} a {method} {path}: {response.text[:300]}")
    return response.json() if response.text else None


def open_issue(session: Session, repo: Repo) -> dict[str, Any] | None:
    """La issue abierta de los avisos (la más antigua, si hubiera dos). Sin pull requests."""
    issues = call(session, repo, "GET", "/issues", params={"state": "open", "per_page": 100}) or []
    ours = [i for i in issues if i.get("title") == TITLE and "pull_request" not in i]
    return min(ours, key=lambda i: i["number"]) if ours else None


def change_comment(avisos: list[Aviso], before: list[str], where: str) -> str:
    new = [aviso.text for aviso in avisos if aviso.key not in before]
    gone = [key for key in before if key not in keys_of(avisos)]
    lines = [f"Cambian los avisos ({where})."]
    if new:
        lines += ["", "Nuevos:", "", *[f"- {text}" for text in new]]
    if gone:
        lines += ["", "Resueltos:", "", *[f"- `{key}`" for key in gone]]
    return "\n".join(lines) + "\n"


def sync_issue(session: Session, repo: Repo, avisos: list[Aviso], text: str, where: str) -> str:
    """Abre la issue si hay avisos y no hay ninguna abierta; si la hay, la pone al día (con un comentario si cambian
    las claves, para que GitHub avise) o la cierra si ya no queda ningún aviso. Devuelve lo que hizo."""
    current = open_issue(session, repo)
    if current is None:
        if not avisos:
            return "Sin avisos ni issue abierta."
        payload: dict[str, Any] = {"title": TITLE, "body": text}
        if repo.owner:
            payload["assignees"] = [repo.owner]
        created = call(session, repo, "POST", "/issues", json=payload)
        return f"Issue #{created['number']} abierta con {len(avisos)} avisos."
    number = current["number"]
    if not avisos:
        call(session, repo, "POST", f"/issues/{number}/comments",
             json={"body": f"Ya no queda ningún aviso ({where}): se cierra."})
        call(session, repo, "PATCH", f"/issues/{number}", json={"state": "closed", "state_reason": "completed"})
        return f"Issue #{number} cerrada: sin avisos."
    before = keys_in(current.get("body") or "")
    call(session, repo, "PATCH", f"/issues/{number}", json={"body": text})
    if before == keys_of(avisos):
        return f"Issue #{number} puesta al día, con los mismos avisos."
    call(session, repo, "POST", f"/issues/{number}/comments", json={"body": change_comment(avisos, before, where)})
    return f"Issue #{number} puesta al día: cambian los avisos."


# --- Línea de órdenes -----------------------------------------------------------------------------------

def run_link(env: Mapping[str, str]) -> str:
    """"[ejecución 123](…)" en Actions; fuera, de dónde salen los avisos."""
    if env.get("GITHUB_RUN_ID") and env.get("GITHUB_REPOSITORY"):
        server = env.get("GITHUB_SERVER_URL", "https://github.com")
        return (f"[ejecución {env['GITHUB_RUN_ID']}]({server}/{env['GITHUB_REPOSITORY']}/actions/runs/"
                f"{env['GITHUB_RUN_ID']})")
    return "datos de `data/processed/`"


def outcomes_of(env: Mapping[str, str]) -> dict[str, str]:
    """Resultado de cada paso de `RUN_STEPS`, de las variables `PASO_<PASO>` que pone `datos.yml`."""
    return {step: env.get(f"PASO_{step.upper()}", "") for step in RUN_STEPS}


def save(path: Path, avisos: list[Aviso], text: str, where: str) -> None:
    payload = {"avisos": [asdict(aviso) for aviso in avisos], "cuerpo": text, "ejecucion": where}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load(path: Path) -> tuple[list[Aviso], str, str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [Aviso(**item) for item in payload["avisos"]], payload["cuerpo"], payload["ejecucion"]


def main(argv: list[str], env: Mapping[str, str] | None = None, session: Session | None = None,
         processed: Path = process.PROCESSED, today: date | None = None) -> int:
    """Sin argumentos, escribe los avisos de hoy. `--guardar FICHERO`: además los guarda para `--issue FICHERO`, que
    pone al día la issue. Sale con 2 si los argumentos no valen."""
    env = os.environ if env is None else env
    if len(argv) == 2 and argv[0] == "--issue":
        avisos, text, where = load(Path(argv[1]))
        if session is None:
            import requests
            session = requests.Session()
        print(sync_issue(session, Repo.from_env(env), avisos, text, where))
        return 0
    if argv and (len(argv) != 2 or argv[0] != "--guardar"):
        print("Uso: python -m src.data.avisos [--guardar FICHERO | --issue FICHERO]", file=sys.stderr)
        return 2
    today = today or date.today()
    where = run_link(env)
    avisos = collect(process.load_metadata(processed), today, outcomes_of(env))
    text = body(avisos, where, today)
    print(text if avisos else "Sin avisos.")
    if argv:
        save(Path(argv[1]), avisos, text, where)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
