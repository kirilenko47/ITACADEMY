"""Escenarios propios de la página Proyecciones (`docs/PLAN-APP.md`, 7.2): la brecha entre hogares nuevos y viviendas
terminadas hasta 2041 (PRO-03 y PRO-04), la construcción que sale de los visados (PRO-09, 7.4) y la aritmética de la
accesibilidad (PRO-08, retirado de la app el 2026-12-14 en T16c: la aritmética se queda, con sus tests).

Funciones puras con números y series anuales indexadas por año ("2026"): no leen ficheros ni usan Streamlit. Las
sendas de demanda y los valores por defecto salen de los datos en `src/data/indicadores.py`. Son escenarios, no
previsiones: dicen qué pasa si se cumplen sus supuestos.

Brecha (7.2). La del cálculo propio de CAU-02: aumento de hogares menos viviendas terminadas, acumulado (contraste 3).
No es un número de viviendas que faltan (regla 13).
- Demanda: aumento de hogares de cada año. Senda A, la proyección de hogares del INE (Y01); senda B, el aumento medio
  de 2021 a 2025 (D01), constante.
- Oferta: viviendas terminadas al año, constantes.
- Brecha a 1 de enero de t + 1 = brecha a 1 de enero de t + aumento de hogares de t − viviendas terminadas de t.
- Construcción necesaria para cerrar la brecha en N años = (brecha inicial + aumento de hogares de esos N años) / N.
- Límites: sin demolición, cambio de uso, vivienda vacía ni segunda residencia, y el precio no cambia la demanda.

Visados (PRO-09, 7.4). Un % de los visados de obra nueva acaba en vivienda terminada unos años después (el paso y el
retardo: supuestos, no datos). Viviendas terminadas del año t = paso × visados del año t − retardo. Los primeros años
salen de los visados ya concedidos, que no cambian; después, de los visados del escenario, los mismos cada año.

Accesibilidad (PRO-08). Años de renta = precio / renta. Si el precio crece un p % al año y la renta un r %, a los k
años el cociente es el de hoy × ((1 + p / 100) / (1 + r / 100))^k.
"""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd


def _years(index: Iterable) -> list[int]:
    """Los años de una serie anual, que deben ir seguidos y en orden ("2026", "2027"...)."""
    years = [int(year) for year in index]
    if not years:
        raise ValueError("Senda sin años")
    if years != list(range(years[0], years[0] + len(years))):
        raise ValueError(f"Los años de la senda no van seguidos: {years}")
    return years


def constant_path(value: float, years: Iterable) -> pd.Series:
    """Senda con el mismo aumento de hogares cada año (senda B), indexada por año."""
    index = [str(year) for year in years]
    _years(index)
    return pd.Series(float(value), index=index, dtype=float)


def accumulate(start: float, changes: pd.Series) -> pd.Series:
    """Nivel a 1 de enero de cada año, del primer año de `changes` al siguiente del último: `start` el primero y,
    cada 1 de enero siguiente, el anterior más el cambio del año (los hogares de una senda, por ejemplo)."""
    years = _years(changes.index)
    path = float(start) + changes.astype(float).cumsum()
    return pd.Series([float(start), *path.tolist()], index=[str(years[0]), *(str(y + 1) for y in years)],
                     dtype=float)


def gap_path(initial: float, demand: pd.Series, built: float | pd.Series) -> pd.Series:
    """Brecha a 1 de enero de cada año, del primer año de `demand` al siguiente del último.

    El primer año vale `initial`; cada 1 de enero siguiente suma el aumento de hogares del año anterior (`demand`) y
    resta las viviendas terminadas: `built`, las mismas cada año o, en una serie con los años de `demand`, las de cada
    año (PRO-09). Puede bajar de cero: la brecha se ha cerrado.
    Con la demanda de 2026 a 2040, da la brecha del 1 de enero de 2026 al de 2041.
    """
    if isinstance(built, pd.Series):
        if list(built.index) != list(demand.index):
            raise ValueError(f"Viviendas terminadas de otros años que la demanda: {list(built.index)}")
        return accumulate(initial, demand.astype(float) - built.astype(float))
    return accumulate(initial, demand.astype(float) - float(built))


