"""Trata los ficheros de `data/raw/` y escribe una tabla por serie en `data/processed/` (T05b a T05e).

Corre en GitHub Actions (`.github/workflows/datos.yml`), tras la descarga: el entorno de Claude no llega a las
fuentes. Cada fichero se lee con el lector de su método: INE (`src/data/ine.py`), Banco de España
(`src/data/bde.py`), Eurostat y OCDE (`src/data/internacional.py`), CSV del MIVAU (`src/data/mivau.py`), XLS del
Boletín online del MIVAU y del MITMS (`src/data/boletin.py`) y CSV del Catastro (`src/data/catastro.py`, R14). Los
libros XLSX tienen un lector por fichero (`XLSX_READERS`: SERPAVI, CGPJ y OCDE) y las capas de mapa (ZIP) se tratan
en G02 (`src/data/mapas.py`). Los microdatos del Censo 2021 (ZIP con un Parquet, `CENSUS_MICRODATA`) los lee
`ine.read_census_microdata` (D08). Las cifras transcritas de informes y notas de prensa (`data/transcritas/`,
`src/data/transcritas.py`) hacen de fichero del registro.
Por cada serie (`src/data/series_ine.py`, `src/data/series_bde.py`, `src/data/series_internacional.py`,
`src/data/series_mivau.py` y `src/data/series_ficheros.py`) escribe `data/processed/<id>.csv` y su entrada en
`data/processed/metadatos.json` (fuente, tablas, fechas de consulta, periodos, unidades, notas y valores de
control), y rehace `data/processed/INDEX.md`. G02 escribe además un GeoJSON por nivel. Si falta un fichero o falla
el lector, conserva la salida anterior.
Uso: `python -m src.data.process [serie ...]`. Salida: 0 si todo fue bien, 1 si falló alguna serie y 2 si
un ID no existe.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import traceback
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd

from src.data import bde, boletin, calculos, catastro, cgpj, internacional, mapas, mivau, serpavi, transcritas
from src.data.fetch import MANIFEST, RAW, read_manifest
from src.data.ine import CODED, LEVELS, NATIONAL_CODE, NATIONAL_NAME, Names, fold, frequency, period_sort_key, \
    period_start, read_census_microdata, read_municipalities, read_raw, read_table, spanish_period
from src.data.series_bde import BDE_SERIES
from src.data.series_ficheros import FILE_SERIES
from src.data.series_ine import INE_SERIES, UNTREATED_INE
from src.data.series_internacional import INTERNATIONAL_SERIES, UNTREATED_INTERNACIONAL
from src.data.series_mivau import MIVAU_SERIES, O03_PARTS, UNTREATED_MIVAU
from src.data.sources import by_key
from src.data.specs import INE_CITATION, Control, Series, Table

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
METADATA = "metadatos.json"
INDEX = "INDEX.md"
FREQUENCY_NAMES = {"M": "mensual", "T": "trimestral", "S": "semestral", "A": "anual", "F": "fecha"}
INE_METHODS = ("INE-CSV", "INE-PX")
BOLETIN_METHODS = ("BOL-XLS", "BOLC-XLS")
# Métodos del registro con lector (`docs/DATASETS.md`, sección 2). INE-API no tiene: sus datos llegan por las tablas.
TREATED_METHODS = (*INE_METHODS, "BDE-CSV", "EUROSTAT", "OCDE", "MIVAU-CSV", *BOLETIN_METHODS, "XLSX", "ZIP",
                   "CATASTRO-CSV")
# Libros XLSX: un lector por fichero. La relación de municipios del INE la lee G01 (`build_g01`).
# ZIP de microdatos: el fichero de personas del Censo 2021 (D08). Se cuentan las personas por las columnas de `rename`.
CENSUS_MICRODATA = ("ine_censo21_personas",)
XLSX_READERS: dict[str, Callable[[Path, Names | None], pd.DataFrame]] = {
    "mivau_serpavi": serpavi.read_book,
    "cgpj_provincias": lambda path, names: cgpj.read_book(path, "provincia", names),
    "cgpj_tsj": lambda path, names: cgpj.read_book(path, "ccaa", names),
    "ocde_ph4_2": lambda path, names: internacional.read_ahd(path),
}
# Orden de los niveles en las salidas: los del INE y, al final, los de Eurostat y la OCDE.
LEVEL_ORDER = (*LEVELS, *internacional.LEVELS)

MUNICIPALITY_COUNT = ("INE, número de municipios por provincias y comunidades autónomas "
                      "(ine.es/daco/daco42/codmun/cod_num_muni_provincia_ccaa.htm), consultado el 13/10/2026")


def municipalities(where: Callable[[pd.DataFrame], pd.Series]) -> Callable[[pd.DataFrame], float]:
    """Número de municipios de G01 que cumplen una condición."""
    return lambda data: float((data["nivel"].eq("municipio") & where(data)).sum())


G01 = Series(
    "G01",
    "Códigos y nombres de las comunidades autónomas, las provincias y los municipios",
    (Table("ine_6150"), Table("ine_codmun", name="relación de municipios del INE a 1 de enero de 2026")),
    unit="",
    citation=INE_CITATION,
    notes=("Comunidades y provincias: tabla 6150 del INE, que da cada provincia con su comunidad autónoma. "
           "España lleva el código 00.",
           "Municipios: relación de municipios del INE a 1 de enero de 2026, con el código de cinco cifras de las "
           "tablas del INE (provincia y municipio, sin el dígito de control) y su comunidad autónoma."),
    controls=(
        Control({}, "52", "DATASETS.md", compute=lambda d: float((d["nivel"] == "provincia").sum()),
                label="Número de provincias"),
        Control({}, "19", "Códigos de CCAA del INE", compute=lambda d: float((d["nivel"] == "ccaa").sum()),
                label="Número de comunidades y ciudades autónomas"),
        Control({}, "51", "DATASETS.md", label="Código de la provincia de Ceuta",
                compute=lambda d: float(d.loc[(d["nivel"] == "provincia") & (d["territorio"] == "Ceuta"), "codigo"].item())),
        Control({}, "52", "DATASETS.md", label="Código de la provincia de Melilla",
                compute=lambda d: float(d.loc[(d["nivel"] == "provincia") & (d["territorio"] == "Melilla"), "codigo"].item())),
        Control({}, "8.132", MUNICIPALITY_COUNT, label="Número de municipios", compute=municipalities(lambda d: True)),
        Control({}, "785", MUNICIPALITY_COUNT, label="Municipios de Andalucía",
                compute=municipalities(lambda d: d["codigo_ccaa"].eq("01"))),
        Control({}, "2.248", MUNICIPALITY_COUNT, label="Municipios de Castilla y León",
                compute=municipalities(lambda d: d["codigo_ccaa"].eq("07"))),
        Control({}, "371", MUNICIPALITY_COUNT, label="Municipios de la provincia de Burgos",
                compute=municipalities(lambda d: d["codigo"].str.startswith("09"))),
    ),
)
G01_COLUMNS = ("nivel", "codigo", "territorio", "codigo_ccaa", "ccaa")

# Capa de cada nivel de G02 y atribución que pide la licencia del IGN (CC BY 4.0) para una obra derivada.
MAP_LEVELS = {"mivau_g02_provincias": "provincia", "mivau_g02_ccaa": "ccaa"}
# La corta va al pie de cada mapa (`loaders.source_note`); la larga, en el GeoJSON y en las notas.
G02_LICENCE = "Obra derivada de Líneas límite (SIGLIM) 2020 CC-BY 4.0 ign.es"
G02_ATTRIBUTION = (f"{G02_LICENCE}: recintos de provincias y comunidades autónomas del centro de descargas del CNIG "
                   "a 21-10-2020, pasados a Web Mercator por el MIVAU (página de SERPAVI) y simplificados para la app.")
G02 = Series(
    "G02",
    "Límites de las provincias y las comunidades autónomas para los mapas",
    (Table("mivau_g02_provincias", name="capa de provincias de la página de SERPAVI del MIVAU"),
     Table("mivau_g02_ccaa", name="capa de comunidades autónomas de la página de SERPAVI del MIVAU")),
    unit="",
    agency="Instituto Geográfico Nacional",
    citation="Fuente: Instituto Geográfico Nacional, Líneas límite (CC BY 4.0 ign.es), capas de SERPAVI del Ministerio "
             "de Vivienda y Agenda Urbana",
    notes=(
        "Los límites van en `g02_provincias.geojson` y `g02_ccaa.geojson`: longitud y latitud (WGS 84), un elemento por "
        "territorio con `id` = código de G01. La tabla `g02.csv` da los recintos y los vértices de cada uno.",
        f"Licencia CC BY 4.0 del IGN. Atribución (va también en el GeoJSON): {G02_ATTRIBUTION} El aviso legal del MIVAU "
        "permite reutilizar sus capas citando el origen.",
        f"Simplificados a {mapas.TOLERANCE:g} m de Web Mercator (unos 380 m sobre el terreno): sirven para mapas de "
        "España, no para medir.",
        "Fuera los recintos que la capa llama \"Territorio no asociado a ninguna autonomía\" (o provincia): no tienen "
        "código en G01.",
    ),
    controls=(
        Control({}, "52", "G01", label="Provincias en el mapa", compute=lambda d: float((d["nivel"] == "provincia").sum())),
        Control({}, "19", "G01", label="Comunidades y ciudades autónomas en el mapa",
                compute=lambda d: float((d["nivel"] == "ccaa").sum())),
    ),
)
G02_COLUMNS = ("nivel", "codigo", "territorio", "recintos", "anillos", "vertices_capa", "vertices")
SERIES: tuple[Series, ...] = (G01, G02, *INE_SERIES, *BDE_SERIES, *INTERNATIONAL_SERIES, *MIVAU_SERIES, *FILE_SERIES)
# Ficheros del registro con lector que ninguna serie trata, con el motivo (salen en INDEX.md).
UNTREATED = {**UNTREATED_INE, **UNTREATED_MIVAU, **UNTREATED_INTERNACIONAL}


@dataclass
class Outcome:
    """Resultado de una serie en esta ejecución."""

    series: Series
    status: str  # ok, conservado, error o sin datos
    data: pd.DataFrame | None = None
    checks: list[str] = field(default_factory=list)  # comprobaciones superadas, como las filas repetidas iguales
    warnings: list[str] = field(default_factory=list)
    error: str = ""
    details: dict[str, dict] = field(default_factory=dict)  # metadatos de cada fichero leído, por clave


# --- G01 ----------------------------------------------------------------------------------------

def split_code(label: str) -> tuple[str, str]:
    match = CODED.match(label.strip())
    if not match:
        raise ValueError(f"Etiqueta sin código en la tabla 6150: {label!r}")
    return match[1], match[2].strip()


def build_regions(raw: Path) -> pd.DataFrame:
    """CCAA y provincias con su código del INE, y la comunidad de cada provincia (tabla 6150)."""
    table = read_raw(raw / by_key()["ine_6150"].filename)
    ccaa_column, province_column = "Comunidades y Ciudades Autónomas", "Provincias"
    rows = {("nacional", NATIONAL_CODE): (NATIONAL_NAME, "", "")}
    for ccaa_label, province_label in table[[ccaa_column, province_column]].drop_duplicates().itertuples(
        index=False, name=None
    ):
        if not ccaa_label.strip():
            continue
        ccaa_code, ccaa_name = split_code(ccaa_label)
        rows[("ccaa", ccaa_code)] = (ccaa_name, ccaa_code, ccaa_name)
        if province_label.strip():
            code, name = split_code(province_label)
            previous = rows.get(("provincia", code))
            if previous and previous[1] != ccaa_code:
                raise ValueError(f"La provincia {province_label!r} sale en dos comunidades")
            rows[("provincia", code)] = (name, ccaa_code, ccaa_name)
    return pd.DataFrame([(level, code, *values) for (level, code), values in rows.items()], columns=list(G01_COLUMNS))


def build_municipalities(raw: Path, regions: pd.DataFrame) -> pd.DataFrame:
    """Municipios de la relación del INE, con la comunidad de su provincia. Falla si no es la de la tabla 6150."""
    towns = read_municipalities(raw / by_key()["ine_codmun"].filename)
    provinces = regions[regions["nivel"] == "provincia"].set_index("codigo")
    unknown = sorted(set(towns["provincia"]) - set(provinces.index))
    if unknown:
        raise ValueError(f"Relación de municipios: provincias que no están en la tabla 6150: {unknown}")
    wrong = towns[towns["codigo_ccaa"] != towns["provincia"].map(provinces["codigo_ccaa"])]
    if len(wrong):
        raise ValueError(f"Relación de municipios: {len(wrong)} municipios con otra comunidad que la de su provincia "
                         f"en la tabla 6150: {wrong['codigo'].tolist()[:5]}")
    names = dict(zip(regions.loc[regions["nivel"] == "ccaa", "codigo"], regions.loc[regions["nivel"] == "ccaa", "ccaa"]))
    return pd.DataFrame({"nivel": "municipio", "codigo": towns["codigo"], "territorio": towns["territorio"],
                         "codigo_ccaa": towns["codigo_ccaa"], "ccaa": towns["codigo_ccaa"].map(names)})


def build_g01(raw: Path) -> pd.DataFrame:
    """España, comunidades, provincias (tabla 6150) y municipios (relación del INE), con su código y su comunidad."""
    regions = build_regions(raw)
    data = pd.concat([regions, build_municipalities(raw, regions)], ignore_index=True)
    data["_nivel"] = data["nivel"].map(LEVELS.index)
    return data.sort_values(["_nivel", "codigo"]).drop(columns="_nivel").reset_index(drop=True)


def g01_checks(data: pd.DataFrame) -> list[str]:
    counts = data["nivel"].value_counts()
    return [f"{counts.get('ccaa', 0)} comunidades, {counts.get('provincia', 0)} provincias y "
            f"{counts.get('municipio', 0)} municipios; cada municipio, en la comunidad de su provincia."]


def g01_names(g01: pd.DataFrame) -> Names:
    """(nivel, nombre sin tildes) -> (código, nombre), para las tablas del INE que no traen códigos."""
    names: dict[tuple[str, str], tuple[str, str]] = {}
    for level, code, name in g01[["nivel", "codigo", "territorio"]].itertuples(index=False, name=None):
        if level in ("ccaa", "provincia"):
            names[(level, fold(name))] = (code, name)
    return names


# --- Series -------------------------------------------------------------------------------------

TRANSCRIBED = "TRANSCRITA"  # método de las tablas de cifras transcritas, que no están en el registro


def method_of(table: Table) -> str:
    """Método del registro de una tabla, o `TRANSCRIBED` si sale de `data/transcritas/`."""
    return TRANSCRIBED if table.key in transcritas.by_key() else by_key()[table.key].method


def read_source(table: Table, raw: Path, names: Names | None) -> pd.DataFrame:
    """Lee un fichero con el lector de su método. Falla si la tabla pide algo que su lector no hace."""
    if table.key in transcritas.by_key():
        if table.keep or table.levels or table.period or table.places or table.drop or table.drop_uncoded or table.labels:
            raise ValueError(f"{table.key}: las cifras transcritas solo admiten `add`, `rename` y `name`")
        return transcritas.read(table.key)
    source = by_key()[table.key]
    path = raw / source.filename
    if source.method in INE_METHODS:
        if table.places:
            raise ValueError(f"{table.key}: `places` es para Eurostat y la OCDE; el INE usa `levels`")
        return read_table(path, keep=table.keep, levels=table.levels, names=names, period=table.period,
                          drop_uncoded=table.drop_uncoded)
    if source.method == "ZIP" and table.key in CENSUS_MICRODATA:
        if table.keep or table.levels or table.places or table.drop or table.drop_uncoded:
            raise ValueError(f"{table.key}: los microdatos del censo solo admiten `rename`, `labels`, `add`, `period` "
                             "y `name`")
        return read_census_microdata(path, tuple(table.rename), table.period)
    if source.method == "CATASTRO-CSV":
        if table.keep or table.levels or table.places or table.drop or table.drop_uncoded or not table.period:
            raise ValueError(f"{table.key}: los ficheros del Catastro piden `period` (su año) y no admiten `keep`, "
                             "`levels`, `places`, `drop` ni `drop_uncoded`")
        return catastro.read_csv(path, names, table.period, level=catastro.key_level(table.key))
    if table.drop and source.method != "MIVAU-CSV":
        raise ValueError(f"{table.key}: `drop` es para los CSV del MIVAU")
    if (table.levels or table.period or table.places) and source.method in ("MIVAU-CSV", *BOLETIN_METHODS):
        raise ValueError(f"{table.key}: `levels`, `period` y `places` no son para el MIVAU ni el MITMS")
    if source.method == "MIVAU-CSV":
        return mivau.read_csv(path, table.keep, names, table.drop, table.drop_uncoded)
    if source.method in BOLETIN_METHODS:
        towns = [raw / by_key()[key].filename for key in boletin.MUNICIPALITY_SOURCES]
        return boletin.read_xls(path, table.keep, names, table.drop_uncoded, municipalities=towns)
    if table.levels or table.period or table.drop_uncoded:
        raise ValueError(f"{table.key}: `levels`, `period` y `drop_uncoded` son para las tablas del INE y del MIVAU")
    if source.method == "BDE-CSV":
        if table.places:
            raise ValueError(f"{table.key}: la tabla 1.5 del Banco de España es nacional; no lleva `places`")
        return bde.read_table(path, table.keep)
    if source.method == "EUROSTAT":
        return internacional.read_jsonstat(path, table.keep, table.places or None)
    if source.method == "OCDE":
        return internacional.read_sdmx(path, table.keep, table.places or None)
    if source.method == "XLSX" and table.key in XLSX_READERS:
        if table.keep or table.places:
            raise ValueError(f"{table.key}: `keep` y `places` no son para los libros XLSX")
        return XLSX_READERS[table.key](path, names)
    raise ValueError(f"{table.key}: no hay lector para el método {source.method}")


def apply_labels(data: pd.DataFrame, table: Table) -> pd.DataFrame:
    """Pasa los códigos de la fuente a nombres en español. Un código sin nombre hace fallar la serie."""
    for column, mapping in table.labels.items():
        if column not in data.columns:
            raise ValueError(f"{table.key}: `labels` nombra la columna {column!r}, que no está en la tabla")
        unknown = sorted(set(data[column]) - set(mapping))
        if unknown:
            raise ValueError(f"{table.key}: códigos de {column!r} sin nombre en español: {unknown}")
        data = data.assign(**{column: data[column].map(dict(mapping))})
    return data


def read_spec_table(table: Table, raw: Path, names: Names | None) -> tuple[pd.DataFrame, list[str], dict]:
    """La tabla con los nombres de columna de la serie, las comprobaciones de la lectura y los metadatos del fichero.

    Comprobaciones: territorios sin código que se quitaron (INE y MIVAU), territorios pedidos sin dato (Eurostat y
    OCDE) y las propias del lector (MIVAU: nombres distintos de G01, filas copiadas al otro nivel).
    """
    data = read_source(table, raw, names)
    checks = []
    uncoded = list(data.attrs.get("sin_codigo", []))
    if uncoded:
        checks.append(f"{table.key}: fuera las filas de {len(uncoded)} territorios sin código: {'; '.join(uncoded)}.")
    absent = list(data.attrs.get("sin_dato", []))
    if absent:
        checks.append(f"{table.key}: {len(absent)} territorios pedidos sin dato en el fichero: {', '.join(absent)}.")
    checks += [f"{table.key}: {check}" for check in data.attrs.get("comprobaciones", [])]
    details = dict(data.attrs.get("detalle", {}))
    data = apply_labels(data, table)
    return data.rename(columns=dict(table.rename)).assign(**dict(table.add)), checks, details


def shape_table(series: Series, table: Table, data: pd.DataFrame) -> pd.DataFrame:
    """Deja las columnas de salida de la serie. Una columna sobrante debe tener un solo valor.

    Una `bandera` sobrante debe estar vacía: el lector del Boletín la da siempre, y una serie sin bandera no puede
    perder la marca del dato provisional.
    """
    expected = set(series.output_columns) - {"tabla"}
    missing = sorted(expected - set(data.columns))
    if missing:
        raise ValueError(f"{table.key}: faltan las columnas {missing}. Columnas: {list(data.columns)}")
    for column in sorted(set(data.columns) - expected):
        values = data[column].unique()
        if len(values) > 1:
            raise ValueError(f"{table.key}: la columna {column!r} tiene {len(values)} valores y la serie no la guarda")
        if column == "bandera" and len(values) and values[0] != "":
            raise ValueError(f"{table.key}: la tabla marca el dato (bandera {values[0]!r}) y la serie no guarda la bandera")
    return data.assign(tabla=table.table_id)[list(series.output_columns)]


def drop_duplicates_checked(data: pd.DataFrame, key: list[str]) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Quita filas repetidas entre tablas (se queda la de la primera tabla) y compara sus valores.

    Devuelve la tabla, la comprobación (cuántas filas se repiten y en qué tablas) y un aviso si los valores difieren.
    Dos valores que solo difieren en el redondeo (el CSV del MIVAU da 1033,35 y su Boletín, 1033,3514...) no dan
    aviso: se cuentan en la comprobación.
    """
    repeated = data.duplicated(key, keep=False)
    if not repeated.any():
        return data, [], []
    groups = data.loc[repeated].groupby(key, dropna=False, sort=False)
    values = groups["valor"].agg(["min", "max"])
    tables = groups["tabla"].agg(lambda t: "+".join(dict.fromkeys(t)))
    tolerance = 1e-6 * values["max"].abs().clip(lower=1)
    differ = values[(values["max"] - values["min"]) > tolerance]
    rounded = pd.Series([same_after_rounding(low, high) for low, high in zip(differ["min"], differ["max"])],
                        index=differ.index, dtype=bool)
    differ = differ[~rounded]
    detail = f" y {int(rounded.sum())} iguales salvo el redondeo" if rounded.any() else ""
    checks = [f"{len(values)} filas repetidas entre tablas ({', '.join(sorted(set(tables)))}), "
              f"{len(values) - len(differ) - int(rounded.sum())} con el mismo valor{detail}: se queda la primera "
              f"tabla."]
    warnings = []
    if len(differ):
        first = differ.index[0]
        warnings.append(f"{len(differ)} filas repetidas con valores distintos. Ejemplo: {first}: "
                        f"{differ.iloc[0]['min']} y {differ.iloc[0]['max']}.")
    return data.drop_duplicates(key, keep="first"), checks, warnings


