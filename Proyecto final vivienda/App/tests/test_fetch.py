"""Prueba la descarga (`src/data/fetch.py`) con un HTTP falso: sin red."""
import base64
import csv
import hashlib
import io
import json
import re
import ssl
import zipfile
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path

import pytest
import requests

from src.data import fetch
from src.data.sources import REGISTRY, Source

CSV = b"\xef\xbb\xbfPeriodo;Total\n2026T2;111,095\n"
HTML_ERROR = b"<!DOCTYPE html><html><body>Servicio no disponible</body></html>"
XLS_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64
HTML_TABLE = b"<html><body><table><tr>" + b"".join(b"<td>%d</td>" % (1000 + i) for i in range(12)) + b"</tr></table></body></html>"
HTML_LAYOUT = b"<html><body><table><tr><td>Servicio en mantenimiento</td></tr></table></body></html>"
JSON_STAT = json.dumps({"id": ["geo"], "dimension": {"geo": {}}, "value": {}}).encode()


def zip_bytes(names: list[str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in names:
            archive.writestr(name, b"x")
    return buffer.getvalue()


@dataclass
class FakeResponse:
    status_code: int
    content: bytes
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class FakeSession:
    """Devuelve, para cada URL, la siguiente respuesta de su lista (o lanza la excepción)."""

    answers: dict[str, list[object]]
    calls: list[str] = field(default_factory=list)
    heads: dict[str, list[object]] = field(default_factory=dict)  # respuestas a HEAD, como `answers`
    head_calls: list[str] = field(default_factory=list)

    def get(self, url: str, timeout: tuple[int, int]) -> FakeResponse:
        self.calls.append(url)
        answer = self.answers[url].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer  # type: ignore[return-value]

    def head(self, url: str, timeout: tuple[int, int]) -> FakeResponse:
        self.head_calls.append(url)
        answer = self.heads[url].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer  # type: ignore[return-value]


def source(key: str, method: str = "INE-CSV", host: str = "www.ine.es") -> Source:
    return Source(key, "INE", method, f"https://{host}/{key}", ("P01",))


def run(sources: list[Source], session: FakeSession, tmp_path: Path, manifest: Path | None = None):
    sleeps: list[float] = []
    results = fetch.fetch_all(sources, session, raw=tmp_path, sleep=sleeps.append, manifest=manifest)
    return results, sleeps


def test_ok_file_is_saved_with_hash_and_headers(tmp_path: Path) -> None:
    src = source("ine_1")
    headers = {"Content-Type": "text/csv", "Last-Modified": "Wed, 07 Oct 2026 09:00:00 GMT"}
    results, _ = run([src], FakeSession({src.url: [FakeResponse(200, CSV, headers)]}), tmp_path)
    result = results[0]
    assert result.estado == "ok" and result.http == "200" and result.formato == "csv"
    assert (tmp_path / "ine_1.csv").read_bytes() == CSV
    assert result.bytes == len(CSV) and len(result.sha256) == 64
    assert result.content_type == "text/csv" and result.last_modified.startswith("Wed, 07 Oct 2026")


@pytest.mark.parametrize(
    "content, fragment",
    [
        (HTML_ERROR, "llegó html"),
        (b"%PDF-1.7\n...", "llegó pdf"),
        (b"\x1f\x8b\x08\x00", "llegó gzip"),
        (b"<body>Error</body>", "llegó html"),
        (b"sin separador\n", "sin separador"),
        (b"", "llegó vacio"),
    ],
)
def test_csv_rejects_other_content(tmp_path: Path, content: bytes, fragment: str) -> None:
    src = source("ine_2")
    results, _ = run([src], FakeSession({src.url: [FakeResponse(200, content)]}), tmp_path)
    assert results[0].estado == "error" and fragment in results[0].error
    assert not (tmp_path / "ine_2.csv").exists()


@pytest.mark.parametrize("content", [XLS_OLE, HTML_TABLE, zip_bytes(["xl/workbook.xml"])])
def test_bulletin_accepts_xls_xlsx_and_html_tables(tmp_path: Path, content: bytes) -> None:
    src = source("bol_1", method="BOL-XLS", host="apps.fomento.gob.es")
    results, _ = run([src], FakeSession({src.url: [FakeResponse(200, content)]}), tmp_path)
    assert results[0].estado == "ok", results[0].error


@pytest.mark.parametrize("content", [HTML_ERROR, HTML_LAYOUT, zip_bytes(["otra_cosa.txt"]), CSV])
def test_bulletin_rejects_error_pages_and_other_files(tmp_path: Path, content: bytes) -> None:
    src = source("bol_2", method="BOL-XLS", host="apps.fomento.gob.es")
    results, _ = run([src], FakeSession({src.url: [FakeResponse(200, content)]}), tmp_path)
    assert results[0].estado == "error"


def test_json_must_have_the_expected_structure(tmp_path: Path) -> None:
    good = source("eurostat_1", method="EUROSTAT", host="ec.europa.eu")
    bad = source("eurostat_2", method="EUROSTAT", host="ec.europa.eu")
    api = source("ine_api_1", method="INE-API", host="servicios.ine.es")
    session = FakeSession({
        good.url: [FakeResponse(200, JSON_STAT)],
        bad.url: [FakeResponse(200, b'{"error": "dataset not found"}')],
        api.url: [FakeResponse(200, b'[{"Id": 1, "Nombre": "Tabla"}]')],
    })
    results, _ = run([good, bad, api], session, tmp_path)
    assert [r.estado for r in results] == ["ok", "error", "ok"]
    assert "JSON-stat" in results[1].error


def test_detect_format_names() -> None:
    assert fetch.detect_format(b"<?xml version='1.0'?><a/>") == "xml"
    assert fetch.detect_format(b"\n" * 600) == "vacio"
    assert fetch.detect_format(b"a;b\x00c") == "binario"
    assert fetch.detect_format(b"PK\x03\x04rest") == "zip"


def test_retries_server_errors_then_succeeds(tmp_path: Path) -> None:
    src = source("ine_3")
    session = FakeSession({src.url: [FakeResponse(503, b""), FakeResponse(200, CSV)]})
    results, sleeps = run([src], session, tmp_path)
    assert results[0].estado == "ok" and len(session.calls) == 2
    assert sleeps == [fetch.BACKOFF]


def test_client_error_is_not_retried(tmp_path: Path) -> None:
    src = source("ine_4")
    session = FakeSession({src.url: [FakeResponse(404, HTML_ERROR)]})
    results, _ = run([src], session, tmp_path)
    assert results[0].estado == "error" and results[0].error == "HTTP 404: Servicio no disponible"
    assert len(session.calls) == 1


@dataclass
class Redirected(FakeResponse):
    url: str = ""
    history: list[FakeResponse] = field(default_factory=list)


def test_error_detail_gives_the_page_title_and_the_redirects() -> None:
    page = b"<html><head><title>P\xc3\xa1gina no encontrada</title></head><body>Men\xc3\xba</body></html>"
    answer = Redirected(404, page, url="https://www.ine.es/Censo2021/api/", history=[FakeResponse(301, b"")])
    assert fetch.error_detail(answer) == " tras redirigir (301) a https://www.ine.es/Censo2021/api/: Página no encontrada"
    assert fetch.error_detail(FakeResponse(404, b'{"error": "' + b"x" * 300 + b'"}')) == ": " + ('{"error": "' + "x" * 300)[:160]
    assert fetch.error_detail(FakeResponse(500, b"")) == ""


def test_a_failure_does_not_stop_the_rest(tmp_path: Path) -> None:
    bad, good = source("ine_5"), source("ine_6")
    timeout = requests.Timeout("lectura lenta")
    session = FakeSession({bad.url: [timeout] * fetch.RETRIES, good.url: [FakeResponse(200, CSV)]})
    results, sleeps = run([bad, good], session, tmp_path)
    assert [r.estado for r in results] == ["error", "ok"]
    assert "Timeout" in results[0].error and results[0].http == ""
    assert fetch.PAUSE in sleeps  # misma máquina: pausa entre peticiones


def test_silent_server_is_skipped_after_two_files(tmp_path: Path) -> None:
    """Un servidor que no responde no se come la ejecución: tras dos ficheros, se omite el resto."""
    files = [source(f"bol_{i}", method="BOL-XLS", host="apps.fomento.gob.es") for i in range(4)]
    other = source("ine_7")
    timeout = requests.Timeout("sin respuesta")
    answers = {s.url: [timeout] * fetch.RETRIES for s in files}
    answers[other.url] = [FakeResponse(200, CSV)]
    session = FakeSession(answers)
    results, _ = run(files + [other], session, tmp_path)
    assert [r.estado for r in results] == ["error"] * 4 + ["ok"]
    assert "omitido: apps.fomento.gob.es no respondió" in results[2].error
    assert files[2].url not in session.calls and files[3].url not in session.calls


def test_no_pause_between_different_hosts(tmp_path: Path) -> None:
    a, b = source("ine_8"), source("mivau_1", method="MIVAU-CSV", host="cdn.mivau.gob.es")
    session = FakeSession({a.url: [FakeResponse(200, CSV)], b.url: [FakeResponse(200, CSV)]})
    _, sleeps = run([a, b], session, tmp_path)
    assert sleeps == []


def read(manifest: Path) -> list[dict[str, str]]:
    with manifest.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_manifest_is_written_after_each_file_and_keeps_last_good(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    a, b = source("ine_9"), source("ine_10")
    monkeypatch.setattr(fetch, "REGISTRY", (a, b))
    manifest = tmp_path / "manifest.csv"
    session = FakeSession({a.url: [FakeResponse(200, CSV)], b.url: [FakeResponse(200, CSV)]})
    run([a, b], session, tmp_path, manifest)
    first = {r["clave"]: r for r in read(manifest)}
    assert list(first) == ["ine_10", "ine_9"] and list(read(manifest)[0]) == fetch.FIELDS
    assert first["ine_10"]["sha256_ok"] == first["ine_10"]["sha256"]

    run([b], FakeSession({b.url: [FakeResponse(404, b"no")]}), tmp_path, manifest)
    second = {r["clave"]: r for r in read(manifest)}
    assert second["ine_9"] == first["ine_9"]  # la clave que no se pidió no cambia
    assert second["ine_10"]["estado"] == "error"
    assert second["ine_10"]["sha256_ok"] == first["ine_10"]["sha256"]  # último fichero bueno
    assert second["ine_10"]["fecha_ok"] == first["ine_10"]["fecha_utc"]


def test_large_file_is_downloaded_again_only_if_the_server_changes_it(tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    """Los microdatos del Censo 2021 pesan 1,3 GB (`revalidate`): con el último fichero bueno en `data/raw/` y la misma
    fecha y tamaño por HEAD, no se bajan otra vez; si algo cambia, o HEAD falla, sí. Los demás ficheros no piden HEAD."""
    big = Source("ine_censo21_x", "INE", "ZIP", "https://www.ine.es/ftp/x.zip", ("D08",), revalidate=True)
    small = source("ine_17")
    monkeypatch.setattr(fetch, "REGISTRY", (big, small))
    manifest, content = tmp_path / "manifest.csv", zip_bytes(["datos.parquet"])
    headers = {"Last-Modified": "Wed, 15 Jul 2026 12:03:32 GMT", "Content-Length": str(len(content))}
    first = FakeSession({big.url: [FakeResponse(200, content, headers)], small.url: [FakeResponse(200, CSV)]})
    run([big, small], first, tmp_path, manifest)
    assert first.head_calls == [] and read(manifest)[0]["http"] == "200"

    same = FakeSession({big.url: [], small.url: [FakeResponse(200, CSV)]}, heads={big.url: [FakeResponse(200, b"", headers)]})
    results, _ = run([big, small], same, tmp_path, manifest)
    assert results[0].estado == "ok" and results[0].http == fetch.UNCHANGED and results[0].bytes == len(content)
    assert same.calls == [small.url] and same.head_calls == [big.url]
    row = {r["clave"]: r for r in read(manifest)}["ine_censo21_x"]
    assert row["sha256_ok"] == row["sha256"] == fetch.sha256_file(tmp_path / big.filename)

    newer = dict(headers, **{"Last-Modified": "Fri, 16 Oct 2026 08:00:00 GMT"})
    for head in (FakeResponse(200, b"", newer), FakeResponse(200, b"", {"Content-Length": headers["Content-Length"]}),
                 FakeResponse(404, b""), requests.ConnectionError("sin red")):
        again = FakeSession({big.url: [FakeResponse(200, content, headers)]}, heads={big.url: [head]})
        results, _ = run([big], again, tmp_path, manifest)
        assert results[0].http == "200" and again.calls == [big.url], head

    (tmp_path / big.filename).write_bytes(content + b"x")  # la caché trae otro fichero: se baja
    other = FakeSession({big.url: [FakeResponse(200, content, headers)]}, heads={big.url: [FakeResponse(200, b"", headers)]})
    results, _ = run([big], other, tmp_path, manifest)
    assert results[0].http == "200" and other.head_calls == []


def test_old_manifest_rows_give_last_good_file() -> None:
    old = {"estado": "ok", "sha256": "abc", "fecha_utc": "2026-10-12T14:12:00Z"}
    assert fetch.last_good(old) == ("abc", "2026-10-12T14:12:00Z")
    assert fetch.last_good({"estado": "error", "sha256": "x"}) == ("", "")


def test_main_exit_codes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    a, b = source("ine_11"), source("ine_12")
    monkeypatch.setattr(fetch, "REGISTRY", (a, b))
    monkeypatch.setattr(fetch.time, "sleep", lambda seconds: None)
    ok = FakeSession({a.url: [FakeResponse(200, CSV)], b.url: [FakeResponse(200, CSV)]})
    assert fetch.main([], session=ok, manifest=tmp_path / "m.csv", raw=tmp_path) == 0
    partial = FakeSession({a.url: [FakeResponse(200, CSV)], b.url: [FakeResponse(404, b"")]})
    assert fetch.main([], session=partial, manifest=tmp_path / "m.csv", raw=tmp_path) == 1
    assert fetch.main(["no_existe"]) == 2


def test_missing_lists_files_absent_or_not_the_last_good(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                         capsys: pytest.CaptureFixture[str]) -> None:
    """La caché del flujo puede traer un fichero de otro mes: si no es el del manifiesto, se vuelve a bajar."""
    a, b, c, d = source("ine_13"), source("ine_14"), source("ine_15"), source("ine_16")
    monkeypatch.setattr(fetch, "REGISTRY", (a, b, c, d))
    monkeypatch.setattr(fetch.time, "sleep", lambda seconds: None)
    manifest = tmp_path / "m.csv"
    session = FakeSession({x.url: [FakeResponse(200, CSV)] for x in (a, b, c)} | {d.url: [FakeResponse(404, b"")]})
    fetch.main([], session=session, manifest=manifest, raw=tmp_path)
    (tmp_path / b.filename).unlink()
    (tmp_path / c.filename).write_bytes(CSV + b"2026T3;112\n")
    capsys.readouterr()
    assert fetch.main(["--faltan"], manifest=manifest, raw=tmp_path) == 0
    assert capsys.readouterr().out.split() == ["ine_14", "ine_15", "ine_16"]


def test_workflow_cache_keeps_every_raw_file_and_nothing_git_keeps() -> None:
    """La caché de `datos.yml` guarda los ficheros originales por prefijo: una fuente nueva necesita el suyo."""
    text = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "datos.yml").read_text(encoding="utf-8")
    block = text.split("CACHE_RAW: |", 1)[1].split("steps:", 1)[0]
    globs = re.findall(r"^\s+(data/raw/\S+)$", block, re.M)
    assert globs
    for source in REGISTRY:
        assert any(fnmatch(f"data/raw/{source.filename}", glob) for glob in globs), source.filename
    for kept in ("data/raw/manifest.csv", "data/raw/ejecucion.log", "data/raw/perfiles/INDEX.md", "data/raw/.gitkeep"):
        assert not any(fnmatch(kept, glob) for glob in globs), kept
    # El paso que elige el modo distingue la descarga completa por el texto del calendario.
    full = re.search(r'cron: "([^"]+)"  # días 3 y 18', text)
    assert full and f'"$CALENDARIO" = "{full[1]}"' in text


def cert_name(cert: dict, part: str) -> dict[str, str]:
    """El sujeto o el emisor (`part`) de un certificado de `ssl.SSLContext.get_ca_certs()`, como diccionario."""
    return {key: value for rdn in cert[part] for key, value in rdn}


def test_session_trusts_certifi_plus_the_pinned_intermediates(tmp_path: Path) -> None:
    """www.ine.es no envía su intermedio desde diciembre de 2026: la sesión confía en certifi y en él (T14d)."""
    session = fetch.make_session(tmp_path / "ca.pem")
    assert session.verify == str(tmp_path / "ca.pem")
    assert session.headers["User-Agent"] == fetch.USER_AGENT
    bundle = (tmp_path / "ca.pem").read_bytes()
    assert bundle.startswith(Path(requests.certs.where()).read_bytes())
    pinned = sorted(fetch.CERTIFICATES.glob("*.pem"))
    assert [pem.name for pem in pinned] == ["fnmt-ac-componentes-informaticos.pem"]
    assert all(pem.read_bytes() in bundle for pem in pinned)
    # OpenSSL lee el fichero entero, y el intermedio entra en el almacén con su emisor, la raíz de la FNMT.
    loaded = ssl.create_default_context(cafile=session.verify).get_ca_certs()
    unit = "AC Componentes Informáticos"
    fnmt = [cert for cert in loaded if cert_name(cert, "subject").get("organizationalUnitName") == unit]
    assert len(fnmt) == 1
    assert cert_name(fnmt[0], "issuer") == {"countryName": "ES", "organizationName": "FNMT-RCM",
                                            "organizationalUnitName": "AC RAIZ FNMT-RCM"}


def test_pinned_certificates_match_the_fingerprint_in_their_header() -> None:
    """Cada PEM de `src/data/certificados/` trae un solo certificado, con la huella SHA-256 que dice su cabecera."""
    for pem in fetch.CERTIFICATES.glob("*.pem"):
        text = pem.read_text(encoding="utf-8")
        blocks = re.findall(r"-----BEGIN CERTIFICATE-----(.+?)-----END CERTIFICATE-----", text, re.S)
        documented = re.findall(r"^# SHA-256: ([0-9A-F:]+)$", text, re.M)
        assert len(blocks) == 1 and len(documented) == 1, pem.name
        der = base64.b64decode("".join(blocks[0].split()))
        assert hashlib.sha256(der).hexdigest().upper() == documented[0].replace(":", ""), pem.name
