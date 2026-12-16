"""Relevo generacional de la página Proyecciones (`docs/PLAN-APP.md`, 7.5): hogares de una persona que se disuelven
por fallecimiento (PRO-10), hogares de España hasta 2076 y año de cruce de cada provincia (PRO-11).

Funciones puras con tablas de pandas: no leen ficheros ni usan Streamlit. Los insumos (D08, Y06, Y02, Y01, O03 y D09,
con las etiquetas de sexo y edad emparejadas) salen de `src/data/indicadores.py`. Es un modelo de cohortes, el tipo de
cálculo de las proyecciones del INE, sin machine learning: dice qué pasa si se cumplen sus supuestos, no es una
previsión. Las tablas por persona llevan `sexo` ("Hombres", "Mujeres") y `edad` (años cumplidos) o grupo de edad en el
índice, y los años ("2026") en las columnas.

1. Hogares disueltos del año t = suma, por sexo y edad, de las defunciones del año (Y06) × la proporción de esa edad que
   vive sola (D08), con la población de los establecimientos colectivos en el denominador, como las defunciones. Solo
   cuenta la muerte de quien vive solo: la de un miembro de una pareja no deja libre la vivienda.
2. Parte del baby boom: las defunciones de las generaciones del tramo (Y06 por generación). Quien muere en t y nació en
   g tiene t − g − 1 o t − g años: lleva la media de las dos proporciones. La generación más antigua de cada año
   (t − 100) suma también las anteriores; cuando cae dentro del tramo, sus defunciones de generaciones anteriores se
   estiman: las que mueren cada año = sus supervivientes × la mortalidad de todo el grupo abierto (defunciones del año
   entre su población a 1 de enero, Y02), y los supervivientes del primer año son la población que ya tenía la edad de
   esas generaciones (100 años o más en 2058).
3. Brecha ajustada = brecha de 7.2 + (1 − cuota) × hogares disueltos acumulados: la cuota es la parte de esas viviendas
   que vuelve a ser vivienda principal (por defecto, todas: el supuesto implícito de 7.2).
4. Hogares con el método del INE (Proyección de hogares, metodología de junio de 2026, secciones 3 y 5): los de cada
   tamaño = población en viviendas familiares de cada sexo y grupo de edad × su propensión a vivir en un hogar de ese
   tamaño / las personas del hogar (para 4 o más, su tamaño medio). Un factor por tamaño hace cuadrar un año con el INE.
5. Cruce: el año desde el que el aumento de hogares queda por debajo de las viviendas terminadas al año y ya no vuelve
   a superarlas (la brecha deja de crecer, no se cierra), y el año desde el que los hogares dejan de crecer.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.models.escenarios import gap_path

OLDEST_DEATH_AGE = 99  # última edad de las defunciones del INE (Y06): "99 y más años"
COLLECTIVE = "Establecimiento colectivo"  # columna de quien no vive en un hogar (D08, tabla 59552)
AGE_GROUPS = ((0, 19), (20, 39), (40, 59), (60, 79), (80, None))  # grupos de edad de las propensiones del INE


# --- Hogares que se disuelven por fallecimiento (PRO-10) ------------------------------------------

def cap_ages(table: pd.DataFrame, oldest: int) -> pd.DataFrame:
    """La tabla (índice sexo y edad) con las edades de `oldest` o más sumadas en `oldest`."""
    sexes, ages = table.index.get_level_values(0), table.index.get_level_values(1)
    capped = table.groupby([sexes, np.minimum(ages, oldest)]).sum()
    capped.index.names = table.index.names
    return capped


def share_alone(people: pd.DataFrame, alone: str) -> pd.Series:
    """Proporción de cada sexo y edad que vive sola: la columna `alone` entre todas las personas de la fila, también
    las de los establecimientos colectivos. Falla si una fila no tiene a nadie."""
    total = people.sum(axis=1)
    if (total <= 0).any():
        raise ValueError(f"Filas sin personas: {list(total.index[total <= 0])}")
    return people[alone] / total


def dissolved_households(deaths: pd.DataFrame, shares: pd.Series) -> pd.Series:
    """Hogares de una persona que se disuelven cada año: defunciones de cada sexo y edad (filas) y año (columnas) por
    la proporción de esa edad que vive sola, sumadas. Falla si a una fila le falta su proporción."""
    missing = deaths.index.difference(shares.index)
    if len(missing):
        raise ValueError(f"Sin proporción que vive sola: {list(missing)}")
    return deaths.mul(shares.reindex(deaths.index), axis=0).sum().astype(float)


@dataclass(frozen=True)
class BoomPart:
    """La parte del baby boom de cada año (índice, "2026"): defunciones de sus generaciones, hogares de una persona que
    disuelven y defunciones estimadas de las generaciones anteriores en el grupo abierto (0 si aún no cae en el
    tramo)."""

    deaths: pd.Series
    households: pd.Series
    earlier: pd.Series


def _share_at(shares: pd.Series, sex: str, age: int, oldest: int) -> float:
    return float(shares[(sex, min(max(age, 0), oldest))])


def boom_part(deaths: pd.DataFrame, shares: pd.Series, boom: tuple[int, int], population: pd.DataFrame,
              oldest: int = OLDEST_DEATH_AGE) -> BoomPart:
    """Defunciones y hogares disueltos de las generaciones `boom` (primera y última, incluidas) cada año.

    `deaths`: defunciones por sexo y generación (filas) y año (columnas); la generación más antigua de cada año,
    t − `oldest` − 1, suma también las anteriores. `shares`: proporción que vive sola por sexo y edad, de 0 a `oldest`
    (la última suma las mayores). `population`: población a 1 de enero por sexo y edad (la última suma las mayores) y
    año, para separar del grupo abierto las generaciones anteriores al tramo. Falla si falta una generación del tramo o
    si el grupo abierto llega a generaciones posteriores al tramo.
    """
    first, last = boom
    sexes = list(dict.fromkeys(deaths.index.get_level_values(0)))
    top = int(population.index.get_level_values(1).max())
    survivors: dict[str, float] = {}  # de las generaciones anteriores al tramo, dentro del grupo abierto
    rows = []
    for year in deaths.columns:
        t = int(year)
        oldest_generation = t - oldest - 1
        if oldest_generation > last:
            raise ValueError(f"En {year} el grupo abierto ya suma generaciones posteriores a {last}")
        total_deaths = total_households = earlier = 0.0
        for sex in sexes:
            by_generation = deaths.loc[sex, year]
            for generation in range(max(first, oldest_generation + 1), last + 1):
                value = by_generation.get(generation, np.nan)
                if pd.isna(value):
                    raise ValueError(f"Faltan las defunciones de la generación {generation} en {year} ({sex})")
                share = (_share_at(shares, sex, t - generation - 1, oldest)
                         + _share_at(shares, sex, t - generation, oldest)) / 2
                total_deaths += value
                total_households += value * share
            if oldest_generation < first:
                continue
            ages = population.loc[sex, year]
            if sex not in survivors:  # nacidos antes de `first`: a 1 de enero de t tienen t − first años o más
                if t - first > top:
                    raise ValueError(f"Y02 no llega a la edad {t - first} para separar el grupo abierto en {year}")
                survivors[sex] = float(ages[ages.index >= t - first].sum())
            open_deaths = float(by_generation[oldest_generation])
            open_population = float(ages[ages.index >= oldest].sum())
            before = min(survivors[sex] * open_deaths / open_population, open_deaths)
            survivors[sex] -= before
            earlier += before
            total_deaths += open_deaths - before
            total_households += (open_deaths - before) * _share_at(shares, sex, oldest, oldest)
        rows.append((year, total_deaths, total_households, earlier))
    table = pd.DataFrame(rows, columns=["periodo", "deaths", "households", "earlier"]).set_index("periodo")
    return BoomPart(table["deaths"], table["households"], table["earlier"])


def adjusted_gap(initial: float, demand: pd.Series, built: float, dissolved: pd.Series,
                 share_back: float) -> pd.Series:
    """Brecha de 7.2 a 1 de enero de cada año (`escenarios.gap_path`) más (1 − `share_back`) × los hogares disueltos
    acumulados desde el primer año de `demand`: `share_back` (de 0 a 1) es la parte de sus viviendas que vuelve a ser
    vivienda principal. Con 1, la brecha de 7.2."""
    if not 0 <= share_back <= 1:
        raise ValueError(f"La cuota debe ir de 0 a 1: {share_back}")
    lost = (1 - share_back) * dissolved.reindex(demand.index)
    if lost.isna().any():
        raise ValueError("Faltan hogares disueltos de algún año de la demanda")
    return gap_path(initial, demand.astype(float) + lost, built)


# --- Hogares hasta 2076 (PRO-11) ----------------------------------------------------------------

def group_label(low: int, high: int | None) -> str:
    """"0-19", "80 y más"."""
    return f"{low} y más" if high is None else f"{low}-{high}"


def age_groups(table: pd.DataFrame, groups: Sequence[tuple[int, int | None]] = AGE_GROUPS) -> pd.DataFrame:
    """La tabla (índice sexo y edad) sumada por sexo y grupo de edad, en el orden de `groups`. Falla si una edad no
    cae en ningún grupo."""
    ages = table.index.get_level_values(1)
    labels = pd.Series(index=table.index, dtype=object)
    for low, high in groups:
        labels[(ages >= low) & (ages <= (high if high is not None else ages.max()))] = group_label(low, high)
    if labels.isna().any():
        raise ValueError(f"Edades fuera de los grupos: {sorted(set(ages[labels.isna().to_numpy()]))}")
    summed = table.groupby([table.index.get_level_values(0), labels.to_numpy()], sort=False).sum()
    summed.index.names = [table.index.names[0], "grupo"]
    return summed


def propensities(people: pd.DataFrame, sizes: Sequence[str]) -> pd.DataFrame:
    """Propensión de cada fila a vivir en un hogar de cada tamaño: las personas del tamaño entre las que viven en
    viviendas familiares (sin los establecimientos colectivos)."""
    family = people[list(sizes)].sum(axis=1)
    if (family <= 0).any():
        raise ValueError("Grupos sin personas en viviendas familiares")
    return people[list(sizes)].div(family, axis=0)


def collective_share(people: pd.DataFrame) -> pd.Series:
    """Parte de cada fila que vive en establecimientos colectivos (columna `COLLECTIVE`)."""
    return people[COLLECTIVE] / people.sum(axis=1)


def households_by_size(population: pd.DataFrame, shares: pd.DataFrame, collective: pd.Series,
                       sizes: Mapping[str, float]) -> pd.DataFrame:
    """Hogares de cada tamaño (columnas) y año (filas): suma de la población de cada sexo y grupo (filas de
    `population`, años en columnas) sin la de los establecimientos colectivos, por su propensión a cada tamaño, entre
    las personas del hogar (`sizes`: tamaño → personas; para 4 o más, su tamaño medio)."""
    missing = population.index.difference(shares.index).union(population.index.difference(collective.index))
    if len(missing):
        raise ValueError(f"Grupos sin propensión o sin parte en colectivos: {list(missing)}")
    family = population.mul(1 - collective.reindex(population.index), axis=0)
    return pd.DataFrame({size: family.mul(shares[size].reindex(family.index), axis=0).sum() / persons
                         for size, persons in sizes.items()}).astype(float)


def calibration(model: pd.DataFrame, target: pd.DataFrame, year: str) -> pd.Series:
    """Factor de cada tamaño (columnas) que hace cuadrar el modelo con `target` en `year`."""
    if year not in model.index or year not in target.index:
        raise ValueError(f"Sin hogares de {year} en el modelo o en el objetivo")
    return target.loc[year, model.columns].astype(float) / model.loc[year]


def peak_year(values: pd.Series) -> str | None:
    """Año del máximo de una serie, si no es el último: None si crece hasta el final."""
    top = str(values.idxmax())
    return None if top == str(values.index[-1]) else top


# --- Año de cruce (PRO-11, vista Provincias) ---------------------------------------------------------

def _after_last(path: pd.Series, holds: Callable[[float], bool]) -> str | None:
    """Primer año de `path` después del último en que se cumple `holds`: el primero si nunca se cumple; None si se
    cumple el último año."""
    years = [year for year, value in path.items() if holds(value)]
    rest = path.index[path.index > years[-1]] if years else path.index
    return str(rest[0]) if len(rest) else None


def first_below(path: pd.Series, value: float) -> str | None:
    """Primer año en que el aumento de hogares queda por debajo de `value` y ya no vuelve a llegar a él."""
    return _after_last(path, lambda growth: growth >= value)


def stops_growing(path: pd.Series) -> str | None:
    """Primer año desde el que los hogares ya no crecen: el siguiente al último con aumento positivo."""
    return _after_last(path, lambda growth: growth > 0)


def crossing_years(increases: pd.DataFrame, built: pd.Series) -> pd.DataFrame:
    """Para cada territorio (filas de `increases`, con el aumento de hogares de cada año en columnas) y sus viviendas
    terminadas al año (`built`): `cruce`, el año desde el que el aumento queda por debajo de ellas (`first_below`), y
    `sin_crecer`, el año desde el que los hogares dejan de crecer (`stops_growing`). Vacío si no pasa en la senda."""
    rows = {code: (first_below(path, float(built[code])) if pd.notna(built.get(code)) else None,
                   stops_growing(path))
            for code, path in increases.iterrows()}
    return pd.DataFrame.from_dict(rows, orient="index", columns=["cruce", "sin_crecer"]).rename_axis(
        increases.index.name)