def decimals(value: float) -> int:
    text = f"{value:.10f}".rstrip("0")
    return len(text.split(".")[1])


def same_after_rounding(low: float, high: float) -> bool:
    """Si el valor con más decimales, redondeado a los del otro (al menos uno), es el otro."""
    places = min(decimals(low), decimals(high))
    return places >= 1 and abs(round(low, places) - round(high, places)) < 1e-9


def sort_output(data: pd.DataFrame, columns: tuple[str, ...]) -> pd.DataFrame:
    order = data.assign(
        _nivel=data["nivel"].map(LEVEL_ORDER.index),
        _periodo=data["periodo"].map({p: period_sort_key(p) for p in data["periodo"].unique()}),
    )
    order = order.sort_values(["_nivel", "codigo", *columns, "_periodo", "tabla"], kind="stable")
    return order.drop(columns=["_nivel", "_periodo"]).reset_index(drop=True)


def negative_warning(data: pd.DataFrame, columns: tuple[str, ...]) -> list[str]:
    negative = data[data["valor"] < 0]
    if negative.empty:
        return []
    first = negative.iloc[0]
    where = ", ".join(str(first[c]) for c in ("territorio", *columns, "periodo"))
    return [f"{len(negative)} valores negativos en una serie que no debería tenerlos. Ejemplo: {where} = {first['valor']}."]


