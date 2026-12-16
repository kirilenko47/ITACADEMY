"""Lector de la estadística de titularidad del Catastro, "Padrón urbano - Uso residencial" (R14, T05i).

Un CSV por año y ámbito (`src/data/sources.py`): España (`total`), comunidades (`aut`) y provincias (`prov`). Separador
`;`, enteros sin separador de miles y Windows-1252 (el de España no lleva acentos). Columnas: el año (`AREF`;
`EJERCICIO` en el de España de 2024), el nombre de la comunidad (`CCAANOM`) y el de la provincia (`PROVINCIA`), sin
código; el total de titulares (`NUM_SUJETOS_PASIVOS`) y uno por tipo y tramo (`U_PF_HASTA_1`…), y el total de
viviendas (`INMUEBLES`) y uno por tipo y tramo (`I_U_PF_HASTA_1`…).

Titular: el sujeto pasivo del IBI, quien figura como contribuyente (metodología de sujetos pasivos e inmuebles, p. 1
y 2). Tipos: persona física (PF), jurídica privada (PJ), jurídica pública (PE) y otros (PD). Tramo: número de
viviendas del titular en el territorio. Los tramos no son acumulados ("HASTA_5" es de 2 a 5): en cada fila suman el
total, y las viviendas por titular de cada celda caen dentro de su tramo. El lector lo comprueba en cada fila y falla
si no. Cada fichero tiene que ser del ámbito de su clave (`key_level`).

Cada ámbito cuenta a un titular una vez dentro de su territorio: las comunidades suman más titulares que España, y el
tramo de un titular cambia con el ámbito. Las viviendas sí suman (`levels_check`).
"""
from __future__ import annotations

import io
import re
from collections.abc import Mapping
from pathlib import Path

import pandas as pd

from src.data.ine import NATIONAL_CODE, NATIONAL_NAME, Names, thousands
from src.data.mivau import SINGLE_PROVINCE, PlaceIndex

HOLDERS, HOMES = "Titulares", "Viviendas"
TOTAL = "Total"
TYPES = {"PF": "Persona física", "PJ": "Persona jurídica privada", "PE": "Persona jurídica pública", "PD": "Otros"}
# Tramo de las columnas -> nombre y viviendas por titular, mínimo y máximo (None: sin máximo).
BRACKETS = {
    "HASTA_1": ("1", 1, 1),
    "HASTA_5": ("2 a 5", 2, 5),
    "HASTA_10": ("6 a 10", 6, 10),
    "HASTA_25": ("11 a 25", 11, 25),
    "HASTA_100": ("26 a 100", 26, 100),
    "MAYOR_100": ("Más de 100", 101, None),
}
PREFIXES = {HOLDERS: "U", HOMES: "I_U"}
TOTALS = {HOLDERS: "NUM_SUJETOS_PASIVOS", HOMES: "INMUEBLES"}
YEAR = ("AREF", "EJERCICIO")
CCAA, PROVINCE = "CCAANOM", "PROVINCIA"
PLACES = {"nacional": (), "ccaa": (CCAA,), "provincia": (CCAA, PROVINCE)}
# País Vasco y Navarra tienen catastro propio: la estadística cubre el resto ("régimen común", metodología, p. 1 y 2).
FORAL = {"ccaa": {"15", "16"}, "provincia": {"01", "20", "31", "48"}}
COLUMNS = ["periodo", "nivel", "codigo", "territorio", "medida", "tipo_titular", "tramo", "valor"]
LEVEL_NAMES = {"nacional": "España", "ccaa": "comunidades", "provincia": "provincias"}
# Ámbito de la clave del registro (`catastro_p_spi_{ámbito}_v_{año}`, `src/data/sources.py`) -> nivel de la salida.
KEY_LEVELS = {"total": "nacional", "aut": "ccaa", "prov": "provincia"}
KEY = re.compile(r"catastro_p_spi_(total|aut|prov)_v_\d{4}")


