"""Prueba el lector de las capas de mapa (`src/data/mapas.py`, G02, T05e): sin red.

Las capas de ejemplo salen de `tests/shapes.py`: polígonos en Web Mercator (metros) con el código del INE en `CodINE`,
como las capas del MIVAU, y un recinto sin código de G01 ("Territorio no asociado"), que el lector deja fuera.
"""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from src.data import mapas
from tests.shapes import shapefile_zip, square

FIELDS = [("CodINE", "C", 2), ("NAMEUNIT", "C", 128)]
NAMES = {"04": "Almería", "48": "Bizkaia"}
EARTH = 6378137.0


def mercator(lon: float, lat: float) -> tuple[float, float]:
    return EARTH * math.radians(lon), EARTH * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def noisy_square(x: float, y: float, side: float, points: int = 200) -> list[tuple[float, float]]:
    """Cuadrado en sentido horario con muchos vértices casi alineados (ruido de 50 m): RDP los quita."""
    corners = [(x, y), (x, y + side), (x + side, y + side), (x + side, y), (x, y)]
    ring = []
    for (x0, y0), (x1, y1) in zip(corners[:-1], corners[1:]):
        for step in range(points):
            t = step / points
            wobble = 50.0 * (-1) ** step if 0 < step else 0.0
            ring.append((x0 + (x1 - x0) * t + wobble * (y1 - y0) / side, y0 + (y1 - y0) * t + wobble * (x0 - x1) / side))
    return ring + [ring[0]]


def layer(tmp_path: Path, features: list, name: str = "capa.zip", **options: object) -> Path:
    path = tmp_path / name
    path.write_bytes(shapefile_zip("EGRN_Provincias_WM_20201021", FIELDS, features, **options))
    return path


def almeria_and_bizkaia() -> list:
    ax, ay = mercator(-2.6, 36.9)
    bx, by = mercator(-3.0, 43.2)
    hole = square(bx + 5000, by + 5000, 4000, clockwise=False)
    return [
        (["04", "Almería"], [noisy_square(ax, ay, 40000), square(ax + 60000, ay, 3000)]),  # dos recintos
        (["48", "Bizkaia"], [square(bx, by, 20000), hole]),  # un recinto con un hueco
        (["54", "Territorio no asociado a ninguna provincia"], [square(ax, ay - 90000, 1000)]),
    ]


def test_layer_becomes_geojson_with_g01_codes_and_names(tmp_path: Path) -> None:
    collection, table, checks = mapas.read_layer(layer(tmp_path, almeria_and_bizkaia()), "provincia", NAMES, "CC-BY")
    assert collection["type"] == "FeatureCollection" and collection["atribucion"] == "CC-BY"
    assert [f["id"] for f in collection["features"]] == ["04", "48"]
    almeria, bizkaia = collection["features"]
    assert almeria["properties"] == {"nivel": "provincia", "codigo": "04", "territorio": "Almería"}
    assert almeria["geometry"]["type"] == "MultiPolygon" and len(almeria["geometry"]["coordinates"]) == 2
    assert len(bizkaia["geometry"]["coordinates"]) == 1 and len(bizkaia["geometry"]["coordinates"][0]) == 2
    exterior = np.array(bizkaia["geometry"]["coordinates"][0][0])
    assert mapas.signed_area(exterior) < 0 and mapas.signed_area(np.array(bizkaia["geometry"]["coordinates"][0][1])) > 0
    assert exterior[:, 0].min() == pytest.approx(-3.0, abs=1e-4) and exterior[:, 1].min() == pytest.approx(43.2, abs=1e-4)
    assert table[["codigo", "recintos", "anillos"]].values.tolist() == [["04", 2, 2], ["48", 1, 2]]
    almeria_row = table.iloc[0]
    assert almeria_row["vertices_capa"] > 800 and almeria_row["vertices"] < 20  # el ruido de 50 m se va
    assert checks[0].startswith("EGRN_Provincias_WM_20201021: 2 territorios; código del INE en el campo CodINE, "
                                "nombre en NAMEUNIT.")
    assert checks[1] == ("EGRN_Provincias_WM_20201021: fuera 1 registros con un código que no es de G01: 54 Territorio "
                         "no asociado a ninguna provincia.")