def flag_check(data: pd.DataFrame) -> list[str]:
    """Recuento de las banderas de la salida (Eurostat: `p` provisional, `b` ruptura de serie...; OCDE: `e`...)."""
    if "bandera" not in data.columns:
        return []
    summary = internacional.flag_summary(data["bandera"])
    return [f"Banderas del dato: {summary}."] if summary else []


def build_series(series: Series, raw: Path, names: Names | None) -> tuple[pd.DataFrame, list[str], list[str], dict]:
    frames, checks, details = [], [], {}
    for table in series.tables:
        data, table_checks, details[table.key] = read_spec_table(table, raw, names)
        frame = shape_table(series, table, data)
        if frame.empty:
            raise ValueError(f"{table.key}: la tabla queda vacía tras filtrar")
        checks += table_checks
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    data, implausible = drop_implausible(data, series)
    key = ["periodo", "nivel", "codigo", *series.columns]
    data, repeated, warnings = drop_duplicates_checked(data, key)
    if series.annual_gaps:
        data, gaps = drop_annual_gaps(data, series.columns)
        checks += gaps
    if series.align_to:
        data, cut = align_periods(data, series.unit_column, series.align_to)
        checks += cut
    if series.non_negative:
        warnings += negative_warning(data, series.columns)
    return sort_output(data, series.columns), checks + implausible + repeated + flag_check(data), warnings, details


