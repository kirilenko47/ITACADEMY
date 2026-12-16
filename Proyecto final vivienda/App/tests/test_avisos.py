"""Prueba los avisos del flujo de datos y su issue de GitHub (`src/data/avisos.py`, H1 de la revisión del 2026-11-02):
sin red, con una API de GitHub falsa."""
import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from src.data import avisos, loaders, process
from src.data.avisos import Aviso
from src.data.specs import Series

ROOT = Path(__file__).resolve().parents[1]
STALE = Series("X01", "x", (), unit_column="medida", stale_after=(300, "mira la fuente"))
FRESH_DAY = date(2026, 11, 2)


def entry(**fields: Any) -> dict[str, Any]:
    return {"estado": "ok", "error": "", "controles": [], "avisos": [], **fields}


# --- Qué avisa ------------------------------------------------------------------------------------------------

def test_a_stale_series_says_what_the_treatment_says_with_todays_date() -> None:
    meta = entry(ultimo_periodo="2026T2", ultimos_periodos={"a": "2026T2", "b": "2025T4"})
    found = avisos.stale(STALE, meta, FRESH_DAY)
    frame = pd.DataFrame({"periodo": ["2026T2", "2025T4"], "medida": ["a", "b"]})
    assert found == [Aviso("desfase", f"**X01**: {process.stale_warnings(STALE, frame, FRESH_DAY)[0]}",
                           "X01:desfase:2025T4")]
    assert "b: el último periodo, 4T 2025, empezó hace 397 días" in found[0].text
    assert avisos.stale(STALE, meta, date(2026, 7, 28)) == []  # 300 días: aún no
    later = avisos.stale(STALE, meta, date(2027, 6, 1))  # las dos unidades, en un solo aviso
    assert len(later) == 1 and later[0].key == "X01:desfase:2025T4,2026T2"


def test_a_series_without_units_uses_its_last_period_and_one_without_stale_after_never_warns() -> None:
    plain = Series("X02", "x", (), stale_after=(700, "añade el año"))
    found = avisos.stale(plain, entry(ultimo_periodo="2024", ultimos_periodos={}), date(2026, 1, 1))
    assert [a.key for a in found] == ["X02:desfase:2024"] and "2024, empezó hace 731 días" in found[0].text
    assert avisos.stale(plain, entry(ultimo_periodo="", ultimos_periodos={}), date(2030, 1, 1)) == []
    assert avisos.stale(Series("X03", "x", ()), entry(ultimo_periodo="2001"), date(2030, 1, 1)) == []


def test_series_that_were_not_treated_warn_with_their_error() -> None:
    assert avisos.series_problem("F09", entry()) == []
    error = avisos.series_problem("F09", entry(estado="error", error="ValueError: Hoja de 'x':  ninguna"))
    assert error == [Aviso("serie", "**F09**: el tratamiento falló y la app sigue con su salida anterior "
                                    "(ValueError: Hoja de 'x': ninguna).", "F09:error")]
    kept = avisos.series_problem("G01", entry(estado="conservado", error="faltan los ficheros ['ine_6150']"))
    assert kept[0].key == "G01:conservado" and "faltan sus ficheros y la app sigue" in kept[0].text
    assert avisos.series_problem("X09", entry(estado="sin datos"))[0].text == (
        "**X09**: faltan sus ficheros y la app no tiene esta serie.")


def test_controls_that_do_not_match_warn_and_the_others_do_not() -> None:
    controls = [{"control": "a = 1", "esperado": "4.474", "fuente": "Nota", "obtenido": 4474.0, "estado": "ok"},
                {"control": "Variación  (%)", "esperado": "-35,7", "fuente": "Nota", "obtenido": -35.6,
                 "estado": "difiere"},
                {"control": "b = 2", "esperado": "9", "fuente": "Nota", "obtenido": None, "estado": "sin dato"}]
    found = avisos.control_problems("F09", entry(controles=controls))
    assert [a.key for a in found] == ["F09:control:Variación (%)", "F09:control:b = 2"]
    assert found[0].text == "**F09**: Variación (%): esperado -35,7 (Nota), obtenido -35.6 (difiere)."


