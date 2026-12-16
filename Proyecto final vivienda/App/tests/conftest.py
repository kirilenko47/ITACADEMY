"""Carpetas `data/raw/` y `data/processed/` de ejemplo para probar el tratamiento sin red (T05b y T05c).

`make_raw` copia a una carpeta temporal los ficheros de `tests/fixtures/` de G01 y de las series de `SUBSET`, con
el nombre del registro y un manifiesto. Los binarios grandes se crean al vuelo (`GENERATED`: el ZIP de microdatos del
Censo 2021, `tests/censo.py`). Las cifras transcritas no se copian: se leen de `data/transcritas/`.
`processed_folder` corre el tratamiento una vez sobre esa carpeta.
`SUBSET` lleva series del INE, del Banco de España (R01, A08), de Eurostat (R08) y de la OCDE (P07).
"""
import csv
import shutil
from pathlib import Path

import pytest

from src.data import process
from src.data.fetch import FIELDS
from src.data.sources import by_key
from tests.censo import microdata_zip

FIXTURES = Path(__file__).parent / "fixtures"
SUBSET = {"P01", "D01", "O07", "R06", "R01", "A08", "R08", "P07"}
CONSULTED = "2026-10-12T15:47:34Z"
GENERATED = {"ine_censo21_personas.zip": microdata_zip}  # fichero -> función que da sus bytes


def make_raw(folder: Path, ids: set[str] = SUBSET) -> tuple[Path, Path]:
    """Copia los ficheros de ejemplo de G01 y de `ids` y escribe su manifiesto. Devuelve (raw, manifiesto)."""
    raw = folder / "raw"
    raw.mkdir(parents=True)
    keys = sorted({table.key for series in process.SERIES if series.id in ids | {"G01"} for table in series.tables
                   if process.method_of(table) != process.TRANSCRIBED})  # las transcritas están en el repositorio
    manifest = raw / "manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for key in keys:
            source = by_key()[key]
            if source.filename in GENERATED:
                (raw / source.filename).write_bytes(GENERATED[source.filename]())
            else:
                shutil.copy(FIXTURES / source.filename, raw / source.filename)
            digest = process.sha256_of(raw / source.filename)
            writer.writerow({"clave": key, "url": source.url, "estado": "ok", "sha256": digest, "fecha_utc": CONSULTED,
                             "sha256_ok": digest, "fecha_ok": CONSULTED})
    return raw, manifest


@pytest.fixture(scope="session")
def processed_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("datos")
    raw, manifest = make_raw(folder)
    process.run(SUBSET, raw=raw, processed=folder / "processed", manifest_path=manifest)
    return folder / "processed"