def needed_construction(initial: float, demand: pd.Series) -> pd.Series:
    """Viviendas terminadas al año, las mismas cada año, que cierran la brecha a 1 de enero de cada año, indexadas
    por ese año: para cerrarla en N años, (brecha inicial + aumento de hogares de esos N años) / N."""
    years = _years(demand.index)
    totals = float(initial) + demand.astype(float).cumsum()
    counts = range(1, len(years) + 1)
    return pd.Series([total / count for total, count in zip(totals, counts)], index=[str(y + 1) for y in years],
                     dtype=float)


def built_from_permits(observed: pd.Series, permits: float, share: float, lag: int, years: Iterable) -> pd.Series:
    """Viviendas terminadas de cada año de `years` si el `share` (de 0 a 1) de los visados de obra nueva acaba en
    vivienda terminada `lag` años después: share × visados del año t − lag (PRO-09). Los visados de antes del primer
    año son los ya concedidos (`observed`, indexados por año) y, desde el primero, `permits` al año. Falla si falta
    alguno de los ya concedidos."""
    index = [str(year) for year in years]
    first = _years(index)[0]
    if not 0 <= share <= 1 or lag < 0:
        raise ValueError(f"El paso va de 0 a 1 y el retardo no es negativo: {share}, {lag}")
    sources = [int(year) - lag for year in index]
    missing = [str(year) for year in sources if year < first and str(year) not in observed.index]
    if missing:
        raise ValueError(f"Faltan los visados ya concedidos de {missing}")
    values = [share * (float(observed[str(year)]) if year < first else float(permits)) for year in sources]
    return pd.Series(values, index=index, dtype=float)


def needed_permits(initial: float, demand: pd.Series, observed: pd.Series, share: float, lag: int) -> pd.Series:
    """Visados al año, los mismos cada año desde el primero de `demand`, que cierran la brecha a 1 de enero de cada año
    (PRO-09), indexados por ese año. Las viviendas terminadas de los `lag` primeros años salen de los visados ya
    concedidos (`observed`) y no dependen de ellos: (brecha inicial + aumento de hogares − esas terminadas) / (share ×
    años con viviendas de visados nuevos hasta ese día). NaN si ninguna vivienda de un visado nuevo se termina antes de
    ese día; 0 o menos si la brecha se cierra sin visados nuevos."""
    years = _years(demand.index)
    if not 0 < share <= 1:
        raise ValueError(f"El paso va de más de 0 a 1: {share}")
    pipeline = built_from_permits(observed, 0.0, share, lag, demand.index)  # sin visados nuevos
    totals = float(initial) + (demand.astype(float) - pipeline).cumsum()  # brecha del 1 de enero siguiente
    counts = [count - lag for count in range(1, len(years) + 1)]  # años con viviendas de visados nuevos
    return pd.Series([total / (share * count) if count > 0 else float("nan") for total, count in zip(totals, counts)],
                     index=[str(y + 1) for y in years], dtype=float)


def closing_year(path: pd.Series) -> str | None:
    """Año en el que la brecha llega a cero: el anterior al primer 1 de enero con brecha de 0 o menos (si la brecha
    llega a cero durante 2033, el 1 de enero de 2034 ya es 0 o menos). Si ya es 0 o menos el primer día, ese año.
    None si no llega a cero en la senda."""
    closed = [year for year, value in path.items() if value <= 0]
    if not closed:
        return None
    first = closed[0]
    return first if first == path.index[0] else str(int(first) - 1)


def ratio_path(start: float, price_growth: float, income_growth: float, years: int) -> pd.Series:
    """Cociente precio / renta a los 0, 1 … `years` años, si el precio crece un `price_growth` % al año y la renta
    un `income_growth` %: start × ((1 + p / 100) / (1 + r / 100))^k. Indexado por k."""
    if years < 1:
        raise ValueError("El horizonte debe ser de un año o más")
    factor = (1 + price_growth / 100) / (1 + income_growth / 100)
    return pd.Series([start * factor ** k for k in range(years + 1)], index=range(years + 1), dtype=float)


def price_growth_for(start: float, target: float, years: int, income_growth: float) -> float:
    """Crecimiento anual del precio (%) que lleva el cociente de `start` a `target` en `years` años si la renta crece
    un `income_growth` % al año: (1 + r / 100) × (target / start)^(1 / years) − 1, en %."""
    if years < 1 or start <= 0 or target <= 0:
        raise ValueError("Hacen falta un horizonte de un año o más y cocientes positivos")
    return ((1 + income_growth / 100) * (target / start) ** (1 / years) - 1) * 100