def test_islets_that_rounding_collapses_are_dropped_and_counted(tmp_path: Path) -> None:
    # Un islote de 3 m y un hueco de 2 m que empiezan en un punto de la rejilla de 4 decimales: quedan en ese punto.
    almeria, bizkaia, other = almeria_and_bizkaia()
    almeria = (almeria[0], almeria[1] + [square(*mercator(-2.0, 36.5), 3)])
    bizkaia = (bizkaia[0], bizkaia[1] + [square(*mercator(-2.9, 43.25), 2, clockwise=False)])
    collection, table, checks = mapas.read_layer(layer(tmp_path, [almeria, bizkaia, other]), "provincia", NAMES)
    assert table[["codigo", "recintos", "anillos"]].values.tolist() == [["04", 2, 2], ["48", 1, 2]]
    assert checks[-1] == ("EGRN_Provincias_WM_20201021: fuera 2 anillos que el redondeo a 4 decimales deja sin área o "
                          "del revés (islotes de pocos metros).")
    for feature in collection["features"]:
        for part in feature["geometry"]["coordinates"]:
            assert all(mapas.ring_ok(ring, hole=index > 0) for index, ring in enumerate(part))


def test_a_valid_ring_has_four_positions_and_the_orientation_of_its_role() -> None:
    clockwise = [[0.0, 0.0], [0.0, 1.0], [1.0, 1.0], [1.0, 0.0], [0.0, 0.0]]
    assert mapas.ring_ok(clockwise, hole=False) and not mapas.ring_ok(clockwise, hole=True)
    assert mapas.ring_ok(clockwise[::-1], hole=True) and not mapas.ring_ok(clockwise[::-1], hole=False)
    assert not mapas.ring_ok([[0.0, 0.0], [1.0, 1.0], [0.0, 0.0]], hole=False)  # una raya
    assert not mapas.ring_ok([[0.0, 0.0], [1.0, 1.0], [2.0, 2.0], [0.0, 0.0]], hole=False)  # sin área
    assert not mapas.ring_ok([[0.0, 0.0]], hole=False)  # un punto
    # Rayas de la capa de provincias (Cádiz y Santa Cruz de Tenerife). En coma flotante su área da un resto que cambia
    # con la máquina: -6e-14 en el entorno de Claude y 0 en el flujo de GitHub.
    line = [[-5.4374, 36.0642], [-5.4375, 36.0642], [-5.4373, 36.0642], [-5.4374, 36.0642]]
    spike = [[-16.2307, 28.5665], [-16.2306, 28.5665], [-16.2305, 28.5665], [-16.2306, 28.5665], [-16.2307, 28.5665]]
    assert not any(mapas.ring_ok(ring, hole) for ring in (line, spike) for hole in (False, True))


def test_geojson_text_is_compact_and_keeps_accents(tmp_path: Path) -> None:
    collection, _, _ = mapas.read_layer(layer(tmp_path, almeria_and_bizkaia()), "provincia", NAMES)
    text = mapas.geojson_text(collection)
    assert "Almería" in text and ", " not in text and text.endswith("\n")
    assert json.loads(text) == collection and "atribucion" not in collection


def test_layers_outside_web_mercator_or_spain_or_without_codes_fail(tmp_path: Path) -> None:
    wgs84 = 'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]]]'
    with pytest.raises(ValueError, match="no está en Web Mercator"):
        mapas.read_layer(layer(tmp_path, almeria_and_bizkaia(), prj=wgs84), "provincia", NAMES)
    far = [(["04", "Almería"], [square(*mercator(10.0, 50.0), 1000)]), (["48", "Bizkaia"], [square(0, 4.5e6, 1000)])]
    with pytest.raises(ValueError, match="sale de la caja de España"):
        mapas.read_layer(layer(tmp_path, far, "lejos.zip"), "provincia", NAMES)
    with pytest.raises(ValueError, match="Campos con los códigos de G01: ninguno"):
        mapas.read_layer(layer(tmp_path, almeria_and_bizkaia(), "otra.zip"), "provincia", {**NAMES, "28": "Madrid"})


def test_a_ring_too_small_to_simplify_is_kept_and_holes_need_an_owner() -> None:
    tiny = np.array(square(0, 0, 100), dtype=float)
    assert np.array_equal(mapas.simplify_ring(tiny, 500.0), tiny)

    class Shape:
        points = square(0, 0, 10) + square(50, 50, 2, clockwise=False)
        parts = [0, 5]

    with pytest.raises(ValueError, match="hueco que no cae dentro"):
        mapas.polygons(Shape())


def test_mercator_to_degrees() -> None:
    x, y = mercator(-3.7, 40.4)
    assert mapas.to_lonlat(np.array([[x, y]])).tolist() == [[pytest.approx(-3.7), pytest.approx(40.4)]]
