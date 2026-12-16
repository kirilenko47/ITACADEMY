"""Lector de las tablas CSV de la Síntesis de indicadores del Banco de España (T05c).

La tabla 1.5 ("Indicadores del mercado inmobiliario", `si_1_5.csv`) trae una serie por columna
(`docs/HALLAZGOS-T05.md`, sección T05c):

- arriba, filas de metadatos: código de la serie, número secuencial, alias (`SI_1_5.43`), descripción,
  unidades y frecuencia; abajo, las filas FUENTE y NOTAS;
- una fila por mes, con la fecha en la primera celda (`MAR 2026`). Una serie trimestral solo tiene dato en el
  último mes del trimestre, y una anual en diciembre;
- codificación cp1252, separador `,`, decimal con punto y `_` para el dato que falta.
Una fila con un año en su etiqueta que no es una fecha `MES AAAA` hace fallar la lectura: la fecha cambió de forma.

`read_table` devuelve una tabla larga como la del INE (`src/data/ine.py`): `alias`, `periodo`, `nivel`, `codigo`,
`territorio` y `valor`. El periodo sale de la fecha y de la frecuencia de la columna: `MAR 2026` es `2026M03` en
una serie mensual y `2026T1` en una trimestral. Solo lee columnas cuya FUENTE está en la lista de fuentes oficiales
cuyas cifras guarda el repositorio (`BDE_OFFICIAL`, `src/data/profile.py`): un portal o Registradores hacen fallar la
lectura. Toda fila sale como nacional (España, código `00`): las columnas regionales de la tabla (Madrid, Barcelona,
costa) necesitan su territorio antes de usarse.
"""
from __future__ import annotations

import csv
import io
import re
from collections.abc import Iterable, Mapping
from pathlib import Path

import pandas as pd

from src.data.ine import NATIONAL_CODE, NATIONAL_NAME, fold
from src.data.profile import BDE_MONTHS, BDE_OFFICIAL
from src.data.profile import decode as decode_text

DATE = re.compile(r"^([A-Z]{3}) (\d{4})$")
YEAR = re.compile(r"(?<!\d)(19|20)\d{2}(?!\d)")
NUMBER = re.compile(r"^-?\d+(\.\d+)?$")
MISSING = {"", "_"}
# Filas de metadatos por su etiqueta sin tildes (la primera celda) -> campo.
FIELDS = {
    "codigo de la serie": "codigo_serie",
    "numero secuencial": "numero",
    "alias de la serie": "alias",
    "descripcion de la serie": "descripcion",
    "descripcion de las unidades": "unidades",
    "frecuencia": "frecuencia",
    "fuente": "fuente",
    "notas": "nota",
}
REQUIRED = ("alias", "frecuencia", "fuente")


def fix_mojibake(text: str) -> str:
    """Arregla un texto UTF-8 leído como cp1252: SI_1_5.82 trae "EstadÃ­sticas" en vez de "Estadísticas"."""
    if "Ã" not in text and "Â" not in text:
        return text
    try:
        return text.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def to_period(label: str, frequency: str) -> str:
    """Fecha del Banco de España ("MAR 2026") como periodo normalizado según la frecuencia de la serie."""
    match = DATE.match(label.strip())
    if not match or match[1] not in BDE_MONTHS:
        raise ValueError(f"Fecha desconocida: {label!r}")
    month, year = BDE_MONTHS[match[1]], match[2]
    kind = fold(frequency)
    if kind == "mensual":
        return f"{year}M{month:02d}"
    if kind == "trimestral" and month % 3 == 0:
        return f"{year}T{month // 3}"
    if kind == "semestral" and month % 6 == 0:
        return f"{year}S{month // 6}"
    if kind == "anual" and month == 12:
        return year
    raise ValueError(f"Dato de {label} en una serie de frecuencia {frequency!r}")