def test_fixed_warnings_of_progress_md_do_not_count() -> None:
    meta = {"F09": entry(avisos=["1 filas repetidas con valores distintos. Ejemplo: …"], ultimo_periodo="2026T2",
                         ultimos_periodos={"Lanzamientos practicados": "2026T2"})}
    assert avisos.collect(meta, date(2026, 11, 2)) == []


def test_failed_steps_of_the_workflow_warn_and_skipped_ones_do_not() -> None:
    outcomes = {"tests_tratamiento": "failure", "tratar": "skipped", "tests_app": "success"}
    assert [a.key for a in avisos.run_problems(outcomes)] == ["ejecucion:tests_tratamiento"]
    assert avisos.run_problems({}) == []
    assert avisos.outcomes_of({"PASO_TESTS_APP": "failure"}) == {"tests_tratamiento": "", "tratar": "",
                                                                 "tests_app": "failure"}


def test_collect_orders_by_kind_and_reads_every_kind() -> None:
    meta = {
        "F09": entry(ultimo_periodo="2026T1", ultimos_periodos={"Lanzamientos practicados": "2026T1"}),
        "A01": entry(controles=[{"control": "c", "esperado": "1", "fuente": "s", "obtenido": 2.0,
                                 "estado": "difiere"}]),
        "B02": entry(estado="error", error="x"),
        "Z99": entry(estado="error", error="serie que ya no está en el catálogo"),
    }
    found = avisos.collect(meta, date(2026, 11, 2), {"tests_app": "failure"})
    assert [(a.kind, a.key) for a in found] == [
        ("desfase", "F09:desfase:2026T1"), ("serie", "B02:error"), ("serie", "Z99:error"),
        ("control", "A01:control:c"), ("ejecucion", "ejecucion:tests_app")]
    assert "cambia `CGPJ_FILES`" in found[0].text  # la pista de F09 llega a la issue


# --- Cuerpo de la issue ------------------------------------------------------------------------------------------

def test_body_has_one_section_per_kind_and_the_keys_at_the_end() -> None:
    found = [Aviso("control", "**A01**: c.", "A01:control:c"), Aviso("desfase", "**F09**: viejo.", "F09:desfase:2026T1")]
    text = avisos.body(found, "[ejecución 7](https://x)", date(2026, 11, 2))
    assert text.startswith("2 avisos del flujo de datos ([ejecución 7](https://x), 02/11/2026).")
    assert text.index("### Series desfasadas") < text.index("### Controles que no coinciden")
    assert "### Series sin tratar" not in text and "### Ejecución" not in text
    assert text.endswith("<!-- avisos: A01:control:c | F09:desfase:2026T1 -->\n")
    assert avisos.keys_in(text) == ["A01:control:c", "F09:desfase:2026T1"]
    assert avisos.body(found[:1], "x", date(2026, 11, 2)).startswith("1 aviso del flujo")
    assert avisos.keys_in("Sin claves") == [] and avisos.keys_in("") == []


# --- La issue: API de GitHub falsa -----------------------------------------------------------------------------

@dataclass
class FakeResponse:
    status_code: int
    payload: Any = None

    @property
    def text(self) -> str:
        return "" if self.payload is None else json.dumps(self.payload)

    def json(self) -> Any:
        return self.payload


@dataclass
class FakeGitHub:
    """Guarda cada llamada y responde con las issues abiertas que se le dan."""

    open_issues: list[dict[str, Any]] = field(default_factory=list)
    calls: list[tuple[str, str, Any]] = field(default_factory=list)
    fail: int = 0  # código HTTP de error para las escrituras

    def request(self, method: str, url: str, **kwargs: Any) -> FakeResponse:
        assert kwargs["headers"]["Authorization"] == "Bearer t" and kwargs["timeout"] == 30
        path = url.removeprefix("https://api.github.com/repos/yo/repo")
        self.calls.append((method, path, kwargs.get("json") or kwargs.get("params")))
        if method == "GET":
            return FakeResponse(200, self.open_issues)
        if self.fail:
            return FakeResponse(self.fail, {"message": "Resource not accessible by integration"})
        return FakeResponse(201, {"number": 41})

    def writes(self) -> list[tuple[str, str, Any]]:
        return [call for call in self.calls if call[0] != "GET"]


