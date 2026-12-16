"""Capas shapefile de ejemplo, en memoria, para probar el perfil y el lector de G02 (T05e): sin red."""
import io
import zipfile

import shapefile

# Proyección de las capas del MIVAU (`EGRN_*_WM`): Web Mercator, en metros.
WEB_MERCATOR = (
    'PROJCS["WGS_1984_Web_Mercator_Auxiliary_Sphere",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",'
    'SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],'
    'PROJECTION["Mercator_Auxiliary_Sphere"],PARAMETER["False_Easting",0.0],PARAMETER["False_Northing",0.0],'
    'PARAMETER["Central_Meridian",0.0],PARAMETER["Standard_Parallel_1",0.0],'
    'PARAMETER["Auxiliary_Sphere_Type",0.0],UNIT["Meter",1.0]]'
)
Ring = list[tuple[float, float]]


def square(x: float, y: float, side: float, clockwise: bool = True) -> Ring:
    """Cuadrado cerrado con la esquina inferior izquierda en (x, y). Sentido horario: anillo exterior del shapefile."""
    ring = [(x, y), (x, y + side), (x + side, y + side), (x + side, y), (x, y)]
    return ring if clockwise else ring[::-1]


def shapefile_zip(
    stem: str,
    fields: list[tuple[str, str, int]],
    features: list[tuple[list[str], list[Ring]]],
    prj: str = WEB_MERCATOR,
    encoding: str = "UTF-8",
    xml: str = "",
) -> bytes:
    """ZIP con `.shp`, `.shx`, `.dbf`, `.prj` y `.cpg` (y `.shp.xml` si se da) de una capa de polígonos."""
    shp, shx, dbf = io.BytesIO(), io.BytesIO(), io.BytesIO()
    writer = shapefile.Writer(shp=shp, shx=shx, dbf=dbf, shapeType=shapefile.POLYGON, encoding=encoding)
    for name, kind, size in fields:
        writer.field(name, kind, size=size)
    for values, rings in features:
        writer.poly(rings)
        writer.record(*values)
    writer.close()
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zf:
        for extension, content in ((".shp", shp), (".shx", shx), (".dbf", dbf)):
            zf.writestr(stem + extension, content.getvalue())
        zf.writestr(stem + ".prj", prj)
        zf.writestr(stem + ".cpg", encoding)
        if xml:
            zf.writestr(stem + ".shp.xml", xml)
    return archive.getvalue()