def key_level(key: str) -> str:
    """Nivel que da la clave de un fichero en el registro. Falla si la clave no es de la estadística."""
    match = KEY.fullmatch(key)
    if match is None:
        raise ValueError(f"{key}: no es la clave de un fichero de la estadística de titularidad")
    return KEY_LEVELS[match[1]]


def column(measure: str, kind: str, bracket: str) -> str:
    return f"{PREFIXES[measure]}_{kind}_{bracket}"


def cells(measure: str) -> list[str]:
    """Columnas de tipo y tramo de una medida, en el orden del fichero: tramo y, dentro, tipo."""
    return [column(measure, kind, bracket) for bracket in BRACKETS for kind in TYPES]


def expected_columns(level: str, year: str) -> list[str]:
    """Cabecera de un fichero del nivel, con su columna de año."""
    return [year, *PLACES[level], TOTALS[HOLDERS], *cells(HOLDERS), TOTALS[HOMES], *cells(HOMES)]


def decode(raw: bytes) -> tuple[str, str]:
    """Texto y codificación: UTF-8 si lo es (el de España no lleva acentos) y, si no, Windows-1252."""
    try:
        return raw.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252"


def read_text(path: Path) -> tuple[pd.DataFrame, str, str, str]:
    """El CSV como texto, su nivel, su columna de año y su codificación. Falla si la cabecera no es la esperada."""
    text, encoding = decode(path.read_bytes())
    table = pd.read_csv(io.StringIO(text), sep=";", dtype=str, keep_default_na=False)
    table.columns = [str(name).strip() for name in table.columns]
    table = table.apply(lambda values: values.str.strip())
    years = [name for name in YEAR if name in table.columns]
    if len(years) != 1:
        raise ValueError(f"{path.name}: se esperaba una columna de año ({' o '.join(YEAR)}) y hay {years or 'ninguna'}")
    level = "provincia" if PROVINCE in table.columns else "ccaa" if CCAA in table.columns else "nacional"
    expected = expected_columns(level, years[0])
    if set(table.columns) != set(expected) or len(table.columns) != len(expected):
        missing = [name for name in expected if name not in table.columns]
        extra = [name for name in table.columns if name not in expected]
        raise ValueError(f"{path.name}: la cabecera no es la de la estadística de titularidad. Faltan: "
                         f"{missing or 'ninguna'}. Sobran: {extra or 'ninguna'}")
    if table.empty:
        raise ValueError(f"{path.name}: sin filas")
    return table, level, years[0], encoding


def integers(table: pd.DataFrame, name: str) -> pd.DataFrame:
    """Las cifras como enteros. Falla si una celda no es un entero sin signo ni separador de miles."""
    values = table[[TOTALS[HOLDERS], *cells(HOLDERS), TOTALS[HOMES], *cells(HOMES)]]
    bad = ~values.apply(lambda cells_: cells_.str.fullmatch(r"\d+"))
    if bad.any().any():
        first = bad.any().idxmax()
        raise ValueError(f"{name}: {int(bad.sum().sum())} celdas no son enteros, como {first} = "
                         f"{values.loc[bad[first], first].iloc[0]!r}")
    return values.astype("int64")


def bracket_problems(values: pd.DataFrame, labels: list[str]) -> list[str]:
    """Filas en que los tramos no suman el total o las viviendas por titular de una celda no caen en su tramo."""
    problems = []
    for measure in (HOLDERS, HOMES):
        summed = values[cells(measure)].sum(axis=1)
        for row in values.index[summed != values[TOTALS[measure]]]:
            problems.append(f"{labels[row]}: los tramos de {measure.lower()} suman {summed[row]} y el total es "
                            f"{values.at[row, TOTALS[measure]]}")
    for bracket, (label, low, high) in BRACKETS.items():
        for kind in TYPES:
            holders, homes = values[column(HOLDERS, kind, bracket)], values[column(HOMES, kind, bracket)]
            wrong = (homes < low * holders) | ((holders == 0) & (homes > 0))
            if high is not None:
                wrong |= homes > high * holders
            for row in values.index[wrong]:
                problems.append(f"{labels[row]}: {holders[row]} titulares {kind} del tramo {label} con {homes[row]} "
                                "viviendas")
    return problems