def drop_implausible(data: pd.DataFrame, series: Series) -> tuple[pd.DataFrame, list[str]]:
    """Quita los valores por debajo de `Series.minimum`: no son dato (P03: 0 €/m² en el CSV del MIVAU; P04: 15 €/m²
    en 2013T2, con "n.r" en los trimestres de al lado). Van antes de quitar los repetidos: otra tabla puede dar el dato."""
    if series.minimum is None:
        return data, []
    if isinstance(series.minimum, Mapping):
        floor = data[series.unit_column].map(series.minimum).astype(float)
        limit = "; ".join(f"{name}: {value:g}" for name, value in series.minimum.items())
    else:
        floor = pd.Series(float(series.minimum), index=data.index)
        limit = f"{series.minimum:g} {series.unit}"
    low = data["valor"] < floor
    if not low.any():
        return data, []
    rows = data.loc[low]
    periods = sorted(rows["periodo"].unique(), key=period_sort_key)
    places = list(dict.fromkeys(rows["territorio"]))
    shown = ", ".join(places[:8]) + (" …" if len(places) > 8 else "")
    values = ", ".join(f"{value:g}" for value in sorted(rows["valor"].unique()))
    tables = ", ".join(sorted(rows["tabla"].unique()))
    return data.loc[~low], [f"Fuera {len(rows)} valores por debajo del mínimo ({limit}), que no son dato: valen "
                            f"{values}; tabla {tables}; {periods[0]} … {periods[-1]}; {len(places)} territorios "
                            f"({shown})."]


