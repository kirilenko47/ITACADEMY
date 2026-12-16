"""ZIP de ejemplo del fichero de personas del Censo 2021 (D08, T05g): un Parquet como el del INE, con las columnas que
lee el tratamiento (`SEXO`, `VAREDAD`, `TAM_HOG` y `NORDEN`, con sus tipos) y una fila por persona.

Las personas por tamaño del hogar y por sexo son las de la muestra real (perfil
`data/raw/perfiles/ine_censo21_personas.md`, descarga del 2026-10-16), y las de los hogares de una persona por sexo y
edad (menos de 65 años y 65 o más, por `VAREDAD`, como las cuenta el lector), las de `data/processed/d08.csv` entre
10: por 10 dan los controles de D08 con sus valores reales (0,99504 en los hombres de 65 o más que viven solos). El
reparto por edades y el de los hogares de 2 o más personas entre los dos sexos son inventados.
"""
import functools
import io
import zipfile

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from src.data.ine import CENSUS_PARQUET

# (sexo, edad, tamaño del hogar) -> personas de la muestra. Hombre "1", mujer "6" (diseño de registro, T_SEXO).
PEOPLE = {
    ("6", "40", 1): 123_105, ("1", "40", 1): 167_703, ("6", "80", 1): 148_018, ("1", "100", 1): 60_671,
    ("6", "0", 2): 40_000, ("6", "40", 2): 500_000, ("1", "1", 2): 2_700, ("1", "40", 2): 500_000,
    ("6", "40", 3): 580_000, ("1", "40", 3): 569_351,
    ("6", "40", 4): 630_000, ("1", "80", 4): 617_704,
    ("6", "40", 5): 377_549, ("1", "40", 5): 390_385,
}
HOUSEHOLDS = {1: 499_497, 2: 521_350, 3: 383_117, 4: 311_926, 5: 137_772}  # muestra: personas con NORDEN 01


def codes(values: list[str], counts: np.ndarray) -> pa.Array:
    """Columna de texto con cada valor repetido su número de veces."""
    labels = sorted(set(values))
    indices = np.repeat([labels.index(value) for value in values], counts)
    return pa.array(labels).take(pa.array(indices))


@functools.lru_cache(maxsize=1)
def microdata_zip() -> bytes:
    """El ZIP con el Parquet: 4.707.186 personas de 1.853.662 hogares, como la muestra real."""
    keys = sorted(PEOPLE, key=lambda key: key[2])
    counts = np.array([PEOPLE[key] for key in keys])
    sizes = np.repeat([key[2] for key in keys], counts).astype("int32")
    first = np.zeros(len(sizes), dtype="int8")  # 1: la persona 01 de su hogar
    for size, households in HOUSEHOLDS.items():
        first[np.flatnonzero(sizes == size)[:households]] = 1
    table = pa.table({
        "CPRO": codes(["28"], np.array([len(sizes)])),
        "NORDEN": pa.array(["02", "01"]).take(pa.array(first)),
        "VAREDAD": codes([key[1] for key in keys], counts),
        "SEXO": codes([key[0] for key in keys], counts),
        "TAM_HOG": pa.array(sizes),
    })
    parquet = io.BytesIO()
    pq.write_table(table, parquet)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_STORED) as handle:
        handle.writestr("Leeme.txt", "Ejemplo para los tests\n")
        handle.writestr(CENSUS_PARQUET, parquet.getvalue())
    return archive.getvalue()
