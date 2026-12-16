"""Descarga los ficheros del registro en `data/raw/` y escribe `data/raw/manifest.csv` (T05a).

Corre en GitHub Actions (`.github/workflows/datos.yml`): el entorno de Claude no llega a las fuentes.
Un fallo no para el resto. El manifiesto se escribe tras cada fichero, para no perderlo si el
trabajo se corta. Uso: `python -m src.data.fetch [clave ...]`.
Salida: 0 si todo bajó bien, 1 si falló algún fichero y 2 si una clave no está en el registro.
`python -m src.data.fetch --faltan` no descarga: escribe las claves cuyo fichero falta en `data/raw/` o no es el
último bueno del manifiesto. El flujo baja solo esas cuando restaura `data/raw/` de su caché (T05b).
Un fichero grande que casi no cambia (`Source.revalidate`) no se vuelve a bajar si el de `data/raw/` es el último
bueno y el servidor da, por HEAD, la misma fecha (`Last-Modified`) y el mismo tamaño (T05g).
"""
import csv
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Mapping, Protocol
from urllib.parse import urlparse

import requests
from requests import certs

from src.data.sources import REGISTRY, Source

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MANIFEST = RAW / "manifest.csv"
CERTIFICATES = Path(__file__).with_name("certificados")  # intermedios que un servidor no envía (T14d)
CA_BUNDLE = Path(tempfile.gettempdir()) / "vivienda-espana-ca.pem"  # certifi más esos intermedios

# Conexión y silencio máximo entre dos bloques de bytes, en segundos. No es la duración total:
# SERPAVI (unos 68 MB) baja igual con este tope.
TIMEOUT = (15, 60)
RETRIES = 3  # intentos por fichero
BACKOFF = 5.0  # segundos antes del segundo intento; se dobla en el tercero
PAUSE = 1.0  # pausa entre peticiones al mismo servidor
HOST_FAILURES = 2  # ficheros seguidos sin respuesta de un servidor: se omite el resto de sus ficheros
USER_AGENT = "vivienda-espana/0.1 (+https://github.com/kirilenko47/vivienda-espana)"
RETRY_STATUS = {429, 500, 502, 503, 504}
NUMERIC_CELL = re.compile(rb"<td[^>]*>\s*-?[\d.,]+\s*</td>", re.I)
TITLE = re.compile(rb"<title[^>]*>(.*?)</title>", re.I | re.S)
TAG = re.compile(rb"<[^>]*>")
DETAIL_CHARS = 160  # caracteres de una respuesta de error que pasan al manifiesto

FIELDS = [
    "clave", "url", "estado", "http", "formato", "bytes", "sha256", "fecha_utc",
    "content_type", "last_modified", "error", "sha256_ok", "fecha_ok",
]


class Response(Protocol):
    status_code: int
    content: bytes
    headers: Mapping[str, str]


class Session(Protocol):
    def get(self, url: str, timeout: tuple[int, int]) -> Response: ...

    def head(self, url: str, timeout: tuple[int, int]) -> Response: ...


@dataclass
class Result:
    clave: str
    url: str
    estado: str  # ok o error
    http: str = ""
    formato: str = ""
    bytes: int = 0
    sha256: str = ""
    fecha_utc: str = ""
    content_type: str = ""
    last_modified: str = ""
    error: str = ""


def detect_format(content: bytes) -> str:
    """Formato real por los primeros bytes: xls, zip (también XLSX), pdf, gzip, html, xml, json, csv,
    binario o vacio."""
    if content.startswith(b"\xd0\xcf\x11\xe0"):
        return "xls"
    if content.startswith(b"PK\x03\x04"):
        return "zip"
    if content.startswith(b"%PDF"):
        return "pdf"
    if content.startswith(b"\x1f\x8b"):
        return "gzip"
    head = content[:4096].lstrip(b"\xef\xbb\xbf \t\r\n")
    if not head:
        return "vacio"
    if b"\x00" in head:
        return "binario"
    lower = head.lower()
    if lower.startswith(b"<"):
        return "xml" if lower.startswith(b"<?xml") and b"<html" not in lower else "html"
    if head[:1] in (b"{", b"["):
        return "json"
    return "csv"