def parse_rows(text: str) -> tuple[dict[str, list[str]], list[list[str]], list[str]]:
    """Separa las filas de metadatos (por campo), las filas de datos y las etiquetas de fila desconocidas.

    Falla si una etiqueta desconocida lleva un año ("Jun 2026", "2026T3"): sería una fila de datos que se perdería.
    """
    meta: dict[str, list[str]] = {}
    data: list[list[str]] = []
    unknown: list[str] = []
    for row in csv.reader(io.StringIO(text)):
        if not row or not row[0].strip():
            continue
        first = row[0].strip()
        if DATE.match(first):
            data.append(row)
        elif fold(first) in FIELDS:
            meta[FIELDS[fold(first)]] = row
        else:
            unknown.append(first)
    dated = [label for label in unknown if YEAR.search(label)]
    if dated:
        raise ValueError(f"Filas con una fecha en un formato desconocido: {dated[:5]}")
    missing = [name for name in REQUIRED if name not in meta]
    if missing:
        raise ValueError(f"Faltan las filas de metadatos {missing}. Etiquetas desconocidas: {unknown[:5]}")
    if not data:
        raise ValueError("El fichero no tiene filas de datos con fecha")
    return meta, data, unknown


def column_info(meta: Mapping[str, list[str]], column: int) -> dict[str, str]:
    """Metadatos de una columna: código, alias, descripción, unidades, frecuencia, fuente y nota."""
    info = {}
    for name in FIELDS.values():
        row = meta.get(name, [])
        info[name] = fix_mojibake(" ".join(row[column].split())) if column < len(row) else ""
    return info


def parse_value(text: str, alias: str, label: str) -> float | None:
    value = text.strip()
    if value in MISSING:
        return None
    if not NUMBER.match(value):
        raise ValueError(f"{alias}, {label}: {value!r} no es un número del Banco de España")
    return float(value)


def read_table(path: Path, keep: Mapping[str, Iterable[str]]) -> pd.DataFrame:
    """Tabla larga de las columnas de `keep["alias"]`: `alias`, `periodo`, nivel nacional y `valor`.

    Falla si un alias no está en el fichero, si su fuente no está en `BDE_OFFICIAL`, si una fecha no cuadra con la
    frecuencia o si una celda no es un número. `attrs["detalle"]` guarda los metadatos de cada columna leída
    (código, descripción, unidades, frecuencia, fuente y nota) y las etiquetas de fila que no reconoce.
    """
    unknown_keys = set(keep) - {"alias"}
    if unknown_keys or not keep.get("alias"):
        raise ValueError(f"El Banco de España se lee por alias: keep={dict(keep)}")
    wanted = list(dict.fromkeys(keep["alias"]))
    meta, data, unknown = parse_rows(decode_text(path.read_bytes())[0])
    aliases = [alias.strip() for alias in meta["alias"]]
    absent = [alias for alias in wanted if alias not in aliases]
    if absent:
        raise ValueError(f"Alias que no están en el fichero: {absent}")
    rows, columns = [], []
    for alias in wanted:
        column = aliases.index(alias)
        info = column_info(meta, column)
        if info["fuente"] not in BDE_OFFICIAL:
            raise ValueError(f"{alias}: la fuente {info['fuente']!r} no está entre las fuentes oficiales cuyas cifras "
                             "guarda el repositorio (BDE_OFFICIAL)")
        columns.append(info)
        for row in data:
            value = parse_value(row[column] if column < len(row) else "", alias, row[0])
            if value is not None:
                rows.append((alias, to_period(row[0], info["frecuencia"]), value))
    out = pd.DataFrame(rows, columns=["alias", "periodo", "valor"])
    out = out.assign(nivel="nacional", codigo=NATIONAL_CODE, territorio=NATIONAL_NAME)
    out = out[["alias", "periodo", "nivel", "codigo", "territorio", "valor"]]
    out.attrs["detalle"] = {"columnas": columns, **({"filas_sin_reconocer": unknown} if unknown else {})}
    return out
