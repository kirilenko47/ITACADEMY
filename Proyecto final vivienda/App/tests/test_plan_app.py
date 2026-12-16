"""Comprueba el plan de la app (docs/PLAN-APP.md) contra el catálogo (docs/DATASETS.md).

Criterio de T03: cada gráfico apunta a series del catálogo por su ID.
Además:
- ningún gráfico usa una serie excluida (fuente no oficial) o bloqueada;
- cada serie "núcleo" está en algún gráfico MVP;
- las listas y los recuentos del plan coinciden con sus tablas.
No comprueba los datos: eso es trabajo de T05.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs" / "PLAN-APP.md"
CATALOG = ROOT / "docs" / "DATASETS.md"

PAGES = {"POR": "Portada", "SIT": "Situación", "CAU": "Causas", "PRO": "Proyecciones"}
CHART_ID = re.compile(r"^(POR|SIT|CAU|PRO)-\d{2}$")
CHART_REF = re.compile(r"\b(?:POR|SIT|CAU|PRO)-\d{2}\b")
SERIES_ID = re.compile(r"\b[PAFODRYG]\d{2}\b")
ID_LIKE = re.compile(r"\b[A-Z]\d{2}\b")
ROADMAP_TASK = re.compile(r"^T\d{2}$")
PRIORITIES = {"MVP", "Extra"}
BLOCKED: set[str] = set()  # series que ningún gráfico puede usar todavía (A08 lo estuvo hasta T05c)
UNUSED = {"A08"}  # tratadas y oficiales, sin gráfico en el plan (A08: T05c explicó en parte el contraste 6)
CHART_COLUMNS = 6  # ID, gráfico, series, cálculo y tipo, prioridad, avisos


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def section(text: str, number: str) -> str:
    """Devuelve el texto de la sección `## number.` (o `### number`) hasta la siguiente del mismo nivel."""
    level = "###" if "." in number else "##"
    match = re.search(
        rf"^{level} {re.escape(number)}\.? .*?(?=^{level} \d|\Z)", text, flags=re.M | re.S
    )
    assert match, f"Falta la sección {number}"
    return match.group(0)


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def catalog() -> dict[str, dict[str, str]]:
    """ID de la sección 3 del catálogo -> prioridad y estado."""
    series: dict[str, dict[str, str]] = {}
    for line in section(read(CATALOG), "3").splitlines():
        if not line.startswith("|"):
            continue
        row = cells(line)
        if re.fullmatch(r"[PAFODRYG]\d{2}", row[0]):
            state = re.match(r"\*\*(\w+)", row[7])
            series[row[0]] = {
                "pages": row[6].split(" · ")[0],
                "priority": row[6].split(" · ")[-1],
                "state": state.group(1) if state else "",
            }
    return series


def chart_rows() -> list[list[str]]:
    rows = []
    for line in read(PLAN).splitlines():
        if line.startswith("| "):
            row = cells(line)
            if CHART_ID.match(row[0]):
                rows.append(row)
    return rows


def series_of(row: list[str]) -> set[str]:
    return set(SERIES_ID.findall(row[2]))


def used_series(priority: str | None = None) -> set[str]:
    used: set[str] = set()
    for row in chart_rows():
        if priority is None or row[4] == priority:
            used |= series_of(row)
    return used


def ids_after(text: str, label: str) -> tuple[int, set[str]]:
    """Lee 'label, N:' y los ID que siguen hasta la siguiente línea en blanco."""
    match = re.search(rf"{re.escape(label)}[^\n]*?, (\d+):\n(.*?)(?:\n\n|\Z)", text, flags=re.S)
    assert match, f"Falta la lista '{label}' en la sección 9"
    return int(match.group(1)), set(SERIES_ID.findall(match.group(2)))


def test_chart_rows_are_complete() -> None:
    rows = chart_rows()
    assert rows, "El plan no tiene filas de gráficos"
    for row in rows:
        assert len(row) == CHART_COLUMNS, f"{row[0]}: tiene {len(row)} columnas y debe tener {CHART_COLUMNS}"
        assert all(row), f"{row[0]}: hay columnas vacías (usa '—' si no hay aviso)"
        assert row[4] in PRIORITIES, f"{row[0]}: prioridad no válida: {row[4]!r}"


def test_chart_ids_are_unique() -> None:
    ids = [row[0] for row in chart_rows()]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    assert not repeated, f"ID de gráfico repetidos: {repeated}"


def test_every_page_has_mvp_charts() -> None:
    prefixes = {row[0][:3] for row in chart_rows() if row[4] == "MVP"}
    assert prefixes == set(PAGES), f"Páginas sin gráficos MVP: {sorted(set(PAGES) - prefixes)}"


def test_every_chart_points_to_catalog_series() -> None:
    """Criterio de hecho de T03."""
    known = set(catalog())
    for row in chart_rows():
        found = series_of(row)
        assert found, f"{row[0]}: no cita ninguna serie del catálogo"
        unknown = sorted(found - known)
        assert not unknown, f"{row[0]}: cita series que no están en el catálogo: {unknown}"


def test_no_chart_uses_excluded_or_blocked_series() -> None:
    series = catalog()
    excluded = {sid for sid, info in series.items() if info["priority"] == "excluida"}
    assert excluded, "El catálogo no marca ninguna serie excluida: revisa la regla de fuentes oficiales"
    for row in chart_rows():
        bad = sorted(series_of(row) & (excluded | BLOCKED))
        assert not bad, f"{row[0]}: usa series excluidas o bloqueadas: {bad}"


def test_core_series_are_in_mvp_charts() -> None:
    core = {sid for sid, info in catalog().items() if info["priority"] == "núcleo"}
    missing = sorted(core - used_series("MVP"))
    assert not missing, f"Series núcleo sin gráfico MVP: {missing}"


def test_every_catalog_series_is_accounted_for() -> None:
    series = catalog()
    excluded = {sid for sid, info in series.items() if info["priority"] == "excluida"}
    unused = sorted(set(series) - used_series() - excluded - BLOCKED - UNUSED)
    assert not unused, f"Series del catálogo que el plan ni usa ni descarta: {unused}"


def test_series_lists_match_the_charts() -> None:
    text = section(read(PLAN), "9")
    mvp = used_series("MVP")
    extra_only = used_series("Extra") - mvp
    count, listed = ids_after(text, "Series de los gráficos MVP")
    assert listed == mvp and count == len(mvp), (
        f"Lista MVP: sobran {sorted(listed - mvp)}, faltan {sorted(mvp - listed)}, dice {count} y son {len(mvp)}"
    )
    count, listed = ids_after(text, "Series que solo usan gráficos extra")
    assert listed == extra_only and count == len(extra_only), (
        f"Lista extra: sobran {sorted(listed - extra_only)}, faltan {sorted(extra_only - listed)}"
    )
    excluded = {sid for sid, info in catalog().items() if info["priority"] == "excluida"}
    count, listed = ids_after(text, "Series del catálogo que el plan no usa")
    assert listed == excluded | BLOCKED | UNUSED and count == len(listed), "La lista de series no usadas no coincide"


def test_mvp_counts_match_section_2() -> None:
    text = section(read(PLAN), "2")
    rows = chart_rows()
    for prefix, page in PAGES.items():
        line = next((ln for ln in text.splitlines() if ln.startswith("|") and page in cells(ln)[0]), None)
        assert line, f"La tabla de la sección 2 no tiene la página {page}"
        declared = int(re.match(r"\d+", cells(line)[3]).group(0))
        actual = sum(row[0].startswith(prefix) and row[4] == "MVP" for row in rows)
        assert declared == actual, f"{page}: la sección 2 dice {declared} elementos MVP y las tablas dan {actual}"
    total = re.search(r"Total: (\d+) elementos MVP \((\d+) cifras y (\d+) gráficos\) y (\d+) gráficos extra", text)
    assert total, "Falta la línea 'Total: ...' en la sección 2"
    mvp_kpis = sum(row[0].startswith("POR") and row[4] == "MVP" for row in rows)
    mvp_charts = sum(not row[0].startswith("POR") and row[4] == "MVP" for row in rows)
    extras = sum(row[4] == "Extra" for row in rows)
    declared = tuple(int(g) for g in total.groups())
    assert declared == (mvp_kpis + mvp_charts, mvp_kpis, mvp_charts, extras), (
        f"La línea 'Total' dice {declared} y las tablas dan {(mvp_kpis + mvp_charts, mvp_kpis, mvp_charts, extras)}"
    )


def test_partial_series_table_matches_catalog() -> None:
    """La tabla 10.1 lista las series parciales de los gráficos MVP y los gráficos que las usan."""
    series = catalog()
    rows = chart_rows()
    partial = {sid for sid, info in series.items() if info["state"] == "Parcial" and info["priority"] != "excluida"}
    expected = partial & used_series("MVP")
    table: dict[str, set[str]] = {}
    for line in section(read(PLAN), "10.1").splitlines():
        if line.startswith("|"):
            row = cells(line)
            if SERIES_ID.fullmatch(row[0]):
                table[row[0]] = set(CHART_REF.findall(row[1]))
    assert set(table) == expected, (
        f"Tabla 10.1: sobran {sorted(set(table) - expected)}, faltan {sorted(expected - set(table))}"
    )
    for sid, charts in table.items():
        users = {row[0] for row in rows if row[4] == "MVP" and sid in series_of(row)}
        assert charts == users, f"Tabla 10.1, {sid}: dice {sorted(charts)} y los gráficos MVP que la usan son {sorted(users)}"


def test_cited_ids_exist() -> None:
    known = set(catalog())
    cited = set(ID_LIKE.findall(read(PLAN)))
    unknown = sorted(t for t in cited if t not in known and not ROADMAP_TASK.match(t))
    assert not unknown, f"El plan cita series que no existen: {unknown}"


def test_cited_charts_exist() -> None:
    defined = {row[0] for row in chart_rows()}
    cited = set(CHART_REF.findall(read(PLAN)))
    assert cited <= defined, f"El plan cita gráficos que no existen: {sorted(cited - defined)}"


def test_catalog_use_matches_plan() -> None:
    """La columna Uso del catálogo sigue el plan: páginas donde se usa la serie y prioridad."""
    page_code = {"SIT": "Sit", "CAU": "Cau", "PRO": "Pro"}
    rows = chart_rows()
    for sid, info in catalog().items():
        if info["priority"] == "excluida" or sid in BLOCKED | UNUSED:
            continue
        users = [row for row in rows if sid in series_of(row)]
        expected = "núcleo" if any(row[4] == "MVP" for row in users) else "opcional"
        assert info["priority"] == expected, f"{sid}: prioridad {info['priority']!r} y el plan pide {expected!r}"
        pages = {page_code[row[0][:3]] for row in users if row[0][:3] in page_code}
        declared = set(page_code.values()) if info["pages"] == "Todas" else set(info["pages"].split("/"))
        assert declared == pages, f"{sid}: Uso dice {sorted(declared)} y el plan la usa en {sorted(pages)}"
