"""Límites de provincias y comunidades para los mapas de la app (G02, T05e).

Las capas vienen del MIVAU (página de SERPAVI) en shapefile, en Web Mercator (metros) y con todo el detalle: son los
recintos de las Líneas límite del IGN que el centro de descargas del CNIG daba el 21-10-2020 (metadatos de la capa),
con el código del INE en `CodINE`. La de provincias pesa 16,5 MB. El lector las pasa a GeoJSON en longitud y latitud (WGS 84) y las
simplifica (Ramer–Douglas–Peucker, `TOLERANCE` metros) para que el mapa cargue rápido; los límites comunes de dos
provincias se simplifican por separado y pueden quedar huecos o solapes de ese tamaño, que no se ven a escala de España.

Cada recinto conserva el orden de sus anillos del shapefile: exterior en sentido horario y huecos al revés. Es el
orden que pide Plotly (d3-geo) para pintar un polígono; RFC 7946 recomienda el contrario, que d3 pintaría como el
resto del globo. Cada elemento lleva `id` = código del INE y las propiedades `nivel`, `codigo` y `territorio` de G01.
Un islote de pocos metros queda sin área (un punto o una raya) o del revés al redondear a `DIGITS` decimales: sale del
mapa (RFC 7946 pide anillos de cuatro posiciones o más) y las comprobaciones lo cuentan.
"""
from __future__ import annotations

import io
import json
import math
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import shapefile

from src.data.ine import fold

EARTH_RADIUS = 6378137.0  # esfera de Web Mercator (EPSG:3857)
TOLERANCE = 500.0  # metros de Web Mercator: unos 380 m sobre el terreno en España
DIGITS = 4  # decimales de grado: unos 10 m
WEB_MERCATOR_NAMES = ("Mercator_Auxiliary_Sphere", "Pseudo-Mercator", "Pseudo_Mercator", "Web_Mercator")
# Caja de España con Canarias, en grados: un punto fuera indica una proyección mal leída.
SPAIN_BOX = (-18.5, 27.4, 4.6, 44.0)
Ring = np.ndarray  # (n, 2), cerrado: el primer punto se repite al final


def to_lonlat(points: np.ndarray) -> np.ndarray:
    """De Web Mercator (metros) a longitud y latitud en grados."""
    lon = np.degrees(points[:, 0] / EARTH_RADIUS)
    lat = np.degrees(2 * np.arctan(np.exp(points[:, 1] / EARTH_RADIUS)) - math.pi / 2)
    return np.column_stack([lon, lat])


def signed_area(ring: Ring) -> float:
    """Área con signo (fórmula del cordón): negativa si el anillo va en sentido horario con el eje y hacia arriba."""
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))