def drop_annual_gaps(data: pd.DataFrame, columns: tuple[str, ...]) -> tuple[pd.DataFrame, list[str]]:
    """Quita los doce meses de un año que valen 0 cuando la tabla anual no da ese año para ese territorio.

    El Boletín del MIVAU pone "ND" (no proporciona datos) en sus tablas anuales de calificaciones de Canarias en 2024;
    su tabla mensual y el CSV ponen 0 en cada mes. Solo cuenta si la tabla anual da ese año en otros territorios y ese
    territorio en otros años.
    """
    place = ["nivel", "codigo", *columns]
    annual = data[data["periodo"].str.fullmatch(r"\d{4}")]
    months = data[data["periodo"].str.fullmatch(r"\d{4}M\d{2}")]
    months = months.assign(ano=months["periodo"].str[:4])
    sums = months.groupby([*place, "ano"])["valor"].agg(["count", "sum"])
    empty = sums.index[(sums["count"] == 12) & (sums["sum"] == 0)]
    reported = set(annual[[*place, "periodo"]].itertuples(index=False, name=None))
    years = set(annual[[*columns, "periodo"]].itertuples(index=False, name=None))
    places = set(annual[place].itertuples(index=False, name=None))
    gaps = {gap for gap in empty if gap not in reported and (*gap[2:-1], gap[-1]) in years and gap[:-1] in places}
    if not gaps:
        return data, []
    keys = months[[*place, "ano"]].itertuples(index=False, name=None)
    gone = months.index[[key in gaps for key in keys]]
    names = dict(zip(zip(months["nivel"], months["codigo"]), months["territorio"]))
    labels = [f"{names[gap[:2]]} {gap[-1]}" + (f" ({', '.join(gap[2:-1])})" if columns else "") for gap in sorted(gaps)]
    return data.drop(index=gone), [f"Fuera {len(gone)} meses de {len(gaps)} años que valen 0 en cada mes y que la "
                                   f"tabla anual no da: {'; '.join(labels)}."]


def align_periods(data: pd.DataFrame, column: str, value: str) -> tuple[pd.DataFrame, list[str]]:
    """Quita los periodos posteriores al último de `value` en `column`.

    La 76125 puede traer las tasas de un mes (dato adelantado del IPC, sin verificar) con el índice de ese mes aún
    vacío (pasó con 2026M09 en T05b): el deflactor acaba en el último índice y la serie también.
    """
    rows = data.loc[data[column] == value, "periodo"].unique()
    if len(rows) == 0:
        raise ValueError(f"No hay filas con {column} = {value!r} para cerrar la serie")
    last = period_start(max(rows, key=lambda p: (period_start(p), p)))
    later = data["periodo"].map({p: period_start(p) > last for p in data["periodo"].unique()})
    if not later.any():
        return data, []
    periods = sorted(data.loc[later, "periodo"].unique(), key=period_sort_key)
    return data.loc[~later], [f"Fuera {int(later.sum())} filas de periodos sin {value.lower()} "
                              f"({', '.join(periods)}): la serie acaba en el último {value.lower()}."]


# --- Controles y metadatos ----------------------------------------------------------------------

def check_control(control: Control, data: pd.DataFrame) -> dict[str, object]:
    result: dict[str, object] = {"control": control.describe(), "esperado": control.expected, "fuente": control.source}
    try:
        if control.compute is not None:
            obtained = float(control.compute(data))
        else:
            mask = pd.Series(True, index=data.index)
            for column, value in control.where.items():
                mask &= data[column].astype(str) == value
            rows = data.loc[mask, "valor"]
            if len(rows) != 1:
                return {**result, "obtenido": None, "estado": "sin dato" if rows.empty else f"{len(rows)} filas"}
            obtained = float(rows.iloc[0])
    except Exception as exc:  # una celda que falta no debe parar el resto
        return {**result, "obtenido": None, "estado": f"error: {type(exc).__name__}: {exc}"[:200]}
    tolerance = 0.5 * 10 ** -control.decimals + 1e-9
    status = "ok" if abs(obtained - control.expected_value) <= tolerance else "difiere"
    return {**result, "obtenido": round(obtained, max(control.decimals, 6)), "estado": status}


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def table_path(table: Table, raw: Path) -> Path:
    """Fichero de una tabla: el de la descarga o, si es de cifras transcritas, el de `data/transcritas/`."""
    transcription = transcritas.by_key().get(table.key)
    return transcritas.FOLDER / transcription.file if transcription else raw / by_key()[table.key].filename