def locate(table: pd.DataFrame, level: str, index: PlaceIndex, name: str) -> list[tuple[str, str]]:
    """(código, nombre de G01) de cada fila. Falla si un nombre no está en G01, si un territorio se repite o si no es
    el ámbito de la estadística: todas las comunidades o provincias de G01 menos el País Vasco y Navarra."""
    if level == "nacional":
        if len(table) != 1:
            raise ValueError(f"{name}: el fichero de España tiene {len(table)} filas")
        return [(NATIONAL_CODE, NATIONAL_NAME)]
    labels = table[PROVINCE if level == "provincia" else CCAA]
    found = [index.find(level, label) for label in labels]
    unknown = [label for label, place in zip(labels, found) if place is None]
    # La comunidad de cada provincia también debe estar en G01. Que sea la de su provincia no se comprueba: la salida
    # y `levels_check` toman la comunidad de G01.
    if level == "provincia":
        unknown += [f"comunidad {label}" for label in sorted(set(table[CCAA])) if index.find("ccaa", label) is None]
    if unknown:
        raise ValueError(f"{name}: territorios sin código en G01 ({level}): {', '.join(unknown)}")
    codes = [place[0] for place in found if place]
    expected = {code for (lvl, code) in index.by_code if lvl == level} - FORAL[level]
    repeated = sorted({code for code in codes if codes.count(code) > 1})
    missing, foral = sorted(expected - set(codes)), sorted(set(codes) & FORAL[level])
    if repeated or missing or foral:
        raise ValueError(f"{name}: no es el ámbito de la estadística (G01 sin el País Vasco ni Navarra). Repetidos: "
                         f"{repeated or 'ninguno'}. Faltan: {missing or 'ninguno'}. Forales: {foral or 'ninguno'}")
    return [place for place in found if place]


def read_csv(path: Path, names: Names | None, period: str, level: str | None = None) -> pd.DataFrame:
    """Titulares y viviendas por tipo de titular y tramo de un fichero, en formato largo.

    `period`: el año del fichero en el registro (`Table.period`), que debe ser el de su columna de año. `level`: el
    nivel que da su clave (`key_level`), que debe ser el de su cabecera; el tratamiento lo pasa siempre. Los totales
    del fichero van con tipo y tramo "Total". `attrs`: comprobaciones y detalle (columna del año y codificación).
    """
    if names is None:
        raise ValueError(f"{path.name}: el Catastro necesita G01 para los códigos")
    table, found, year, encoding = read_text(path)
    if level is not None and found != level:
        raise ValueError(f"{path.name}: es un fichero de {LEVEL_NAMES[found]} y su clave es la de {LEVEL_NAMES[level]}")
    level = found
    years = sorted(set(table[year]))
    if years != [period]:
        raise ValueError(f"{path.name}: el año del fichero ({', '.join(years)}) no es el del registro ({period})")
    places = locate(table, level, PlaceIndex(names), path.name)
    values = integers(table, path.name)
    problems = bracket_problems(values, [territory for _, territory in places])
    if problems:
        raise ValueError(f"{path.name}: {len(problems)} cifras no cuadran con tramos no acumulados (¿tramos "
                         f"acumulados u otro formato?): {'; '.join(problems[:3])}")
    records = []
    for (code, territory), row in zip(places, values.itertuples(index=False)):
        cell = dict(zip(values.columns, row))
        for measure in (HOLDERS, HOMES):
            records.append((period, level, code, territory, measure, TOTAL, TOTAL, cell[TOTALS[measure]]))
            for bracket, (label, _, _) in BRACKETS.items():
                records += [(period, level, code, territory, measure, TYPES[kind], label,
                             cell[column(measure, kind, bracket)]) for kind in TYPES]
    data = pd.DataFrame(records, columns=COLUMNS).astype({"valor": float})
    count = {"nacional": "España", "ccaa": f"{len(places)} comunidades y ciudades autónomas",
             "provincia": f"{len(places)} provincias"}[level]
    data.attrs["comprobaciones"] = [f"{count}, {period}: en cada fila, los tramos suman el total de titulares y el de "
                                    "viviendas, y las viviendas por titular de cada tramo caen dentro de él."]
    data.attrs["detalle"] = {"columna_periodo": year, "codificacion": encoding}
    return data