ACCEPTED = {
    "csv": {"csv"},
    "json": {"json"},
    "xls": {"xls", "zip", "html"},  # el Boletín online puede servir XLSX o una tabla HTML
    "xlsx": {"zip"},
    "zip": {"zip"},
}


def check_csv(source: Source, content: bytes) -> str:
    first = content.lstrip(b"\xef\xbb\xbf").split(b"\n", 1)[0]
    return "" if (b";" in first or b"," in first) else "CSV sin separador en la primera línea"


def check_json(source: Source, content: bytes) -> str:
    try:
        doc = json.loads(content)
    except ValueError as exc:
        return f"JSON no válido: {exc}"[:200]
    if source.method == "EUROSTAT":
        ok = isinstance(doc, dict) and {"id", "dimension", "value"} <= set(doc)
        return "" if ok else "JSON sin la estructura JSON-stat de Eurostat (id, dimension, value)"
    if source.method == "OCDE":
        data = doc.get("data", doc) if isinstance(doc, dict) else {}
        return "" if isinstance(data, dict) and "dataSets" in data else "JSON sin dataSets (SDMX-JSON)"
    if source.method == "INE-API":
        ok = isinstance(doc, list) and doc and isinstance(doc[0], dict) and "Id" in doc[0]
        return "" if ok else "JSON de la API del INE sin la lista esperada"
    return ""


def check_zip(source: Source, content: bytes) -> str:
    try:
        names = zipfile.ZipFile(io.BytesIO(content)).namelist()
    except zipfile.BadZipFile as exc:
        return f"ZIP no válido: {exc}"[:200]
    if source.format in {"xls", "xlsx"} and "xl/workbook.xml" not in names:
        return "ZIP que no es un libro XLSX"
    return "" if names else "ZIP vacío"


def check_html(source: Source, content: bytes) -> str:
    """El Boletín puede servir una tabla HTML. Una página de error o de mantenimiento no trae cifras."""
    return "" if len(NUMERIC_CELL.findall(content)) >= 10 else "HTML sin tabla de cifras: probablemente una página de error"


VALIDATORS: dict[str, Callable[[Source, bytes], str]] = {
    "csv": check_csv,
    "json": check_json,
    "zip": check_zip,
    "html": check_html,
}


def check_content(source: Source, content: bytes) -> tuple[str, str]:
    """Devuelve (formato detectado, error). El error está vacío si el contenido vale."""
    found = detect_format(content)
    if found not in ACCEPTED[source.format]:
        return found, f"se esperaba {source.format} y llegó {found}"
    validator = VALIDATORS.get(found)
    return found, validator(source, content) if validator else ""


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_with_retries(
    session: Session, url: str, sleep: Callable[[float], None]
) -> tuple[Response | None, str]:
    """Pide la URL hasta RETRIES veces. Devuelve la última respuesta y el último error de red."""
    response: Response | None = None
    error = ""
    for attempt in range(RETRIES):
        if attempt:
            sleep(BACKOFF * 2 ** (attempt - 1))
        try:
            response = session.get(url, timeout=TIMEOUT)
            error = ""
        except requests.RequestException as exc:
            response, error = None, f"{type(exc).__name__}: {exc}"[:300]
            continue
        if response.status_code not in RETRY_STATUS:
            break
    return response, error


def error_detail(response: Response) -> str:
    """Qué dice una respuesta de error: título de la página (o su texto, sin etiquetas) y, si hubo redirecciones, sus
    códigos y la URL final. "HTTP 404" solo no dice qué página respondió (T05g: la de error del INE)."""
    head = (response.content or b"")[:4096]
    title = TITLE.search(head)
    text = title[1] if title else TAG.sub(b" ", head)
    snippet = " ".join(text.decode("utf-8", "replace").split())[:DETAIL_CHARS]
    redirects = [str(getattr(step, "status_code", "")) for step in getattr(response, "history", None) or []]
    via = f" tras redirigir ({', '.join(redirects)}) a {getattr(response, 'url', '')}" if redirects else ""
    return via + (f": {snippet}" if snippet else "")


