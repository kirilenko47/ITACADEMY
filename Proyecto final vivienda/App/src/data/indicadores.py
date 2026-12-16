"""Cálculos propios de las páginas de la app, con insumos oficiales (T06a: precio y compraventas; T06b: alquiler y
acceso; T06c: consecuencias; T07a: demanda frente a oferta y demanda; T07b: oferta; T07c: financiación y precio
frente a renta; T08: insumos de las proyecciones, cuyos escenarios están en `src/models/escenarios.py`; T08b: insumos
del relevo generacional, cuyo modelo está en `src/models/relevo.py`; T06d: propiedad).

Funciones puras sobre las tablas largas de `data/processed/` (`periodo`, `nivel`, `codigo`, `territorio`, `valor` y
las columnas de cada serie): no leen ficheros ni usan Streamlit. `src/charts/` las llama con los loaders.
Los cálculos del tratamiento (IPC enlazado y O03) están en `src/data/calculos.py`, que corre en el flujo de datos:
los de las páginas van aparte para que un fallo de una página no pare el tratamiento.

Reglas del plan (`docs/PLAN-APP.md`, sección 3): precio real = índice nominal / IPC × 100, con la media del IPC en el
trimestre (regla 5); un valor en euros pasa a euros del último trimestre con IPC, con el mismo IPC. Las tasas y las sumas
móviles solo se calculan con periodos completos: si falta un mes o un trimestre, el resultado queda vacío.
"""
from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np
import pandas as pd

from src.data.ine import frequency

LAGS = {"T": 4, "M": 12, "A": 1}  # periodos que hay en un año, por frecuencia
PLACE = ["nivel", "codigo"]

# Nombres de las series en los ficheros de `data/processed/`.
P01_INDEX = "Índice"
P01_ANNUAL = "Variación anual"
P01_GENERAL = "General"
P03_FREE, P03_ALL_AGES = "Libre", "Total"
P05_MEAN = "Media de los cuatro métodos"
P09_INDEX, P09_CHAINED = "Índice", "Índice enlazado"
F01_TYPES = {"Viviendas: Total": "Total", "Vivienda nueva": "Nueva", "Vivienda usada": "Segunda mano"}
F02_COUNT = "Número de transacciones"
F02_TYPES = {"Total": "Total", "Nueva": "Nueva", "Segunda mano": "Segunda mano"}
R04_NET_PER_HOUSEHOLD = "Renta neta media por hogar"
P04_VALUE, P04_COUNT = "Valor tasado", "Número de tasaciones"
PROVISIONAL = "p"
P02_MEAN = "Media anual"
IPVA_BUILDING, IPVA_CONTRACT = "Tipo de edificación", "Antigüedad del contrato"  # `desglose` de A01 y A02
IPVA_TOTAL, IPVA_NEW, IPVA_EXISTING = "Total", "Nuevo contrato", "Contrato existente"  # `categoria`
INDEX, ANNUAL = "Índice", "Variación anual"  # `medida` de A01, A02, A05 y P09
A04_RENT_M2, A04_RENT, A04_COUNT = "Alquiler mensual por m²", "Alquiler mensual por vivienda", "Viviendas alquiladas"
A04_FLATS, A04_HOUSES, A04_MEDIAN = "Vivienda colectiva", "Vivienda unifamiliar", "Mediana"


@dataclass(frozen=True)
class Point:
    """Un valor con su periodo: un máximo, un mínimo o el último dato de una serie."""

    period: str
    value: float


# --- Periodos -----------------------------------------------------------------------------------

def period_number(period: str) -> int:
    """Número de orden de un periodo dentro de su frecuencia: dos periodos seguidos se diferencian en 1."""
    kind, year = frequency(period), int(period[:4])
    if kind == "T":
        return year * 4 + int(period[5]) - 1
    if kind == "M":
        return year * 12 + int(period[5:7]) - 1
    if kind == "A":
        return year
    raise ValueError(f"Frecuencia sin orden: {period!r}")


def quarter_of(month: str) -> str:
    """Trimestre de un mes: "2026M08" → "2026T3"."""
    return f"{month[:4]}T{(int(month[5:7]) - 1) // 3 + 1}"


def last_month_of(quarter: str) -> str:
    """Último mes de un trimestre: "2026T2" → "2026M06". Sirve para comparar sumas de 12 meses y de 4 trimestres."""
    return f"{quarter[:4]}M{3 * int(quarter[5]):02d}"


def _single_frequency(values: pd.Series) -> str:
    kinds = {frequency(p) for p in values.index}
    if len(kinds) != 1:
        raise ValueError(f"La serie mezcla frecuencias: {sorted(kinds)}")
    return kinds.pop()


def _by_number(values: pd.Series) -> pd.Series:
    numbers = [period_number(p) for p in values.index]
    if len(set(numbers)) != len(numbers):
        raise ValueError("La serie repite periodos")
    return pd.Series(values.to_numpy(dtype=float), index=numbers)


# --- Tasas, sumas y referencias -----------------------------------------------------------------

def annual_change(values: pd.Series) -> pd.Series:
    """Variación interanual (%) de una serie indexada por periodo: cada periodo frente al mismo del año anterior.

    Queda vacía si el periodo de un año antes no está en la serie (no se compara con el periodo anterior que haya).
    """
    if values.empty:
        return values.astype(float)
    lag = LAGS[_single_frequency(values)]
    by_number = _by_number(values)
    previous = by_number.reindex(by_number.index - lag).to_numpy()
    return pd.Series((by_number.to_numpy() / previous - 1) * 100, index=values.index)


def rolling_sum(values: pd.Series, window: int) -> pd.Series:
    """Suma de los `window` periodos que acaban en cada periodo (12 meses, 4 trimestres).

    Solo da valor con la ventana completa.
    """
    if values.empty:
        return values.astype(float)
    by_number = _by_number(values)
    full = by_number.reindex(range(min(by_number.index), max(by_number.index) + 1))
    sums = full.rolling(window, min_periods=window).sum()
    return pd.Series(sums.reindex(by_number.index).to_numpy(), index=values.index)


def change(new: float, old: float) -> float:
    """Variación porcentual de `old` a `new`."""
    return (new / old - 1) * 100


def extreme(values: pd.Series, first: str | None = None, last: str | None = None, *, highest: bool = True) -> Point:
    """Máximo (o mínimo) de una serie indexada por periodo, entre `first` y `last` (incluidos). Sin datos, falla."""
    numbers = pd.Series([period_number(p) for p in values.index], index=values.index)
    inside = values[(numbers >= (period_number(first) if first else -np.inf))
                    & (numbers <= (period_number(last) if last else np.inf))].dropna()
    if inside.empty:
        raise ValueError(f"Sin datos entre {first} y {last}")
    period = inside.idxmax() if highest else inside.idxmin()
    return Point(period, float(inside[period]))


def last_point(values: pd.Series) -> Point:
    """Último dato de una serie indexada por periodo (el periodo más reciente con valor)."""
    clean = values.dropna()
    if clean.empty:
        raise ValueError("Serie sin datos")
    period = max(clean.index, key=period_number)
    return Point(period, float(clean[period]))


def rebase(values: pd.Series, base: str) -> pd.Series:
    """Índice con `base` = 100."""
    return values / values[base] * 100


def series_of(data: pd.DataFrame, **filters: str) -> pd.Series:
    """`valor` de las filas que cumplen los filtros, indexado por periodo y en orden. Falla si un periodo se repite."""
    rows = data
    for column, value in filters.items():
        rows = rows[rows[column] == value]
    values = rows.set_index("periodo")["valor"]
    if values.index.duplicated().any():
        raise ValueError(f"Periodos repetidos con los filtros {filters}")
    return values.loc[sorted(values.index, key=period_number)]


# --- Precios reales (regla 5) -------------------------------------------------------------------

def quarterly_cpi(p09: pd.DataFrame, measure: str = P09_INDEX) -> pd.DataFrame:
    """IPC trimestral: media de los tres meses de cada trimestre, por territorio. Un trimestre incompleto no sale."""
    rows = p09[(p09["medida"] == measure) & (p09["periodo"].map(frequency) == "M")]
    rows = rows.assign(trimestre=rows["periodo"].map(quarter_of))
    grouped = rows.groupby([*PLACE, "trimestre"])["valor"].agg(["mean", "count"]).reset_index()
    complete = grouped[grouped["count"] == 3]
    return complete.rename(columns={"trimestre": "periodo", "mean": "ipc"})[[*PLACE, "periodo", "ipc"]]


def real_price_index(p01: pd.DataFrame, p09: pd.DataFrame) -> pd.DataFrame:
    """IPV nominal y real (SIT-01), por territorio y tipo de vivienda, trimestral.

    Real = IPV / IPC medio del trimestre × 100, cada territorio con su IPC (la 76136 da el de cada comunidad).
    Columnas: nivel, codigo, territorio, tipo_vivienda, periodo, nominal, ipc y real. Sin IPC, `real` queda vacío.
    """
    ipv = p01[p01["medida"] == P01_INDEX]
    ipv = ipv[[*PLACE, "territorio", "tipo_vivienda", "periodo", "valor"]].rename(columns={"valor": "nominal"})
    merged = ipv.merge(quarterly_cpi(p09), on=[*PLACE, "periodo"], how="left", validate="many_to_one")
    return merged.assign(real=merged["nominal"] / merged["ipc"] * 100)


def real_base(nominal: pd.Series, cpi: pd.Series) -> str:
    """Último periodo con valor y con IPC: los euros reales son los de ese periodo. Si el IPC llega con retraso, es
    anterior al último dato de `nominal`."""
    both = nominal.dropna().index.intersection(cpi.dropna().index)
    if both.empty:
        raise ValueError("Ningún periodo tiene valor e IPC")
    return max(both, key=period_number)


def real_values(nominal: pd.Series, cpi: pd.Series, base: str | None = None) -> pd.Series:
    """Valores en euros pasados a euros de `base` (por defecto, `real_base`): v(t) × IPC(base) / IPC(t)."""
    base = base or real_base(nominal, cpi)
    return nominal * cpi[base] / cpi.reindex(nominal.index)


# --- Las tres medidas del precio (contraste 1; las dibujaba SIT-02, retirado el 2026-12-14) ----------