def table_metadata(table: Table, raw: Path, manifest: dict[str, dict[str, str]],
                   detail: dict | None = None) -> dict[str, object]:
    """Fichero de una tabla: URL, fecha de consulta y huella. Fuera del INE, también su nombre para el pie
    (`nombre`) y lo que el lector sacó del fichero (`detalle`: título, fecha de actualización, metadatos).

    Cifras transcritas (`transcrita`): la URL y la fecha de consulta son las del informe más reciente que citan; los
    demás informes van en `detalle`. No están en el manifiesto de la descarga."""
    path = table_path(table, raw)
    read = sha256_of(path) if path.exists() else ""
    if table.key in transcritas.by_key():
        cited = (detail or {}).get("fuentes", [])
        entry: dict[str, object] = {
            "tabla": table.table_id,
            "clave": table.key,
            "url": cited[0]["url"] if cited else "",
            "fecha_consulta": max((item["fecha_consulta"] for item in cited), default=""),
            "sha256": read,
            "transcrita": True,
        }
    else:
        row = manifest.get(table.key, {})
        entry = {
            "tabla": table.table_id,
            "clave": table.key,
            "url": by_key()[table.key].url,
            "fecha_consulta": row.get("fecha_ok", "")[:10],
            "last_modified": row.get("last_modified", ""),
            "sha256": read,
            "coincide_con_manifiesto": bool(read) and read == row.get("sha256_ok", ""),
        }
    if table.name:
        entry["nombre"] = table.name
    if detail:
        entry["detalle"] = detail
    return entry


def periods_by_frequency(data: pd.DataFrame) -> dict[str, list[str]]:
    if "periodo" not in data.columns:
        return {}
    ranges: dict[str, list[str]] = {}
    for period in sorted(data["periodo"].unique(), key=period_sort_key):
        name = FREQUENCY_NAMES[frequency(period)]
        ranges.setdefault(name, [period, period])[1] = period
    return ranges


def last_by_unit(series: Series, data: pd.DataFrame) -> dict[str, str]:
    """Último periodo de cada valor de la columna de unidades: en P09, el índice puede acabar un mes antes que las tasas."""
    if not series.unit_column or "periodo" not in data.columns:
        return {}
    return {value: max(group["periodo"].unique(), key=lambda p: (period_start(p), p))
            for value, group in data.groupby(series.unit_column, sort=True)}


def unit_metadata(series: Series) -> object:
    if isinstance(series.unit, str):
        return series.unit
    return {"columna": series.unit_column, "valores": dict(series.unit)}


def unique_tables(series: Series) -> list[Table]:
    """Las tablas de la serie, una por fichero: D08 lee tres veces la 59535 (hogares por tamaño y personas solas)."""
    tables: dict[str, Table] = {}
    for table in series.tables:
        tables.setdefault(table.key, table)
    return list(tables.values())


def series_metadata(outcome: Outcome, raw: Path, manifest: dict[str, dict[str, str]]) -> dict[str, object]:
    series, data = outcome.series, outcome.data
    assert data is not None
    last = max(data["periodo"].unique(), key=lambda p: (period_start(p), p)) if "periodo" in data.columns else ""
    return {
        "id": series.id,
        "titulo": series.title,
        "fuente": series.agency,
        "cita": series.citation,
        "experimental": series.experimental,
        "proyeccion": series.projection,
        "fichero": series.filename,
        "columnas": list(data.columns),
        "unidad": unit_metadata(series),
        "filas": int(len(data)),
        "periodos": periods_by_frequency(data),
        "ultimo_periodo": last,
        "ultimos_periodos": last_by_unit(series, data),
        "tablas": [table_metadata(table, raw, manifest, outcome.details.get(table.key))
                   for table in unique_tables(series)],
        **({"mapas": sorted(data.attrs["ficheros"])} if data.attrs.get("ficheros") else {}),
        **({"atribucion": data.attrs["atribucion"]} if data.attrs.get("atribucion") else {}),
        "notas": list(series.notes),
        "controles": [check_control(control, data) for control in series.controls],
        "comprobaciones": outcome.checks,
        "avisos": outcome.warnings,
        "estado": "ok",
        "error": "",
    }


# --- Escritura ----------------------------------------------------------------------------------

def format_value(value: float) -> str:
    if pd.isna(value):
        return ""
    return str(int(value)) if float(value).is_integer() and abs(value) < 1e15 else repr(float(value))


def write_csv(data: pd.DataFrame, path: Path) -> None:
    out = data.copy()
    if "valor" in out.columns:
        out["valor"] = out["valor"].map(format_value)
    out.to_csv(path, index=False, lineterminator="\n")


def load_metadata(processed: Path) -> dict[str, dict[str, object]]:
    path = processed / METADATA
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def write_metadata(metadata: dict[str, dict[str, object]], processed: Path) -> None:
    ordered = {key: metadata[key] for key in sorted(metadata)}
    text = json.dumps(ordered, ensure_ascii=False, indent=1) + "\n"
    (processed / METADATA).write_text(text, encoding="utf-8")