REPO = avisos.Repo("https://api.github.com", "yo/repo", "t", "yo")
F09_STALE = [Aviso("desfase", "**F09**: viejo.", "F09:desfase:2026T1")]


def issue(number: int, keys: str, title: str = avisos.TITLE, **extra: Any) -> dict[str, Any]:
    return {"number": number, "title": title, "body": f"…\n<!-- avisos: {keys} -->\n", **extra}


def test_new_warnings_open_an_issue_assigned_to_the_owner() -> None:
    github = FakeGitHub(open_issues=[issue(3, "x", title="Otra cosa"), issue(4, "x", pull_request={"url": "…"})])
    text = avisos.body(F09_STALE, "ejecución 7", FRESH_DAY)
    assert avisos.sync_issue(github, REPO, F09_STALE, text, "ejecución 7") == "Issue #41 abierta con 1 avisos."
    assert github.calls[0] == ("GET", "/issues", {"state": "open", "per_page": 100})
    assert github.writes() == [("POST", "/issues", {"title": avisos.TITLE, "body": text, "assignees": ["yo"]})]


def test_same_warnings_only_edit_the_body_so_github_does_not_notify() -> None:
    github = FakeGitHub(open_issues=[issue(9, "F09:desfase:2026T1")])
    result = avisos.sync_issue(github, REPO, F09_STALE, "cuerpo nuevo", "ejecución 8")
    assert result == "Issue #9 puesta al día, con los mismos avisos."
    assert github.writes() == [("PATCH", "/issues/9", {"body": "cuerpo nuevo"})]


def test_changed_warnings_edit_the_body_and_comment_what_changed() -> None:
    github = FakeGitHub(open_issues=[issue(9, "F09:desfase:2026T1 | P07:control:c"), issue(12, "x")])
    found = [*F09_STALE, Aviso("serie", "**R14**: falló.", "R14:error")]
    assert avisos.sync_issue(github, REPO, found, "cuerpo", "ejecución 8") == (
        "Issue #9 puesta al día: cambian los avisos.")
    assert github.writes()[0] == ("PATCH", "/issues/9", {"body": "cuerpo"})
    method, path, payload = github.writes()[1]
    assert (method, path) == ("POST", "/issues/9/comments")
    assert payload["body"] == ("Cambian los avisos (ejecución 8).\n\nNuevos:\n\n- **R14**: falló.\n\n"
                               "Resueltos:\n\n- `P07:control:c`\n")


def test_no_warnings_close_the_open_issue_with_a_comment_and_do_nothing_without_one() -> None:
    github = FakeGitHub(open_issues=[issue(9, "F09:desfase:2026T1")])
    assert avisos.sync_issue(github, REPO, [], "", "ejecución 9") == "Issue #9 cerrada: sin avisos."
    assert github.writes() == [
        ("POST", "/issues/9/comments", {"body": "Ya no queda ningún aviso (ejecución 9): se cierra."}),
        ("PATCH", "/issues/9", {"state": "closed", "state_reason": "completed"})]
    quiet = FakeGitHub()
    assert avisos.sync_issue(quiet, REPO, [], "", "ejecución 9") == "Sin avisos ni issue abierta."
    assert quiet.writes() == []


def test_an_api_error_fails_loudly() -> None:
    with pytest.raises(RuntimeError, match="GitHub respondió 403 a POST /issues: .*not accessible"):
        avisos.sync_issue(FakeGitHub(fail=403), REPO, F09_STALE, "x", "ejecución 7")