def fetch_one(source: Source, session: Session, raw: Path, sleep: Callable[[float], None]) -> Result:
    response, error = get_with_retries(session, source.url, sleep)
    result = Result(source.key, source.url, "error", fecha_utc=now_utc(), error=error)
    if response is None:
        return result
    content = response.content
    headers = getattr(response, "headers", {}) or {}
    found, error = check_content(source, content)
    if response.status_code != 200:
        error = f"HTTP {response.status_code}{error_detail(response)}"
    if not error:
        (raw / source.filename).write_bytes(content)
    result.estado = "error" if error else "ok"
    result.http = str(response.status_code)
    result.formato = found
    result.bytes = len(content)
    result.sha256 = hashlib.sha256(content).hexdigest()
    result.content_type = headers.get("Content-Type", "")
    result.last_modified = headers.get("Last-Modified", "")
    result.error = error
    return result


UNCHANGED = "HEAD 200"  # columna `http` de un fichero que no se volvió a bajar: HEAD da su fecha y su tamaño


def unchanged(source: Source, session: Session, raw: Path, previous: dict[str, str] | None) -> Result | None:
    """Resultado sin descarga si el fichero de `raw` es el último bueno del manifiesto y el servidor da, por HEAD, su
    misma fecha y su mismo tamaño; None si hay que bajarlo (también si HEAD falla o el servidor no da la fecha)."""
    path = raw / source.filename
    if not source.revalidate or not previous or not path.exists():
        return None
    good, modified, size = previous.get("sha256_ok", ""), previous.get("last_modified", ""), previous.get("bytes", "")
    if not good or not modified or previous.get("sha256") != good or sha256_file(path) != good:
        return None
    try:
        response = session.head(source.url, timeout=TIMEOUT)
    except requests.RequestException:
        return None
    headers = getattr(response, "headers", {}) or {}
    if response.status_code != 200 or headers.get("Last-Modified") != modified or headers.get("Content-Length") != size:
        return None
    return Result(source.key, source.url, "ok", http=UNCHANGED, formato=previous.get("formato", ""), bytes=int(size),
                  sha256=good, fecha_utc=now_utc(), content_type=headers.get("Content-Type", ""),
                  last_modified=modified)


def fetch_all(
    sources: tuple[Source, ...] | list[Source],
    session: Session,
    raw: Path = RAW,
    sleep: Callable[[float], None] | None = None,
    manifest: Path | None = None,
) -> list[Result]:
    """Descarga cada fichero con una pausa entre peticiones al mismo servidor.

    Si un servidor no responde en HOST_FAILURES ficheros seguidos, el resto de sus ficheros se omite.
    Con `manifest`, el manifiesto se escribe tras cada fichero, y un fichero con `revalidate` que no cambió no se baja.
    """
    sleep = sleep or time.sleep
    raw.mkdir(parents=True, exist_ok=True)
    previous = read_manifest(manifest) if manifest is not None else {}
    last_call: dict[str, float] = {}
    silent: dict[str, int] = {}
    results = []
    for source in sources:
        host = urlparse(source.url).hostname or ""
        if silent.get(host, 0) >= HOST_FAILURES:
            result = Result(
                source.key, source.url, "error", fecha_utc=now_utc(),
                error=f"omitido: {host} no respondió en {HOST_FAILURES} ficheros seguidos",
            )
        else:
            if host in last_call:
                sleep(PAUSE)
            try:
                result = (unchanged(source, session, raw, previous.get(source.key))
                          or fetch_one(source, session, raw, sleep))
            except Exception as exc:  # un fallo no para el resto
                result = Result(source.key, source.url, "error", fecha_utc=now_utc(), error=f"{type(exc).__name__}: {exc}"[:300])
            last_call[host] = time.monotonic()
            silent[host] = silent.get(host, 0) + 1 if not result.http else 0
        results.append(result)
        if manifest is not None:
            write_manifest([result], manifest)
        note = "sin cambios: no se vuelve a bajar" if result.http == UNCHANGED else result.error
        print(f"{result.estado:5} {result.http:3} {result.bytes:>10} {source.key} {note}", flush=True)
    return results


def read_manifest(path: Path = MANIFEST) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {row["clave"]: row for row in csv.DictReader(handle)}