# --- España, comunidades y provincias -------------------------------------------------------------

def and_list(items: list[str]) -> str:
    """"a", "a y b", "a, b y c"."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} y {items[-1]}"


def by_type(data: pd.DataFrame, measure: str) -> pd.Series:
    """Total y suma de los tramos de cada tipo de titular, por año, nivel y territorio."""
    rows = data[data["medida"] == measure]
    parts = rows[rows["tipo_titular"] != TOTAL].groupby(["periodo", "nivel", "codigo", "tipo_titular"])["valor"].sum()
    totals = rows[rows["tipo_titular"] == TOTAL].set_index(["periodo", "nivel", "codigo", "tipo_titular"])["valor"]
    return pd.concat([totals, parts]).sort_index()


def homes_check(homes: pd.Series, province_ccaa: Mapping[str, str]) -> tuple[int, list[str]]:
    """Viviendas: comunidades y provincias frente a España, y provincias frente a su comunidad, en total y por tipo.

    Devuelve cuántas cifras se compararon y las que no cuadran ("2026, 01, Persona física: 10 y 12")."""
    table = homes.reset_index()
    table["grupo"] = table["codigo"].where(table["nivel"] != "provincia", table["codigo"].map(province_ccaa))
    national = table[table["nivel"] == "nacional"].set_index(["periodo", "tipo_titular"])["valor"]
    pairs = []
    for level in ("ccaa", "provincia"):
        summed = table[table["nivel"] == level].groupby(["periodo", "tipo_titular"])["valor"].sum()
        pairs += [(f"{period}, {LEVEL_NAMES[level]} y España, {kind}", summed[key], national[key])
                  for key in summed.index.intersection(national.index) for period, kind in [key]]
    regions = table[table["nivel"] == "ccaa"].set_index(["periodo", "codigo", "tipo_titular"])["valor"]
    provinces = table[table["nivel"] == "provincia"].groupby(["periodo", "grupo", "tipo_titular"])["valor"].sum()
    pairs += [(f"{period}, provincias de {code} y su comunidad, {kind}", provinces[key], regions[key])
              for key in provinces.index.intersection(regions.index) for period, code, kind in [key]]
    differ = [f"{label}: {thousands(int(left))} y {thousands(int(right))}" for label, left, right in pairs
              if left != right]
    return len(pairs), differ


def holders_excess(holders: pd.Series, province_ccaa: Mapping[str, str]) -> tuple[dict[str, dict[str, int]], list[str]]:
    """Titulares de más al sumar comunidades o provincias frente a España, y provincias frente a su comunidad.

    Cada ámbito cuenta a un titular una vez dentro de su territorio: la suma de las partes no puede quedar por debajo
    del todo. Devuelve el exceso total por nivel y año y las cifras por debajo."""
    table = holders.xs(TOTAL, level="tipo_titular").reset_index()
    national = table[table["nivel"] == "nacional"].set_index("periodo")["valor"]
    excess: dict[str, dict[str, int]] = {}
    below = []
    for level in ("ccaa", "provincia"):
        summed = table[table["nivel"] == level].groupby("periodo")["valor"].sum()
        for period in summed.index.intersection(national.index):
            gap = int(summed[period] - national[period])
            excess.setdefault(level, {})[period] = gap
            if gap < 0:
                below.append(f"{period}, {LEVEL_NAMES[level]}: {thousands(-gap)} menos que España")
    regions = table[table["nivel"] == "ccaa"].set_index(["periodo", "codigo"])["valor"]
    provinces = table[table["nivel"] == "provincia"].assign(grupo=lambda t: t["codigo"].map(province_ccaa))
    summed = provinces.groupby(["periodo", "grupo"])["valor"].sum()
    below += [f"{period}, provincias de {code}: {thousands(int(regions[key] - summed[key]))} menos que su comunidad"
              for key in summed.index.intersection(regions.index) if summed[key] < regions[key]
              for period, code in [key]]
    return excess, below


def single_province_check(data: pd.DataFrame) -> tuple[int, list[str]]:
    """Comunidades de una sola provincia: las mismas cifras en el fichero de comunidades y en el de provincias."""
    key = ["periodo", "medida", "tipo_titular", "tramo"]
    compared, differ = 0, []
    for ccaa, province in SINGLE_PROVINCE.items():
        region = data[(data["nivel"] == "ccaa") & (data["codigo"] == ccaa)].set_index(key)["valor"]
        own = data[(data["nivel"] == "provincia") & (data["codigo"] == province)].set_index(key)["valor"]
        common = region.index.intersection(own.index)
        if len(common):
            compared += 1
            if not region[common].equals(own[common]) or len(common) != len(region) or len(common) != len(own):
                differ.append(ccaa)
    return compared, differ


def levels_check(data: pd.DataFrame, province_ccaa: Mapping[str, str]) -> tuple[list[str], list[str]]:
    """España, comunidades y provincias entre sí, por año. Devuelve comprobaciones y avisos.

    Viviendas: las comunidades y las provincias suman las de España, y las provincias de cada comunidad, las de su
    comunidad, en total y por tipo de titular (cada vivienda está en un territorio; el tramo no, porque cambia con el
    ámbito). Titulares: las partes suman al menos el todo. Comunidades de una provincia: las mismas cifras en los dos
    ficheros. `province_ccaa`: comunidad de cada provincia (G01).
    """
    checks, warnings = [], []
    compared, differ = homes_check(by_type(data, HOMES), province_ccaa)
    if compared:
        checks.append(f"Viviendas: comunidades y provincias suman las de España, y las provincias de cada comunidad, "
                      f"las de su comunidad, en total y por tipo de titular ({compared - len(differ)} de {compared} "
                      "sumas cuadran).")
    if differ:
        warnings.append(f"Viviendas: hay sumas que no cuadran ({len(differ)}), como {'; '.join(differ[:3])}.")
    excess, below = holders_excess(by_type(data, HOLDERS), province_ccaa)
    if excess:
        parts = [f"las {LEVEL_NAMES[level]}, " + and_list([f"{thousands(gap)} en {period}"
                                                           for period, gap in sorted(gaps.items())])
                 for level, gaps in excess.items()]
        checks.append("Titulares: cada ámbito cuenta a un titular una vez dentro de su territorio, así que las partes "
                      f"suman más que España: {'; '.join(parts)}.")
    if below:
        warnings.append(f"Titulares: hay sumas por debajo del territorio que las contiene ({len(below)}), como "
                        f"{'; '.join(below[:3])}. ¿Cambió la forma de contar?")
    compared, differ = single_province_check(data)
    if compared:
        checks.append(f"Las {compared} comunidades de una sola provincia dan las mismas cifras en el fichero de "
                      f"comunidades y en el de provincias{f', salvo {len(differ)}' if differ else ''}.")
    if differ:
        warnings.append("Comunidades de una sola provincia con cifras distintas en los dos ficheros: "
                        f"{', '.join(differ)}.")
    return checks, warnings