def test_repo_comes_from_the_actions_variables() -> None:
    env = {"GITHUB_REPOSITORY": "yo/repo", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY_OWNER": "yo"}
    assert avisos.Repo.from_env(env) == REPO
    with pytest.raises(RuntimeError, match="GITHUB_TOKEN"):
        avisos.Repo.from_env({"GITHUB_REPOSITORY": "yo/repo"})
    assert avisos.run_link({"GITHUB_RUN_ID": "7", "GITHUB_REPOSITORY": "yo/repo"}) == (
        "[ejecución 7](https://github.com/yo/repo/actions/runs/7)")
    assert avisos.run_link({}) == "datos de `data/processed/`"


# --- Línea de órdenes y flujo ------------------------------------------------------------------------------------

def test_main_saves_the_warnings_and_then_syncs_the_issue(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    processed = tmp_path / "processed"
    processed.mkdir()
    meta = {"F09": entry(ultimo_periodo="2026T1", ultimos_periodos={"Lanzamientos practicados": "2026T1"})}
    (processed / process.METADATA).write_text(json.dumps(meta), encoding="utf-8")
    env = {"GITHUB_RUN_ID": "7", "GITHUB_REPOSITORY": "yo/repo", "GITHUB_TOKEN": "t", "PASO_TRATAR": "failure"}
    saved = tmp_path / "avisos.json"
    assert avisos.main(["--guardar", str(saved)], env, processed=processed, today=FRESH_DAY) == 0
    assert "### Series desfasadas" in capsys.readouterr().out
    found, text, where = avisos.load(saved)
    assert [a.key for a in found] == ["F09:desfase:2026T1", "ejecucion:tratar"] and where.startswith("[ejecución 7]")
    github = FakeGitHub()
    assert avisos.main(["--issue", str(saved)], env, session=github) == 0
    assert github.writes() == [("POST", "/issues", {"title": avisos.TITLE, "body": text})]  # sin propietario: sin asignar
    assert avisos.main(["--otra"], env) == 2
    (processed / process.METADATA).write_text("{}", encoding="utf-8")
    assert avisos.main([], {}, processed=processed, today=FRESH_DAY) == 0
    assert capsys.readouterr().out.endswith("Sin avisos.\n")


def test_the_data_workflow_saves_the_warnings_and_writes_the_issue_last() -> None:
    text = (ROOT / ".github" / "workflows" / "datos.yml").read_text(encoding="utf-8")
    assert "issues: write" in text
    save, sync, store = (text.index(step) for step in ("python -m src.data.avisos --guardar",
                                                        "python -m src.data.avisos --issue",
                                                        "- name: Guardar el manifiesto"))
    assert text.index("- name: Tests de la app con los datos nuevos") < save < store < sync
    for step in avisos.RUN_STEPS:
        assert f"PASO_{step.upper()}: ${{{{ steps.{step}.outcome }}}}" in text, step


# --- Con los datos de verdad -------------------------------------------------------------------------------------

@pytest.mark.skipif(not (process.PROCESSED / process.METADATA).exists(), reason="sin salidas del tratamiento")
@pytest.mark.parametrize("series", [s for s in process.SERIES if s.stale_after], ids=lambda s: s.id)
def test_metadata_gives_the_same_staleness_as_the_processed_table(series: Series) -> None:
    """El último periodo de `metadatos.json` da el mismo desfase que la tabla entera, el día que su último periodo
    pasa de plazo y el anterior."""
    meta = process.load_metadata(process.PROCESSED)
    if series.id not in meta or "columnas" not in meta[series.id]:
        pytest.skip(f"{series.id}: el flujo aún no la ha tratado")
    data = loaders.read_series(series.id, process.PROCESSED)
    newest = max(process.period_start(p) for p in data["periodo"].unique())
    for today in (newest + timedelta(days=series.stale_after[0]), newest + timedelta(days=series.stale_after[0] + 1)):
        expected = process.stale_warnings(series, data, today)
        found = avisos.stale(series, meta[series.id], today)
        assert [a.text for a in found] == ([f"**{series.id}**: {' '.join(expected)}"] if expected else [])
