"""Comprueba las salidas que el flujo `datos.yml` sube a `data/processed/` (sin red).

El flujo lo corre con la suite completa después de tratar los datos: si falla, `data/processed/` no sube a `main`.
No va en los tests de antes del tratamiento, porque allí una salida mala de la ejecución anterior bloquearía la
siguiente. Se salta si no hay salidas. Mira la forma, no los valores de control: un control que no cuadra sale en
`INDEX.md` y no es un fallo. Una serie nueva sin entrada en `metadatos.json`, o cuyas columnas cambiaron, se salta
hasta que el flujo la trate (tras el push que la añade o la cambia). También una serie nueva cuyo primer tratamiento
falló: no tiene salida y su error sale en `INDEX.md` y en el aviso del flujo.
"""
import json
from pathlib import Path

import pandas as pd
import pytest

from src.data import loaders, mapas, process

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"
META = PROCESSED / process.METADATA
pytestmark = pytest.mark.skipif(not META.exists(), reason="sin salidas del tratamiento")


def metadata() -> dict[str, dict]:
    return json.loads(META.read_text(encoding="utf-8"))


def never_treated(entry: dict) -> bool:
    """Serie que falló sin haber tenido nunca salida: su entrada no tiene columnas ni fichero."""
    return entry["estado"] == "error" and "columnas" not in entry and not (PROCESSED / entry["fichero"]).exists()


def test_every_series_has_its_output_and_metadata() -> None:
    meta = metadata()
    known = {series.id for series in process.SERIES}
    assert set(meta) <= known, set(meta) - known
    # Una serie con "error" (el lector falló y la app sigue con su salida anterior) no deja la suite en verde: así el
    # flujo de datos no sube datos con una serie rota sin avisar (revisión independiente, H17).
    failed = {series_id: entry.get("error", "") for series_id, entry in meta.items() if entry["estado"] == "error"}
    assert not failed, failed
    for series_id, entry in meta.items():
        assert entry["estado"] in ("ok", "conservado"), (series_id, entry["estado"])
        assert (PROCESSED / entry["fichero"]).exists(), series_id
        # Las cifras transcritas (`data/transcritas/`) no están en el manifiesto de la descarga.
        assert all(t["fecha_consulta"] and (t.get("transcrita") or t["coincide_con_manifiesto"])
                   for t in entry["tablas"]), series_id
    pending = sorted(known - set(meta))
    if pending:
        pytest.skip(f"Series que el flujo aún no ha tratado bien: {pending}")


@pytest.mark.parametrize("series", [s for s in process.SERIES if s.id not in ("G01", "G02")], ids=lambda s: s.id)
def test_outputs_have_unique_keys_and_known_places(series) -> None:
    meta = metadata()
    if series.id not in meta:
        pytest.skip(f"{series.id}: el flujo aún no la ha tratado")
    if never_treated(meta[series.id]):
        pytest.skip(f"{series.id}: su primer tratamiento falló ({meta[series.id]['error']})")
    if meta[series.id]["columnas"] != list(series.output_columns):
        pytest.skip(f"{series.id}: salida de una definición anterior; el flujo la rehace tras el push")
    data = loaders.read_series(series.id, PROCESSED)
    assert list(data.columns[:-2]) == list(series.output_columns)
    assert not data.duplicated(["periodo", "nivel", "codigo", *series.columns]).any()
    assert data["valor"].notna().all()
    g01 = pd.read_csv(PROCESSED / "g01.csv", dtype=str, keep_default_na=False)
    known = set(zip(g01["nivel"], g01["codigo"]))
    upper = data[data["nivel"].isin(["nacional", "ccaa", "provincia", "municipio"])]
    unknown = set(zip(upper["nivel"], upper["codigo"])) - known
    assert not unknown, f"{series.id}: códigos que no están en G01 (¿G01 de otro año?): {sorted(unknown)[:5]}"


def skip_without_maps() -> None:
    meta = metadata()
    if "G02" not in meta or never_treated(meta["G02"]) or "mapas" not in meta["G02"]:
        pytest.skip("G02: el flujo aún no la ha tratado")


def test_maps_have_one_feature_per_g01_place_inside_spain() -> None:
    """G02: cada GeoJSON trae un elemento por comunidad o provincia de G01, con su nombre, y la atribución del IGN."""
    skip_without_maps()
    g01 = pd.read_csv(PROCESSED / "g01.csv", dtype=str, keep_default_na=False)
    for level in ("ccaa", "provincia"):
        collection = loaders.read_map(level, PROCESSED)
        assert collection["atribucion"] == process.G02_ATTRIBUTION
        expected = g01.loc[g01["nivel"] == level, ["codigo", "territorio"]].values.tolist()
        assert [[f["id"], f["properties"]["territorio"]] for f in collection["features"]] == expected
        for feature in collection["features"]:
            points = [point for polygon in feature["geometry"]["coordinates"] for ring in polygon for point in ring]
            assert all(-18.5 <= lon <= 4.6 and 27.4 <= lat <= 44.0 for lon, lat in points), feature["id"]


def test_map_rings_are_closed_with_four_positions_and_the_orientation_of_their_role() -> None:
    """G02: anillos válidos para RFC 7946 y Plotly (`mapas.ring_ok`): ningún islote queda en un punto o una raya."""
    skip_without_maps()
    for level in ("ccaa", "provincia"):
        for feature in loaders.read_map(level, PROCESSED)["features"]:
            for part in feature["geometry"]["coordinates"]:
                assert all(ring[0] == ring[-1] and mapas.ring_ok(ring, hole=index > 0)
                           for index, ring in enumerate(part)), (level, feature["id"])
