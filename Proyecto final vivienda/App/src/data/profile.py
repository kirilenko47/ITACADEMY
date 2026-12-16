"""Escribe un perfil por fichero descargado en `data/raw/perfiles/<clave>.md` (T05a).

El perfil deja ver la estructura de cada fichero sin abrirlo: columnas, categorías (con tope),
periodos, títulos, notas y primeras y últimas filas. Claude lee los perfiles en el repositorio,
porque su entorno no llega a las fuentes ni a los artefactos del flujo, y los ficheros originales
no entran en git. Uso: `python -m src.data.profile [clave ...]`. Salida: 1 si algún perfil falla.
"""
import csv
import io
import json
import re
import sys
import zipfile
from collections import Counter, deque
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import IO, Iterable

from src.data.fetch import MANIFEST, RAW, detect_format, read_manifest
from src.data.sources import REGISTRY, Source

PROFILES = RAW / "perfiles"
MAX_VALUES = 40  # valores distintos que se listan por columna
MAX_CELL = 120  # caracteres por celda en las primeras líneas de un CSV
MAX_TEXT = 300  # títulos, unidades y notas: filas con una o dos celdas
MAX_NOTE = 600  # caracteres de cada nota del Banco de España
HEAD_LINES = 5
FIRST_ROWS = 25  # primeras filas no vacías de cada hoja pintada
NARROW_FIRST_ROWS = 60  # hojas de 5 columnas o menos: suelen ser metadatos o definiciones
LAST_ROWS = 10  # últimas filas no vacías: notas al pie, fuente, avisos
MAX_LABELS = 200  # etiquetas de fila por hoja
MAX_PRINTED_SHEETS = 8  # hojas pintadas enteras por libro
NARROW = 5  # columnas usadas
WIDE = 16  # columnas usadas a partir de las que una fila de datos se resume
PERIOD_NAMES = {"periodo", "año", "anyo", "trimestre", "mes", "mes_numero", "fecha", "time", "time_period"}
VALUE_NAMES = {"total", "valor", "value"}
NUMBER = re.compile(r"^-?\d{1,3}(\.\d{3})*(,\d+)?$|^-?\d+([.,]\d+)?$")
BDE_DATE = re.compile(r"^[A-Z]{3} \d{4}$")
EMPTY = {"", '""', ".", "..", "_"}
SPANISH_NUMBERS = {"INE-CSV", "INE-PX"}  # punto de miles y coma decimal
# Banco de España, tabla 1.5: fuentes cuyas cifras puede guardar el perfil (fila FUENTE).
BDE_OFFICIAL = {
    "Banco de España",
    "Instituto Nacional de Estadística",
    "Ministerio de Vivienda y Agenda Urbana",
    "Ministerio de Transportes y Movilidad Sostenible",
    "Eurostat",
}
# Fuentes oficiales sin licencia abierta declarada: el repositorio no guarda sus cifras.
BDE_NO_OPEN_LICENSE = ("Colegio de Registradores", "Centro de Información Estadística del Notariado")
MONTHS = {
    name: number
    for number, name in enumerate(
        ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
        start=1,
    )
}
BDE_MONTHS = {name: number for number, name in enumerate(
    ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"], start=1)}
PERIOD_PATTERNS = (
    (re.compile(r"^(\d{4})T([1-4])\b"), lambda m: (int(m[1]), int(m[2]) * 3, 0)),
    (re.compile(r"^(\d{4})M(\d{2})\b"), lambda m: (int(m[1]), int(m[2]), 0)),
    (re.compile(r"^(\d{4})S([12])\b"), lambda m: (int(m[1]), int(m[2]) * 6, 0)),
    (re.compile(r"^(\d{4})-Q([1-4])$"), lambda m: (int(m[1]), int(m[2]) * 3, 0)),
    (re.compile(r"^(\d{4})-(\d{2})$"), lambda m: (int(m[1]), int(m[2]), 0)),
    (re.compile(r"^(\d{1,2}) de (\w+) de (\d{4})$"), lambda m: (int(m[3]), MONTHS.get(m[2].lower(), 0), int(m[1]))),
    (re.compile(r"^([A-Z]{3}) (\d{4})$"), lambda m: (int(m[2]), BDE_MONTHS.get(m[1], 0), 0)),
    (re.compile(r"^(\d{4})$"), lambda m: (int(m[1]), 0, 0)),
)


# --- Utilidades ---------------------------------------------------------------------------------

def decode(content: bytes) -> tuple[str, str]:
    """Texto y codificación. El Banco de España no usa UTF-8 (`DATASETS.md`, sección 2)."""
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return content.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return content.decode("latin-1"), "latin-1"


def short(value: object, limit: int = MAX_CELL) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def md_escape(value: object, limit: int = MAX_CELL) -> str:
    return short(value, limit).replace("|", "\\|")


def head_block(text: str, lines: int = HEAD_LINES) -> list[str]:
    head = [short(line, 300) for line in text.splitlines()[:lines]]
    return ["Primeras líneas:", "", "```text", *head, "```", ""]


def sniff_delimiter(first_line: str) -> str:
    return ";" if first_line.count(";") >= first_line.count(",") else ","


def is_number(value: str) -> bool:
    return bool(NUMBER.match(value.strip()))


def to_number(value: str, spanish: bool) -> float | None:
    text = value.strip()
    if spanish:
        text = text.replace(".", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def fmt_number(number: float) -> str:
    return str(int(number)) if float(number).is_integer() else format(number, ".10g")


def period_key(value: str) -> tuple:
    """Clave de orden cronológico para los formatos de periodo de las fuentes."""
    text = value.strip()
    for pattern, key in PERIOD_PATTERNS:
        match = pattern.match(text)
        if match:
            return (0, *key(match), text)
    if is_number(text):
        return (0, float(text.replace(",", ".")), 0, 0, text)
    return (1, 0, 0, 0, text)


def period_range(values: Iterable[str]) -> str:
    ordered = sorted(set(values), key=period_key)
    return f"{ordered[0]} … {ordered[-1]}" if ordered else "ninguno"


# --- CSV ----------------------------------------------------------------------------------------

def numeric_summary(filled: list[str], spanish: bool) -> str:
    numbers = [n for n in (to_number(v, spanish) for v in filled) if n is not None]
    if not numbers:
        return "Numérica, sin valores legibles"
    examples = list(dict.fromkeys(filled))[:5]
    return (
        f"Numérica: mínimo {fmt_number(min(numbers))}, máximo {fmt_number(max(numbers))}, "
        f"{sum(n == 0 for n in numbers)} ceros. Ejemplos distintos: {', '.join(md_escape(v) for v in examples)}"
    )


def column_profile(name: str, values: list[str], with_data: list[bool], spanish: bool) -> list[str]:
    """Resumen de una columna: valores distintos, rango de periodos o resumen numérico."""
    filled = [v for v in values if v.strip() not in EMPTY]
    empty = len(values) - len(filled)
    distinct = Counter(filled)
    numeric = filled and sum(is_number(v) for v in filled) / len(filled) > 0.9
    out = [f"- **{md_escape(name)}**: {len(distinct)} valores distintos, {empty} vacíos."]
    if name.strip().lower() in PERIOD_NAMES:
        out.append(f"  - Periodos: {md_escape(period_range(distinct), 200)}")
        dated = [v for v, ok in zip(values, with_data) if ok and v.strip() not in EMPTY]
        out.append(f"  - Periodos con dato: {md_escape(period_range(dated), 200)}")
        if len(distinct) <= MAX_VALUES:
            out.append(f"  - Lista: {', '.join(md_escape(v) for v in sorted(distinct, key=period_key))}")
        return out
    if numeric and len(distinct) > MAX_VALUES:
        out.append(f"  - {numeric_summary(filled, spanish)}")
        return out
    shown = [f"{md_escape(v)} ({n})" for v, n in sorted(distinct.items())[:MAX_VALUES]]
    more = f" … y {len(distinct) - MAX_VALUES} más" if len(distinct) > MAX_VALUES else ""
    out.append(f"  - Valores: {'; '.join(shown)}{more}")
    return out


def value_column(header: list[str]) -> int:
    """Columna del valor: la que se llama Total o Valor; si no hay, la última."""
    names = [name.strip().lower() for name in header]
    return next((i for i, name in enumerate(names) if name in VALUE_NAMES), len(header) - 1)


def profile_csv(content: bytes, method: str = "") -> list[str]:
    text, encoding = decode(content)
    lines = text.splitlines()
    delimiter = sniff_delimiter(lines[0] if lines else "")
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    header, body = (rows[0], rows[1:]) if rows else ([], [])
    spanish = method in SPANISH_NUMBERS
    convention = "punto de miles y coma decimal" if spanish else "punto decimal"
    out = [
        f"Codificación: {encoding}. Separador: `{delimiter}`. Números: {convention}. "
        f"Filas de datos: {len(body)}. Columnas: {len(header)}.",
        "",
    ]
    out += head_block(text)
    if header:
        target = value_column(header)
        with_data = [len(r) > target and r[target].strip() not in EMPTY for r in body]
        out += [f"Columna del valor: **{md_escape(header[target])}** ({sum(with_data)} filas con dato).", "", "Columnas:", ""]
        for index, name in enumerate(header):
            column = [r[index] if index < len(r) else "" for r in body]
            out += column_profile(name or f"(columna {index + 1})", column, with_data, spanish)
    bad = sum(len(r) != len(header) for r in body)
    if bad:
        out += ["", f"Aviso: {bad} filas con un número de columnas distinto de la cabecera."]
    return out


def bde_status(source_name: str) -> str:
    """Vacío si el perfil puede guardar las cifras de esa fuente; si no, el motivo."""
    name = source_name.strip()
    if name in BDE_OFFICIAL:
        return ""
    if name.startswith(BDE_NO_OPEN_LICENSE):
        return "omitido: fuente oficial sin licencia abierta declarada"
    return "omitido: fuente no oficial"


def profile_bde_csv(content: bytes) -> list[str]:
    """Tabla del Banco de España: metadatos arriba y abajo (FUENTE, NOTAS) y una serie por columna.

    Las cifras y notas de las columnas de fuentes no oficiales o sin licencia abierta no se pintan
    (regla de fuentes oficiales, `CLAUDE.md`).
    """
    text, encoding = decode(content)
    delimiter = sniff_delimiter(text.splitlines()[0])
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    data = [r for r in rows if r and BDE_DATE.match(r[0].strip())]
    meta = [r for r in rows if r and r[0].strip() and not BDE_DATE.match(r[0].strip())]
    notes = [r for r in meta if r[0].strip().upper().startswith("NOTA")]
    labels_rows = [r for r in meta if r not in notes]
    source_row = next((r for r in labels_rows if r[0].strip().upper() == "FUENTE"), None)
    alias_row = next((r for r in labels_rows if "ALIAS" in r[0].upper()), None)
    width = max((len(r) for r in rows), default=0)
    status = {col: bde_status(source_row[col] if source_row and col < len(source_row) else "") for col in range(1, width)}
    allowed = [v.strip() for r in data for col, v in enumerate(r) if col and not status.get(col) and v.strip() not in EMPTY]
    sample = next((v for v in allowed if "." in v or "," in v), allowed[0] if allowed else "")
    decimal = "coma" if "," in sample else "punto" if "." in sample else "sin decimales a la vista"
    out = [
        f"Codificación: {encoding}. Separador: `{delimiter}`. Decimal: {decimal} (ejemplo: `{sample}`). "
        f"Filas de metadatos: {len(meta)}. Filas de datos: {len(data)}.",
        "",
    ]
    if data:
        out += [f"Primera fecha: {data[0][0]}. Última fecha: {data[-1][0]}.", ""]
    omitted = sum(bool(s) for s in status.values())
    out += [f"Columnas con cifras omitidas (fuente no oficial o sin licencia abierta): {omitted}.", ""]
    labels = [short(r[0], 40) for r in labels_rows]
    out += ["| Col. | " + " | ".join(md_escape(label) for label in labels) + " | Primera fecha con dato | Último dato | Fecha del último dato |"]
    out += ["|---" * (len(labels) + 4) + "|"]
    for col in range(1, width):
        cells = [md_escape(r[col]) if col < len(r) else "" for r in labels_rows]
        if status[col]:
            first, last = ("", ""), ("", status[col])
        else:
            with_value = [(r[0], r[col]) for r in data if col < len(r) and r[col].strip() not in EMPTY]
            first = with_value[0] if with_value else ("", "")
            last = with_value[-1] if with_value else ("", "")
        out.append(
            f"| {col} | " + " | ".join(cells) + f" | {md_escape(first[0])} | {md_escape(last[1])} | {md_escape(last[0])} |"
        )
    for note_row in notes:
        out += ["", f"{note_row[0].strip()} por serie (texto completo, hasta {MAX_NOTE} caracteres):", ""]
        for col in range(1, len(note_row)):
            if note_row[col].strip() and not status.get(col):
                alias = alias_row[col] if alias_row and col < len(alias_row) else f"columna {col}"
                out.append(f"- {alias}: {short(note_row[col], MAX_NOTE)}")
    return out


# --- JSON ---------------------------------------------------------------------------------------

def profile_jsonstat(doc: dict) -> list[str]:
    """Eurostat (JSON-stat 2.0): dimensiones, categorías y número de valores."""
    out = [f"Título: {short(doc.get('label', ''))}. Actualizado: {doc.get('updated', '')}.", ""]
    values = doc.get("value", {})
    out += [f"Valores con dato: {len(values)}. Tamaño: {dict(zip(doc.get('id', []), doc.get('size', [])))}.", ""]
    for dim in doc.get("id", []):
        category = doc["dimension"][dim]["category"]
        labels = category.get("label", {})
        index = category.get("index", {})
        codes = sorted(index, key=index.get) if isinstance(index, dict) else list(index)
        shown = [f"{code} ({short(labels.get(code, ''), 60)})" for code in codes[:MAX_VALUES]]
        more = f" … y {len(codes) - MAX_VALUES} más" if len(codes) > MAX_VALUES else ""
        out.append(f"- **{dim}** ({short(doc['dimension'][dim].get('label', ''), 60)}): {len(codes)} códigos.")
        if dim == "time" and codes:
            out.append(f"  - Periodos: {codes[0]} … {codes[-1]}")
        else:
            out.append(f"  - {'; '.join(shown)}{more}")
    return out


def profile_sdmx(doc: dict) -> list[str]:
    """OCDE (SDMX-JSON): dimensiones de la estructura y número de observaciones."""
    data = doc.get("data", doc)
    structure = (data.get("structures") or [data.get("structure", {})])[0]
    datasets = data.get("dataSets", [])
    observations = datasets[0].get("observations", {}) if datasets else {}
    out = [f"Nombre: {short(structure.get('name', ''))}. Observaciones: {len(observations)}.", ""]
    for dim in structure.get("dimensions", {}).get("observation", []):
        values = dim.get("values", [])
        out.append(f"- **{dim.get('id')}** ({short(dim.get('name', ''), 60)}): {len(values)} valores.")
        if dim.get("id") == "TIME_PERIOD" and values:
            out.append(f"  - Periodos: {period_range(v.get('id', '') for v in values)}")
            continue
        shown = [f"{v.get('id')} ({short(v.get('name', ''), 50)})" for v in values[:MAX_VALUES]]
        more = f" … y {len(values) - MAX_VALUES} más" if len(values) > MAX_VALUES else ""
        out.append(f"  - {'; '.join(shown)}{more}")
    return out


def api_date(value: object) -> str:
    """Fecha de la API del INE: milisegundos desde 1970 o un texto, que se deja tal cual."""
    if isinstance(value, (int, float)) and value > 10**11:
        return datetime.fromtimestamp(value / 1000, timezone.utc).strftime("%Y-%m-%d")
    return "—" if value in (None, "") else str(value)


def profile_ine_api_list(doc: list) -> list[str]:
    """API del INE: lista de tablas de una operación, con su periodo inicial y sus fechas.

    Varias tablas tienen el mismo nombre: las fechas dicen cuál sigue viva.
    """
    out = [f"Lista de la API del INE: {len(doc)} elementos. Campos: {', '.join(doc[0].keys())}.", ""]
    for item in doc[:300]:
        code = f" (código {item['Codigo']})" if item.get("Codigo") else ""
        dates = (
            f" Desde {api_date(item.get('Anyo_Periodo_ini'))}; fin: {api_date(item.get('FechaRef_fin'))};"
            f" modificada: {api_date(item.get('Ultima_Modificacion'))}."
        )
        out.append(f"- {item.get('Id')}: {short(item.get('Nombre', ''), 160)}{code}.{dates}")
    return out


def profile_json(content: bytes) -> list[str]:
    doc = json.loads(decode(content)[0])
    if isinstance(doc, dict) and "dimension" in doc and "id" in doc:
        return profile_jsonstat(doc)
    if isinstance(doc, dict) and ("dataSets" in doc or "dataSets" in doc.get("data", {})):
        return profile_sdmx(doc)
    if isinstance(doc, list) and doc and isinstance(doc[0], dict) and "Id" in doc[0]:
        return profile_ine_api_list(doc)
    keys = list(doc)[:MAX_VALUES] if isinstance(doc, dict) else []
    return [f"JSON sin formato conocido. Claves: {keys}"]


# --- Hojas de cálculo (XLS, XLSX y tablas HTML) -------------------------------------------------

def is_blank(cell: object) -> bool:
    if cell is None:
        return True
    if isinstance(cell, float) and cell != cell:  # NaN de pandas
        return True
    return str(cell).strip() in EMPTY


def is_numeric_cell(cell: object) -> bool:
    if isinstance(cell, bool):
        return False
    if isinstance(cell, (int, float, datetime, date)):
        return True
    return is_number(str(cell))


def fmt(cell: object) -> str:
    """Texto de una celda: enteros sin '.0' y decimales sin ruido de coma flotante."""
    if isinstance(cell, bool):
        return str(cell)
    if isinstance(cell, (int, float)):
        return fmt_number(cell)
    if isinstance(cell, (datetime, date)):
        return cell.isoformat()
    return " ".join(str(cell).split())


def letter(index: int) -> str:
    """Letra de columna de Excel para un índice que empieza en 0."""
    name = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        name = chr(65 + rest) + name
    return name


@dataclass
class SheetSummary:
    name: str
    declared_rows: int
    declared_cols: int
    used_rows: int = 0
    used_cols: int = 0
    first_rows: list[tuple[int, list]] = field(default_factory=list)
    last_rows: deque = field(default_factory=lambda: deque(maxlen=LAST_ROWS))
    data_start: int | None = None
    header: list | None = None
    data_rows: int = 0
    labels: list[str] = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)
    texts: list[str] = field(default_factory=list)  # primera celda de las primeras filas

    @property
    def signature(self) -> tuple:
        """Forma de la hoja para un lector: columnas usadas y fila donde empiezan los datos.

        El número de filas de datos no cuenta: cambia de un trimestre a otro sin cambiar la forma.
        """
        return (self.used_cols, self.data_start)

    def header_names(self) -> bool:
        """La cabecera da un nombre distinto a la mayoría de las columnas usadas.

        Los meses sin año ("Ene", "Feb"…) o los subtítulos repetidos no sirven de nombre: entonces
        las columnas se nombran por su letra.
        """
        if not self.header:
            return False
        names = [fmt(c) for c in self.header if not is_blank(c)]
        return len(names) >= max(3, self.used_cols / 2) and len(set(names)) >= 0.8 * len(names)


def summarize_sheet(name: str, rows: Iterable[list], declared_rows: int, declared_cols: int) -> SheetSummary:
    """Recorre la hoja una vez: tamaño usado, primeras y últimas filas, cabecera, etiquetas y recuentos."""
    sheet = SheetSummary(name, declared_rows, declared_cols)
    pending_header: list | None = None
    for number, cells in enumerate(rows, start=1):
        filled = [(i, c) for i, c in enumerate(cells) if not is_blank(c)]
        if not filled:
            continue
        sheet.used_rows += 1
        sheet.used_cols = max(sheet.used_cols, filled[-1][0] + 1)
        if len(sheet.first_rows) < NARROW_FIRST_ROWS:
            sheet.first_rows.append((number, cells))
        if len(sheet.texts) < 6:
            sheet.texts.append(fmt(filled[0][1]))
        sheet.last_rows.append((number, cells))
        numeric = sum(is_numeric_cell(c) for _, c in filled)
        is_data = len(filled) >= 3 and numeric >= len(filled) / 2
        if sheet.data_start is None:
            if is_data:
                sheet.data_start, sheet.header = number, pending_header
            elif len(filled) >= 3:
                pending_header = cells
        if sheet.data_start is None or not is_data:
            continue
        sheet.data_rows += 1
        for index, _ in filled:
            sheet.counts[index] += 1
        label = next((fmt(c) for _, c in filled if not is_numeric_cell(c)), "")
        if label and len(sheet.labels) < MAX_LABELS and (not sheet.labels or sheet.labels[-1] != label):
            sheet.labels.append(label)
    return sheet


def render_row(number: int, cells: list, sheet: SheetSummary) -> str:
    filled = [(i, c) for i, c in enumerate(cells) if not is_blank(c)]
    if len(filled) <= 2:  # títulos, unidades y notas: texto completo
        return f"{number:>5} " + " | ".join(f"{letter(i)}: {short(fmt(c), MAX_TEXT)}" for i, c in filled)
    if sheet.used_cols <= WIDE:
        limit = MAX_TEXT if sheet.used_cols <= NARROW else 60
        cells_text = [short(fmt(c), limit) if not is_blank(c) else "" for c in cells[: sheet.used_cols]]
        while cells_text and not cells_text[-1]:
            cells_text.pop()
        return f"{number:>5} " + " | ".join(cells_text)
    if cells is sheet.header and sheet.header_names():
        return f"{number:>5} (cabecera: {len(filled)} nombres; ver «Celdas con dato por columna»)"
    numeric = sum(is_numeric_cell(c) for _, c in filled)
    if numeric < len(filled) / 2:  # fila de cabecera: cada celda con su letra
        return f"{number:>5} " + "; ".join(f"{letter(i)}={short(fmt(c), 60)}" for i, c in filled)
    head = "; ".join(f"{letter(i)}={short(fmt(c), 60)}" for i, c in filled[:3])
    tail = "; ".join(f"{letter(i)}={short(fmt(c), 60)}" for i, c in filled[-3:])
    return f"{number:>5} {head} … ({len(filled)} celdas con dato) … {tail}"


def counts_line(sheet: SheetSummary) -> str:
    """Celdas con dato por columna desde la primera fila de datos."""
    if sheet.header_names():
        names = sheet.header + [None] * (sheet.used_cols - len(sheet.header))
        pairs = [
            f"{short(fmt(names[i]), 40) if not is_blank(names[i]) else letter(i)} ({sheet.counts.get(i, 0)})"
            for i in range(sheet.used_cols)
        ]
        return ", ".join(pairs)
    runs: list[str] = []
    start = 0
    for i in range(1, sheet.used_cols + 1):
        if i == sheet.used_cols or sheet.counts.get(i, 0) != sheet.counts.get(start, 0):
            span = letter(start) if i - 1 == start else f"{letter(start)}–{letter(i - 1)}"
            runs.append(f"{span}: {sheet.counts.get(start, 0)}")
            start = i
    return "; ".join(runs)


def sheet_lines(sheet: SheetSummary) -> list[str]:
    out = [
        f"### Hoja `{sheet.name}`: {sheet.used_rows} filas con dato y {sheet.used_cols} columnas usadas "
        f"(declara {sheet.declared_rows} × {sheet.declared_cols})",
        "",
    ]
    if not sheet.used_rows:
        return out + ["Hoja vacía.", ""]
    limit = NARROW_FIRST_ROWS if sheet.used_cols <= NARROW else FIRST_ROWS
    shown = sheet.first_rows[:limit]
    out += ["Primeras filas (número de fila y celdas):", "", "```text"]
    out += [render_row(number, cells, sheet) for number, cells in shown]
    out += ["```", ""]
    last_shown = shown[-1][0] if shown else 0
    tail = [(n, c) for n, c in sheet.last_rows if n > last_shown]
    if tail:
        out += ["Últimas filas:", "", "```text"]
        out += [render_row(number, cells, sheet) for number, cells in tail]
        out += ["```", ""]
    if sheet.data_start is not None:
        out += [f"Datos desde la fila {sheet.data_start}: {sheet.data_rows} filas de datos.", ""]
        if sheet.labels:
            out += [f"Etiquetas de fila ({len(sheet.labels)}): {'; '.join(short(x, 60) for x in sheet.labels)}", ""]
        out += [f"Celdas con dato por columna: {counts_line(sheet)}", ""]
    return out


def choose_sheets(sheets: list[SheetSummary]) -> list[int]:
    """Pinta la primera hoja, la última y cada estructura nueva (con tope)."""
    if len(sheets) <= 3:
        return list(range(len(sheets)))
    chosen: list[int] = []
    seen: set[tuple] = set()
    for index, sheet in enumerate(sheets):
        new = sheet.signature not in seen
        if (index in (0, len(sheets) - 1) or new) and len(chosen) < MAX_PRINTED_SHEETS:
            chosen.append(index)
        seen.add(sheet.signature)
    if len(sheets) - 1 not in chosen:
        chosen[-1] = len(sheets) - 1
    return chosen


def workbook_lines(kind: str, sheets: list[SheetSummary]) -> list[str]:
    chosen = choose_sheets(sheets)
    out = [f"Formato real: {kind}. Hojas: {len(sheets)}. Se pintan {len(chosen)}: la primera, la última y cada estructura nueva.", ""]
    for index in chosen:
        out += sheet_lines(sheets[index])
    others = [s for i, s in enumerate(sheets) if i not in chosen]
    if others:
        printed = {sheets[i].signature for i in chosen}
        reference = set(sheets[0].texts)
        out += [f"Otras hojas ({len(others)}):", ""]
        for sheet in others:
            mark = "" if sheet.signature in printed else " **Estructura sin pintar.**"
            new_texts = [short(t, 80) for t in sheet.texts if t not in reference][:2]
            texts = f" Textos propios: {' / '.join(new_texts)}." if new_texts else ""
            out.append(
                f"- `{sheet.name}`: {sheet.used_rows} filas con dato, {sheet.used_cols} columnas usadas, "
                f"datos desde la fila {sheet.data_start} ({sheet.data_rows} filas).{texts}{mark}"
            )
    return out


def profile_xls(content: bytes) -> list[str]:
    import xlrd

    book = xlrd.open_workbook(file_contents=content, on_demand=True)
    sheets = []
    for sheet in book.sheets():
        rows = (sheet.row_values(i) for i in range(sheet.nrows))
        sheets.append(summarize_sheet(sheet.name, rows, sheet.nrows, sheet.ncols))
    return workbook_lines("XLS", sheets)


def profile_xlsx(content: bytes) -> list[str]:
    from openpyxl import load_workbook

    book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    sheets = []
    for ws in book.worksheets:
        rows = (list(row) for row in ws.iter_rows(values_only=True))
        sheets.append(summarize_sheet(ws.title, rows, ws.max_row or 0, ws.max_column or 0))
    book.close()
    return workbook_lines("XLSX", sheets)


# Diseño de registro de los microdatos del Censo 2021 (D08): sus libros, sueltos o dentro de un ZIP, se pintan
# enteros, hasta LISTING_ROWS filas por hoja, porque el tratamiento necesita el código y el nombre de cada valor (T05g).
FULL_LISTING_PREFIXES = ("ine_censo21_",)
LISTING_ROWS = 3000


def profile_listing(content: bytes) -> list[str]:
    """Libro XLSX de referencia (un diseño de registro): cada fila con dato de cada hoja, con sus celdas separadas
    por ` | `."""
    from openpyxl import load_workbook

    book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    out = [f"Formato real: XLSX. Hojas: {len(book.worksheets)}. Fichero de referencia: se pintan todas las filas.", ""]
    for ws in book.worksheets:
        rows = []
        for number, row in enumerate(ws.iter_rows(values_only=True), start=1):
            cells = ["" if is_blank(cell) else short(fmt(cell), MAX_TEXT) for cell in row]
            while cells and not cells[-1]:
                cells.pop()
            if cells:
                rows.append(f"{number:>5} " + " | ".join(cells))
        out += [f"### Hoja `{ws.title}`: {len(rows)} filas con dato", "", "```text", *rows[:LISTING_ROWS]]
        if len(rows) > LISTING_ROWS:
            out.append(f"… y {len(rows) - LISTING_ROWS} filas más, sin pintar")
        out += ["```", ""]
    book.close()
    return out


def profile_zip(content: bytes, full: bool = False, depth: int = 0) -> list[str]:
    """ZIP: sus ficheros con su tamaño y el perfil de los que se pueden leer (capas shapefile; en los microdatos, el
    CSV, los libros XLSX, los scripts y los ZIP de dentro). `full` pinta los libros enteros (FULL_LISTING_PREFIXES)."""
    archive = zipfile.ZipFile(io.BytesIO(content))
    names = archive.namelist()
    if "xl/workbook.xml" in names:
        return profile_listing(content) if full else profile_xlsx(content)
    out = [f"Formato real: ZIP con {len(names)} ficheros.", "", "| Fichero | Bytes |", "|---|---|"]
    out += [f"| {md_escape(info.filename)} | {info.file_size} |" for info in archive.infolist()[:MAX_VALUES]]
    for name in names:
        if name.lower().endswith(".shp"):
            out += shapefile_lines(archive, name[:-4])
    for info in archive.infolist():
        out += member_lines(archive, info, full, depth)
    return out


# --- Microdatos en ZIP (D08, T05g) -----------------------------------------------------------------

MICRO_CHUNK = 250_000  # filas por bloque: el fichero de personas del Censo 2021 tiene millones
MICRO_VALUES = 150  # valores distintos que se cuentan por columna: la edad año a año pasa de 100
SCRIPT_LINES = 80  # primeras líneas de cada script o texto (lectura en R, SPSS o Stata: nombres y etiquetas)
SCRIPT_SUFFIXES = (".r", ".sps", ".do", ".sas", ".txt", ".md")
MAX_DEPTH = 2  # ZIP dentro de ZIP


def member_lines(archive: zipfile.ZipFile, info: zipfile.ZipInfo, full: bool, depth: int) -> list[str]:
    """Perfil de un fichero de dentro del ZIP que se puede leer; vacío para el resto (datos de R, SPSS o Stata)."""
    name = info.filename.lower()
    title = ["", f"## `{md_escape(info.filename, 200)}`", ""]
    if info.is_dir() or not info.file_size:
        return []
    if name.endswith((".zip", ".xlsx")) and depth < MAX_DEPTH:
        return title + profile_zip(archive.read(info), full, depth + 1)
    if name.endswith(".csv"):
        with archive.open(info) as stream:
            return title + profile_large_csv(stream)
    if name.endswith(".parquet"):
        return title + profile_parquet(archive.read(info))
    if name.endswith(SCRIPT_SUFFIXES):
        with archive.open(info) as stream:
            text = decode(cut_at_line(stream.read(1 << 16)))[0]
        return title + head_block(text, SCRIPT_LINES)
    return []


def cut_at_line(head: bytes) -> bytes:
    """Primeros bytes hasta el último salto de línea: un carácter UTF-8 cortado haría fallar la codificación."""
    end = head.rfind(b"\n")
    return head[: end + 1] if end > 0 else head


def micro_delimiter(first_line: str) -> str:
    return max((";", ",", "\t", "|"), key=first_line.count)


def micro_number(value: str) -> float | None:
    """Número de una celda de microdatos, con punto o con coma decimal (`10,5`)."""
    for text in (value, value.replace(",", ".") if value.count(",") == 1 and "." not in value else ""):
        try:
            return float(text)
        except ValueError:
            continue
    return None


@dataclass
class MicroColumn:
    """Recuento de una columna de microdatos: cada valor con sus filas, o, si pasa de MICRO_VALUES valores, mínimo,
    máximo y suma de los números (exactos: salen del recuento y de los bloques siguientes)."""

    counts: Counter = field(default_factory=Counter)
    overflow: bool = False
    low: float | None = None
    high: float | None = None
    total: float = 0.0
    empty: int = 0
    text: int = 0  # celdas con dato que no son números, ya pasado el tope

    def add_numbers(self, values: Iterable[tuple[str, int]]) -> None:
        for value, times in values:
            if value.strip() in EMPTY:
                self.empty += times
                continue
            number = micro_number(value)
            if number is None:
                self.text += times
                continue
            self.low = number if self.low is None else min(self.low, number)
            self.high = number if self.high is None else max(self.high, number)
            self.total += number * times

    def update(self, counts: dict[str, int]) -> None:
        if self.overflow:
            self.add_numbers(counts.items())
            return
        self.counts.update(counts)
        if len(self.counts) > MICRO_VALUES:
            self.overflow = True
            self.add_numbers(self.counts.items())
            self.counts = Counter()

    def lines(self, name: str) -> list[str]:
        if self.overflow:
            numbers = "sin números" if self.low is None else (
                f"mínimo {fmt_number(self.low)}, máximo {fmt_number(self.high)}, suma {fmt_number(self.total)}")
            return [f"- **{md_escape(name)}**: más de {MICRO_VALUES} valores distintos; {self.empty} vacíos, "
                    f"{self.text} que no son números. Números: {numbers}."]
        empty = sum(n for v, n in self.counts.items() if v.strip() in EMPTY)
        key = (lambda v: (0, micro_number(v), v) if micro_number(v) is not None else (1, 0.0, v))
        shown = "; ".join(f"{md_escape(v) if v else '(vacía)'} ({n})"
                          for v, n in sorted(self.counts.items(), key=lambda item: key(item[0])))
        return [f"- **{md_escape(name)}**: {len(self.counts)} valores distintos, {empty} vacíos.",
                f"  - Valores: {shown}"]


def profile_parquet(content: bytes) -> list[str]:
    """Parquet de microdatos, columna a columna: tipo y cada valor con su número de filas (hasta MICRO_VALUES valores;
    con más, mínimo, máximo y suma). Los microdatos del Censo 2021 traen el mismo fichero en Parquet y en CSV."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    parquet = pq.ParquetFile(pa.BufferReader(content))
    schema = parquet.schema_arrow
    out = [f"Parquet de microdatos. Filas: {parquet.metadata.num_rows}. Columnas: {len(schema)}.", "",
           "Columnas (tipo; cada valor con su número de filas):", ""]
    for field_ in schema:
        counts = pc.value_counts(parquet.read(columns=[field_.name]).column(0))
        column = MicroColumn()
        column.update({"" if value is None else str(value): number for value, number in
                       zip(counts.field("values").to_pylist(), counts.field("counts").to_pylist())})
        lines = column.lines(field_.name)
        out += [lines[0].replace(f"**{md_escape(field_.name)}**:", f"**{md_escape(field_.name)}** ({field_.type}):", 1),
                *lines[1:]]
    return out


def profile_large_csv(stream: IO[bytes]) -> list[str]:
    """CSV de microdatos dentro de un ZIP, por bloques de MICRO_CHUNK filas: cabecera, primeras líneas y, por columna,
    cada valor con su número de filas (hasta MICRO_VALUES valores; con más, mínimo, máximo y suma)."""
    import pandas as pd

    head = cut_at_line(stream.read(1 << 16))
    text, encoding = decode(head)
    delimiter = micro_delimiter(text.splitlines()[0] if text else "")
    stream.seek(0)
    columns: dict[str, MicroColumn] = {}
    rows = 0
    for chunk in pd.read_csv(stream, sep=delimiter, dtype=str, keep_default_na=False, encoding=encoding,
                             chunksize=MICRO_CHUNK):
        rows += len(chunk)
        for name in chunk.columns:
            columns.setdefault(name, MicroColumn()).update(chunk[name].value_counts().to_dict())
    shown = "tabulador" if delimiter == "\t" else f"`{delimiter}`"
    out = [f"CSV de microdatos. Codificación: {encoding}. Separador: {shown}. Filas de datos: {rows}. "
           f"Columnas: {len(columns)}.", ""]
    out += head_block(text)
    out += ["Columnas (cada valor con su número de filas):", ""]
    for name, column in columns.items():
        out += column.lines(name)
    return out


# --- Capas shapefile (G02, T05e) ------------------------------------------------------------------

SHAPE_TYPES = {0: "nula", 1: "punto", 3: "polilínea", 5: "polígono", 8: "multipunto", 11: "punto Z",
               13: "polilínea Z", 15: "polígono Z", 18: "multipunto Z", 21: "punto M", 23: "polilínea M",
               25: "polígono M", 28: "multipunto M", 31: "multiparche"}
DBF_ROWS = 60  # registros del .dbf que se pintan enteros; si hay más, los primeros y los últimos
XML_LINES = 60  # textos del .shp.xml (metadatos de ArcGIS: título, resumen, créditos, limitaciones de uso)


def member(archive: zipfile.ZipFile, stem: str, extension: str) -> bytes | None:
    """Fichero `stem + extension` del ZIP, sin distinguir mayúsculas en la extensión."""
    wanted = (stem + extension).lower()
    for name in archive.namelist():
        if name.lower() == wanted:
            return archive.read(name)
    return None


def shp_header(content: bytes) -> list[str]:
    """Tipo de geometría y caja (xmin, ymin, xmax, ymax) de la cabecera de 100 bytes del `.shp`."""
    import struct

    if len(content) < 100 or struct.unpack(">i", content[:4])[0] != 9994:
        return ["Cabecera del `.shp` no válida."]
    shape_type = struct.unpack("<i", content[32:36])[0]
    box = struct.unpack("<4d", content[36:68])
    return [f"Geometría: {SHAPE_TYPES.get(shape_type, shape_type)} (tipo {shape_type}). "
            f"Caja: x {box[0]:.1f} … {box[2]:.1f}; y {box[1]:.1f} … {box[3]:.1f}."]


def read_dbf(content: bytes, encoding: str) -> tuple[list[tuple[str, str, int, int]], list[list[str]]]:
    """Campos (nombre, tipo, longitud, decimales) y registros de un `.dbf` (dBase III), como texto."""
    import struct

    count, header_size, record_size = struct.unpack("<IHH", content[4:12])
    fields = []
    for start in range(32, header_size - 1, 32):
        block = content[start:start + 32]
        if block[0] == 0x0D:
            break
        name = block[:11].split(b"\0", 1)[0].decode("ascii", "replace")
        fields.append((name, chr(block[11]), block[16], block[17]))
    records = []
    for index in range(count):
        start = header_size + index * record_size
        row = content[start:start + record_size]
        if not row or row[:1] == b"*":  # registro borrado
            continue
        cells, position = [], 1
        for _, _, length, _ in fields:
            cells.append(row[position:position + length].decode(encoding, "replace").strip())
            position += length
        records.append(cells)
    return fields, records


def xml_texts(content: bytes) -> list[str]:
    """Textos de los metadatos XML del `.shp.xml`: etiqueta y texto, sin miniaturas ni bloques largos."""
    from xml.etree import ElementTree

    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError as exc:
        return [f"XML no válido: {exc}"]
    lines = []
    for element in root.iter():
        text = " ".join((element.text or "").split())
        if len(text) < 2 or len(text) > 2000 or re.fullmatch(r"[A-Za-z0-9+/=]{200,}", text):
            continue
        lines.append(f"- {element.tag}: {short(text, MAX_TEXT)}")
        if len(lines) >= XML_LINES:
            lines.append("- (más textos sin pintar)")
            break
    return lines


def shapefile_lines(archive: zipfile.ZipFile, stem: str) -> list[str]:
    """Proyección (`.prj`), codificación (`.cpg`), geometría (`.shp`), campos y registros (`.dbf`) y metadatos."""
    out = ["", f"### Capa `{stem}`", ""]
    prj, cpg, shp, dbf, xml = (member(archive, stem, ext) for ext in (".prj", ".cpg", ".shp", ".dbf", ".shp.xml"))
    encoding = (cpg or b"").decode("ascii", "replace").strip() or "latin-1"
    out.append(f"- Proyección (`.prj`): {short(prj.decode('latin-1').strip(), 700) if prj else 'sin fichero'}")
    out.append(f"- Codificación (`.cpg`): {encoding if cpg else 'sin fichero (se lee como latin-1)'}")
    if shp:
        out += [f"- {line}" for line in shp_header(shp)]
    if dbf:
        try:
            fields, records = read_dbf(dbf, encoding)
        except (LookupError, ValueError, IndexError) as exc:
            out += [f"`.dbf` no legible: {exc}"]
        else:
            out += ["", f"Campos del `.dbf` ({len(fields)}) y {len(records)} registros:", "",
                    "| Campo | Tipo | Longitud | Decimales |", "|---|---|---|---|"]
            out += [f"| {md_escape(name)} | {kind} | {length} | {places} |" for name, kind, length, places in fields]
            shown = records if len(records) <= DBF_ROWS else records[:FIRST_ROWS] + [["…"]] + records[-LAST_ROWS:]
            out += ["", "```text", " | ".join(name for name, *_ in fields)]
            out += [" | ".join(short(cell, 60) for cell in row) for row in shown]
            out += ["```"]
    if xml:
        out += ["", "Metadatos (`.shp.xml`):", ""] + xml_texts(xml)
    return out


def profile_html(content: bytes) -> list[str]:
    import pandas as pd

    text, encoding = decode(content)
    tables = pd.read_html(io.StringIO(text), header=None)
    sheets = [
        summarize_sheet(f"tabla {number}", (list(r) for r in table.values.tolist()), table.shape[0], table.shape[1])
        for number, table in enumerate(tables, start=1)
    ]
    return [f"HTML ({encoding}) con {len(tables)} tablas.", ""] + workbook_lines("HTML", sheets)


# --- Perfiles e índice --------------------------------------------------------------------------

def profile_content(source: Source, content: bytes) -> list[str]:
    found = detect_format(content)
    if source.method == "BDE-CSV":
        return profile_bde_csv(content)
    if found == "csv":
        return profile_csv(content, source.method)
    if found == "zip":
        return profile_zip(content, full=source.key.startswith(FULL_LISTING_PREFIXES))
    handlers = {"json": profile_json, "xls": profile_xls, "html": profile_html}
    if found not in handlers:
        return [f"Formato no reconocido: {found}."]
    return handlers[found](content)


def profile_text(source: Source, content: bytes, manifest_row: dict[str, str]) -> tuple[str, str]:
    """Texto del perfil y error al perfilar (vacío si todo fue bien)."""
    header = [
        f"# Perfil de `{source.key}`",
        "",
        f"- Fuente: {source.agency}. Método: {source.method}. Series: {', '.join(source.series)}.",
        f"- URL: {source.url}",
        f"- Nota del registro: {source.note or '—'}",
        f"- Descarga: {manifest_row.get('fecha_utc', '')}. Bytes: {len(content)}. "
        f"sha256: `{manifest_row.get('sha256', '')[:16]}…`. Formato detectado: {detect_format(content)}.",
        f"- Cabeceras HTTP: Content-Type `{manifest_row.get('content_type', '') or '—'}`; "
        f"Last-Modified `{manifest_row.get('last_modified', '') or '—'}`.",
        "",
    ]
    error = ""
    try:
        body = profile_content(source, content)
    except Exception as exc:  # un perfil que falla no para el resto
        error = f"{type(exc).__name__}: {short(exc, 300)}"
        body = [f"Error al perfilar: {error}"]
    return "\n".join(header + body).rstrip() + "\n", error


STALE_PREFIX = "> Aviso: la descarga"


def mark_stale(path: Path, row: dict[str, str]) -> None:
    """Avisa en un perfil viejo de que la última descarga falló y de qué descarga es el perfil."""
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if not line.startswith(STALE_PREFIX)]
    warning = (
        f"{STALE_PREFIX} del {row.get('fecha_utc', '')} falló ({row.get('error', '')}). "
        f"Este perfil es de la descarga del {row.get('fecha_ok', '') or 'fecha desconocida'}."
    )
    lines[1:1] = ["", warning]
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_profiles(keys: set[str] | None = None, raw: Path = RAW, profiles: Path = PROFILES) -> tuple[list[str], list[str]]:
    """Escribe los perfiles de los ficheros descargados y el índice. Devuelve (perfilados, con error)."""
    manifest = read_manifest(raw / MANIFEST.name)
    profiles.mkdir(parents=True, exist_ok=True)
    done, failed = [], []
    for source in REGISTRY:
        if keys and source.key not in keys:
            continue
        path = raw / source.filename
        target = profiles / f"{source.key}.md"
        row = manifest.get(source.key, {})
        if not path.exists():
            if target.exists() and row.get("estado") == "error":
                mark_stale(target, row)
            continue
        text, error = profile_text(source, path.read_bytes(), row)
        target.write_text(text, encoding="utf-8")
        done.append(source.key)
        print(f"perfil {source.key}" + (f" ERROR {error}" if error else ""), flush=True)
        if error:
            failed.append(source.key)
    for key in remove_orphans(profiles):
        print(f"perfil {key} borrado: la clave ya no está en el registro", flush=True)
    write_index(manifest, profiles)
    return done, failed


def remove_orphans(profiles: Path) -> list[str]:
    """Borra los perfiles de las claves que salieron del registro (T05g: la API del Censo 2021). Devuelve sus claves."""
    keys = {source.key for source in REGISTRY}
    orphans = sorted(path for path in profiles.glob("*.md") if path.name != "INDEX.md" and path.stem not in keys)
    for path in orphans:
        path.unlink()
    return [path.stem for path in orphans]


def write_index(manifest: dict[str, dict[str, str]], profiles: Path) -> None:
    lines = [
        "# Perfiles de los ficheros descargados",
        "",
        "| Clave | Series | Estado | Formato | Bytes | Último fichero bueno | Error |",
        "|---|---|---|---|---|---|---|",
    ]
    for source in REGISTRY:
        row = manifest.get(source.key, {})
        name = f"[{source.key}]({source.key}.md)" if (profiles / f"{source.key}.md").exists() else source.key
        lines.append(
            f"| {name} | {', '.join(source.series)} | {row.get('estado', 'sin descargar')} | "
            f"{row.get('formato', '')} | {row.get('bytes', '')} | {row.get('fecha_ok', '')} | "
            f"{md_escape(row.get('error', ''))} |"
        )
    (profiles / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str]) -> int:
    done, failed = write_profiles(set(argv) or None)
    print(f"{len(done)} perfiles escritos en {PROFILES}. Con error: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