def price_measures(p01: pd.DataFrame, p03: pd.DataFrame, p05: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """IPV, valor tasado y ventas repetidas de España, trimestral: `nivel` (índice o €/m²) y `variacion` (%).

    La variación del IPV es la que publica el INE (un decimal); la del valor tasado y la de las ventas repetidas se
    calculan con sus niveles (`annual_change`).
    """
    national = {"nivel": "nacional"}
    ipv = series_of(p01, **national, tipo_vivienda=P01_GENERAL, medida=P01_INDEX)
    ipv_rate = series_of(p01, **national, tipo_vivienda=P01_GENERAL, medida=P01_ANNUAL)
    appraised = series_of(p03, **national, regimen=P03_FREE, antiguedad=P03_ALL_AGES)
    repeated = series_of(p05, **national, metodo=P05_MEAN)
    return {
        "IPV": pd.DataFrame({"nivel": ipv, "variacion": ipv_rate.reindex(ipv.index)}),
        "Valor tasado": pd.DataFrame({"nivel": appraised, "variacion": annual_change(appraised)}),
        "Ventas repetidas": pd.DataFrame({"nivel": repeated, "variacion": annual_change(repeated)}),
    }


def common_start(measures: dict[str, pd.DataFrame], column: str) -> str:
    """Primer periodo en el que todas las medidas tienen dato en `column`."""
    starts = [frame[column].dropna().index for frame in measures.values()]
    common = set(starts[0]).intersection(*starts[1:])
    if not common:
        raise ValueError(f"Las medidas no comparten ningún periodo con {column}")
    return min(common, key=period_number)


# --- Valor tasado por provincia (SIT-03) ------------------------------------------------------

def provincial_appraisal(p03: pd.DataFrame, r04: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Por provincia y para España: valor tasado de la vivienda libre en el último trimestre, su variación interanual
    y m² que compra un año de renta (vista b de SIT-03).

    m² por año de renta = renta neta media por hogar del último año del Atlas (R04) / media de los cuatro trimestres
    de ese año del valor tasado (P03). Un año sin los cuatro trimestres queda vacío.
    Devuelve la tabla (nivel, codigo, territorio, valor, variacion, renta, valor_anual, m2_renta) y los periodos usados.
    """
    rows = p03[(p03["regimen"] == P03_FREE) & (p03["antiguedad"] == P03_ALL_AGES)
               & p03["nivel"].isin(["nacional", "provincia"])]
    last = max(rows["periodo"], key=period_number)
    year_before = f"{int(last[:4]) - 1}{last[4:]}"
    income = r04[(r04["indicador"] == R04_NET_PER_HOUSEHOLD) & r04["nivel"].isin(["nacional", "provincia"])]
    income_year = max(income.loc[income["valor"].notna(), "periodo"], key=period_number)
    current = rows[rows["periodo"] == last].set_index(PLACE)
    table = current[["territorio", "valor"]].copy()
    table["variacion"] = (table["valor"] / rows[rows["periodo"] == year_before].set_index(PLACE)["valor"] - 1) * 100
    in_year = rows[rows["periodo"].str.startswith(income_year) & (rows["periodo"].map(frequency) == "T")]
    annual = in_year.groupby(PLACE)["valor"].agg(["mean", "count"])
    table["renta"] = income[income["periodo"] == income_year].set_index(PLACE)["valor"]
    table["valor_anual"] = annual["mean"].where(annual["count"] == 4)
    table["m2_renta"] = table["renta"] / table["valor_anual"]
    periods = {"ultimo": last, "anterior": year_before, "renta": income_year}
    return table.reset_index(), periods


def ranks(values: pd.Series, *, descending: bool = True) -> pd.Series:
    """Puesto de cada valor (1 = el más alto si `descending`); los empates comparten el puesto más alto."""
    return values.rank(ascending=not descending, method="min").astype("Int64")


# --- Compraventas (SIT-07, contraste 7) ---------------------------------------------------------

def registered_sales(f01: pd.DataFrame) -> pd.DataFrame:
    """Compraventas de viviendas inscritas en el registro (INE), España: suma de 12 meses por tipo.

    Columnas: periodo (mes final), tipo (Total, Nueva, Segunda mano), mensual y suma_12m.
    """
    rows = f01[(f01["nivel"] == "nacional") & (f01["periodo"].map(frequency) == "M")
               & f01["regimen_estado"].isin(F01_TYPES)]
    parts = []
    for source_name, name in F01_TYPES.items():
        monthly = series_of(rows, regimen_estado=source_name)
        parts.append(pd.DataFrame({"periodo": monthly.index, "tipo": name, "mensual": monthly.to_numpy(),
                                   "suma_12m": rolling_sum(monthly, 12).to_numpy()}))
    return pd.concat(parts, ignore_index=True)


def notarial_sales(f02: pd.DataFrame) -> pd.DataFrame:
    """Transacciones de vivienda escrituradas ante notario (MIVAU), España: suma de 4 trimestres por tipo.

    `provisional` dice si algún trimestre de la suma es provisional (`bandera` = p).
    Columnas: periodo (trimestre final), tipo, trimestral, suma_4t y provisional.
    """
    rows = f02[(f02["nivel"] == "nacional") & (f02["medida"] == F02_COUNT) & f02["tipo_vivienda"].isin(F02_TYPES)]
    parts = []
    for source_name, name in F02_TYPES.items():
        typed = rows[rows["tipo_vivienda"] == source_name]
        quarterly = series_of(typed, tipo_vivienda=source_name)
        flags = typed.set_index("periodo")["bandera"].reindex(quarterly.index).eq(PROVISIONAL).astype(float)
        parts.append(pd.DataFrame({
            "periodo": quarterly.index, "tipo": name, "trimestral": quarterly.to_numpy(),
            "suma_4t": rolling_sum(quarterly, 4).to_numpy(),
            "provisional": rolling_sum(flags, 4).fillna(0).gt(0).to_numpy(),
        }))
    return pd.concat(parts, ignore_index=True)


def calendar_years(values: pd.Series) -> pd.Series:
    """Totales de cada año natural completo de una serie mensual o trimestral indexada por periodo."""
    kind = _single_frequency(values)
    per_year = LAGS[kind]
    groups = values.groupby(values.index.str[:4])
    totals = groups.sum()[groups.count() == per_year]
    return totals.astype(float)


# --- Municipios grandes (SIT-06) ----------------------------------------------------------------

def large_municipalities(p04: pd.DataFrame, g01: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Valor tasado de la vivienda libre y número de tasaciones en el último trimestre, por municipio, con el nombre y
    la comunidad de G01 por el código (el Boletín escribe algunos nombres antiguos). Devuelve la tabla y el periodo."""
    rows = p04[p04["antiguedad"] == P03_ALL_AGES]
    last = max(rows["periodo"], key=period_number)
    current = rows[rows["periodo"] == last].pivot(index="codigo", columns="medida", values="valor")
    names = g01[g01["nivel"] == "municipio"].set_index("codigo")[["territorio", "codigo_ccaa", "ccaa"]]
    table = current.join(names, how="left")
    missing = table["territorio"].isna()
    if missing.any():
        raise ValueError(f"Municipios de P04 sin nombre en G01: {sorted(table.index[missing])}")
    table = table.rename(columns={P04_VALUE: "valor", P04_COUNT: "tasaciones"})
    return table.dropna(subset=["valor"]).reset_index(), last


# --- Alquiler frente a compra (SIT-08) ----------------------------------------------------------

def rebase_by_place(data: pd.DataFrame, base: str) -> pd.Series:
    """`valor` de cada fila con el periodo `base` de su territorio = 100 (vacío si el territorio no tiene `base`)."""
    at_base = data[data["periodo"] == base].set_index(PLACE)["valor"]
    reference = pd.MultiIndex.from_frame(data[PLACE]).map(at_base.to_dict())
    return pd.Series(data["valor"].to_numpy() / np.asarray(reference, dtype=float) * 100, index=data.index)


def rent_versus_purchase(a01: pd.DataFrame, p02: pd.DataFrame, base: str = "2015") -> pd.DataFrame:
    """Alquiler (IPVA, base 2015) y precio de compra (IPV, media anual pasada a `base` = 100), por territorio y año.

    Solo los territorios y años con IPVA total (A01 no tiene Navarra ni el País Vasco). Columnas: nivel, codigo,
    territorio, periodo, compra, alquiler, nuevos (índice de los contratos nuevos, desde 2021), var_nuevos y
    var_existentes (variación anual que publica el INE de los contratos nuevos y de los que ya existían).
    """
    ipva = a01[(a01["desglose"] == IPVA_BUILDING) & (a01["categoria"] == IPVA_TOTAL) & (a01["medida"] == INDEX)]
    table = ipva[[*PLACE, "territorio", "periodo", "valor"]].rename(columns={"valor": "alquiler"})
    ipv = p02[(p02["medida"] == P02_MEAN) & (p02["tipo_vivienda"] == P01_GENERAL)]
    ipv = ipv.assign(compra=rebase_by_place(ipv, base))[[*PLACE, "periodo", "compra"]]
    contract = a01[a01["desglose"] == IPVA_CONTRACT]
    parts = {
        "nuevos": contract[(contract["categoria"] == IPVA_NEW) & (contract["medida"] == INDEX)],
        "var_nuevos": contract[(contract["categoria"] == IPVA_NEW) & (contract["medida"] == ANNUAL)],
        "var_existentes": contract[(contract["categoria"] == IPVA_EXISTING) & (contract["medida"] == ANNUAL)],
    }
    table = table.merge(ipv, on=[*PLACE, "periodo"], how="left", validate="one_to_one")
    for name, rows in parts.items():
        values = rows[[*PLACE, "periodo", "valor"]].rename(columns={"valor": name})
        table = table.merge(values, on=[*PLACE, "periodo"], how="left", validate="one_to_one")
    columns = [*PLACE, "territorio", "periodo", "compra", "alquiler", "nuevos", "var_nuevos", "var_existentes"]
    return table[columns].sort_values([*PLACE, "periodo"]).reset_index(drop=True)


# --- Subida del alquiler por provincia y municipio (SIT-11) -------------------------------------

def change_between(rows: pd.DataFrame, first: str, last: str) -> pd.DataFrame:
    """Variación (%) de `valor` de `first` a `last` en cada territorio que tiene los dos periodos.

    Columnas: nivel, codigo, territorio (el nombre de su última fila), inicio, fin y variacion.
    """
    ends = rows[rows["periodo"].isin([first, last])]
    wide = ends.pivot_table(index=PLACE, columns="periodo", values="valor", aggfunc="first")
    wide = wide.reindex(columns=[first, last]).dropna()
    names = rows.drop_duplicates(subset=PLACE, keep="last").set_index(PLACE)["territorio"]
    table = pd.DataFrame({"territorio": names.reindex(wide.index), "inicio": wide[first], "fin": wide[last]})
    table["variacion"] = (table["fin"] / table["inicio"] - 1) * 100
    return table.reset_index()


# --- Alquiler y esfuerzo por provincia (SIT-10) -------------------------------------------------

def rent_effort(a04: pd.DataFrame, r04: pd.DataFrame, typology: str = A04_FLATS) -> tuple[pd.DataFrame, dict[str, str]]:
    """Alquiler mediano por provincia (SERPAVI) y esfuerzo (vista b de SIT-10): alquiler mensual mediano por vivienda
    × 12 / renta neta media por hogar (R04) × 100, en el último año que tienen las dos series.

    Columnas: nivel, codigo, territorio, m2 (€/m² al mes, último año de A04), alquiler_ultimo (€ al mes, último año),
    alquiler (€ al mes, año de la renta), renta (€, año de la renta) y esfuerzo (%). Devuelve también los dos años.
    """
    rows = a04[(a04["nivel"] == "provincia") & (a04["tipologia"] == typology) & (a04["estadistico"] == A04_MEDIAN)]
    if rows.empty:
        raise ValueError(f"A04 sin medianas de provincias ({typology})")
    last = max(rows["periodo"], key=period_number)
    income = r04[(r04["indicador"] == R04_NET_PER_HOUSEHOLD) & (r04["nivel"] == "provincia") & r04["valor"].notna()]
    rents = rows[(rows["medida"] == A04_RENT) & rows["valor"].notna()]
    common = set(income["periodo"]) & set(rents["periodo"])
    if not common:
        raise ValueError("A04 y R04 no comparten ningún año")
    income_year = max(common, key=period_number)

    def values(measure: str, period: str) -> pd.Series:
        return rows[(rows["medida"] == measure) & (rows["periodo"] == period)].set_index(PLACE)["valor"]

    table = rows[[*PLACE, "territorio"]].drop_duplicates(subset=PLACE, keep="last").set_index(PLACE)
    table = table.assign(m2=values(A04_RENT_M2, last), alquiler_ultimo=values(A04_RENT, last),
                         alquiler=values(A04_RENT, income_year),
                         renta=income[income["periodo"] == income_year].set_index(PLACE)["valor"])
    table["esfuerzo"] = table["alquiler"] * 12 / table["renta"] * 100
    return table.reset_index(), {"ultimo": last, "renta": income_year}


def share_of_flats(a04: pd.DataFrame) -> tuple[str, float]:
    """Último año con los dos recuentos de España y % de pisos (vivienda colectiva) entre las viviendas alquiladas."""
    counts = a04[(a04["nivel"] == "nacional") & (a04["medida"] == A04_COUNT)]
    wide = counts.pivot_table(index="periodo", columns="tipologia", values="valor", aggfunc="first")
    wide = wide.reindex(columns=[A04_FLATS, A04_HOUSES]).dropna()
    if wide.empty:
        raise ValueError("A04 sin recuentos de España")
    year = max(wide.index, key=period_number)
    flats, houses = wide.loc[year, A04_FLATS], wide.loc[year, A04_HOUSES]
    return year, float(flats / (flats + houses) * 100)


# --- Consecuencias (T06c) -----------------------------------------------------------------------

def last_common(*series: pd.Series) -> str:
    """Último periodo con valor en todas las series (España y la UE, por ejemplo). Sin ninguno común, falla."""
    common = set.intersection(*(set(values.dropna().index) for values in series))
    if not common:
        raise ValueError("Las series no comparten ningún periodo con valor")
    return max(common, key=period_number)


def lowest_quarters(values: pd.Series) -> pd.Series:
    """Trimestre (1 a 4) con el valor más bajo de cada año completo de una serie trimestral indexada por periodo."""
    if _single_frequency(values) != "T":
        raise ValueError("La serie no es trimestral")
    clean = values.dropna()
    table = pd.DataFrame({"year": clean.index.str[:4], "quarter": clean.index.str[5].astype(int),
                          "value": clean.to_numpy()})
    wide = table.pivot(index="year", columns="quarter", values="value").dropna()
    return wide.idxmin(axis=1).astype(int)


R10_ALL_SIZES, R10_ALL_AREAS, R10_NO_AREA = "Total (tamaño del hogar)", "Total (superficie útil)", "No consta"
# Personas de cada tamaño del hogar de R10: las del hogar, o las mínimas del último tramo ("5 o más").
R10_PEOPLE = {"1 persona": 1, "2 personas": 2, "3 personas": 3, "4 personas": 4, "5 o más personas": 5}
# m² útiles más altos de cada tramo de superficie de R10. El censo da m² enteros: "Entre 30 y 45m2" llega a 45 y el
# siguiente empieza en 46; "Menos de 30m2" no llega a 30.
R10_AREA_TOPS = {"Menos de 30m2": 30.0, "Entre 30 y 45m2": 45.0, "Entre 46 y 60m2": 60.0, "Entre 61 y 75m2": 75.0,
                 "Entre 76 y 90m2": 90.0, "Entre 91 y 105m2": 105.0, "Entre 106 y 120m2": 120.0,
                 "Entre 121 y 150m2": 150.0, "Entre 151 y 180m2": 180.0, "Más de 180m2": np.inf}
SMALL_SPACE = 15.0  # m² útiles por persona (SIT-21)


def sure_areas(people: int, limit: float = SMALL_SPACE) -> list[str]:
    """Tramos de superficie de R10 en los que un hogar de `people` personas tiene seguro `limit` m² o menos por
    persona: los m² más altos del tramo entre las personas no pasan de `limit`."""
    return [area for area, top in R10_AREA_TOPS.items() if top / people <= limit]


def small_space(r10: pd.DataFrame, limit: float = SMALL_SPACE) -> pd.DataFrame:
    """Hogares con `limit` m² útiles o menos por persona (SIT-21), por territorio y tamaño del hogar: una cota
    inferior con los tramos del Censo 2021.

    Un hogar cuenta si su tramo entero cumple, con los m² más altos del tramo y las personas mínimas de su tamaño
    (`sure_areas`): con 15 m², 2 personas en menos de 30 m², 3 en 45 m² o menos, 4 en 60 o menos y 5 o más en 75 o
    menos. Un tamaño sin ningún tramo seguro (1 persona) queda vacío y cuenta 0 en el total del territorio. Las
    viviendas sin superficie ("No consta") quedan en el total de hogares y fuera de la cuenta.
    Columnas: nivel, codigo, territorio, tamano_hogar (los cinco tamaños y el total), hogares, poco_espacio,
    sin_superficie y porcentaje (poco_espacio / hogares × 100).
    """
    keys = [*PLACE, "territorio", "tamano_hogar"]
    rows = r10[r10["tamano_hogar"].isin([*R10_PEOPLE, R10_ALL_SIZES])]
    wide = rows.pivot_table(index=keys, columns="superficie", values="valor", aggfunc="first")
    missing = sorted({*R10_AREA_TOPS, R10_ALL_AREAS, R10_NO_AREA} - set(wide.columns))
    if missing:
        raise ValueError(f"R10 sin los tramos de superficie {missing}")
    sizes = wide.index.get_level_values("tamano_hogar")
    by_size = wide[sizes != R10_ALL_SIZES]
    sure = pd.DataFrame([[area in sure_areas(R10_PEOPLE[size], limit) for area in R10_AREA_TOPS]
                         for size in by_size.index.get_level_values("tamano_hogar")],
                        index=by_size.index, columns=list(R10_AREA_TOPS))
    counted = by_size[list(R10_AREA_TOPS)].where(sure).sum(axis=1, min_count=1)  # vacío sin ningún tramo seguro
    table = pd.DataFrame({"hogares": wide[R10_ALL_AREAS], "poco_espacio": counted.reindex(wide.index),
                          "sin_superficie": wide[R10_NO_AREA]})
    totals = counted.groupby(level=[*PLACE, "territorio"]).sum()  # un tamaño sin tramo seguro suma 0
    is_total = sizes == R10_ALL_SIZES
    table.loc[is_total, "poco_espacio"] = totals.reindex(wide.index[is_total].droplevel("tamano_hogar")).to_numpy()
    table["porcentaje"] = table["poco_espacio"] / table["hogares"] * 100
    return table.reset_index()


R13_PLACES, R13_USED = "Número medio de plazas existentes", "Número medio de plazas ocupadas"
R13_RATIO = "Ratio de ocupación total %"


def shelter_places(r13: pd.DataFrame) -> pd.DataFrame:
    """Plazas de alojamiento para personas sin hogar en España (media diaria), por edición de la ECAPSH (SIT-23):
    existentes, ocupadas y ocupación = ocupadas / existentes × 100 (el INE solo da la ratio de 2024 en la 75682; el
    cálculo da la misma con un decimal). Columnas: periodo, existentes, ocupadas y ocupacion."""
    rows = r13[(r13["nivel"] == "nacional") & r13["indicador"].isin([R13_PLACES, R13_USED])]
    wide = rows.pivot_table(index="periodo", columns="indicador", values="valor", aggfunc="first")
    wide = wide.reindex(columns=[R13_PLACES, R13_USED]).dropna()
    if wide.empty:
        raise ValueError("R13 sin plazas existentes y ocupadas de España")
    table = pd.DataFrame({"existentes": wide[R13_PLACES], "ocupadas": wide[R13_USED]})
    table["ocupacion"] = table["ocupadas"] / table["existentes"] * 100
    table = table.loc[sorted(table.index, key=period_number)]
    return table.rename_axis("periodo").reset_index()


def value_before(value: float, growth: float) -> float:
    """Valor de partida que, con una variación de `growth` %, da `value`: value / (1 + growth / 100)."""
    return value / (1 + growth / 100)


# --- Demanda frente a oferta y demanda (T07a) ---------------------------------------------------

D01_TOTAL = "Total"  # `tamano_hogar` de D01: todos los hogares
D02_TOTAL = "Total"  # `personas_hogar` de D02
D02_UNIT = 1000  # D02 da miles de hogares
EPA_NEW_BASE = 2021  # la EPA usa la población del Censo 2021 desde el 1T de este año (INE, 19/04/2024)
D03_TOTAL = "Total"  # `sexo` de D03 y D04
D04_ABROAD = "Extranjero"  # `pais_nacimiento` de D04
D05_EXTERNAL, D05_BOTH, D05_SPANISH = "Saldo exterior", "Ambos sexos", "Española"
F03_NOTARY = "Transacciones ante notario"  # `medida` de F03 (b); la otra es el % del registro, F03 (a)
F03_RESIDENT, F03_NON_RESIDENT, F03_FOREIGN = "Residentes en España", "No residentes en España", "Extranjeros"
JANUARY = "-01-01"  # D01, D03 y D04 dan fechas: el 1 de enero de cada año acaba así


def dated_series(data: pd.DataFrame, **filters: str) -> pd.Series:
    """`valor` de las filas que cumplen los filtros, indexado por fecha ("2021-01-01") y en orden. Para las series
    que dan fechas puntuales (D01, D03 y D04), que `series_of` no ordena."""
    rows = data
    for column, value in filters.items():
        rows = rows[rows[column] == value]
    values = rows.set_index("periodo")["valor"]
    if values.index.duplicated().any():
        raise ValueError(f"Fechas repetidas con los filtros {filters}")
    if not all(frequency(day) == "F" for day in values.index):
        raise ValueError("La serie no da fechas puntuales")
    return values.sort_index().astype(float)


def january_values(values: pd.Series) -> pd.Series:
    """Los valores del 1 de enero de una serie de fechas, indexados por año ("2021")."""
    january = values[values.index.str.endswith(JANUARY)]
    return pd.Series(january.to_numpy(dtype=float), index=january.index.str[:4])


def changes_in_year(values: pd.Series) -> pd.Series:
    """Aumento de cada año de una serie del 1 de enero indexada por año: el 1 de enero siguiente menos el del año.
    Solo los años con los dos datos."""
    years = [year for year in values.index if str(int(year) + 1) in values.index]
    return pd.Series([values[str(int(year) + 1)] - values[year] for year in years], index=years, dtype=float)


def household_growth(d01: pd.DataFrame, d02: pd.DataFrame, first: str = "2008") -> pd.DataFrame:
    """Aumento de los hogares de España en cada año natural desde `first` (CAU-01).

    Desde el primer año de la Estadística Continua de Población (D01, 2021), del 1 de enero al 1 de enero siguiente.
    Antes, con la EPA (D02, en miles), del cuarto trimestre del año anterior al del año, y como mucho hasta 2020: la
    EPA pasa en el 1T 2021 (`EPA_NEW_BASE`) a la población del Censo 2021 sin rehacer los trimestres anteriores (nota
    de prensa del INE de 19/04/2024), y comparar un trimestre de 2021 con uno de 2020 mezclaría las dos bases. Solo
    salen los años con sus dos datos. Columnas: periodo (año), hogares (aumento) y fuente ("D02" o "D01").
    """
    ecp = changes_in_year(january_values(dated_series(d01, nivel="nacional", tamano_hogar=D01_TOTAL)))
    if ecp.empty:
        raise ValueError("D01 sin dos 1 de enero de España")
    switch = min(int(ecp.index[0]), EPA_NEW_BASE)  # la EPA, solo con la base anterior
    epa = series_of(d02[d02["nivel"] == "nacional"], personas_hogar=D02_TOTAL)
    rows = []
    for year in range(int(first), switch):
        now, before = f"{year}T4", f"{year - 1}T4"
        if now in epa.index and before in epa.index:
            rows.append((str(year), (epa[now] - epa[before]) * D02_UNIT, "D02"))
    rows.extend((year, value, "D01") for year, value in ecp.items() if int(year) >= int(first))
    return pd.DataFrame(rows, columns=["periodo", "hogares", "fuente"])


def built_homes(o03: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Viviendas terminadas (O03) de España: los años y los meses, indexados por periodo."""
    national = o03[o03["nivel"] == "nacional"]
    kinds = national["periodo"].map(frequency)
    return series_of(national[kinds == "A"]), series_of(national[kinds == "M"])


def completed_in(annual: pd.Series, monthly: pd.Series, year: int, months: int = 12) -> float | None:
    """Viviendas terminadas en los `months` primeros meses de `year`: el dato anual si es el año entero y lo hay; si
    no, la suma de los meses, solo si están todos. Sin dato, None."""
    if months == 12 and str(year) in annual.index:
        return float(annual[str(year)])
    wanted = [f"{year}M{month:02d}" for month in range(1, months + 1)]
    return float(monthly[wanted].sum()) if all(month in monthly.index for month in wanted) else None


def housing_gap(d01: pd.DataFrame, o03: pd.DataFrame, start: str = "2021") -> pd.DataFrame:
    """Brecha entre hogares nuevos y viviendas terminadas en España desde el 1 de enero de `start` (CAU-02 y
    contraste 3).

    Cada año completo: aumento de hogares del 1 de enero al 1 de enero siguiente (D01) menos viviendas terminadas en
    el año (O03). El año en curso sale si D01 da un día 1 posterior al 1 de enero (el 1 de julio, por ejemplo) y O03
    tiene todos los meses de antes (enero a junio): `completo` es False. Valor de control: 754.613 de 2021 a 2025.
    Columnas: periodo (año), inicio y fin (fechas de los hogares), hogares, terminadas, brecha, acumulada y completo.
    """
    households = dated_series(d01, nivel="nacional", tamano_hogar=D01_TOTAL)
    annual, monthly = built_homes(o03)
    rows, year = [], int(start)
    while f"{year}{JANUARY}" in households.index:
        begin, end = f"{year}{JANUARY}", f"{year + 1}{JANUARY}"
        built = completed_in(annual, monthly, year) if end in households.index else None
        if built is not None:
            rows.append((str(year), begin, end, households[end] - households[begin], built, True))
            year += 1
            continue
        later = sorted((day for day in households.index if day.startswith(f"{year}-") and day > begin), reverse=True)
        for day in later:  # el último día 1 con todos los meses de antes en O03
            built = completed_in(annual, monthly, year, int(day[5:7]) - 1)
            if built is not None:
                rows.append((str(year), begin, day, households[day] - households[begin], built, False))
                break
        break
    table = pd.DataFrame(rows, columns=["periodo", "inicio", "fin", "hogares", "terminadas", "completo"])
    table["brecha"] = table["hogares"] - table["terminadas"]
    table["acumulada"] = table["brecha"].cumsum()
    return table[["periodo", "inicio", "fin", "hogares", "terminadas", "brecha", "acumulada", "completo"]]


def provincial_gap(d01: pd.DataFrame, o03: pd.DataFrame, p03: pd.DataFrame, first: str = "2021",
                   last: str = "2025") -> pd.DataFrame:
    """Brecha y valor tasado por provincia de `first` a `last` (CAU-03).

    brecha = aumento de hogares del 1 de enero de `first` al 1 de enero siguiente a `last` (D01) − viviendas
    terminadas en la provincia en esos años (O03, vacía si falta un año); brecha_1000 = brecha / hogares del 1 de
    enero de `first` × 1.000. variacion = cambio (%) de la media de los cuatro trimestres de `first` a la de `last` del
    valor tasado de la vivienda libre (P03; vacío sin los cuatro trimestres). Salen todas las provincias de D01, con
    los huecos vacíos. Columnas: codigo, territorio, hogares, aumento, terminadas, brecha, brecha_1000, valor_inicio,
    valor_fin y variacion.
    """
    end = str(int(last) + 1)
    households = d01[(d01["nivel"] == "provincia") & (d01["tamano_hogar"] == D01_TOTAL)]
    wide = households.pivot_table(index="codigo", columns="periodo", values="valor", aggfunc="first")
    wide = wide.reindex(columns=[f"{first}{JANUARY}", f"{end}{JANUARY}"])
    names = households.drop_duplicates(subset="codigo", keep="last").set_index("codigo")["territorio"]
    years = [str(year) for year in range(int(first), int(last) + 1)]
    built = o03[(o03["nivel"] == "provincia") & o03["periodo"].isin(years)]
    built = built.pivot_table(index="codigo", columns="periodo", values="valor", aggfunc="first")
    built = built.reindex(index=wide.index, columns=years)
    table = pd.DataFrame({"territorio": names.reindex(wide.index), "hogares": wide[f"{first}{JANUARY}"],
                          "aumento": wide[f"{end}{JANUARY}"] - wide[f"{first}{JANUARY}"],
                          "terminadas": built.sum(axis=1, min_count=len(years)).where(built.notna().all(axis=1))})
    table["brecha"] = table["aumento"] - table["terminadas"]
    table["brecha_1000"] = table["brecha"] / table["hogares"] * 1000
    appraisal = p03[(p03["nivel"] == "provincia") & (p03["regimen"] == P03_FREE) & (p03["antiguedad"] == P03_ALL_AGES)
                    & (p03["periodo"].map(frequency) == "T")]
    for column, year in (("valor_inicio", first), ("valor_fin", last)):
        in_year = appraisal[appraisal["periodo"].str.startswith(year)]
        quarters = in_year.groupby("codigo")["valor"].agg(["mean", "count"])
        table[column] = quarters["mean"].where(quarters["count"] == 4).reindex(table.index)
    table["variacion"] = (table["valor_fin"] / table["valor_inicio"] - 1) * 100
    return table.rename_axis("codigo").reset_index()


@dataclass(frozen=True)
class Fit:
    """Recta de mínimos cuadrados y = intercept + slope × x, con el coeficiente de correlación de Pearson."""

    slope: float
    intercept: float
    r: float
    n: int


def linear_fit(x: pd.Series, y: pd.Series) -> Fit:
    """Recta de ajuste y correlación de los pares con los dos valores. Con menos de tres pares, falla."""
    both = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(both) < 3:
        raise ValueError("Hacen falta al menos tres pares con dato")
    slope, intercept = np.polyfit(both["x"], both["y"], 1)
    r = np.corrcoef(both["x"], both["y"])[0, 1]
    return Fit(float(slope), float(intercept), float(r), len(both))


# --- Margen de la brecha y de la correlación (T15a: revisión exhaustiva del 2026-11-05, E2 y E3) ---

CONFIDENCE = 0.95  # nivel del intervalo de la correlación de CAU-03
PERMUTATIONS = 10_000  # repartos al azar de la prueba de permutación de CAU-03
PERMUTATION_SEED = 2026  # semilla fija: los mismos datos dan siempre el mismo p


def gap_by_start(d01: pd.DataFrame, d02: pd.DataFrame, o03: pd.DataFrame, start: str = "2021") -> pd.Series:
    """Brecha acumulada hasta el último 1 de enero con el año completo según el año en que empieza el cálculo (E2).

    Desde `start`, la brecha de cada año completo de CAU-02 (`housing_gap`); antes, la de cada año natural con el
    aumento de hogares de CAU-01 (`household_growth`: la ECP desde 2021 y, antes, la EPA, del cuarto trimestre del año
    anterior al del año) menos las viviendas terminadas del año (O03). Cada año de partida suma su brecha y la de todos
    los años siguientes, así que el valor de `start` es la brecha de CAU-02 sin el año en curso (754.613 de 2021 a
    2025). Solo salen los años de partida sin huecos hasta el final. Indexada por año ("2003"), en orden.
    """
    gap = housing_gap(d01, o03, start)
    complete = gap[gap["completo"]]
    if complete.empty:
        raise ValueError(f"Sin un año completo de brecha desde {start}")
    yearly = dict(zip(complete["periodo"], complete["brecha"].astype(float)))
    epa_first = min(d02.loc[d02["nivel"] == "nacional", "periodo"].astype(str))[:4]  # el primer año de la EPA
    growth = household_growth(d01, d02, epa_first)
    annual, monthly = built_homes(o03)
    for row in growth[growth["periodo"] < start].itertuples():
        built = completed_in(annual, monthly, int(row.periodo))
        if built is not None:
            yearly[row.periodo] = float(row.hogares) - built
    totals, total, year = {}, 0.0, int(complete["periodo"].iloc[-1])
    while str(year) in yearly:  # del último año hacia atrás, hasta el primer hueco
        total += yearly[str(year)]
        totals[str(year)] = total
        year -= 1
    return pd.Series(totals, dtype=float).sort_index()


def correlation_interval(r: float, n: int, level: float = CONFIDENCE) -> tuple[float, float] | None:
    """Intervalo de confianza de una correlación de Pearson con la transformación z de Fisher (E3):
    tanh(atanh(r) ± z / √(n − 3)), con z el cuantil de la normal (1,96 para el 95 %). Supone pares independientes y
    una distribución conjunta cercana a la normal. Con tres pares o menos no hay intervalo (None); con |r| = 1, el
    intervalo es el propio r."""
    if n <= 3:
        return None
    if abs(r) >= 1:
        return r, r
    z = NormalDist().inv_cdf(0.5 + level / 2)
    center, half = math.atanh(r), z / math.sqrt(n - 3)
    return math.tanh(center - half), math.tanh(center + half)


def permutation_p_value(x: pd.Series, y: pd.Series, draws: int = PERMUTATIONS,
                        seed: int = PERMUTATION_SEED) -> float:
    """p de una prueba de permutación de dos colas para la correlación de Pearson (E3): reparte `y` al azar entre los
    valores de `x` `draws` veces y cuenta los repartos con una correlación tan lejos de cero como la observada o más.
    Cuenta también la observada, (aciertos + 1) / (draws + 1), para que el p nunca sea cero. Solo los pares con los dos
    valores; con menos de tres, o con una de las dos series constante, falla."""
    both = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(both) < 3:
        raise ValueError("Hacen falta al menos tres pares con dato")
    a = both["x"].to_numpy(dtype=float) - both["x"].mean()
    b = both["y"].to_numpy(dtype=float) - both["y"].mean()
    scale = math.sqrt(float(a @ a) * float(b @ b))
    if scale == 0:
        raise ValueError("Una de las dos series es constante: no hay correlación")
    observed = abs(float(a @ b)) / scale
    shuffled = np.random.default_rng(seed).permuted(np.tile(b, (draws, 1)), axis=1)  # cada fila, un reparto
    hits = int(np.count_nonzero(np.abs(shuffled @ a) / scale >= observed - 1e-12))  # el margen, por el redondeo
    return (hits + 1) / (draws + 1)


def population_changes(d03: pd.DataFrame) -> pd.Series:
    """Aumento de la población residente de España en cada año (D03): del 1 de enero al 1 de enero siguiente."""
    return changes_in_year(january_values(dated_series(d03, nivel="nacional", sexo=D03_TOTAL)))


def migration_balance(d05: pd.DataFrame) -> pd.DataFrame:
    """Saldo migratorio exterior de España por año (D05): total, de españoles y de extranjeros (total − española; la
    tabla no da el total de extranjeros). Columnas: periodo, total, espanoles y extranjeros."""
    rows = d05[(d05["nivel"] == "nacional") & (d05["sexo"] == D05_BOTH) & (d05["tipo_saldo"] == D05_EXTERNAL)]
    total, spanish = series_of(rows, nacionalidad="Total"), series_of(rows, nacionalidad=D05_SPANISH)
    table = pd.DataFrame({"total": total, "espanoles": spanish.reindex(total.index)})
    table["extranjeros"] = table["total"] - table["espanoles"]
    return table.rename_axis("periodo").reset_index()


def foreign_born_share(d04: pd.DataFrame) -> pd.Series:
    """% de la población residente de España nacida en el extranjero (D04), en cada fecha."""
    rows = d04[(d04["nivel"] == "nacional") & (d04["sexo"] == D03_TOTAL) & (d04["nacionalidad"] == "Total")]
    abroad, total = dated_series(rows, pais_nacimiento=D04_ABROAD), dated_series(rows, pais_nacimiento="Total")
    return (abroad / total.reindex(abroad.index) * 100).dropna()


def household_sources(d01: pd.DataFrame, d03: pd.DataFrame) -> pd.DataFrame:
    """Descompone el aumento de hogares de cada año desde 2021 en efecto población y efecto tamaño (CAU-05).

    hogares = población / tamaño, con la población residente (D03) y el tamaño implícito = población / hogares (D01):
    D01 da el tamaño medio con dos decimales, poco para este cálculo, y no da la población en hogares. Descomposición
    de Shapley con dos factores (P población, s tamaño, 0 y 1 los dos 1 de enero): efecto población = ½ (P1 − P0)
    (1/s0 + 1/s1); efecto tamaño = ½ (P0 + P1) (1/s1 − 1/s0). Suman el aumento exacto (H1 − H0).
    Columnas: periodo, hogares, poblacion y tamano (del 1 de enero del año), aumento, efecto_poblacion y efecto_tamano.
    """
    households = january_values(dated_series(d01, nivel="nacional", tamano_hogar=D01_TOTAL))
    people = january_values(dated_series(d03, nivel="nacional", sexo=D03_TOTAL))
    both = pd.DataFrame({"hogares": households, "poblacion": people.reindex(households.index)}).dropna()
    both["tamano"] = both["poblacion"] / both["hogares"]
    rows = []
    for year in both.index:
        after = str(int(year) + 1)
        if after not in both.index:
            continue
        p0, p1, s0, s1 = both.loc[year, "poblacion"], both.loc[after, "poblacion"], both.loc[year, "tamano"], \
            both.loc[after, "tamano"]
        rows.append((year, both.loc[year, "hogares"], p0, s0, both.loc[after, "hogares"] - both.loc[year, "hogares"],
                     (p1 - p0) * (1 / s0 + 1 / s1) / 2, (p0 + p1) * (1 / s1 - 1 / s0) / 2))
    return pd.DataFrame(rows, columns=["periodo", "hogares", "poblacion", "tamano", "aumento", "efecto_poblacion",
                                       "efecto_tamano"])


def foreign_purchases(f03: pd.DataFrame) -> pd.DataFrame:
    """% de las compras de vivienda de España que hacen extranjeros, por trimestre (CAU-06, contraste 5).

    registro: % de las compras inscritas en el registro (F03 a, Registradores). notario: compras ante notario de
    extranjeros residentes en España más las de extranjeros no residentes, entre todas (F03 b, MIVAU; reproduce el
    16,1 % del 4T 2025 del Boletín 57, T2.11), y sus dos partes: residentes y no_residentes. provisional: el MIVAU
    marca el trimestre como provisional (`bandera` = p). Columnas: periodo, registro, notario, residentes,
    no_residentes y provisional; un trimestre sin dato de una fuente queda vacío en su columna.
    """
    national = f03[f03["nivel"] == "nacional"]
    registry = national[national["medida"] != F03_NOTARY]
    notary = national[national["medida"] == F03_NOTARY]
    total = series_of(notary, residencia="Total", nacionalidad="Total")
    residents = series_of(notary, residencia=F03_RESIDENT, nacionalidad=F03_FOREIGN).reindex(total.index)
    others = series_of(notary, residencia=F03_NON_RESIDENT, nacionalidad=F03_FOREIGN).reindex(total.index)
    flags = notary[(notary["residencia"] == "Total") & (notary["nacionalidad"] == "Total")].set_index("periodo")
    table = pd.DataFrame({"residentes": residents / total * 100, "no_residentes": others / total * 100})
    table["notario"] = table["residentes"] + table["no_residentes"]
    table["provisional"] = flags["bandera"].reindex(table.index).eq(PROVISIONAL)
    shares = series_of(registry, nacionalidad=F03_FOREIGN)
    periods = sorted(set(table.index) | set(shares.index), key=period_number)
    table = table.reindex(periods).assign(registro=shares.reindex(periods))
    table["provisional"] = table["provisional"].fillna(False).astype(bool)
    table = table.rename_axis("periodo").reset_index()
    return table[["periodo", "registro", "notario", "residentes", "no_residentes", "provisional"]]


# --- Oferta (T07b) ------------------------------------------------------------------------------

O01_STARTED, O01_FINISHED = "Iniciadas", "Terminadas"  # `estado` de O01: viviendas libres
O02_FINAL = "Definitiva"  # `calificacion` de O02: las viviendas protegidas terminadas (BOL57, p. 10)
O06_TOTAL, O06_MAIN, O06_OTHER = "Total", "Principales", "No principales"  # `tipo` de O06
O07_ALL, O07_EMPTY, O07_SPORADIC = "Viviendas totales", "Viviendas vacías", "Viviendas de uso esporádico"
O08_COUNT, O08_SHARE = "Viviendas turísticas", "Porcentaje de viviendas turísticas"  # `medida` de O08
O09_ALL = "Todos"  # `tamano_municipio` de O09: todos los municipios
CONSTRUCTION = ("terminadas", "libres_terminadas", "protegidas", "libres_iniciadas")  # columnas de `construction`


def _in_order(table: pd.DataFrame) -> pd.DataFrame:
    """Tabla indexada por periodo, en orden y con el periodo en la columna `periodo`."""
    ordered = table.loc[sorted(table.index, key=period_number)]
    return ordered.rename_axis("periodo").reset_index()


def national_series(data: pd.DataFrame, kind: str, **filters: str) -> pd.Series:
    """Serie de España de una frecuencia ("A", "T" o "M"), indexada por periodo y en orden."""
    national = data[data["nivel"] == "nacional"]
    return series_of(national[national["periodo"].map(frequency) == kind], **filters)


def record_since(values: pd.Series, *, highest: bool = True) -> str | None:
    """Último periodo, antes del último dato, en que la serie llegó a ese dato (igual o más; igual o menos con
    `highest=False`): "la cifra más alta desde mayo de 2009". None si ninguno llega: el último dato es el récord."""
    last = last_point(values)
    clean = values.dropna()
    earlier = [p for p in clean.index if period_number(p) < period_number(last.period)
               and (clean[p] >= last.value if highest else clean[p] <= last.value)]
    return max(earlier, key=period_number) if earlier else None


def construction(o01: pd.DataFrame, o02: pd.DataFrame, o03: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Viviendas que se construyen en España, por año y en sumas de 12 meses (CAU-07).

    terminadas: viviendas terminadas (O03) = libres_terminadas (O01) + protegidas (calificaciones definitivas de
    vivienda protegida, O02); libres_iniciadas (O01). Los años salen de las tablas anuales (desde 1991); las sumas,
    de los meses (desde 2008): cada mes con los 12 que acaban en él, solo si están los 12, así que la de diciembre es
    el año. Valor de control: 2025, 93.650 terminadas = 80.792 libres + 12.858 protegidas (BOL57 T1.2 y T1.4).
    Devuelve (años, meses), con la columna `periodo` y las de `CONSTRUCTION`.
    """
    sources = {"terminadas": (o03, {}), "libres_terminadas": (o01, {"estado": O01_FINISHED}),
               "protegidas": (o02, {"calificacion": O02_FINAL}), "libres_iniciadas": (o01, {"estado": O01_STARTED})}
    years = pd.DataFrame({column: national_series(data, "A", **filters) for column, (data, filters) in sources.items()})
    months = pd.DataFrame({column: rolling_sum(national_series(data, "M", **filters), 12)
                           for column, (data, filters) in sources.items()})
    return _in_order(years[list(CONSTRUCTION)]), _in_order(months.dropna(how="all")[list(CONSTRUCTION)])


def stock_per_household(o06: pd.DataFrame, d02: pd.DataFrame) -> pd.DataFrame:
    """Parque de viviendas y hogares de España de cada año (CAU-09).

    parque, principales y no_principales: estimación del MIVAU a 31 de diciembre (O06). hogares: EPA del cuarto
    trimestre (D02, en miles), el más cercano a esa fecha. por_hogar = parque / hogares; no_principales_pct = no
    principales / parque × 100. Solo los años con todos los datos. Valor de control: 2025, 27.099.556 viviendas y
    19.853.400 hogares, 1,365 viviendas por hogar; el 27,8 % no son principales.
    """
    stock = o06[o06["nivel"] == "nacional"]
    table = pd.DataFrame({"parque": series_of(stock, tipo=O06_TOTAL), "principales": series_of(stock, tipo=O06_MAIN),
                          "no_principales": series_of(stock, tipo=O06_OTHER)})
    epa = series_of(d02[d02["nivel"] == "nacional"], personas_hogar=D02_TOTAL)
    fourth = pd.Series({period[:4]: value * D02_UNIT for period, value in epa.items() if period.endswith("T4")},
                       dtype=float)
    table["hogares"] = fourth.reindex(table.index)
    table = table.dropna().astype(float)
    table["por_hogar"] = table["parque"] / table["hogares"]
    table["no_principales_pct"] = table["no_principales"] / table["parque"] * 100
    return _in_order(table)


def non_habitual(o07: pd.DataFrame, o08: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Viviendas vacías y de uso esporádico del Censo 2021 (O07) y viviendas turísticas del último periodo (O08), de
    España y de cada provincia (CAU-10).

    vacias_pct y esporadico_pct, entre las viviendas del censo (cálculo propio); turisticas_pct, el % que publica el
    INE, también sobre las viviendas del Censo 2021. Las turísticas son del último periodo con su número y su % de
    España (las tablas 39364 y 39365 pueden no llegar al mismo); sin ninguno, del último con las dos cifras de algún
    territorio, o del último de O08. Un territorio que solo está en una de las dos series sale con lo que tiene. Valor
    de control: España, 3.828.307 vacías
    (14,38 %), 2.517.628 de uso esporádico (9,46 %) y, en mayo de 2026, 341.001 turísticas (1,28 %). Devuelve la tabla
    (nivel, codigo, territorio, viviendas, vacias, esporadico, turisticas y sus %) y el periodo de las turísticas.
    """
    places = ["nacional", "provincia"]
    keys = ["nivel", "codigo"]
    census = o07[o07["nivel"].isin(places)]
    wide = census.pivot_table(index=keys, columns="categoria", values="valor", aggfunc="first")
    wide = wide.reindex(columns=[O07_ALL, O07_EMPTY, O07_SPORADIC])
    tourist = o08[o08["nivel"].isin(places) & o08["medida"].isin([O08_COUNT, O08_SHARE])].dropna(subset=["valor"])
    both = tourist.groupby(["periodo", "nivel", "codigo"])["medida"].nunique() == 2
    complete = both[both].index
    in_spain = [period for period, level, _ in complete if level == "nacional"]
    period = max(in_spain or [period for period, _, _ in complete] or o08["periodo"].tolist(), key=period_number)
    tourist = tourist[tourist["periodo"] == period]
    shares = tourist.pivot_table(index=keys, columns="medida", values="valor", aggfunc="first")
    shares = shares.reindex(columns=[O08_COUNT, O08_SHARE])
    table = pd.DataFrame({"viviendas": wide[O07_ALL], "vacias": wide[O07_EMPTY], "esporadico": wide[O07_SPORADIC],
                          "turisticas": shares[O08_COUNT], "turisticas_pct": shares[O08_SHARE]})
    table["vacias_pct"] = table["vacias"] / table["viviendas"] * 100
    table["esporadico_pct"] = table["esporadico"] / table["viviendas"] * 100
    names = pd.concat([census, tourist]).drop_duplicates(subset=keys).set_index(keys)["territorio"]
    table["territorio"] = names.reindex(table.index)
    table = table.reset_index()
    columns = ["nivel", "codigo", "territorio", "viviendas", "vacias", "vacias_pct", "esporadico", "esporadico_pct",
               "turisticas", "turisticas_pct"]
    return table[columns].sort_values(["nivel", "codigo"]).reset_index(drop=True), period


def quarterly_mean(values: pd.Series) -> pd.Series:
    """Media de los tres meses de cada trimestre de una serie mensual indexada por periodo. Un trimestre incompleto
    no sale."""
    if _single_frequency(values) != "M":
        raise ValueError("La serie no es mensual")
    groups = values.astype(float).groupby(values.index.map(quarter_of))
    means = groups.mean()[groups.count() == 3]
    return means.loc[sorted(means.index, key=period_number)]


def base_year(values: pd.Series, year: str) -> pd.Series:
    """Índice con la media de `year` = 100. Falla si a `year` le falta un periodo."""
    kind = _single_frequency(values)
    in_year = values[[period[:4] == year for period in values.index]].dropna()
    if len(in_year) != LAGS[kind]:
        raise ValueError(f"{year} no tiene todos sus periodos")
    return values / in_year.mean() * 100


def building_costs(o09: pd.DataFrame, o10: pd.DataFrame, p09: pd.DataFrame, base: str = "2015") -> pd.DataFrame:
    """Precio medio del suelo urbano (O09, todos los municipios), índice de costes de la construcción de edificios
    (O10) e IPC general (P09), de España y por trimestre, y cada uno con la media de `base` = 100 (CAU-11).

    O10 y P09 son mensuales: cada trimestre es la media de sus tres meses (regla 5). Desde el primer trimestre con
    las tres series hasta el último con alguna. Columnas: periodo, suelo (€/m²), costes (base 2021), ipc (base 2025),
    suelo_100, costes_100 e ipc_100.
    """
    sources = {"suelo": series_of(o09[o09["nivel"] == "nacional"], tamano_municipio=O09_ALL).astype(float),
               "costes": quarterly_mean(series_of(o10[o10["nivel"] == "nacional"])),
               "ipc": quarterly_cpi(p09[p09["nivel"] == "nacional"]).set_index("periodo")["ipc"]}
    first = max(period_number(values.dropna().index[0]) for values in sources.values())
    table = pd.DataFrame(sources)
    table = table[[period_number(period) >= first for period in table.index]]
    for column, values in sources.items():
        table[f"{column}_100"] = base_year(values, base).reindex(table.index)
    return _in_order(table.dropna(how="all"))


def finished_homes(o04: pd.DataFrame, o03: pd.DataFrame) -> pd.DataFrame:
    """Viviendas con certificado de fin de obra (O04, años naturales completos) y viviendas terminadas (O03) de
    España, en los años con las dos (CAU-12). certificados_pct = certificados / terminadas × 100. Valor de control:
    2025, 88.254 certificados (BOL57 T1.4) y 93.650 terminadas: 94,2 %."""
    table = pd.DataFrame({"certificados": calendar_years(national_series(o04, "M")),
                          "terminadas": national_series(o03, "A").astype(float)}).dropna()
    table["certificados_pct"] = table["certificados"] / table["terminadas"] * 100
    return _in_order(table)


# --- Financiación y renta (T07c) ----------------------------------------------------------------

F_HOMES = "Viviendas"  # `naturaleza` de F04 y F05: hipotecas sobre viviendas
F04_COUNT, F04_AMOUNT = "Número de hipotecas", "Importe de hipotecas"  # `medida` de F04
F04_AMOUNT_UNIT = 1000  # F04 da el importe en miles de euros
F05_RATE, F05_SHARE = "Tipo de interés medio al inicio", "Porcentaje de hipotecas"  # `medida` de F05
F05_ALL, F05_FIXED = "Total", "Fijo"  # `tipo_interes` de F05
F01_ALL = "Viviendas: Total"  # `regimen_estado` de F01
R02_RAW, R02_LEVEL = "Datos no ajustados de estacionalidad y calendario", "Dato base"  # `ajuste` y `medida` de R02
R02_UNIT = 1_000_000  # R02 da millones de euros
R03_NET = "Renta neta media por hogar"  # `indicador` de R03 (la otra es con alquiler imputado)
R05_ALL, R05_BOTH = "Todos los sectores", "Ambos sexos"  # `sector` y `sexo` de R05
P07_INCOME = "Precio entre renta disponible, % de la media de largo plazo"  # `medida` de P07 (HPI_YDH_AVG)
P07_RENT = "Precio entre alquiler, % de la media de largo plazo"  # (HPI_RPI_AVG)
SPAIN_CODE = "ES"  # código de España en Eurostat y en la OCDE


def annual_mean(values: pd.Series) -> pd.Series:
    """Media de cada año natural completo de una serie mensual o trimestral indexada por periodo (como
    `calendar_years`, que suma)."""
    kind = _single_frequency(values)
    groups = values.astype(float).groupby(values.index.str[:4])
    means = groups.mean()[groups.count() == LAGS[kind]]
    return means.astype(float)


def mortgage_costs(f05: pd.DataFrame, f06: pd.DataFrame) -> pd.DataFrame:
    """Euríbor a 12 meses (F06) y, de las hipotecas sobre viviendas de España (F05), el tipo de interés medio al
    inicio y el % a tipo fijo, por mes (CAU-14).

    Columnas: periodo, euribor, tipo y fijo_pct, desde el primer mes con alguna. Valor de control: julio de 2026, tipo
    del 3,01 % y 62,3 % a tipo fijo (nota de prensa del INE); Euríbor del 2,855 % en julio y del 3,247 % en septiembre
    de 2026 (BOE-A-2026-20519).
    """
    homes = f05[(f05["nivel"] == "nacional") & (f05["naturaleza"] == F_HOMES)]
    table = pd.DataFrame({"euribor": series_of(f06).astype(float),
                          "tipo": series_of(homes, medida=F05_RATE, tipo_interes=F05_ALL).astype(float),
                          "fijo_pct": series_of(homes, medida=F05_SHARE, tipo_interes=F05_FIXED).astype(float)})
    return _in_order(table.dropna(how="all"))


def mortgage_boom(f04: pd.DataFrame, f01: pd.DataFrame, p09: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Hipotecas sobre viviendas (F04) y compraventas de viviendas registradas (F01) de España, por mes (CAU-15).

    hipotecas_mes e importe_medio_mes: las del mes y su importe medio (euros). hipotecas, importe (euros) y
    compraventas: sumas de 12 meses, solo con los 12. importe_medio = importe / hipotecas. importe_real: importe_medio
    en euros del último mes con IPC (P09), con la media del IPC de los 12 meses de cada suma (regla 5). por_100 =
    hipotecas / compraventas × 100: hipotecas por cada 100 compraventas, no el % de compras con hipoteca. Valor de
    control: julio de 2026, 43.372 hipotecas sobre viviendas, con un importe medio de 180.785 € (nota de prensa del
    INE). Devuelve la tabla (columna `periodo`, desde el primer mes con alguna) y el mes de los euros reales.
    """
    homes = f04[(f04["nivel"] == "nacional") & (f04["naturaleza"] == F_HOMES)]
    count = series_of(homes, medida=F04_COUNT).astype(float)
    amount = series_of(homes, medida=F04_AMOUNT).astype(float) * F04_AMOUNT_UNIT
    sales = national_series(f01, "M", regimen_estado=F01_ALL).astype(float)
    cpi = national_series(p09, "M", medida=P09_INDEX).astype(float)
    table = pd.DataFrame({"hipotecas_mes": count, "importe_medio_mes": amount / count,
                          "hipotecas": rolling_sum(count, 12), "importe": rolling_sum(amount, 12),
                          "compraventas": rolling_sum(sales, 12)})
    table["importe_medio"] = table["importe"] / table["hipotecas"]
    yearly_cpi = rolling_sum(cpi, 12) / 12
    base = real_base(table["importe_medio"], yearly_cpi)
    table["importe_real"] = real_values(table["importe_medio"], yearly_cpi, base)
    table["por_100"] = table["hipotecas"] / table["compraventas"] * 100
    columns = ["hipotecas_mes", "importe_medio_mes", "hipotecas", "importe", "importe_medio", "importe_real",
               "compraventas", "por_100"]
    return _in_order(table[columns].dropna(how="all")), base


def price_and_incomes(p02: pd.DataFrame, r02: pd.DataFrame, d02: pd.DataFrame, r03: pd.DataFrame,
                      r05: pd.DataFrame, base: str = "2015") -> pd.DataFrame:
    """Precio de la vivienda y rentas de España por año, en euros corrientes, y cada serie con su valor de `base` =
    100 (CAU-17).

    ipv: media anual del IPV general (P02, base 2025). rdb: renta disponible bruta de los hogares e ISFLSH (R02, sin
    ajustar), suma de los cuatro trimestres, en euros; hogares: media de los cuatro trimestres de la EPA (D02); los
    dos, solo en años completos; rdb_hogar = rdb / hogares. renta_ecv: renta neta media por hogar de la Encuesta de
    Condiciones de Vida (R03), en el año de la renta: la encuesta del año t da la renta de t − 1. ganancia: ganancia
    media anual por trabajador (R05, todos los sectores y ambos sexos). Las columnas `<serie>_100` dan cada serie con
    `base` = 100 (vacías si a la serie le falta ese año). Valor de control: renta disponible bruta por hogar de
    37.658 € en 2015 y 53.582 € en 2025.
    """
    price = national_series(p02, "A", tipo_vivienda=P01_GENERAL, medida=P02_MEAN).astype(float)
    income = national_series(r02, "T", ajuste=R02_RAW, medida=R02_LEVEL).astype(float)
    households = national_series(d02, "T", personas_hogar=D02_TOTAL).astype(float)
    survey = national_series(r03, "A", indicador=R03_NET).astype(float)
    table = pd.DataFrame({"ipv": price, "rdb": calendar_years(income) * R02_UNIT,
                          "hogares": annual_mean(households) * D02_UNIT,
                          "renta_ecv": pd.Series(survey.to_numpy(), index=[str(int(y) - 1) for y in survey.index]),
                          "ganancia": national_series(r05, "A", sector=R05_ALL, sexo=R05_BOTH).astype(float)})
    table["rdb_hogar"] = table["rdb"] / table["hogares"]
    for column in ("ipv", "rdb_hogar", "renta_ecv", "ganancia"):
        values = table[column]
        table[f"{column}_100"] = values / values[base] * 100 if not pd.isna(values.get(base)) else np.nan
    columns = ["ipv", "ipv_100", "rdb", "hogares", "rdb_hogar", "rdb_hogar_100", "renta_ecv", "renta_ecv_100",
               "ganancia", "ganancia_100"]
    return _in_order(table[columns].dropna(how="all"))


def oecd_ratio(p07: pd.DataFrame, measure: str, spain: str = SPAIN_CODE) -> tuple[pd.DataFrame, str, pd.DataFrame]:
    """Países y agregados de la OCDE (P07) con dato de `measure` en el último trimestre de España, de más a menos, con
    su puesto entre los países (CAU-18).

    Devuelve la tabla (nivel, codigo, territorio, valor y puesto, vacío en los agregados), el trimestre y los
    territorios que no tienen dato de ese trimestre, con su último trimestre (nivel, codigo, territorio y periodo).
    Sin España, el trimestre es el último con algún dato.
    """
    rows = p07[(p07["medida"] == measure) & (p07["periodo"].map(frequency) == "T")].dropna(subset=["valor"])
    own = rows.loc[rows["codigo"] == spain, "periodo"].tolist()
    quarter = max(own or rows["periodo"].tolist(), key=period_number)
    shown = rows[rows["periodo"] == quarter][["nivel", "codigo", "territorio", "valor"]]
    shown = shown.sort_values(["valor", "territorio"], ascending=[False, True]).reset_index(drop=True)
    countries = shown["nivel"] == "pais"
    shown["puesto"] = pd.Series(pd.NA, index=shown.index, dtype="Int64")
    shown.loc[countries, "puesto"] = ranks(shown.loc[countries, "valor"])
    last = rows.groupby(["nivel", "codigo", "territorio"])["periodo"].agg(lambda p: max(p, key=period_number))
    missing = last[~last.index.get_level_values("codigo").isin(shown["codigo"])].reset_index()
    missing = missing.assign(orden=missing["periodo"].map(period_number))
    missing = missing.sort_values(["orden", "territorio"], ascending=[False, True]).drop(columns="orden")
    return shown, quarter, missing.reset_index(drop=True)


# --- Proyecciones (T08) -------------------------------------------------------------------------

Y01_TOTAL, Y01_MEAN_SIZE = "Total", "Tamaño medio"  # `tamano_hogar` de Y01
Y01_SIZES = ("1 persona", "2 personas", "3 personas", "4 personas o más")
Y02_TOTAL = "Total"  # `sexo` de Y02 e Y03
Y02_ALL_AGES = "Todas las edades"  # `edad` de Y02: España va también por edad simple (T05g); las CCAA, solo el total
Y03_IN, Y03_OUT = "Inmigraciones del extranjero", "Emigraciones al extranjero"  # `flujo` de Y03
GAP_FIRST = "2021"  # la brecha de CAU-02 y los años recientes de los escenarios empiezan con D01


@dataclass(frozen=True)
class GapInputs:
    """Insumos de los escenarios de la brecha de España (`docs/PLAN-APP.md`, 7.2).

    start: año del 1 de enero de partida, el primero de la proyección de hogares. initial: brecha acumulada desde el
    1 de enero de `GAP_FIRST` hasta ese día (CAU-02). path_a: aumento de hogares de cada año según el INE (Y01), de
    `start` al año anterior al último de la proyección. path_b: el aumento medio de los años recientes, el mismo cada
    año. recent_growth y recent_built: aumento de hogares (D01) y viviendas terminadas (O03) de cada año reciente, de
    `GAP_FIRST` al año anterior a `start`.
    """

    start: str
    initial: float
    path_a: pd.Series
    path_b: pd.Series
    recent_growth: pd.Series
    recent_built: pd.Series

    @property
    def built(self) -> float:
        """Viviendas terminadas al año en los años recientes, de media: la construcción por defecto."""
        return float(self.recent_built.mean())

    @property
    def recent(self) -> tuple[str, str]:
        """Primer y último año reciente ("2021", "2025")."""
        return str(self.recent_growth.index[0]), str(self.recent_growth.index[-1])


def projected_households(y01: pd.DataFrame, size: str = Y01_TOTAL) -> pd.Series:
    """Hogares de España a 1 de enero de cada año según la proyección del INE (Y01), indexados por año."""
    return national_series(y01, "A", tamano_hogar=size).astype(float)


def _all_years(values: pd.Series, first: str, last: str, name: str) -> pd.Series:
    years = [str(year) for year in range(int(first), int(last) + 1)]
    missing = [year for year in years if year not in values.index]
    if missing:
        raise ValueError(f"{name}: faltan los años {missing}")
    return values[years].astype(float)


def gap_inputs(d01: pd.DataFrame, y01: pd.DataFrame, o03: pd.DataFrame, first: str = GAP_FIRST) -> GapInputs:
    """Insumos de los escenarios de la brecha (7.2) con los datos de España.

    El año de partida es el primero de Y01 (2026). La brecha inicial es la de CAU-02 hasta su 1 de enero; la senda B
    y la construcción por defecto usan los años de `first` al anterior al de partida (2021–2025), y fallan si falta
    uno. Valores de control: brecha inicial de 754.613, senda B de 244.567,2 y 93.644,6 viviendas terminadas al año.
    """
    households = projected_households(y01)
    start = households.index[0]
    last = str(int(start) - 1)
    observed = changes_in_year(january_values(dated_series(d01, nivel="nacional", tamano_hogar=D01_TOTAL)))
    recent_growth = _all_years(observed, first, last, "Aumento de hogares (D01)")
    annual, _ = built_homes(o03)
    recent_built = _all_years(annual, first, last, "Viviendas terminadas (O03)")
    gap = housing_gap(d01, o03, first)
    rows = gap[gap["completo"] & (gap["fin"] == f"{start}{JANUARY}")]
    if rows.empty:
        raise ValueError(f"Sin brecha acumulada hasta el 1 de enero de {start}")
    path_a = changes_in_year(households)
    path_b = pd.Series(float(recent_growth.mean()), index=path_a.index, dtype=float)
    return GapInputs(start, float(rows["acumulada"].iloc[0]), path_a, path_b, recent_growth, recent_built)


def household_change(y01: pd.DataFrame, level: str, first: str, last: str) -> pd.DataFrame:
    """Hogares de cada territorio de `level` ("ccaa" o "provincia") a 1 de enero de `first` y de `last` según el INE
    (Y01), su aumento y su variación (%). Columnas: codigo, territorio, inicio, fin, aumento y variacion."""
    rows = y01[(y01["nivel"] == level) & (y01["tamano_hogar"] == Y01_TOTAL) & y01["periodo"].isin([first, last])]
    wide = rows.pivot_table(index="codigo", columns="periodo", values="valor", aggfunc="first")
    if first not in wide.columns or last not in wide.columns:
        raise ValueError(f"Y01 sin hogares de {first} y {last} en el nivel {level}")
    names = rows.drop_duplicates(subset="codigo").set_index("codigo")["territorio"]
    table = pd.DataFrame({"territorio": names.reindex(wide.index), "inicio": wide[first], "fin": wide[last]})
    table["aumento"] = table["fin"] - table["inicio"]
    table["variacion"] = (table["fin"] / table["inicio"] - 1) * 100
    return table.rename_axis("codigo").reset_index()


def households_by_size(y01: pd.DataFrame, years: Sequence[str]) -> pd.DataFrame:
    """Hogares de España por tamaño (Y01) a 1 de enero de cada año de `years`, y su % del total. Columnas:
    tamano_hogar y, por año, `<año>` (hogares) y `<año>_pct`. Falla si los tamaños no suman el total."""
    table = pd.DataFrame(index=list(Y01_SIZES))
    for year in years:
        sizes = {size: projected_households(y01, size).get(year) for size in Y01_SIZES}
        if any(value is None or pd.isna(value) for value in sizes.values()):
            raise ValueError(f"Y01 sin todos los tamaños del hogar en {year}")
        total = float(projected_households(y01).get(year, np.nan))
        if not np.isclose(sum(sizes.values()), total, rtol=0, atol=len(Y01_SIZES)):
            raise ValueError(f"Y01: los tamaños de {year} suman {sum(sizes.values())} y el total es {total}")
        table[year] = pd.Series(sizes, dtype=float)
        table[f"{year}_pct"] = table[year] / total * 100
    return table.rename_axis("tamano_hogar").reset_index()


def projected_migration(y03: pd.DataFrame) -> pd.DataFrame:
    """Inmigraciones del extranjero, emigraciones al extranjero y saldo migratorio exterior de España de cada año
    según la proyección del INE (Y03). Columnas: periodo, inmigraciones, emigraciones y saldo."""
    table = pd.DataFrame({"inmigraciones": national_series(y03, "A", flujo=Y03_IN, sexo=Y02_TOTAL).astype(float),
                          "emigraciones": national_series(y03, "A", flujo=Y03_OUT, sexo=Y02_TOTAL).astype(float)})
    table["saldo"] = table["inmigraciones"] - table["emigraciones"]
    return _in_order(table.dropna())


def income_per_household(r02: pd.DataFrame, d02: pd.DataFrame) -> pd.Series:
    """Renta disponible bruta por hogar de España de cada año completo, en euros (la de CAU-17): renta de los hogares
    e ISFLSH (R02, sin ajustar), suma de los cuatro trimestres, entre la media de los cuatro trimestres de hogares de
    la EPA (D02)."""
    income = national_series(r02, "T", ajuste=R02_RAW, medida=R02_LEVEL).astype(float)
    households = national_series(d02, "T", personas_hogar=D02_TOTAL).astype(float)
    return (calendar_years(income) * R02_UNIT / (annual_mean(households) * D02_UNIT)).dropna()


def mean_growth(values: pd.Series, first: str, last: str) -> float:
    """Crecimiento medio anual (%) de una serie anual de `first` a `last`: (último / primero)^(1 / años) − 1."""
    years = int(last) - int(first)
    if years < 1:
        raise ValueError("Hacen falta dos años distintos")
    return ((float(values[last]) / float(values[first])) ** (1 / years) - 1) * 100


def growth_since(values: pd.Series, last: str, years: int) -> tuple[float, str]:
    """Crecimiento medio anual (%) de una serie trimestral en los `years` años que acaban en el trimestre `last`, y el
    trimestre de partida, el mismo de `years` años antes: (último / primero)^(1 / años) − 1 (PRO-08)."""
    first = f"{int(last[:4]) - years}{last[4:]}"
    if first not in values.index:
        raise ValueError(f"Falta el {first} para el crecimiento de {years} años hasta el {last}")
    return ((float(values[last]) / float(values[first])) ** (1 / years) - 1) * 100, first


def income_growth(r02: pd.DataFrame, d02: pd.DataFrame, years: int = 5) -> tuple[float, str, str]:
    """Crecimiento medio anual (%) de la renta disponible bruta por hogar en los últimos `years` años completos, y el
    primer y el último año (PRO-08). No empieza antes de `EPA_NEW_BASE`: los hogares de la EPA cambian de base ese año
    sin rehacer los anteriores, y el crecimiento mezclaría las dos bases."""
    income = income_per_household(r02, d02)
    last = max(income.index, key=int)
    first = str(max(int(last) - years, EPA_NEW_BASE))
    return mean_growth(income, first, last), first, last


def ratio_income_growth(ratio: pd.Series, ipv: pd.Series, first: str, last: str) -> float:
    """Crecimiento medio anual (%) de `first` a `last` de la renta que implica el cociente precio / renta del Banco de
    España (R01, trimestral) si su precio crece como el IPV (P01, índice trimestral): media anual del índice entre
    media anual del cociente. PRO-08 lo compara con `income_growth`."""
    implied = (annual_mean(ipv.astype(float)) / annual_mean(ratio.astype(float))).dropna()
    return mean_growth(implied, first, last)


def annual_permits(o05: pd.DataFrame) -> pd.Series:
    """Viviendas con visado de obra nueva de España (O05) en cada año natural completo: la suma de sus meses."""
    return calendar_years(national_series(o05, "M").astype(float))


def _built_and_permits(o03: pd.DataFrame, o05: pd.DataFrame, lag: int, first: str | None,
                       last: str | None) -> tuple[pd.Series, pd.Series]:
    """Viviendas terminadas de España (O03) y visados de obra nueva (O05) de `lag` años antes, indexados por el año de
    las terminadas: solo los años con las dos series (entre `first` y `last` si se dan)."""
    built = national_series(o03, "A").astype(float)
    permits = annual_permits(o05)
    permits.index = [str(int(year) + lag) for year in permits.index]
    years = sorted(set(built.index) & set(permits.index), key=int)
    years = [year for year in years if (first is None or year >= first) and (last is None or year <= last)]
    if not years:
        raise ValueError("Sin años con viviendas terminadas y visados")
    return built[years], permits[years]


def completion_ratio(o03: pd.DataFrame, o05: pd.DataFrame, lag: int = 0, first: str | None = None,
                     last: str | None = None) -> tuple[float, str, str]:
    """Viviendas terminadas por cada vivienda visada (`docs/PLAN-APP.md`, 7.4, para PRO-09): suma de las terminadas
    de España (O03) entre la de los visados de obra nueva (O05, años completos) de `lag` años antes, en los años con
    las dos series (entre `first` y `last` si se dan). Devuelve el cociente y el primer y el último año de O03."""
    built, permits = _built_and_permits(o03, o05, lag, first, last)
    return float(built.sum() / permits.sum()), str(built.index[0]), str(built.index[-1])


def permits_lag_fit(o03: pd.DataFrame, o05: pd.DataFrame, lag: int) -> tuple[float, str, str]:
    """Correlación entre las viviendas terminadas de cada año (O03) y los visados de obra nueva de `lag` años antes
    (O05), en todos los años con las dos series, y el primer y el último año de O03. El retardo por defecto de PRO-09
    es el de la correlación más alta: con él, las dos series se mueven más juntas."""
    built, permits = _built_and_permits(o03, o05, lag, None, None)
    if len(built) < 3:
        raise ValueError("Hacen falta tres años o más con las dos series")
    return float(np.corrcoef(built, permits)[0, 1]), str(built.index[0]), str(built.index[-1])


# --- Relevo generacional (T08b) ------------------------------------------------------------------
# Insumos del modelo de `src/models/relevo.py` (`docs/PLAN-APP.md`, 7.5), con las etiquetas emparejadas: D08 dice
# "Hombre" y "Mujer", e Y02 e Y06, "Hombres" y "Mujeres"; la edad pasa a número ("100 y más años" → 100). En D08 se
# filtra siempre por `tabla` (`docs/HALLAZGOS-T05.md`, T05g): sumar sin filtrar cuenta dos veces.

D08_SEXES = {"Hombre": "Hombres", "Mujer": "Mujeres"}
D08_SAMPLE, D08_COLLECTIVE, D08_HOUSEHOLDS, D08_PERSONS = "censo21_personas", "59552", "59535", "censo2021_miembros"
D08_LARGE = ("4 personas", "5 o más personas")  # juntos son el "4 personas o más" de Y01
D08_ALL = ("Ambos sexos", "Todas las edades")  # `sexo` y `edad` de las filas de toda la población de D08
Y06_BY_AGE, Y06_BY_GENERATION = "36647", "36646"  # `tabla` de Y06
Y06_ALL_AGES, Y06_ALL_GENERATIONS = "Todas las edades", "Total generación"
Y02_BY_AGE = "36643"  # `tabla` de Y02 con España por edad simple
F10_INHERITANCE = "Herencia"  # `titulo` de F10
BOOM_BIRTHS = 650_000  # umbral del tramo del baby boom (T05g, `series_ine.BOOM_BIRTHS`; un test los compara)
COLLECTIVE_SIZE = "Establecimiento colectivo"  # `tamano_hogar` de D08 en la tabla 59552


def age_number(label: str) -> int:
    """Edad de una etiqueta del INE: "0 años" → 0, "1 año" → 1, "99 y más años" → 99."""
    found = re.fullmatch(r"(\d+)(?: y más)? años?", label)
    if not found:
        raise ValueError(f"Edad sin número: {label!r}")
    return int(found.group(1))


def _by_sex_and_age(rows: pd.DataFrame, columns: str) -> pd.DataFrame:
    """Filas de una serie por sexo y edad, en ancho: índice (sexo, edad) y una columna por valor de `columns`."""
    rows = rows.assign(edad=rows["edad"].map(age_number))
    wide = rows.pivot_table(index=["sexo", "edad"], columns=columns, values="valor", aggfunc="sum")
    wide.columns = [str(column) for column in wide.columns]
    return wide.sort_index().astype(float)


def census_people(d08: pd.DataFrame) -> pd.DataFrame:
    """Personas del Censo 2021 por sexo ("Hombres", "Mujeres") y edad (índice) y tamaño del hogar (columnas, los de
    Y01) o en establecimientos colectivos (`COLLECTIVE_SIZE`). Los tamaños salen de la muestra de los microdatos, por
    10 (T05g: sirven para proporciones, no para niveles); los colectivos, de la tabla 59552. Falla si falta una edad."""
    sample = d08[d08["tabla"] == D08_SAMPLE]
    sample = sample.assign(tamano_hogar=sample["tamano_hogar"].where(~sample["tamano_hogar"].isin(D08_LARGE),
                                                                     Y01_SIZES[-1]))
    collective = d08[(d08["tabla"] == D08_COLLECTIVE) & (d08["tamano_hogar"] == COLLECTIVE_SIZE)]
    people = _by_sex_and_age(pd.concat([sample, collective]).assign(sexo=lambda d: d["sexo"].map(D08_SEXES)),
                             "tamano_hogar")
    columns = [*Y01_SIZES, COLLECTIVE_SIZE]
    if list(people.columns) != sorted(columns) or people.isna().any().any():
        raise ValueError(f"D08 sin todas las personas por tamaño del hogar: {list(people.columns)}")
    ages = sorted(set(people.index.get_level_values("edad")))
    if ages != list(range(ages[0], ages[-1] + 1)) or len(people) != 2 * len(ages):
        raise ValueError("D08 sin todas las edades de los dos sexos")
    return people[columns]


def large_household_size(d08: pd.DataFrame) -> float:
    """Personas por hogar en los hogares de 4 personas o más del Censo 2021: las personas de la nota de prensa entre los
    hogares de la tabla 59535 (4,48)."""
    persons = d08[(d08["tabla"] == D08_PERSONS) & d08["tamano_hogar"].isin(D08_LARGE)]
    homes = d08[(d08["tabla"] == D08_HOUSEHOLDS) & d08["tamano_hogar"].isin(D08_LARGE)
                & (d08["sexo"] == D08_ALL[0]) & (d08["edad"] == D08_ALL[1])]
    if len(persons) != len(D08_LARGE) or len(homes) != len(D08_LARGE):
        raise ValueError("D08 sin las personas o los hogares de 4 personas o más")
    return float(persons["valor"].sum() / homes["valor"].sum())


def deaths_by_age(y06: pd.DataFrame) -> pd.DataFrame:
    """Defunciones proyectadas de España (Y06, tabla 36647) por sexo y edad (índice; 99 suma las de 99 años o más) y
    año (columnas)."""
    rows = y06[(y06["tabla"] == Y06_BY_AGE) & (y06["nivel"] == "nacional") & y06["sexo"].isin(D08_SEXES.values())
               & (y06["edad"] != Y06_ALL_AGES) & (y06["generacion"] == Y06_ALL_GENERATIONS)]
    return _by_sex_and_age(rows, "periodo")


def deaths_by_generation(y06: pd.DataFrame) -> pd.DataFrame:
    """Defunciones proyectadas de España (Y06, tabla 36646) por sexo y generación (índice, el año de nacimiento) y año
    (columnas). La generación más antigua de cada año suma también las anteriores ("1926 y anteriores" en 2026; desde
    2027 la etiqueta solo da el año): `relevo.boom_part` la trata como grupo abierto."""
    rows = y06[(y06["tabla"] == Y06_BY_GENERATION) & (y06["nivel"] == "nacional")
               & y06["sexo"].isin(D08_SEXES.values()) & (y06["generacion"] != Y06_ALL_GENERATIONS)
               & (y06["edad"] == Y06_ALL_AGES)]
    rows = rows.assign(generacion=rows["generacion"].str[:4].astype(int))
    wide = rows.pivot_table(index=["sexo", "generacion"], columns="periodo", values="valor", aggfunc="sum")
    wide.columns = [str(column) for column in wide.columns]
    return wide.sort_index().astype(float)


def population_by_age(y02: pd.DataFrame) -> pd.DataFrame:
    """Población proyectada de España a 1 de enero (Y02, tabla 36643) por sexo y edad (índice; 100 suma las de 100
    años o más) y año (columnas)."""
    rows = y02[(y02["tabla"] == Y02_BY_AGE) & (y02["nivel"] == "nacional") & y02["sexo"].isin(D08_SEXES.values())
               & (y02["edad"] != Y02_ALL_AGES)]
    return _by_sex_and_age(rows, "periodo")


def annual_births(d09: pd.DataFrame) -> pd.Series:
    """Nacimientos de España de cada año (índice, número) con sus doce meses (D09: 6526 hasta 1974, 6524 desde 1975)."""
    months = d09[(d09["nivel"] == "nacional") & (d09["sexo"] == "Total") & d09["periodo"].str.fullmatch(r"\d{4}M\d\d")]
    totals = months.groupby(months["periodo"].str[:4].astype(int))["valor"].agg(["sum", "count"])
    return totals.loc[totals["count"] == 12, "sum"].astype(float)


def baby_boom(d09: pd.DataFrame, threshold: float = BOOM_BIRTHS) -> tuple[int, int]:
    """Generaciones del baby boom: primer y último año del tramo de años seguidos con más de `threshold` nacimientos
    alrededor del máximo (T05g, `docs/DECISIONS.md`: 1958–1977)."""
    births = annual_births(d09)
    first = last = int(births.idxmax())
    while births.get(first - 1, 0) > threshold:
        first -= 1
    while births.get(last + 1, 0) > threshold:
        last += 1
    return first, last


def inherited_homes(f10: pd.DataFrame) -> tuple[str, float]:
    """Viviendas transmitidas por herencia en España en el último año completo (F10, dato anual): año y cifra."""
    annual = national_series(f10, "A", titulo=F10_INHERITANCE)
    return str(annual.index[-1]), float(annual.iloc[-1])


def main_residences(o06: pd.DataFrame) -> tuple[str, float, float]:
    """Último año del parque de viviendas de España (O06): año, viviendas principales y total."""
    main, total = national_series(o06, "A", tipo=O06_MAIN), national_series(o06, "A", tipo=O06_TOTAL)
    year = max(set(main.index) & set(total.index), key=int)
    return str(year), float(main[year]), float(total[year])


def province_increases(y01: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Aumento de hogares de cada año según el INE (Y01) en cada provincia, con Ceuta y Melilla (filas, por código) y
    año (columnas, del primero al penúltimo de la proyección), y el nombre de cada una."""
    rows = y01[(y01["nivel"] == "provincia") & (y01["tamano_hogar"] == Y01_TOTAL)]
    wide = rows.pivot_table(index="codigo", columns="periodo", values="valor", aggfunc="first").astype(float)
    years = sorted(wide.columns, key=int)
    increases = pd.DataFrame({year: wide[str(int(year) + 1)] - wide[year] for year in years[:-1]})
    names = rows.drop_duplicates(subset="codigo").set_index("codigo")["territorio"].reindex(increases.index)
    return increases, names


def province_built(o03: pd.DataFrame, first: str, last: str) -> pd.DataFrame:
    """Viviendas terminadas al año en cada provincia (O03), de media en los años de `first` a `last` con dato. Columnas
    (índice, código): media, años con dato y años sin él (texto, "2024"; vacío si están todos)."""
    years = [str(year) for year in range(int(first), int(last) + 1)]
    rows = o03[(o03["nivel"] == "provincia") & o03["periodo"].isin(years)]
    wide = rows.pivot_table(index="codigo", columns="periodo", values="valor", aggfunc="first").reindex(columns=years)
    return pd.DataFrame({"media": wide.mean(axis=1), "anos": wide.notna().sum(axis=1),
                         "faltan": [", ".join(wide.columns[row.isna()]) for _, row in wide.iterrows()]})


# --- Propiedad (T06d) ---------------------------------------------------------------------------

R14_HOLDERS, R14_HOMES = "Titulares", "Viviendas"  # `medida` de R14
R14_TOTAL = "Total"  # `tipo_titular` y `tramo` de los totales de cada fichero
R14_PERSONS, R14_COMPANIES = "Persona física", "Persona jurídica privada"  # `tipo_titular` de R14
R14_TYPES = (R14_PERSONS, R14_COMPANIES, "Persona jurídica pública", "Otros")
R14_BRACKETS = ("1", "2 a 5", "6 a 10", "11 a 25", "26 a 100", "Más de 100")  # viviendas del titular, de menos a más
# Umbrales de SIT-25 (retirado en T16d) y sus tramos: más de 10 viviendas es el de gran tenedor (Ley 12/2023, art. 3 k).
R14_LARGE = {"Más de 10": ("11 a 25", "26 a 100", "Más de 100"), "Más de 100": ("Más de 100",)}


def r14_cells(r14: pd.DataFrame, level: str, code: str) -> pd.DataFrame:
    """Titulares y viviendas de un territorio de R14 en cada año, por tipo de titular y tramo: las 24 celdas de cada
    fichero, sin sus totales. Columnas: periodo, tipo_titular, tramo, titulares y viviendas, del primer año al último y
    con los tipos y los tramos en el orden de `R14_TYPES` y `R14_BRACKETS`. Falla si el territorio no tiene filas o
    le falta una celda."""
    rows = r14[(r14["nivel"] == level) & (r14["codigo"] == code) & (r14["tipo_titular"] != R14_TOTAL)]
    if rows.empty:
        raise ValueError(f"R14 sin datos de {level} {code}")
    keys = ["periodo", "tipo_titular", "tramo"]
    wide = rows.pivot_table(index=keys, columns="medida", values="valor", aggfunc="first")
    years = sorted(rows["periodo"].unique(), key=period_number)
    cells = wide.reindex(index=pd.MultiIndex.from_product([years, R14_TYPES, R14_BRACKETS], names=keys),
                         columns=[R14_HOLDERS, R14_HOMES])
    missing = cells.index[cells.isna().any(axis=1)]
    if len(missing):
        raise ValueError(f"R14 de {level} {code} sin {len(missing)} celdas, entre ellas {list(missing[0])}")
    cells = cells.rename(columns={R14_HOLDERS: "titulares", R14_HOMES: "viviendas"}).rename_axis(columns=None)
    return cells.reset_index()


def holdings_by_bracket(r14: pd.DataFrame, level: str, code: str, kind: str = R14_PERSONS) -> pd.DataFrame:
    """Titulares de un tipo (las personas físicas, si no se dice) y viviendas que tienen, por tramo, en cada año de un
    territorio (lo usaba SIT-24 hasta T16d), con el % de cada tramo sobre los titulares y sobre las viviendas de ese
    tipo, que son la suma de sus seis tramos. Columnas: periodo, tramo, titulares, viviendas, pct_titulares y
    pct_viviendas."""
    cells = r14_cells(r14, level, code)
    rows = cells[cells["tipo_titular"] == kind].drop(columns="tipo_titular").reset_index(drop=True)
    totals = rows.groupby("periodo")[["titulares", "viviendas"]].transform("sum")
    rows["pct_titulares"] = rows["titulares"] / totals["titulares"] * 100
    rows["pct_viviendas"] = rows["viviendas"] / totals["viviendas"] * 100
    return rows


def holdings_by_type(r14: pd.DataFrame, level: str, code: str) -> pd.DataFrame:
    """Titulares y viviendas de cada tipo de titular en cada año de un territorio, con su % de las viviendas de uso
    residencial: la suma de las 24 celdas, que es el total del fichero (el tratamiento lo comprueba en cada fila).
    Columnas: periodo, tipo_titular, titulares, viviendas y pct_viviendas."""
    cells = r14_cells(r14, level, code)
    types = cells.groupby(["periodo", "tipo_titular"], sort=False)[["titulares", "viviendas"]].sum().reset_index()
    types["pct_viviendas"] = types["viviendas"] / types.groupby("periodo")["viviendas"].transform("sum") * 100
    return types


def large_holders(r14: pd.DataFrame, level: str = "nacional", code: str = "00") -> pd.DataFrame:
    """Titulares de cada tipo con más de 10 y con más de 100 viviendas (`R14_LARGE`) en cada año de un territorio
    (lo usaba SIT-25, retirado en T16d), con las viviendas que suman y su % de las de uso residencial (todas las
    celdas). Columnas: periodo, umbral, tipo_titular, titulares, viviendas y pct_viviendas, por año, umbral y tipo."""
    cells = r14_cells(r14, level, code)
    rows = []
    for year, group in cells.groupby("periodo", sort=False):
        homes = group["viviendas"].sum()
        for threshold, brackets in R14_LARGE.items():
            for kind in R14_TYPES:
                inside = group[(group["tipo_titular"] == kind) & group["tramo"].isin(brackets)]
                rows.append({"periodo": year, "umbral": threshold, "tipo_titular": kind,
                             "titulares": inside["titulares"].sum(), "viviendas": inside["viviendas"].sum(),
                             "pct_viviendas": inside["viviendas"].sum() / homes * 100})
    return pd.DataFrame(rows)


# Grupos del gráfico de propietarios (SIT-24 desde T16d): tipo de titular y tramos de R14 de cada uno. El Catastro no
# corta en 3 viviendas: el primer grupo de las personas físicas llega a 5 (decisión del usuario, 2026-12-14).
OWNER_GROUPS = {
    "Personas físicas con hasta 5 viviendas": (R14_PERSONS, ("1", "2 a 5")),
    "Personas físicas con 6 a 10 viviendas": (R14_PERSONS, ("6 a 10",)),
    "Personas físicas con más de 10 viviendas": (R14_PERSONS, R14_LARGE["Más de 10"]),
    "Personas jurídicas privadas": (R14_COMPANIES, R14_BRACKETS),
    "Personas jurídicas públicas": ("Persona jurídica pública", R14_BRACKETS),
    "Otros titulares": ("Otros", R14_BRACKETS),
}


def owner_groups(r14: pd.DataFrame, level: str = "nacional", code: str = "00") -> pd.DataFrame:
    """Titulares y viviendas de cada grupo de `OWNER_GROUPS` en cada año de un territorio (SIT-24: España), con el % de
    las viviendas de uso residencial de ese año. Los grupos no se solapan y juntos son las 24 celdas, cuya suma es el
    total del fichero (el tratamiento lo comprueba). Columnas: periodo, grupo, tipo_titular, titulares, viviendas y
    pct_viviendas, por año y en el orden de `OWNER_GROUPS`."""
    cells = r14_cells(r14, level, code)
    rows = []
    for year, group in cells.groupby("periodo", sort=False):
        homes = group["viviendas"].sum()
        for name, (kind, brackets) in OWNER_GROUPS.items():
            inside = group[(group["tipo_titular"] == kind) & group["tramo"].isin(brackets)]
            count = inside["viviendas"].sum()
            rows.append({"periodo": year, "grupo": name, "tipo_titular": kind, "titulares": inside["titulares"].sum(),
                         "viviendas": count, "pct_viviendas": count / homes * 100})
    return pd.DataFrame(rows)


def holder_share_by_place(r14: pd.DataFrame, level: str, kind: str = R14_COMPANIES) -> pd.DataFrame:
    """Viviendas de un tipo de titular (las personas jurídicas privadas, si no se dice) en cada territorio de un ámbito
    (`ccaa` o `provincia`) y año, con su % de las viviendas de uso residencial del territorio (SIT-27, desde T17a). Las
    viviendas de cada tipo suman las de España en cualquier ámbito, aunque los tramos cambien con él (T05i): por eso el
    % se compara entre territorios. El total es la suma de las 24 celdas, que es el del fichero (el tratamiento lo
    comprueba). Falla si el ámbito no tiene filas o a un territorio le falta una celda. Columnas: periodo, codigo,
    territorio, viviendas, total y pct_viviendas, por año (del primero al último) y código."""
    rows = r14[(r14["nivel"] == level) & (r14["medida"] == R14_HOMES) & (r14["tipo_titular"] != R14_TOTAL)
               & (r14["tramo"] != R14_TOTAL)]
    if rows.empty:
        raise ValueError(f"R14 sin datos del ámbito {level}")
    keys = ["periodo", "codigo", "territorio"]
    cells = rows.groupby(keys)["valor"].count()
    if (short := cells[cells != len(R14_TYPES) * len(R14_BRACKETS)]).size:
        raise ValueError(f"R14 de {level} con celdas de menos en {list(short.index[0])}")
    total = rows.groupby(keys)["valor"].sum()
    own = rows[rows["tipo_titular"] == kind].groupby(keys)["valor"].sum().reindex(total.index, fill_value=0)
    shares = pd.DataFrame({"viviendas": own, "total": total}).reset_index()
    shares["pct_viviendas"] = shares["viviendas"] / shares["total"] * 100
    order = shares["periodo"].map(period_number)
    return shares.assign(_orden=order).sort_values(["_orden", "codigo"]).drop(columns="_orden").reset_index(drop=True)


def holders_over_spain(r14: pd.DataFrame, level: str) -> pd.Series:
    """Titulares que las comunidades (o las provincias) de R14 suman de más sobre los de España en cada año: cada
    ámbito cuenta a un titular una vez dentro de su territorio, y quien tiene viviendas en dos cuenta en los dos.
    Sale de los totales de cada fichero; indexada por año, del primero al último."""
    totals = r14[(r14["medida"] == R14_HOLDERS) & (r14["tipo_titular"] == R14_TOTAL) & (r14["tramo"] == R14_TOTAL)]
    by_level = totals.pivot_table(index="periodo", columns="nivel", values="valor", aggfunc="sum")
    if "nacional" not in by_level or level not in by_level:
        raise ValueError(f"R14 sin los totales de España o del nivel {level}")
    excess = by_level[level] - by_level["nacional"]
    return excess.loc[sorted(excess.index, key=period_number)].rename_axis(None)
