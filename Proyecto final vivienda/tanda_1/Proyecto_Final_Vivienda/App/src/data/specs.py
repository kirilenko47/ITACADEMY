"""Descripción de cada serie tratada: de qué ficheros sale, qué se guarda y con qué valores se controla (T05b).

Una `Series` es una serie del catálogo (`docs/DATASETS.md`) y da un fichero `data/processed/<id>.csv`.
Sus `Table` dicen qué fichero del registro (`src/data/sources.py`) se lee, qué filas se guardan y cómo se
llaman las columnas. Los `Control` comparan la salida con los valores de control del catálogo.
T05c añade el Banco de España, Eurostat y la OCDE: sus códigos (`SI_1_5.43`, `RENT_MKT`) pasan a nombres en
español con `labels`, y `places` elige países. T05d añade el MIVAU y el MITMS: `drop` quita una columna que repite
otra (`Descripción` repetía `Estado` en `VDP007_01` hasta su cambio de formato del 2026-10-22).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import pandas as pd

INE_CITATION = "Fuente: Sitio web del INE: www.ine.es"
INE_TREATED = "Elaboración propia con datos extraídos del sitio web del INE: www.ine.es"
# Columnas comunes de todas las salidas, delante de las dimensiones propias de cada serie.
BASE_COLUMNS = ("tabla", "periodo", "nivel", "codigo", "territorio")


@dataclass(frozen=True)
class Table:
    """Un fichero del registro y lo que se guarda de él."""

    key: str  # clave del registro: "ine_79563"
    keep: Mapping[str, tuple[str, ...]] = field(default_factory=dict)  # columna del INE -> valores que se guardan
    levels: tuple[str, ...] = ()  # niveles territoriales que se guardan; vacío: todos
    rename: Mapping[str, str] = field(default_factory=dict)  # columna del INE -> columna de salida
    add: Mapping[str, str] = field(default_factory=dict)  # columnas que la tabla no trae, con su valor
    period: str = ""  # periodo de las tablas sin columna Periodo; en el Catastro, el año del fichero
    drop_uncoded: bool = False  # quita las filas de territorios sin código ("Resto Cantabria") en vez de fallar
    # Código de la fuente -> nombre en español, por columna de la fuente. Un código sin nombre hace fallar la serie.
    labels: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    places: tuple[str, ...] = ()  # Eurostat y OCDE: territorios que se guardan (código de la fuente); vacío: todos
    name: str = ""  # nombre para el pie si no es una tabla del INE: "tabla 1.5 de la Síntesis de indicadores"
    # MIVAU: columnas de la fuente que repiten otra y no se guardan. El lector comprueba que no juntan filas.
    drop: tuple[str, ...] = ()

    @property
    def table_id(self) -> str:
        return self.key.split("_", 1)[1]


@dataclass(frozen=True)
class Control:
    """Un valor de control: la cifra que da el catálogo (o una nota de prensa) para una celda de la salida.

    `expected` se escribe como en el catálogo ("111,095", "19.874.860"): sus decimales fijan el redondeo.
    `compute` calcula la cifra desde la tabla cuando no es una celda (por ejemplo, un importe medio).
    """

    where: Mapping[str, str]
    expected: str
    source: str
    compute: Callable[[pd.DataFrame], float] | None = None
    label: str = ""

    @property
    def decimals(self) -> int:
        return len(self.expected.split(",", 1)[1]) if "," in self.expected else 0

    @property
    def expected_value(self) -> float:
        return float(self.expected.replace(".", "").replace(",", "."))

    def describe(self) -> str:
        if self.label:
            return self.label
        return ", ".join(f"{column} = {value}" for column, value in self.where.items())


@dataclass(frozen=True)
class Series:
    """Una serie del catálogo y su fichero de salida."""

    id: str
    title: str
    tables: tuple[Table, ...]
    columns: tuple[str, ...] = ()  # dimensiones propias, en este orden, tras las columnas comunes
    unit: str | Mapping[str, str] = ""  # una unidad, o una por valor de `unit_column` ("*": las demás)
    unit_column: str = ""
    agency: str = "INE"
    citation: str = INE_CITATION
    notes: tuple[str, ...] = ()
    experimental: bool = False
    controls: tuple[Control, ...] = ()
    non_negative: bool = False  # avisa si sale un valor negativo (recuentos, euros)
    align_to: str = ""  # valor de `unit_column` cuyo último periodo cierra la serie (P09: "Índice")
    projection: bool = False  # proyección del INE, no dato observado (regla 4 del plan)
    # Columnas que describen el valor y no forman parte de la clave (la bandera de Eurostat: `p` provisional).
    attributes: tuple[str, ...] = ()
    # Valor más bajo con sentido: lo que queda por debajo no es dato y se quita (P03 y P04: 100 €/m²). Un número, o
    # uno por valor de `unit_column` (los demás valores, sin mínimo).
    minimum: float | Mapping[str, float] | None = None
    # Quita los doce meses de un año si valen 0 y la tabla anual no da ese año (O02: "ND" en Canarias, 2024).
    annual_gaps: bool = False
    # Aviso de serie atrasada, para las fuentes que no se ponen al día solas (un fichero con la edición en el nombre,
    # cifras transcritas a mano): días desde el inicio del último periodo y qué hay que mirar.
    stale_after: tuple[int, str] | None = None

    @property
    def filename(self) -> str:
        return f"{self.id.lower()}.csv"

    @property
    def output_columns(self) -> tuple[str, ...]:
        return (*BASE_COLUMNS, *self.columns, *self.attributes, "valor")