def last_good(previous: dict[str, str] | None) -> tuple[str, str]:
    """sha256 y fecha del último fichero bueno según la fila anterior del manifiesto."""
    if not previous:
        return "", ""
    if previous.get("sha256_ok"):
        return previous["sha256_ok"], previous.get("fecha_ok", "")
    if previous.get("estado") == "ok":  # manifiestos anteriores a estas columnas
        return previous.get("sha256", ""), previous.get("fecha_utc", "")
    return "", ""


def write_manifest(results: list[Result], path: Path = MANIFEST) -> None:
    """Escribe el manifiesto ordenado por clave, para que git muestre cada cambio.

    Conserva las filas de las claves del registro que esta ejecución no descargó, y en cada fila
    el sha256 y la fecha del último fichero bueno (`sha256_ok`, `fecha_ok`).
    """
    valid = {source.key for source in REGISTRY}
    rows = {key: row for key, row in read_manifest(path).items() if key in valid}
    for result in results:
        row = {key: str(value) for key, value in asdict(result).items()}
        if result.estado == "ok":
            row["sha256_ok"], row["fecha_ok"] = result.sha256, result.fecha_utc
        else:
            row["sha256_ok"], row["fecha_ok"] = last_good(rows.get(result.clave))
        rows[result.clave] = row
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for key in sorted(rows):
            writer.writerow({field: rows[key].get(field, "") for field in FIELDS})


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def missing(raw: Path = RAW, manifest: Path = MANIFEST) -> list[str]:
    """Claves sin fichero en `raw`, o cuyo fichero no es el último bueno del manifiesto (una caché de otro mes)."""
    rows = read_manifest(manifest)
    keys = []
    for source in REGISTRY:
        path = raw / source.filename
        good = rows.get(source.key, {}).get("sha256_ok", "")
        if not good or not path.exists() or sha256_file(path) != good:
            keys.append(source.key)
    return keys


def ca_bundle(out: Path = CA_BUNDLE, extra: Path = CERTIFICATES) -> Path:
    """Escribe en `out` las raíces de certifi, las que requests usa por defecto, seguidas de los certificados de
    `extra`, y devuelve `out`. En `extra` solo hay intermedios que un servidor no envía (T14d)."""
    parts = [Path(certs.where()).read_bytes()]
    parts += [pem.read_bytes() for pem in sorted(extra.glob("*.pem"))]
    out.write_bytes(b"\n".join(parts))
    return out


def make_session(bundle: Path = CA_BUNDLE) -> requests.Session:
    """Sesión con el User-Agent del proyecto que confía en certifi y en los intermedios de `src/data/certificados/`.

    Un servidor tiene que enviar su certificado con los intermedios que lo unen a una raíz. www.ine.es dejó de
    enviar el suyo entre el 30 de noviembre y el 4 de diciembre de 2026: un navegador lo busca solo y Python no, así
    que cada descarga del INE fallaba con «unable to get local issuer certificate» (T14d). Con el intermedio en el
    almacén, la cadena llega a la raíz de certifi y se comprueba como siempre: firmas, fechas y nombre del servidor.
    Si están definidas `REQUESTS_CA_BUNDLE` o `CURL_CA_BUNDLE`, requests usa esas en lugar de esta (en Actions no).
    """
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    session.verify = str(ca_bundle(bundle))
    return session


def main(argv: list[str], session: Session | None = None, manifest: Path = MANIFEST, raw: Path = RAW) -> int:
    if argv == ["--faltan"]:
        print(" ".join(missing(raw, manifest)))
        return 0
    keys = set(argv)
    unknown = keys - {source.key for source in REGISTRY}
    if unknown:
        print(f"Claves que no están en el registro: {sorted(unknown)}", file=sys.stderr)
        return 2
    sources = [source for source in REGISTRY if not keys or source.key in keys]
    results = fetch_all(sources, session or make_session(), raw=raw, manifest=manifest)
    failed = [r for r in results if r.estado != "ok"]
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for result in failed:
            print(f"::warning title=Descarga fallida::{result.clave}: {result.error}")
    print(f"{len(results) - len(failed)} de {len(results)} ficheros descargados. Errores: {[r.clave for r in failed]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