def md(text: object) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def write_index(metadata: dict[str, dict[str, object]], processed: Path) -> None:
    lines = [
        "# Datos procesados",
        "",
        "Salida de `python -m src.data.process` en el flujo `datos.yml`. No se editan a mano.",
        "Una tabla por serie del catálogo (`docs/DATASETS.md`). Metadatos completos: `metadatos.json`.",
        "Columnas comunes: `tabla` (tabla de origen), `periodo`, `nivel`, `codigo` (España: `00`), `territorio`; "
        "al final, `valor`. `codigo` es único dentro de cada `nivel`: la CCAA 01 es Andalucía y la provincia 01, "
        "Araba/Álava.",
        "Eurostat y OCDE: `nivel` es `pais` o `agregado` y `codigo` es el código de país de Eurostat (España: `ES`; "
        "Grecia: `EL`). `bandera` es el estado del dato (Eurostat: `p` provisional, `b` ruptura de serie...; OCDE: "
        "OBS_STATUS en minúscula, `e` estimado; MIVAU: `p` provisional); vacía si el dato es normal.",
        "Cifras transcritas de los informes de la ERI (P05 y la variante (a) de F03) y de notas de prensa del INE (D08, "
        "R11, R12 y R13): `data/transcritas/`, con su cita, su enlace y su página (en los PDF). G02 da los límites de "
        "los mapas en `g02_provincias.geojson` y `g02_ccaa.geojson`.",
        "",
        "| Serie | Título | Fichero | Filas | Periodos | Consulta | Controles | Estado |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for key, meta in sorted(metadata.items()):
        controls = meta.get("controles", [])
        good = sum(c.get("estado") == "ok" for c in controls)
        periods = "; ".join(f"{name}: {a} … {b}" for name, (a, b) in meta.get("periodos", {}).items())
        dates = sorted({t.get("fecha_consulta", "") for t in meta.get("tablas", []) if t.get("fecha_consulta")})
        state = meta.get("estado", "")
        name = meta.get("fichero", "")
        link = f"[{name}]({name})" if "filas" in meta else "sin fichero"
        lines.append(
            f"| {key} | {md(meta.get('titulo', ''))} | {link} | "
            f"{meta.get('filas', '')} | {md(periods)} | {', '.join(dates)} | {good} de {len(controls)} | {md(state)} |"
        )
    problems = []
    for key, meta in sorted(metadata.items()):
        for control in meta.get("controles", []):
            if control.get("estado") != "ok":
                problems.append(f"- {key}: {md(control['control'])}. Esperado {control['esperado']} "
                                f"({md(control['fuente'])}); obtenido {control.get('obtenido')}: {control['estado']}.")
        for warning in meta.get("avisos", []):
            problems.append(f"- {key}: {md(warning)}")
        if meta.get("error"):
            problems.append(f"- {key}: error: {md(meta['error'])}")
        for table in meta.get("tablas", []):
            if table.get("sha256") and not table.get("transcrita") and not table.get("coincide_con_manifiesto"):
                problems.append(f"- {key}: el fichero leído de la tabla {table['tabla']} no coincide con el manifiesto.")
    lines += ["", "## Controles que no coinciden, avisos y errores", ""]
    lines += problems or ["Ninguno."]
    lines += ["", "## Tablas del registro sin tratar", ""]
    lines += [f"- `{key}`: {reason}" for key, reason in sorted(UNTREATED.items())]
    (processed / INDEX).write_text("\n".join(lines) + "\n", encoding="utf-8")


# --- Ejecución ----------------------------------------------------------------------------------

Built = tuple[pd.DataFrame, list[str], list[str], dict]
Builder = Callable[[Series, Path, Names | None], Built]


def build_p09(series: Series, raw: Path, names: Names | None) -> Built:
    """P09 y su índice nacional enlazado antes de 2002 con las tasas anuales de la 76134 (`calculos.chained_cpi`)."""
    data, checks, warnings, details = build_series(series, raw, names)
    chained, chain_checks, chain_warnings = calculos.chained_cpi(data)
    data = sort_output(pd.concat([data, chained], ignore_index=True), series.columns)
    return data, checks + chain_checks, warnings + chain_warnings, details


def build_o03(series: Series, raw: Path, names: Names | None) -> Built:
    """O03: cada parte (`O03_PARTS`) se trata como una serie y luego se suman (`calculos.sum_parts`)."""
    parts, checks, warnings, details = {}, [], [], {}
    for name, tables in O03_PARTS.items():
        part = Series(series.id, name, tables, annual_gaps=series.annual_gaps)
        data, part_checks, part_warnings, part_details = build_series(part, raw, names)
        parts[name] = data
        checks += [f"{name}: {check}" for check in part_checks]
        warnings += [f"{name}: {warning}" for warning in part_warnings]
        details.update(part_details)
    data, sum_checks = calculos.sum_parts(parts)
    data = sort_output(data, series.columns)
    return data, checks + sum_checks + calculos.annual_vs_months(data), warnings + negative_warning(data, ()), details


def build_g01_series(series: Series, raw: Path, names: Names | None) -> Built:
    data = build_g01(raw)
    return data, g01_checks(data), [], {}


def build_g02(series: Series, raw: Path, names: Names | None) -> Built:
    """Resumen de las capas (una fila por territorio) y su GeoJSON, en `attrs["ficheros"]` (`mapas.read_layer`)."""
    if names is None:
        raise ValueError("G02 necesita G01 para los códigos")
    frames, checks, files = [], [], {}
    for table in series.tables:
        level = MAP_LEVELS[table.key]
        level_names = {code: name for (found, _), (code, name) in names.items() if found == level}
        collection, summary, layer_checks = mapas.read_layer(raw / by_key()[table.key].filename, level, level_names,
                                                             G02_ATTRIBUTION)
        frames.append(summary)
        checks += layer_checks
        files[f"{table.table_id}.geojson"] = mapas.geojson_text(collection)
    data = pd.concat(frames, ignore_index=True)
    data = data.assign(_nivel=data["nivel"].map(LEVELS.index)).sort_values(["_nivel", "codigo"])
    data = data.drop(columns="_nivel").reset_index(drop=True)[list(G02_COLUMNS)]
    data.attrs["ficheros"] = files
    data.attrs["atribucion"] = G02_LICENCE
    return data, checks, [], {}


def build_f09(series: Series, raw: Path, names: Names | None) -> Built:
    """F09 y la comparación de las provincias con España y con el TSJ de su comunidad (`cgpj`)."""
    data, checks, warnings, details = build_series(series, raw, names)
    regions = build_regions(raw)
    provinces = regions[regions["nivel"] == "provincia"]
    checks.append(cgpj.national_vs_provinces(data))
    checks.append(cgpj.provinces_vs_regions(data, dict(zip(provinces["codigo"], provinces["codigo_ccaa"]))))
    return data, checks, warnings, details


def build_r14(series: Series, raw: Path, names: Names | None) -> Built:
    """R14 y la comparación de España, las comunidades y las provincias entre sí (`catastro.levels_check`)."""
    data, checks, warnings, details = build_series(series, raw, names)
    regions = build_regions(raw)
    provinces = regions[regions["nivel"] == "provincia"]
    province_ccaa = dict(zip(provinces["codigo"], provinces["codigo_ccaa"]))
    level_checks, level_warnings = catastro.levels_check(data, province_ccaa)
    return data, checks + level_checks, warnings + level_warnings, details


BUILDERS: dict[str, Builder] = {
    "G01": build_g01_series,
    "G02": build_g02,
    "P09": build_p09,
    "O03": build_o03,
    "F09": build_f09,
    "R14": build_r14,
}


def missing_files(series: Series, raw: Path) -> list[str]:
    return [table.key for table in unique_tables(series) if not table_path(table, raw).exists()]


def stale_warnings(series: Series, data: pd.DataFrame, today: date) -> list[str]:
    """Aviso si el último periodo (de cada valor de `unit_column`) empezó hace más de los días de `stale_after`."""
    if series.stale_after is None or "periodo" not in data.columns:
        return []
    days, hint = series.stale_after
    keys = data[series.unit_column] if series.unit_column else pd.Series("", index=data.index)
    last = {key: max(group.unique(), key=period_sort_key) for key, group in data["periodo"].groupby(keys)}
    stale: dict[str, list[str]] = {}
    for key, period in last.items():
        if (today - period_start(period)).days > days:
            stale.setdefault(period, []).append(str(key))
    return [(f"{'; '.join(sorted(keys))}: " if len(keys) < len(last) else "")
            + f"el último periodo, {spanish_period(period)}, empezó hace {(today - period_start(period)).days} días y "
            f"la fuente ya debería tener otro ({hint})." for period, keys in sorted(stale.items())]


def process_one(series: Series, raw: Path, names: Names | None, today: date | None = None) -> Outcome:
    missing = missing_files(series, raw)
    if missing:
        return Outcome(series, "conservado", error=f"faltan los ficheros {missing}")
    builder = BUILDERS.get(series.id, build_series)
    try:
        data, checks, warnings, details = builder(series, raw, names)
    except Exception as exc:  # una serie que falla no para el resto
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        where = f"{Path(frame.filename).name}:{frame.lineno}"
        return Outcome(series, "error", error=f"{type(exc).__name__}: {exc} ({where})"[:600])
    warnings = warnings + stale_warnings(series, data, today or date.today())
    return Outcome(series, "ok", data=data, checks=checks, warnings=warnings, details=details)


def run(
    ids: set[str] | None = None,
    raw: Path = RAW,
    processed: Path = PROCESSED,
    manifest_path: Path = MANIFEST,
    today: date | None = None,
) -> list[Outcome]:
    processed.mkdir(parents=True, exist_ok=True)
    manifest = read_manifest(manifest_path)
    known = {series.id for series in SERIES}
    metadata = {key: value for key, value in load_metadata(processed).items() if key in known}
    outcomes = []
    names: Names | None = None
    for series in SERIES:
        if ids and series.id not in ids and series.id != "G01":
            continue
        outcome = process_one(series, raw, names, today)
        if outcome.status == "ok" and outcome.data is not None:
            write_csv(outcome.data, processed / series.filename)
            for name, text in outcome.data.attrs.get("ficheros", {}).items():  # G02: un GeoJSON por nivel
                (processed / name).write_text(text, encoding="utf-8")
            metadata[series.id] = series_metadata(outcome, raw, manifest)
        else:
            previous = metadata.get(series.id)
            kept = previous is not None and (processed / series.filename).exists()
            if not kept and outcome.status == "conservado":
                outcome.status = "sin datos"
            entry = dict(previous) if kept else {"id": series.id, "titulo": series.title, "fichero": series.filename}
            entry.update(estado=outcome.status, error=outcome.error)
            metadata[series.id] = entry
        if series.id == "G01":
            path = processed / G01.filename
            if path.exists():
                names = g01_names(pd.read_csv(path, dtype=str, keep_default_na=False))
        outcomes.append(outcome)
        print(log_line(outcome, metadata[series.id]), flush=True)
    write_metadata(metadata, processed)
    write_index(metadata, processed)
    return outcomes


def log_line(outcome: Outcome, meta: dict[str, object]) -> str:
    controls = meta.get("controles", [])
    good = sum(c.get("estado") == "ok" for c in controls) if isinstance(controls, list) else 0
    rows = meta.get("filas", 0)
    detail = outcome.error or "; ".join(outcome.warnings + outcome.checks)
    total = len(controls) if isinstance(controls, list) else 0
    return f"{outcome.status:10} {outcome.series.id:4} {rows:>7} filas  controles {good}/{total}  {detail}"


def control_warnings(outcomes: list[Outcome], metadata: dict[str, dict[str, object]]) -> list[str]:
    """Un aviso `::warning` de Actions por cada serie tratada con algún control que no da "ok". Antes solo quedaba en
    `INDEX.md` y en el resumen del flujo: con la descarga del 2026-10-26 dos controles de P07 dejaron de cuadrar y la
    ejecución acabó en verde (auditoría del 2026-10-28). Las series no tratadas ya tienen su aviso en `main()`, y sus
    controles son los de la salida anterior."""
    lines = []
    for outcome in outcomes:
        controls = metadata.get(outcome.series.id, {}).get("controles", []) if outcome.status == "ok" else []
        failed = [c for c in controls if c.get("estado") != "ok"]
        if failed:
            detail = "; ".join(f"{c.get('control')}: esperado {c.get('esperado')}, obtenido {c.get('obtenido')} "
                               f"({c.get('estado')})" for c in failed)
            title = f"Serie {outcome.series.id} ({len(controls) - len(failed)} de {len(controls)} controles)"
            lines.append(f"::warning title={title}::{' '.join(detail.split())[:300]}")
    return lines


def main(argv: list[str]) -> int:
    ids = {arg.upper() for arg in argv}
    unknown = ids - {series.id for series in SERIES}
    if unknown:
        print(f"Series que no se tratan: {sorted(unknown)}", file=sys.stderr)
        return 2
    outcomes = run(ids or None)
    failed = [o.series.id for o in outcomes if o.status == "error"]
    kept = [o.series.id for o in outcomes if o.status in ("conservado", "sin datos")]
    if os.environ.get("GITHUB_ACTIONS") == "true":  # aviso visible en la ejecución: la app sigue con datos viejos
        for outcome in outcomes:
            if outcome.status != "ok" or outcome.warnings:
                detail = outcome.error or "; ".join(outcome.warnings)
                print(f"::warning title=Serie {outcome.series.id} ({outcome.status})::{detail[:300]}")
        for line in control_warnings(outcomes, load_metadata(PROCESSED)):
            print(line)
    print(f"{len(outcomes) - len(failed) - len(kept)} de {len(outcomes)} series tratadas. "
          f"Errores: {failed}. Sin fichero: {kept}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
