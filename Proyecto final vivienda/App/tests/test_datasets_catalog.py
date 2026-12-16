"""Comprueba la estructura del catálogo de series (docs/DATASETS.md).

El catálogo es un documento, pero otras tareas dependen de sus ID.
Estos tests fallan si una fila pierde un campo, si un ID se repite o está mal escrito,
o si el documento cita una serie, un método o un contraste que no existe.
No comprueban los datos: eso necesita acceso a las fuentes (tarea T05).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs" / "DATASETS.md"

BLOCKS = "PAFODRYG"  # la letra T queda para las tareas del ROADMAP (T01, T02...)
ID_PATTERN = re.compile(rf"^[{BLOCKS}]\d{{2}}$")
ID_LIKE = re.compile(r"\b[A-Z]\d{2}\b")
ROADMAP_TASK = re.compile(r"^T\d{2}$")
USE_PATTERN = re.compile(r"^(Todas|(Sit|Cau|Pro)(/(Sit|Cau|Pro))*) · (núcleo|opcional|excluida)$")
STATE_PATTERN = re.compile(r"^\*\*(Verificada|Parcial|Sin verificar)\b")
UPPER_TOKEN = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{2,}(?:-[A-ZÁÉÍÓÚÑ]{2,})?\b")
TOTALS = re.compile(
    r"Total: (\d+) series\. (\d+) verificadas y (\d+) parcial(?:es)?\. "
    r"(\d+) de prioridad núcleo, (\d+) de prioridad opcional y (\d+) excluidas \(fuente no oficial\)\."
)
COLUMNS = 8  # ID, serie, fuente, periodo, obtención, informes, uso, comprobación


def catalog_text() -> str:
    return CATALOG.read_text(encoding="utf-8")


def section(number: int) -> str:
    """Devuelve el texto de la sección `## number.` del catálogo."""
    match = re.search(rf"^## {number}\. .*?(?=^## \d+\. |\Z)", catalog_text(), flags=re.M | re.S)
    assert match, f"Falta la sección {number}"
    return match.group(0)


def table_rows(text: str) -> list[list[str]]:
    """Devuelve las filas de las tablas de `text`, sin cabeceras ni separadores."""
    rows: list[list[str]] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        is_separator = all(set(cell) <= set("-: ") for cell in cells)
        is_header = cells[0] in {"ID", "Clave"}
        if not is_separator and not is_header:
            rows.append(cells)
    return rows


def series_rows() -> list[list[str]]:
    return table_rows(section(3))


def method_keys() -> set[str]:
    keys: set[str] = set()
    for row in table_rows(section(2)):
        keys.update(key.strip() for key in row[0].split(","))
    return keys


def test_all_sections_exist() -> None:
    for number in range(1, 10):
        section(number)


def test_series_ids_are_valid() -> None:
    bad = [row[0] for row in series_rows() if not ID_PATTERN.match(row[0])]
    assert not bad, f"ID mal escritos en la sección 3 (letra de {BLOCKS} y dos cifras): {bad}"


def test_ids_are_unique() -> None:
    ids = [row[0] for row in series_rows()]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    assert not repeated, f"ID repetidos: {repeated}"


def test_all_blocks_exist() -> None:
    blocks = {row[0][0] for row in series_rows()}
    assert blocks == set(BLOCKS), f"Bloques que faltan o sobran: {sorted(blocks ^ set(BLOCKS))}"


def test_every_row_is_complete() -> None:
    for row in series_rows():
        assert len(row) == COLUMNS, f"{row[0]}: tiene {len(row)} columnas y debe tener {COLUMNS}"
        empty = [index for index, cell in enumerate(row) if not cell]
        assert not empty, f"{row[0]}: columnas vacías {empty}"


def test_use_and_state_have_valid_values() -> None:
    for row in series_rows():
        assert USE_PATTERN.match(row[6]), f"{row[0]}: uso no válido: {row[6]!r}"
        assert STATE_PATTERN.match(row[7]), f"{row[0]}: la comprobación debe empezar por un estado en negrita"


def test_verified_rows_give_a_control_value() -> None:
    for row in series_rows():
        if row[7].startswith("**Verificada"):
            assert re.search(r"\d", row[7]), f"{row[0]}: 'Verificada' sin valor de control"


def test_methods_are_defined_in_section_2() -> None:
    keys = method_keys()
    for row in series_rows():
        cell = row[4]
        assert any(key in cell for key in keys), f"{row[0]}: sin método de obtención definido: {cell!r}"
        unknown = [token for token in UPPER_TOKEN.findall(cell) if token not in keys]
        assert not unknown, f"{row[0]}: método no definido en la sección 2: {unknown}"


def test_cited_ids_exist() -> None:
    ids = {row[0] for row in series_rows()}
    cited = set(ID_LIKE.findall(catalog_text()))
    unknown = sorted(token for token in cited if token not in ids and not ROADMAP_TASK.match(token))
    assert not unknown, f"El documento cita series que no existen: {unknown}"


def test_cited_contrasts_exist() -> None:
    defined = {int(n) for n in re.findall(r"^### Contraste (\d+)\.", section(4), flags=re.M)}
    assert defined == set(range(1, len(defined) + 1)), f"Numeración de contrastes con huecos: {sorted(defined)}"
    cited = {int(n) for n in re.findall(r"\bcontraste (\d+)", catalog_text())}
    assert cited <= defined, f"Contrastes citados que no existen: {sorted(cited - defined)}"


def test_declared_totals_match_the_tables() -> None:
    match = TOTALS.search(catalog_text())
    assert match, "Falta la línea 'Total: N series...' al principio del catálogo"
    declared = tuple(int(group) for group in match.groups())
    rows = series_rows()
    actual = (
        len(rows),
        sum(row[7].startswith("**Verificada") for row in rows),
        sum(row[7].startswith("**Parcial") for row in rows),
        sum(row[6].endswith("núcleo") for row in rows),
        sum(row[6].endswith("opcional") for row in rows),
        sum(row[6].endswith("excluida") for row in rows),
    )
    assert declared == actual, f"La línea 'Total' dice {declared} y las tablas dan {actual}"


def test_excluded_rows_give_the_reason() -> None:
    """Una serie excluida dice en su comprobación que la fuente no es oficial (regla del 2026-10-12)."""
    for row in series_rows():
        if row[6].endswith("excluida"):
            assert "**Excluida**" in row[7] and "no oficial" in row[7], f"{row[0]}: excluida sin motivo"
        else:
            assert "**Excluida**" not in row[7], f"{row[0]}: dice 'Excluida' pero su uso no es 'excluida'"
