"""Cifras de control calculadas aquí con pandas, sin `src/`, a partir de `data/processed/`.

Los tests con datos comparan lo que da la app con estas cifras, no con las de un día: así siguen valiendo cuando el
flujo de datos baja una publicación nueva (revisión independiente del 2026-10-21; `docs/DECISIONS.md`). Cada función
lee el CSV de su serie y repite el cálculo de la definición de `docs/PLAN-APP.md`, no el código de la app.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"
GAP_FIRST = 2021  # la brecha empieza el 1 de enero de 2021 (CAU-02, 7.2)


@cache
def read(series_id: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / f"{series_id.lower()}.csv", dtype=str, keep_default_na=False)


def national(series_id: str, **filters: str) -> pd.Series:
    """`valor` de España con los filtros, indexado por periodo tal como viene en el CSV."""
    rows = read(series_id)
    rows = rows[rows["nivel"] == "nacional"]
    for column, value in filters.items():
        rows = rows[rows[column] == value]
    values = rows.set_index("periodo")["valor"].replace("", np.nan).astype(float)
    assert not values.index.duplicated().any(), (series_id, filters)
    return values


def annual(values: pd.Series) -> pd.Series:
    """Solo los periodos anuales ("2025")."""
    return values[values.index.str.fullmatch(r"\d{4}")]


def monthly(values: pd.Series) -> pd.Series:
    """Solo los periodos mensuales ("2025M01")."""
    return values[values.index.str.fullmatch(r"\d{4}M\d{2}")]


def full_years(values: pd.Series) -> pd.Series:
    """Suma de cada año con sus 12 meses."""
    months = monthly(values)
    groups = months.groupby(months.index.str[:4])
    return groups.sum()[groups.count() == 12]


def households_on_january() -> pd.Series:
    """Hogares de España el 1 de enero de cada año (D01, total), indexados por año (int)."""
    values = national("D01", tamano_hogar="Total")
    january = values[values.index.str.endswith("-01-01")]
    return pd.Series(january.to_numpy(), index=[int(day[:4]) for day in january.index])


def completed(year: int) -> float | None:
    """Viviendas terminadas en España en un año (O03): el dato anual o, sin él, sus 12 meses."""
    values = national("O03")
    if str(year) in values.index:
        return float(values[str(year)])
    months = [f"{year}M{month:02d}" for month in range(1, 13)]
    return float(values[months].sum()) if all(month in values.index for month in months) else None


def projected_households() -> pd.Series:
    """Hogares de España a 1 de enero de cada año según el INE (Y01, total), indexados por año (int)."""
    values = national("Y01", tamano_hogar="Total")
    return pd.Series(values.to_numpy(), index=[int(year) for year in values.index])


@dataclass(frozen=True)
class Gap:
    """La brecha de 7.2 con los datos de hoy: año de partida (el primero de Y01), brecha a su 1 de enero, aumento de
    hogares y viviendas terminadas de 2021 al año anterior, y el aumento anual de hogares del INE (senda A)."""

    start: int
    initial: float
    growth: pd.Series  # aumento de hogares de cada año de 2021 a start − 1 (D01)
    built: pd.Series  # viviendas terminadas de esos años (O03)
    path_a: pd.Series  # aumento anual de hogares del INE, del año de partida al penúltimo de Y01

    @property
    def recent(self) -> tuple[str, str]:
        return str(GAP_FIRST), str(self.start - 1)

    @property
    def mean_growth(self) -> float:
        return float(self.growth.mean())

    @property
    def mean_built(self) -> float:
        return float(self.built.mean())

    def path(self, increases: pd.Series, built: float) -> pd.Series:
        """Brecha a 1 de enero de cada año desde el de partida: la anterior + hogares nuevos − terminadas."""
        values = [self.initial]
        for increase in increases:
            values.append(values[-1] + increase - built)
        return pd.Series(values, index=[self.start + k for k in range(len(values))])

    def needed(self, increases: pd.Series, year: int) -> float:
        """Viviendas terminadas al año que dejan la brecha en cero el 1 de enero de `year`."""
        years = year - self.start
        return (self.initial + float(increases.iloc[:years].sum())) / years


@cache
def gap() -> Gap:
    households, projected = households_on_january(), projected_households()
    start = int(projected.index[0])
    years = range(GAP_FIRST, start)
    growth = pd.Series([households[year + 1] - households[year] for year in years], index=list(years))
    built = pd.Series([completed(year) for year in years], index=list(years), dtype=float)
    assert not built.isna().any(), "faltan viviendas terminadas de algún año de la brecha"
    path_a = pd.Series(np.diff(projected.to_numpy()), index=projected.index[:-1])
    return Gap(start, float(growth.sum() - built.sum()), growth, built, path_a)


def permits_by_year() -> pd.Series:
    """Viviendas visadas de obra nueva en España (O05) en cada año completo, indexadas por año (int)."""
    years = full_years(national("O05"))
    return pd.Series(years.to_numpy(), index=[int(year) for year in years.index])


def built_by_year() -> pd.Series:
    """Viviendas terminadas en España (O03) de cada año con dato anual, indexadas por año (int)."""
    years = annual(national("O03"))
    return pd.Series(years.to_numpy(), index=[int(year) for year in years.index])


def built_and_permits(lag: int, first: int | None = None, last: int | None = None) -> tuple[pd.Series, pd.Series]:
    """Terminadas de cada año y visadas `lag` años antes, en los años con las dos series (de `first` a `last`)."""
    built, permits = built_by_year(), permits_by_year()
    permits.index = permits.index + lag
    years = sorted(set(built.index) & set(permits.index))
    years = [year for year in years if (first is None or year >= first) and (last is None or year <= last)]
    return built[years], permits[years]


@dataclass(frozen=True)
class PermitsDefaults:
    """Valores por defecto de PRO-09 (7.4): último año completo de visados y sus visadas, el retardo de 0 a 4 años
    con la correlación más alta entre terminadas y visadas, esa correlación y sus años, el paso (terminadas entre
    visadas con ese retardo, en % entero) y el de los años recientes de la brecha."""

    year: int
    permits: float
    lag: int
    fit: float
    span: tuple[int, int]
    share: int
    recent_share: int


def whole_percent(ratio: float) -> int:
    return int(np.floor(ratio * 100 + 0.5))


@cache
def permits_defaults() -> PermitsDefaults:
    permits = permits_by_year()
    fits = {}
    for lag in range(5):
        built, before = built_and_permits(lag)
        fits[lag] = (float(np.corrcoef(built, before)[0, 1]), (int(built.index[0]), int(built.index[-1])))
    lag = max(fits, key=lambda value: fits[value][0])
    built, before = built_and_permits(lag)
    first, last = (int(year) for year in gap().recent)
    recent_built, recent_before = built_and_permits(lag, first, last)
    return PermitsDefaults(int(permits.index[-1]), float(permits.iloc[-1]), lag, fits[lag][0], fits[lag][1],
                           whole_percent(built.sum() / before.sum()),
                           whole_percent(recent_built.sum() / recent_before.sum()))


def built_from_permits(permits: float, share: int, lag: int) -> pd.Series:
    """Viviendas terminadas de cada año de la senda A en PRO-09: el `share` % de las visadas `lag` años antes, las ya
    concedidas (O05) antes del año de partida y `permits` desde él. Indexadas por año (int)."""
    start, observed = gap().start, permits_by_year()
    return pd.Series([share / 100 * (observed[year - lag] if year - lag < start else permits)
                      for year in gap().path_a.index], index=gap().path_a.index)


def needed_permits(increases: pd.Series, share: int, lag: int, year: int) -> float:
    """Visados al año, desde el de partida, que dejan la brecha en cero el 1 de enero de `year`; NaN si ninguna
    vivienda de un visado nuevo se termina antes."""
    start, observed = gap().start, permits_by_year()
    years = range(start, year)
    granted = sum(share / 100 * observed[k - lag] for k in years if k - lag < start)
    new = sum(1 for k in years if k - lag >= start)
    if new == 0:
        return float("nan")
    return (gap().initial + float(increases.loc[start:year - 1].sum()) - granted) / (share / 100 * new)


# --- Demografía (PRO-05 a PRO-07) -------------------------------------------------------------

SIZES = ("1 persona", "2 personas", "3 personas", "4 personas o más")  # `tamano_hogar` de Y01, sin el total


def households_by_size(year: int) -> pd.DataFrame:
    """Hogares de España de cada tamaño el 1 de enero de `year` (Y01) y su % del total del INE; y el tamaño medio."""
    y01 = read("Y01")
    rows = y01[(y01["nivel"] == "nacional") & (y01["periodo"] == str(year))]
    values = rows.set_index("tamano_hogar")["valor"].astype(float)
    return pd.DataFrame({"hogares": values[list(SIZES)], "pct": values[list(SIZES)] / values["Total"] * 100,
                         "medio": values["Tamaño medio"]})


def household_change(level: str) -> pd.DataFrame:
    """Hogares de cada territorio de `level` el primer y el último año de Y01, su aumento y su variación (%), del que
    más crece al que menos. Columnas: codigo, territorio, inicio, fin, aumento, variacion."""
    years = projected_households().index
    y01 = read("Y01")
    rows = y01[(y01["nivel"] == level) & (y01["tamano_hogar"] == "Total")]
    wide = rows.pivot(index=["codigo", "territorio"], columns="periodo", values="valor").astype(float)
    table = pd.DataFrame({"inicio": wide[str(years[0])], "fin": wide[str(years[-1])]}).reset_index()
    table["aumento"] = table["fin"] - table["inicio"]
    table["variacion"] = (table["fin"] / table["inicio"] - 1) * 100
    return table.sort_values("variacion", ascending=False, ignore_index=True)


def projected_population() -> pd.Series:
    """Población de España a 1 de enero de cada año según el INE (Y02, todas las edades), indexada por año (int)."""
    values = national("Y02", sexo="Total", edad="Todas las edades")
    return pd.Series(values.to_numpy(), index=[int(year) for year in values.index])


def projected_migration() -> pd.DataFrame:
    """Inmigraciones del extranjero, emigraciones al extranjero y su saldo de cada año según el INE (Y03)."""
    flows = {name: national("Y03", sexo="Total", flujo=flow) for name, flow in
             (("inmigraciones", "Inmigraciones del extranjero"), ("emigraciones", "Emigraciones al extranjero"))}
    table = pd.DataFrame(flows).dropna()
    table.index = [int(year) for year in table.index]
    table["saldo"] = table["inmigraciones"] - table["emigraciones"]
    return table.sort_index()


def observed_population() -> pd.Series:
    """Población residente de España el 1 de enero de cada año desde 2021 (D03, total), indexada por año (int)."""
    values = national("D03", sexo="Total")
    january = values[values.index.str.endswith("-01-01")]
    january = pd.Series(january.to_numpy(), index=[int(day[:4]) for day in january.index]).sort_index()
    return january[january.index >= GAP_FIRST]


def observed_balance() -> pd.Series:
    """Saldo migratorio exterior de España de cada año desde 2021 (D05, total de nacionalidades y ambos sexos)."""
    values = national("D05", nacionalidad="Total", sexo="Ambos sexos", tipo_saldo="Saldo exterior")
    values = pd.Series(values.to_numpy(), index=[int(year) for year in values.index]).sort_index()
    return values[values.index >= GAP_FIRST]


# --- Relevo generacional (PRO-10 y PRO-11) -----------------------------------------------------

def main_share() -> tuple[float, int]:
    """% del parque de viviendas de España que es vivienda principal (O06) en el último año con los dos datos."""
    main, total = annual(national("O06", tipo="Principales")), annual(national("O06", tipo="Total"))
    year = max(set(main.index) & set(total.index), key=int)
    return float(main[year] / total[year] * 100), int(year)


def province_increases() -> pd.DataFrame:
    """Aumento de hogares de cada año según el INE (Y01) en cada provincia (filas, código; columnas, año en texto, del
    primero al penúltimo de la proyección)."""
    y01 = read("Y01")
    rows = y01[(y01["nivel"] == "provincia") & (y01["tamano_hogar"] == "Total")]
    wide = rows.pivot(index="codigo", columns="periodo", values="valor").astype(float)
    years = sorted(wide.columns, key=int)
    return pd.DataFrame({year: wide[next_year] - wide[year] for year, next_year in zip(years, years[1:])})


def province_built() -> pd.DataFrame:
    """Viviendas terminadas al año en cada provincia (O03) en los años recientes de la brecha: media de los años con
    dato, cuántos son y cuáles faltan ("2024")."""
    first, last = (int(year) for year in gap().recent)
    years = [str(year) for year in range(first, last + 1)]
    o03 = read("O03")
    rows = o03[(o03["nivel"] == "provincia") & o03["periodo"].isin(years)]
    wide = rows.pivot(index="codigo", columns="periodo", values="valor").replace("", np.nan).astype(float)
    wide = wide.reindex(columns=years)
    return pd.DataFrame({"media": wide.mean(axis=1), "anos": wide.notna().sum(axis=1),
                         "faltan": [", ".join(wide.columns[row.isna()]) for _, row in wide.iterrows()]})


def year_from(holds: pd.Series) -> str | None:
    """Primer año desde el que `holds` es cierto hasta el final de la senda; None si el último año no lo es."""
    to_end = holds[::-1].cummin()[::-1]
    return str(to_end.index[to_end.to_numpy().argmax()]) if to_end.any() else None


def crossing_years(increases: pd.DataFrame, built: pd.Series) -> pd.DataFrame:
    """Por provincia: `cruce`, el primer año desde el que el aumento de hogares queda siempre por debajo de las
    viviendas terminadas al año; `sin_crecer`, el primero desde el que los hogares ya no crecen (7.6)."""
    rows = {code: (year_from(path < built[code]) if pd.notna(built.get(code)) else None, year_from(path <= 0))
            for code, path in increases.iterrows()}
    return pd.DataFrame.from_dict(rows, orient="index", columns=["cruce", "sin_crecer"])


def province_names() -> pd.Series:
    """Nombre del INE de cada provincia (Y01), por código."""
    y01 = read("Y01")
    rows = y01[y01["nivel"] == "provincia"].drop_duplicates(subset="codigo")
    return rows.set_index("codigo")["territorio"]


# --- Propiedad (SIT-24; un solo gráfico desde T16d) --------------------------------------------

def lowest_homes(bracket: str) -> int:
    """Viviendas por titular con que empieza un tramo de R14: "1" → 1, "2 a 5" → 2, "Más de 100" → 101."""
    first = int(re.search(r"\d+", bracket).group(0))
    return first + 1 if bracket.startswith("Más") else first


def owners(level: str = "nacional", code: str = "00") -> pd.DataFrame:
    """Filas de R14 de un territorio, con `valor` en número."""
    r14 = read("R14")
    rows = r14[(r14["nivel"] == level) & (r14["codigo"] == code)]
    return rows.assign(valor=rows["valor"].astype(float))


def owner_years() -> list[str]:
    return sorted(set(read("R14")["periodo"]), key=int)


def residential_homes(year: str, level: str = "nacional", code: str = "00") -> float:
    """Viviendas de uso residencial de un territorio: el total del fichero (tipo y tramo "Total")."""
    rows = owners(level, code)
    rows = rows[(rows["periodo"] == year) & (rows["medida"] == "Viviendas") & (rows["tipo_titular"] == "Total")]
    return float(rows["valor"].item())


def owner_group(year: str, kind: str, low: int = 1, high: int | None = None) -> tuple[float, float]:
    """Titulares de un tipo de España cuyo tramo empieza entre `low` y `high` viviendas (sin tope si no se dice), y las
    viviendas que suman, en un año (SIT-24, 5.6): "hasta 5" es (1, 5), "de 6 a 10" (6, 10) y "más de 10" (11, None)."""
    rows = owners()
    rows = rows[(rows["periodo"] == year) & (rows["tipo_titular"] == kind) & (rows["tramo"] != "Total")]
    lowest = rows["tramo"].map(lowest_homes)
    rows = rows[(lowest >= low) & (lowest <= (high if high is not None else lowest.max()))]
    sums = rows.groupby("medida")["valor"].sum()
    return float(sums["Titulares"]), float(sums["Viviendas"])


# --- Propiedad: empresas por tramo y por provincia (SIT-26 y SIT-27, T17a) ----------------------

def company_brackets(year: str) -> dict[str, tuple[float, float]]:
    """Titulares y viviendas de las personas jurídicas privadas de España en cada tramo de R14, en un año (SIT-26)."""
    rows = owners()
    rows = rows[(rows["periodo"] == year) & (rows["tipo_titular"] == "Persona jurídica privada")]
    wide = rows.pivot_table(index="tramo", columns="medida", values="valor", aggfunc="sum")
    return {bracket: (float(wide.loc[bracket, "Titulares"]), float(wide.loc[bracket, "Viviendas"]))
            for bracket in wide.index}


def company_province_shares(year: str) -> pd.Series:
    """% de las viviendas de uso residencial de cada provincia que tienen las personas jurídicas privadas en un año
    (SIT-27): sus viviendas entre el total del fichero de cada provincia (tipo y tramo "Total"), por código."""
    r14 = read("R14")
    rows = r14[(r14["nivel"] == "provincia") & (r14["periodo"] == year) & (r14["medida"] == "Viviendas")]
    rows = rows.assign(valor=rows["valor"].astype(float))
    total = rows[rows["tipo_titular"] == "Total"].set_index("codigo")["valor"]
    companies = rows[rows["tipo_titular"] == "Persona jurídica privada"].groupby("codigo")["valor"].sum()
    return (companies / total * 100).dropna()


def company_share(year: str) -> float:
    """% de las viviendas de uso residencial de España que tienen las personas jurídicas privadas en un año."""
    homes = sum(homes for _, homes in company_brackets(year).values())
    return homes / residential_homes(year) * 100