def rdp(points: np.ndarray, tolerance: float) -> np.ndarray:
    """Ramer–Douglas–Peucker sin recursión sobre una línea abierta: conserva el primer y el último punto."""
    keep = np.zeros(len(points), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        start, end = stack.pop()
        if end - start < 2:
            continue
        a, b = points[start], points[end]
        segment = b - a
        inner = points[start + 1:end]
        length = math.hypot(*segment)
        if length == 0:
            distances = np.hypot(*(inner - a).T)
        else:
            distances = np.abs(segment[0] * (inner[:, 1] - a[1]) - segment[1] * (inner[:, 0] - a[0])) / length
        index = int(np.argmax(distances))
        if distances[index] > tolerance:
            middle = start + 1 + index
            keep[middle] = True
            stack += [(start, middle), (middle, end)]
    return points[keep]


def simplify_ring(ring: Ring, tolerance: float) -> Ring:
    """Simplifica un anillo cerrado partiéndolo por el punto más lejano del primero. Un anillo que quedaría con menos
    de cuatro puntos (tres vértices) se simplifica con una tolerancia diez veces menor, y si no, se deja entero."""
    if len(ring) <= 4:
        return ring
    far = int(np.argmax(np.hypot(*(ring - ring[0]).T)))
    for step in (tolerance, tolerance / 10):
        simple = np.vstack([rdp(ring[:far + 1], step)[:-1], rdp(ring[far:], step)])
        if len(simple) >= 4:
            return simple
    return ring


def inside(point: np.ndarray, ring: Ring) -> bool:
    """Punto dentro de un anillo (rayo hacia la derecha)."""
    x, y = point
    xs, ys = ring[:-1, 0], ring[:-1, 1]
    xe, ye = ring[1:, 0], ring[1:, 1]
    crosses = (ys > y) != (ye > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        at = xs + (y - ys) * (xe - xs) / (ye - ys)
    return bool(np.count_nonzero(crosses & (x < at)) % 2)


def polygons(shape: shapefile.Shape) -> list[list[Ring]]:
    """Recintos de un registro: cada anillo exterior (horario) con los huecos (antihorarios) que caen dentro."""
    points = np.asarray(shape.points, dtype=float)
    bounds = list(shape.parts) + [len(points)]
    rings = [points[bounds[i]:bounds[i + 1]] for i in range(len(bounds) - 1)]
    outer = [[ring] for ring in rings if signed_area(ring) < 0]
    holes = [ring for ring in rings if signed_area(ring) > 0]
    if not outer:
        raise ValueError("registro sin anillo exterior en sentido horario")
    for hole in holes:
        owner = next((group for group in outer if inside(hole[0], group[0])), None)
        if owner is None:
            raise ValueError("hueco que no cae dentro de ningún anillo exterior")
        owner.append(hole)
    return outer


def rounded(ring: Ring) -> list[list[float]]:
    """Coordenadas redondeadas sin puntos repetidos seguidos; el anillo sigue cerrado."""
    points = np.round(ring, DIGITS)
    same = np.all(points[1:] == points[:-1], axis=1)
    points = np.vstack([points[:1], points[1:][~same]])
    if not np.array_equal(points[0], points[-1]):
        points = np.vstack([points, points[:1]])
    return points.tolist()


def ring_ok(ring: list[list[float]], hole: bool) -> bool:
    """Anillo válido tras redondear: cuatro posiciones o más y área con el signo de su papel (exterior en sentido
    horario, hueco al revés). Un islote que el redondeo deja en un punto, una raya o del revés no lo es.

    El área va en enteros, en pasos de la rejilla de `DIGITS` decimales: en coma flotante, una raya da un resto de
    1e-14 o 0 según la máquina y podía pasar por un exterior."""
    if len(ring) < 4:
        return False
    grid = np.rint(np.asarray(ring) * 10**DIGITS).astype(np.int64)
    twice = int(np.dot(grid[:-1, 0], grid[1:, 1]) - np.dot(grid[1:, 0], grid[:-1, 1]))
    return twice > 0 if hole else twice < 0


def simplified(shape: shapefile.Shape) -> tuple[list[list[list[list[float]]]], int]:
    """Recintos de un registro, simplificados, en grados y redondeados, y anillos que quedan fuera por no ser válidos
    (un exterior que no vale se lleva sus huecos)."""
    parts, dropped = [], 0
    for group in polygons(shape):
        rings = [rounded(to_lonlat(simplify_ring(ring, TOLERANCE))) for ring in group]
        if not ring_ok(rings[0], hole=False):
            dropped += len(rings)
            continue
        kept = [rings[0]] + [ring for ring in rings[1:] if ring_ok(ring, hole=True)]
        dropped += len(rings) - len(kept)
        parts.append(kept)
    return parts, dropped


def open_layer(path: Path) -> tuple[shapefile.Reader, str]:
    """Abre la capa del ZIP. Falla si no está en Web Mercator: el paso a grados solo vale para esa proyección."""
    archive = zipfile.ZipFile(path)
    stems = [name[:-4] for name in archive.namelist() if name.lower().endswith(".shp")]
    if len(stems) != 1:
        raise ValueError(f"{path.name}: se esperaba una capa y hay {len(stems)}")
    stem = stems[0]
    files = {ext: archive.read(stem + ext) for ext in (".shp", ".shx", ".dbf", ".prj")
             if stem + ext in archive.namelist()}
    projection = files.get(".prj", b"").decode("latin-1")
    if not any(name in projection for name in WEB_MERCATOR_NAMES):
        raise ValueError(f"{path.name}: la capa no está en Web Mercator: {projection[:120]!r}")
    encoding = archive.read(stem + ".cpg").decode("ascii").strip() if stem + ".cpg" in archive.namelist() else "latin-1"
    shx = io.BytesIO(files[".shx"]) if ".shx" in files else None
    reader = shapefile.Reader(shp=io.BytesIO(files[".shp"]), shx=shx, dbf=io.BytesIO(files[".dbf"]), encoding=encoding)
    return reader, stem


def code_text(value: object) -> str:
    value = str(value).strip()
    return value.zfill(2) if value.isdigit() else value


def code_field(records: list[dict], codes: set[str]) -> str:
    """El campo que trae cada código de G01 del nivel una sola vez. Puede traer otros códigos: la capa de provincias
    tiene dos recintos de "Territorio no asociado a ninguna provincia" (54), que el lector deja fuera."""
    found = []
    for field in records[0]:
        values = [code_text(record[field]) for record in records]
        if all(values.count(code) == 1 for code in codes):
            found.append(field)
    if len(found) != 1:
        raise ValueError(f"Campos con los códigos de G01: {found or 'ninguno'}. Campos: {list(records[0])}")
    return found[0]


def name_field(records: list[dict], field: str, names: dict[str, str]) -> str:
    """El campo de texto que más nombres de G01 repite (al menos un tercio), o vacío. La capa de comunidades escribe
    muchos de otra forma ("Principado de Asturias", "Cataluña/Catalunya"): menos de la mitad son iguales."""
    best, score = "", 0.0
    for other in records[0]:
        if other == field:
            continue
        hits = sum(fold(str(r[other])) == fold(names[code_text(r[field])]) for r in records)
        if hits / len(records) > score:
            best, score = other, hits / len(records)
    return best if score >= 1 / 3 else ""


def read_layer(path: Path, level: str, names: dict[str, str], attribution: str = "") -> tuple[dict, pd.DataFrame, list[str]]:
    """GeoJSON de una capa, una fila por territorio (recintos y vértices antes y después) y las comprobaciones.

    `names`: código -> nombre de G01 del nivel. Los territorios llevan el nombre de G01; un nombre distinto en la
    capa va a las comprobaciones. `attribution` va en el miembro `atribucion` del GeoJSON: la licencia del IGN pide
    que un conjunto modificado repita la atribución en sus metadatos.
    """
    reader, stem = open_layer(path)
    records = [record.as_dict() for record in reader.records()]
    field = code_field(records, set(names))
    shapes = reader.shapes()
    outside = [(record, shape) for record, shape in zip(records, shapes) if code_text(record[field]) not in names]
    pairs = [(record, shape) for record, shape in zip(records, shapes) if code_text(record[field]) in names]
    label = name_field([record for record, _ in pairs], field, names)
    features, rows, renamed, dropped = [], [], [], 0
    for record, shape in pairs:
        code = code_text(record[field])
        if label and fold(str(record[label])) != fold(names[code]):
            renamed.append(f"{record[label]} ({names[code]})")
        parts, lost = simplified(shape)
        if not parts:
            raise ValueError(f"{path.name}: {names[code]} se queda sin recintos al simplificar")
        dropped += lost
        features.append({"type": "Feature", "id": code,
                         "properties": {"nivel": level, "codigo": code, "territorio": names[code]},
                         "geometry": {"type": "MultiPolygon", "coordinates": parts}})
        rows.append((level, code, names[code], len(parts), sum(len(p) for p in parts), len(shape.points),
                     sum(len(ring) for part in parts for ring in part)))
    points = np.array([point for feature in features for part in feature["geometry"]["coordinates"]
                       for ring in part for point in ring])
    box = [*points.min(axis=0), *points.max(axis=0)]
    if box[0] < SPAIN_BOX[0] or box[1] < SPAIN_BOX[1] or box[2] > SPAIN_BOX[2] or box[3] > SPAIN_BOX[3]:
        raise ValueError(f"{path.name}: la capa sale de la caja de España: {[round(v, 2) for v in box]}")
    features.sort(key=lambda feature: feature["id"])
    collection = {"type": "FeatureCollection", **({"atribucion": attribution} if attribution else {}),
                  "features": features}
    table = pd.DataFrame(rows, columns=["nivel", "codigo", "territorio", "recintos", "anillos", "vertices_capa",
                                        "vertices"]).sort_values("codigo", ignore_index=True)
    checks = [f"{stem}: {len(rows)} territorios; código del INE en el campo {field}"
              + (f", nombre en {label}" if label else ", sin campo de nombre") + f". Vértices: {table['vertices_capa'].sum()} "
              f"en la capa y {table['vertices'].sum()} tras simplificar ({TOLERANCE:g} m). Caja: longitud "
              f"{box[0]:.2f} … {box[2]:.2f}, latitud {box[1]:.2f} … {box[3]:.2f}."]
    if outside:
        found = sorted({(code_text(r[field]), str(r[label]).strip() if label else "") for r, _ in outside})
        checks.append(f"{stem}: fuera {len(outside)} registros con un código que no es de G01: "
                      + "; ".join(f"{code} {name}".strip() for code, name in found) + ".")
    if renamed:
        checks.append(f"{stem}: {len(renamed)} nombres distintos de G01 (manda el código): {'; '.join(renamed)}.")
    if dropped:
        checks.append(f"{stem}: fuera {dropped} anillos que el redondeo a {DIGITS} decimales deja sin área o del revés "
                      "(islotes de pocos metros).")
    return collection, table, checks


def geojson_text(collection: dict) -> str:
    return json.dumps(collection, ensure_ascii=False, separators=(",", ":")) + "\n"
