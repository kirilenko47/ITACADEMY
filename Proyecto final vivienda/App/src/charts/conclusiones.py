"""Conclusiones (T09; `docs/PLAN-APP.md`, 8.1): siete frases que cruzan los gráficos de la app.

Cada conclusión (`Conclusion`) tiene una frase, las cifras que la apoyan, los gráficos de los que salen (por su ID), el
tipo de evidencia (`KINDS`: dato, cruce o escenario), sus límites y su pie. Como el subtítulo de un gráfico, todo se
calcula con los datos (regla 3): si los datos cambian, la frase cambia ("supera" o "no llega a"). Las cifras salen de
`src/data/indicadores.py` y `src/models/escenarios.py` con los mismos filtros que su gráfico, y cada una queda anotada
con él (`Conclusion.figures`): un test comprueba que el subtítulo del gráfico da la misma cifra. Las frases usan el
lenguaje de la regla 9 ("coincide con", "tiende a"), y los límites dicen qué no prueba cada una.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from src.charts import (acceso, alquiler, consecuencias, demanda, demanda_oferta, financiacion, hogares_brecha,
                        precio_renta, situacion)
from src.charts.comun import (EU, NATIONAL, PAST, PERFECT, epa_break, more_less, period_text, rates_text, rise, rows_of,
                              tables_of, versus_peak)
from src.charts.estilo import number, percent
from src.data import indicadores as ind
from src.data import loaders
from src.models import escenarios as esc

KINDS = {  # tipo de evidencia: nombre y qué quiere decir
    "dato": ("Dato", "cifras que publica un organismo oficial, a veces con un cálculo sencillo, como una variación o "
                     "el precio descontada la inflación"),
    "cruce": ("Cruce", "cálculo propio que relaciona series de fuentes o temas distintos: hogares y viviendas, precio "
                       "y renta, brecha y precio por provincia"),
    "escenario": ("Escenario", "lo que pasaría con la proyección de hogares del INE o con un supuesto propio; no es "
                               "una previsión"),
}
CHART_TITLES = {**situacion.TITLES, **alquiler.TITLES, **acceso.TITLES, **consecuencias.TITLES,
                **demanda_oferta.TITLES, **demanda.TITLES, **financiacion.TITLES, **precio_renta.TITLES,
                **hogares_brecha.TITLES}  # la pregunta de cada gráfico, para sus enlaces
GAP_NAME = demanda_oferta.GAP_NAME
SPAIN_CODE = "ES"  # España en Eurostat


@dataclass(frozen=True)
class Conclusion:
    """Una conclusión de la página: la frase, sus cifras, sus gráficos, su tipo de evidencia, sus límites y su pie."""

    key: str  # ancla en la página ("#precio")
    topic: str  # de qué trata, en pocas palabras
    claim: str  # la conclusión: una frase
    evidence: str  # las cifras que la apoyan
    kinds: tuple[str, ...]  # tipos de evidencia (`KINDS`)
    charts: tuple[str, ...]  # los gráficos que la apoyan, por su ID
    limits: str  # lo que no prueba
    note: str  # fuentes y fecha de consulta
    figures: tuple[tuple[str, str], ...]  # (gráfico, cifra): de qué gráfico sale cada cifra de `evidence`


class _Figures:
    """Anota cada cifra de una conclusión con el gráfico que la da (`Conclusion.figures`) y la devuelve tal cual."""

    def __init__(self) -> None:
        self.items: list[tuple[str, str]] = []

    def __call__(self, chart_id: str, text: str) -> str:
        self.items.append((chart_id, text))
        return text


def _sign(value: float, decimals: int = 1) -> int:
    """Signo de `value` redondeado como se escribe: 1, −1 o 0."""
    rounded = round(value, decimals)
    return int(rounded > 0) - int(rounded < 0)


def _span(years: tuple[str, str]) -> str:
    """("2007T1", "2013T4") → "2007–2013"."""
    return f"{years[0][:4]}–{years[1][:4]}"


def _day(year: str) -> str:
    return period_text(f"{year}{ind.JANUARY}")  # "1 de enero de 2026"


def _year_before(period: str) -> str:
    return f"{int(period[:4]) - 1}{period[4:]}"


def _ine_rates() -> pd.Series:
    """Variación anual del IPV general de España que publica el INE (P01): la de SIT-01 y POR-01."""
    return ind.series_of(loaders.load_p01(), nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_ANNUAL)


# --- 1. El precio de compra (SIT-01, SIT-03 y SIT-05) -------------------------------------------

def _level(gap: float) -> str:
    return {1: "por encima de", -1: "por debajo de", 0: "al nivel de"}[_sign(gap)]


def _price_claim(nominal: float, real: float, span: str) -> str:
    """Dónde está el precio frente a su máximo anterior, en euros corrientes y descontada la inflación."""
    signs = (_sign(nominal), _sign(real))
    if signs == (1, -1):
        return f"El precio de compra supera su máximo de {span}, pero no si se descuenta la inflación."
    if signs == (1, 1):
        return f"El precio de compra supera su máximo de {span}, también descontada la inflación."
    if signs == (-1, -1):
        return (f"El precio de compra no llega a su máximo de {span}, ni en euros corrientes ni descontada la "
                "inflación.")
    return (f"El precio de compra está {_level(nominal)} su máximo de {span} y, descontada la inflación, "
            f"{_level(real)} su máximo real.")


def price() -> Conclusion:
    """El IPV de España frente a su máximo de 2007–2013, nominal y real (SIT-01), y su subida en un año frente a la de
    la UE con el índice de Eurostat (SIT-05)."""
    f = _Figures()
    p01, p09 = loaders.load_p01(), loaders.load_p09()
    rows = rows_of(ind.real_price_index(p01, p09), nivel="nacional", codigo=NATIONAL, tipo_vivienda=ind.P01_GENERAL)
    rows = rows.set_index("periodo").loc[sorted(rows["periodo"], key=ind.period_number)]
    span = _span(situacion.PEAK)
    peaks = {kind: ind.extreme(rows[kind], *situacion.PEAK) for kind in ("nominal", "real")}
    lasts = {kind: ind.last_point(rows[kind]) for kind in ("nominal", "real")}
    gaps = {kind: ind.change(lasts[kind].value, peaks[kind].value) for kind in peaks}
    when_real = ("" if lasts["real"].period == lasts["nominal"].period else
                 f" (último dato: {period_text(lasts['real'].period)})")
    text = (f"En el {f('SIT-01', period_text(lasts['nominal'].period))}, el precio de la vivienda "
            f"{f('SIT-01', versus_peak(gaps['nominal']))} de {span} ({period_text(peaks['nominal'].period)}); "
            f"descontada la inflación{when_real}, {f('SIT-01', versus_peak(gaps['real']))} real "
            f"({period_text(peaks['real'].period)}).")
    ine_rates = _ine_rates()
    ine = ind.last_point(ine_rates)
    f("SIT-01", percent(abs(ine.value)))
    p06 = loaders.load_p06()
    europe = {code: ind.series_of(p06, codigo=code) for code in (SPAIN_CODE, EU)}
    ends = {code: ind.last_point(values) for code, values in europe.items()}
    rates = {code: float(ind.annual_change(values)[ends[code].period]) for code, values in europe.items()}
    for code in europe:
        f("SIT-05", percent(abs(rates[code])))
    places = {SPAIN_CODE: "en España", EU: "en la UE"}
    when = "" if ends[SPAIN_CODE].period == ine.period else f" (hasta el {period_text(ends[SPAIN_CODE].period)})"
    if ends[SPAIN_CODE].period != ends[EU].period:  # cada uno, hasta su último trimestre
        when = ""
        places = {code: f"{place} (hasta el {period_text(ends[code].period)})" for code, place in places.items()}
    text += (f" En el último año (hasta el {period_text(ine.period)}), según el INE, el precio {rise(ine.value)}; con "
             f"el índice de Eurostat{when}, que permite comparar países, "
             f"{rates_text([(rates[code], place) for code, place in places.items()])}.")
    limits = "Es la media de España: el nivel y la subida cambian de una provincia a otra (SIT-03)."
    same = ine_rates.get(ends[SPAIN_CODE].period)  # la del INE en el último trimestre de Eurostat, como en SIT-05
    if same is not None and not pd.isna(same) and round(same, 1) != round(rates[SPAIN_CODE], 1):
        limits += (" Para España, la variación en un año con el índice de Eurostat no coincide con la que publica el "
                   "INE: el índice de Eurostat, de base 2015, no es del todo proporcional al del INE, de base 2025 "
                   "(SIT-05).")
    p01_rows = rows_of(p01, nivel="nacional", codigo=NATIONAL, tipo_vivienda=ind.P01_GENERAL)
    p01_rows = p01_rows[p01_rows["medida"].isin([ind.P01_INDEX, ind.P01_ANNUAL])]
    p09_rows = rows_of(p09, nivel="nacional", codigo=NATIONAL, medida=ind.P09_INDEX)
    return Conclusion(
        key="precio",
        topic="El precio de compra",
        claim=_price_claim(gaps["nominal"], gaps["real"], span),
        evidence=text,
        kinds=("dato",),
        charts=("SIT-01", "SIT-03", "SIT-05"),
        limits=limits,
        note=loaders.source_note("P01", "P09", "P06", treated=True, links=True,
                                 tables={"P01": tables_of(p01_rows), "P09": tables_of(p09_rows)}),
        figures=tuple(f.items),
    )


# --- 2. Comprar frente a la renta (SIT-13 y CAU-17) ---------------------------------------------

def _price_income_claim(price_change: float, income_change: float, base: str) -> str:
    """El precio frente a la renta desde `base`: "ha subido más que la renta"; sin dos subidas, las dos tasas."""
    if _sign(price_change) > 0 and _sign(income_change) > 0:
        word = {1: "más", -1: "menos", 0: "lo mismo"}[_sign(price_change - income_change)]
        return f"Desde {base}, el precio de la vivienda ha subido {word} que la renta"
    rates = rates_text([(price_change, "el precio de la vivienda"), (income_change, "la renta")], verbs=PERFECT)
    return f"Desde {base} {rates}"


def _years_claim(change: float, versus_peak_gap: float, span: str) -> str:
    """Los años de renta frente a hace un año y frente al máximo anterior, con el decimal de las cifras del texto."""
    year_word = {1: "más", -1: "menos", 0: "los mismos"}[_sign(change)]
    peak_word = {1: "más", -1: "menos", 0: "lo mismo"}[_sign(versus_peak_gap)]
    joiner = ", aunque" if {year_word, peak_word} == {"más", "menos"} else " y"
    return f"comprar cuesta {year_word} años de renta que hace un año{joiner} {peak_word} que en el máximo de {span}"


def _access_limits(table: pd.DataFrame, base: str, end: str) -> str:
    """Lo que no prueba la conclusión 2. Con las cifras de CAU-17: el precio frente a la renta desde el primer año del
    IPV, porque el año de partida cambia la comparación, y el corte de los hogares de la EPA entre `base` y `end`."""
    text = ("El indicador del Banco de España usa el precio medio de una vivienda libre y la renta del hogar mediano: "
            "no mide el esfuerzo de quien compra su primera vivienda ni el de cada ciudad, y el esfuerzo cambia con el "
            "tipo de interés.")
    first, both = table["ipv"].first_valid_index(), table.dropna(subset=["ipv", "rdb_hogar"]).index
    if first is not None and first in both and first != base and int(both[-1]) > int(first):
        last = both[-1]
        since = rates_text([(ind.change(table.loc[last, column], table.loc[first, column]), name) for column, name
                            in (("ipv", "el precio"), ("rdb_hogar", "la renta disponible bruta por hogar"))], verbs=PAST)
        text += f" El año de partida cambia la comparación: entre {first}, el primer año del IPV, y {last} {since}"
        low = ind.extreme(table["ipv"].dropna(), highest=False)
        fall = ind.change(low.value, table.loc[first, "ipv"])
        if low.period not in (first, last) and round(fall, 1) < 0:
            text += f"; de {first} a {low.period}, el precio bajó un {percent(-fall)}"
        text += " (CAU-17)."
    drop, new = epa_break(), ind.EPA_NEW_BASE
    if drop is not None and int(base) < new <= int(end):
        text += (f" Los hogares de la EPA bajan un {percent(drop[1])} del 4T {new - 1} al 1T {new}, cuando la EPA pasa "
                 f"a usar la población del Censo 2021: desde {new}, la renta por hogar sale más alta, en torno a esa "
                 "proporción, que con la base anterior (CAU-17).")
    return text + " Comparar el precio con la renta no explica por qué cambia el precio."


def access() -> Conclusion:
    """Los años de renta que cuesta una vivienda (R01, SIT-13) y el precio frente a la renta por hogar desde 2015
    (CAU-17)."""
    f = _Figures()
    r01 = loaders.load_r01()
    years, effort = (ind.series_of(r01, medida=measure) for measure in (acceso.R01_YEARS, acceso.R01_EFFORT))
    last = ind.last_point(years)
    before = _year_before(last.period)
    if before not in years.dropna().index:
        raise ValueError(f"R01 sin el {before}")
    peak = ind.extreme(years, *acceso.PEAK)
    last_effort, peak_effort = ind.last_point(effort), ind.extreme(effort, *acceso.PEAK)
    span = _span(acceso.PEAK)
    base = precio_renta.BASE
    table = ind.price_and_incomes(loaders.load_p02(), loaders.load_r02(), loaders.load_d02(), loaders.load_r03(),
                                  loaders.load_r05(), base=base).set_index("periodo")
    end = table.dropna(subset=["ipv_100", "rdb_hogar_100"]).index[-1]
    price_change = ind.change(table.loc[end, "ipv"], table.loc[base, "ipv"])
    income_change = ind.change(table.loc[end, "rdb_hogar"], table.loc[base, "rdb_hogar"])
    effort_when = "" if last_effort.period == last.period else f" en el {period_text(last_effort.period)}"
    since = rates_text([(price_change, "el precio de la vivienda (IPV)"),
                        (income_change, "la renta disponible bruta por hogar")], verbs=PAST)
    text = (f"En el {f('SIT-13', period_text(last.period))}, una vivienda cuesta "
            f"{f('SIT-13', number(last.value, 1))} años de la renta bruta del hogar mediano, frente a "
            f"{f('SIT-13', number(years[before], 1))} un año antes y {f('SIT-13', number(peak.value, 1))} en el "
            f"{period_text(peak.period)}, el máximo de {span}. Las cuotas del primer año de la hipoteca se llevarían"
            f"{effort_when} el {f('SIT-13', percent(last_effort.value))} de su renta disponible, frente al "
            f"{f('SIT-13', percent(peak_effort.value))} del {period_text(peak_effort.period)}. Entre {base} y {end} "
            f"{f('CAU-17', since)}.")
    shown = {name: round(value, 1) for name, value in (("last", last.value), ("before", years[before]),
                                                         ("peak", peak.value))}  # como se escriben
    claim = (f"{_price_income_claim(price_change, income_change, base)}, y "
             f"{_years_claim(shown['last'] - shown['before'], shown['last'] - shown['peak'], span)}.")
    p02 = rows_of(loaders.load_p02(), nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P02_MEAN)
    r02 = rows_of(loaders.load_r02(), nivel="nacional", ajuste=ind.R02_RAW, medida=ind.R02_LEVEL)
    d02 = rows_of(loaders.load_d02(), nivel="nacional", personas_hogar=ind.D02_TOTAL)
    return Conclusion(
        key="acceso",
        topic="Comprar frente a la renta",
        claim=claim,
        evidence=text,
        kinds=("dato", "cruce"),
        charts=("SIT-13", "CAU-17"),
        limits=_access_limits(table, base, end),
        note=loaders.source_note("R01", "P02", "R02", "D02", treated=True, links=True, tables={
            "P02": tables_of(p02), "R02": tables_of(r02),
            "D02": tables_of(d02[d02["periodo"].str[:4].isin([base, end])])}),
        figures=tuple(f.items),
    )


# --- 3. El alquiler (SIT-08, SIT-09, SIT-14 y SIT-15) -------------------------------------------

def rent() -> Conclusion:
    """El % de hogares de alquiler a precio de mercado (R06, SIT-14), la sobrecarga de sus inquilinos frente a la UE
    (R08, SIT-15) y la subida del alquiler de los contratos nuevos y de los que ya existían (A01, SIT-08)."""
    f = _Figures()
    r06 = rows_of(loaders.load_r06(), nivel="nacional", sexo="Ambos sexos", tabla=acceso.R06_TABLE)
    shares = ind.series_of(rows_of(r06, edad="Total", regimen=acceso.MARKET)).dropna()
    young = ind.series_of(rows_of(r06, edad=acceso.YOUNG, regimen=acceso.MARKET)).dropna()
    first, last = shares.index[0], shares.index[-1]
    r08 = loaders.load_r08()
    r08 = r08[r08["codigo"].isin([SPAIN_CODE, EU]) & r08["tenencia"].isin([acceso.TOTAL, acceso.MARKET_TENANTS])]

    def burden(code: str, tenure: str) -> pd.Series:
        return ind.series_of(rows_of(r08, codigo=code, tenencia=tenure)).dropna()

    tenants = {code: burden(code, acceso.MARKET_TENANTS) for code in (SPAIN_CODE, EU)}
    everyone = {code: burden(code, acceso.TOTAL) for code in (SPAIN_CODE, EU)}
    tenants_year, everyone_year = ind.last_common(*tenants.values()), ind.last_common(*everyone.values())
    rents = ind.rent_versus_purchase(loaders.load_a01(), loaders.load_p02(), alquiler.BASE)
    rents = rents[rents["codigo"] == NATIONAL].dropna(subset=["var_nuevos", "var_existentes"]).set_index("periodo")
    rent_year = max(rents.index, key=ind.period_number)
    share_word = {1: "ha ganado peso", -1: "ha perdido peso", 0: "pesa lo mismo"}[_sign(shares[last] - shares[first])]
    since = f"que en {first}" if share_word == "pesa lo mismo" else f"desde {first}"
    burden_word = {1: "más", -1: "menos", 0: "igual de"}[
        _sign(tenants[SPAIN_CODE][tenants_year] - tenants[EU][tenants_year])]
    claim = (f"El alquiler a precio de mercado {share_word} entre los hogares de España {since}, y entre sus "
             f"inquilinos dedicar más del 40 % de la renta a la vivienda es {burden_word} frecuente que en la UE.")
    text = (f"En {f('SIT-14', last)}, el {f('SIT-14', percent(shares[last]))} de los hogares de España vive de "
            f"alquiler a precio de mercado, frente al {f('SIT-14', percent(shares[first]))} en {first}")
    if last in young.index:
        text += f"; entre los hogares con persona de referencia de 16 a 29 años, el {f('SIT-14', percent(young[last]))}"
    lead = "Entre" if tenants_year == last else f"En {tenants_year}, entre"
    everyone_when = "" if everyone_year == tenants_year else f" en {everyone_year}"
    contracts = rates_text([(rents.loc[rent_year, "var_nuevos"], "en los contratos nuevos"),
                            (rents.loc[rent_year, "var_existentes"], "en los que ya existían")], "en un año")
    text += (f". {lead} las personas que viven de alquiler a precio de mercado, el "
             f"{f('SIT-15', percent(tenants[SPAIN_CODE][tenants_year]))} está en hogares que dedican a la vivienda más "
             f"del 40 % de su renta disponible (UE: {f('SIT-15', percent(tenants[EU][tenants_year]))}); en toda la "
             f"población, el {f('SIT-15', percent(everyone[SPAIN_CODE][everyone_year]))}{everyone_when} (UE: "
             f"{f('SIT-15', percent(everyone[EU][everyone_year]))}). En {f('SIT-08', rent_year)}, el alquiler "
             f"{f('SIT-08', contracts)}.")
    a05 = rows_of(loaders.load_a05(), nivel="nacional", medida=ind.ANNUAL)
    p09 = rows_of(loaders.load_p09(), nivel="nacional", medida=ind.ANNUAL, tabla=alquiler.CPI_TABLE)
    paid, general = ind.last_point(ind.series_of(a05)), ind.series_of(p09)
    tenants_paid = "el alquiler que pagan todos los inquilinos"
    f("SIT-09", percent(abs(paid.value)))
    p09 = p09[p09["periodo"] == paid.period]
    if not p09.empty:  # como SIT-09: el alquiler y el IPC general del mismo mes
        f("SIT-09", percent(abs(general[paid.period])))
        rates = rates_text([(paid.value, tenants_paid), (general[paid.period], "el IPC general")])
        text += f" En {f('SIT-09', period_text(paid.period))}, en un año, {rates}."
    else:
        text += (f" En {f('SIT-09', period_text(paid.period))}, {tenants_paid} {rise(paid.value)} en un año, "
                 "según el IPC.")
    a01 = loaders.load_a01()
    a01 = a01[(a01["nivel"] == "nacional") & (a01["desglose"] == ind.IPVA_CONTRACT) & (a01["medida"] == ind.ANNUAL)]
    return Conclusion(
        key="alquiler",
        topic="El alquiler",
        claim=claim,
        evidence=text,
        kinds=("dato",),
        charts=("SIT-14", "SIT-15", "SIT-08", "SIT-09"),
        limits=("La Encuesta de Condiciones de Vida del INE y la EU-SILC de Eurostat son encuestas, con su margen de "
                "error, y la sobrecarga cuenta personas, no hogares. El índice de los contratos nuevos (SIT-08) es una "
                f"estadística experimental del INE, anual, que llega a {rent_year}; el IPC del alquiler (SIT-09) mide "
                "todos los contratos y cambia despacio. Vivir de alquiler depende también de la edad, de la movilidad "
                "y de la renta, no solo del precio de compra."),
        note=loaders.source_note("R06", "R08", "A01", "A05", *(["P09"] if not p09.empty else []), links=True,
                                 tables={"R06": tables_of(r06), "R08": tables_of(r08), "A01": tables_of(a01),
                                         "A05": tables_of(a05), "P09": tables_of(p09)}),
        figures=tuple(f.items),
    )


# --- 4. Los jóvenes (SIT-17, SIT-19 y SIT-20) ---------------------------------------------------

def _years_later(gap: float) -> str:
    """"3,9 años más tarde que" / "0,5 años antes que" / "a la misma edad que"."""
    if _sign(gap) > 0:
        return f"{number(gap, 1)} años más tarde que"
    if _sign(gap) < 0:
        return f"{number(-gap, 1)} años antes que"
    return "a la misma edad que"


def youth() -> Conclusion:
    """La edad a la que los jóvenes dejan el hogar de sus padres (D06, SIT-17), el % de 25 a 29 años que vive con
    ellos (D07, SIT-19), los dos frente a la UE, y el hacinamiento (R09, SIT-20)."""
    f = _Figures()
    places = (SPAIN_CODE, EU)
    ages = {code: ind.series_of(rows_of(loaders.load_d06(), codigo=code)).dropna() for code in places}
    group = consecuencias.SIT_19_DEFAULT
    parents = {code: ind.series_of(rows_of(loaders.load_d07(), codigo=code, edad=group)).dropna() for code in places}
    crowded = {code: ind.series_of(rows_of(loaders.load_r09(), codigo=code, edad="Total",
                                           umbral_pobreza="Total")).dropna() for code in places}
    year = ind.last_common(*ages.values())
    gap = ages[SPAIN_CODE][year] - ages[EU][year]
    common = ind.last_common(*parents.values())
    first = min(parents[SPAIN_CODE].index.intersection(parents[EU].index), key=ind.period_number)
    crowd_year = ind.last_common(*crowded.values())
    crowd_gap = crowded[SPAIN_CODE][crowd_year] - crowded[EU][crowd_year]
    crowd_word = {1: "mayor", -1: "menor", 0: "el mismo"}[_sign(crowd_gap)]
    contrast = _sign(gap) * _sign(crowd_gap) < 0  # más tarde y menos hacinamiento, o al revés
    lead = "El" if common == year else f"En {common}, el"
    text = (f"En {f('SIT-17', year)}, se van a los {f('SIT-17', number(ages[SPAIN_CODE][year], 1))} años de media "
            f"en España y a los {f('SIT-17', number(ages[EU][year], 1))} en la UE. {lead} "
            f"{f('SIT-19', percent(parents[SPAIN_CODE][common]))} de las personas {group.lower()} vive con sus padres, "
            f"frente al {f('SIT-19', percent(parents[EU][common]))} en la UE; en {first}, primer año con dato de la "
            f"UE, eran el {f('SIT-19', percent(parents[SPAIN_CODE][first]))} en España. El hacinamiento"
            f"{', en cambio,' if contrast else ''} es {crowd_word} que en la UE: en {crowd_year}, el "
            f"{f('SIT-20', percent(crowded[SPAIN_CODE][crowd_year]))} de la población de España vive en una vivienda "
            f"hacinada, frente al {f('SIT-20', percent(crowded[EU][crowd_year]))} de la UE.")
    return Conclusion(
        key="jovenes",
        topic="Los jóvenes",
        claim=f"Los jóvenes de España dejan el hogar de sus padres {f('SIT-17', _years_later(gap))} en la UE.",
        evidence=text,
        kinds=("dato",),
        charts=("SIT-17", "SIT-19", "SIT-20"),
        limits=("La edad de emancipación depende también del empleo, de los salarios, de los estudios y de las "
                "costumbres: estos datos no separan el efecto de la vivienda. Eurostat cuenta como si vivieran con sus "
                "padres a algunas personas que estudian o trabajan fuera de casa (SIT-19)."),
        note=loaders.source_note("D06", "D07", "R09", links=True),
        figures=tuple(f.items),
    )


# --- 5. Hogares y viviendas (CAU-01 a CAU-04) ---------------------------------------------------

def _gap_claim(gap: float, r: float) -> str:
    """La brecha acumulada desde 2021 y cómo va unida, por provincia, a la subida del valor tasado (CAU-03)."""
    first = {1: "se forman más hogares de los que se terminan viviendas",
             -1: "se terminan más viviendas de las que se forman hogares",
             0: "se forman tantos hogares como viviendas se terminan"}[_sign(gap, 0)]
    if r >= 0.1:  # los mismos límites que el subtítulo de CAU-03
        second = "y el valor tasado tiende a subir más en las provincias donde la brecha es mayor"
    elif r <= -0.1:
        second = "y el valor tasado tiende a subir menos en las provincias donde la brecha es mayor"
    else:
        second = "pero la subida del valor tasado apenas va unida a la brecha de cada provincia"
    return f"Desde {ind.GAP_FIRST} {first}, {second}."


def supply() -> Conclusion:
    """Hogares nuevos frente a viviendas terminadas (CAU-01), la brecha acumulada desde 2021 (CAU-02), el saldo
    migratorio (CAU-04) y la correlación por provincia entre la brecha y el valor tasado (CAU-03). Desde T15a, con el
    intervalo de confianza de la correlación y, en los límites, lo que daría otro año de partida y el p de la prueba de
    permutación de CAU-03 (revisión exhaustiva del 2026-11-05, E2 y E3)."""
    f = _Figures()
    d01, o03 = loaders.load_d01(), loaders.load_o03()
    growth = ind.household_growth(d01, loaders.load_d02(), demanda_oferta.CAU_01_FIRST)
    annual, _ = ind.built_homes(o03)
    growth = growth.assign(terminadas=growth["periodo"].map(annual)).dropna(subset=["terminadas"])
    last = growth.iloc[-1]
    ratio = last["hogares"] / last["terminadas"]
    gap = ind.housing_gap(d01, o03, ind.GAP_FIRST)
    complete = gap[gap["completo"]]
    end = complete.iloc[-1]
    changes = ind.population_changes(loaders.load_d03())
    migration = ind.migration_balance(loaders.load_d05()).set_index("periodo")
    years = [year for year in migration.index if year in changes.index]
    increase, balance = changes[years].sum(), migration.loc[years, "total"].sum()
    provinces = ind.provincial_gap(d01, o03, loaders.load_p03(), *demanda_oferta.PROVINCE_YEARS)
    fit = ind.linear_fit(provinces["brecha_1000"], provinces["variacion"])
    p = ind.permutation_p_value(provinces["brecha_1000"], provinces["variacion"])  # como CAU-03 (E3)
    totals = demanda_oferta.start_years()  # la brecha según el año de partida, como CAU-02 (E2)
    strength = next(word for limit, word in demanda_oferta.STRENGTH if abs(fit.r) < limit)
    noun = "hogar nuevo" if round(ratio, 1) == 1 else "hogares nuevos"
    last_year_text = (f"En {last['periodo']}, los hogares aumentaron en {number(last['hogares'])} y se terminaron "
                      f"{number(last['terminadas'])} viviendas: {number(ratio, 1)} {noun} por cada vivienda terminada.")
    text = (f"{f('CAU-01', last_year_text)} Del {_day(ind.GAP_FIRST)} al {period_text(end['fin'])}, la {GAP_NAME} "
            f"suma {f('CAU-02', number(end['acumulada']))}")  # la primera frase es la de CAU-01: va anotada entera
    bank_first, bank_last = demanda_oferta.BDE_GAP_YEARS
    if bank_last in complete["periodo"].tolist():
        text += (f"; el Banco de España calcula unas {f('CAU-02', number(demanda_oferta.BDE_GAP))} para "
                 f"{bank_first}–{bank_last} (Informe Anual 2025, p. 157)")
    than = (", más que todo el aumento" if balance > increase else  # como CAU-04
            f", el {percent(balance / increase * 100)} del aumento" if increase > 0 else "")
    first_year, last_year = demanda_oferta.PROVINCE_YEARS
    text += (f". De {years[0]} a {years[-1]}, la población {'aumentó' if increase > 0 else 'cambió'} en "
             f"{f('CAU-04', number(increase))} personas y el saldo migratorio exterior sumó "
             f"{f('CAU-04', number(balance))}{than}. ")
    # las cifras cortas ("50", "1.000"), con su contexto: sueltas, cualquier subtítulo las tendría
    where = f"De {first_year} a {last_year}, en las {number(fit.n)} provincias con datos"
    unit, r = f"por cada {number(1000)}", f"{strength} ({number(fit.r, 2)})"
    margin = demanda_oferta.margin_text(fit)  # el intervalo de confianza del 95 %, como en CAU-03
    text += (f"{f('CAU-03', where)}, la correlación entre la brecha {f('CAU-03', unit)} hogares y la subida del valor "
             f"tasado es {f('CAU-03', r)}{f('CAU-03', margin) if margin else ''}.")
    reuse, share = demanda_oferta.BDE_REUSE
    span = demanda_oferta.start_range(totals)
    start = (f", y la cifra depende del año de partida: con los hogares de la EPA antes de {ind.GAP_FIRST}, la "
             f"brecha hasta el {period_text(end['fin'])} iría {span} (CAU-02)" if span else "")
    chance = (f"La correlación entre provincias podría ser casualidad ({demanda_oferta.p_text(p)} en una prueba de "
              "permutación), y aunque no lo fuera, no probaría" if demanda_oferta.by_chance(p) else
              f"Que la correlación entre provincias difícilmente sea casualidad ({demanda_oferta.p_text(p)} en una "
              "prueba de permutación) no prueba")
    d01_rows = d01[(d01["tamano_hogar"] == ind.D01_TOTAL) & d01["nivel"].isin(["nacional", "provincia"])]
    national_years = {*complete["periodo"], last["periodo"], *totals.index}  # años completos: sin los meses
    province_years = [str(y) for y in range(int(first_year), int(last_year) + 1)]
    o03_rows = o03[((o03["nivel"] == "nacional") & o03["periodo"].isin(national_years))
                   | ((o03["nivel"] == "provincia") & o03["periodo"].isin(province_years))]
    p03 = loaders.load_p03()
    p03_rows = p03[(p03["nivel"] == "provincia") & (p03["regimen"] == ind.P03_FREE)
                   & (p03["antiguedad"] == ind.P03_ALL_AGES) & p03["periodo"].str[:4].isin([first_year, last_year])]
    d03 = rows_of(loaders.load_d03(), nivel="nacional", sexo=ind.D03_TOTAL)
    d05 = rows_of(loaders.load_d05(), nivel="nacional")
    return Conclusion(
        key="hogares",
        topic="Hogares y viviendas",
        claim=_gap_claim(end["acumulada"], fit.r),
        evidence=text,
        kinds=("cruce",),
        charts=("CAU-01", "CAU-02", "CAU-03", "CAU-04"),
        limits=(f"La brecha no es un número de viviendas que faltan. El Banco de España la llama déficit (Informe "
                f"Anual 2025, p. 157), y parte de los hogares nuevos ocupa viviendas ya construidas: según el mismo "
                f"informe, de 2021 a 2025 el parque en uso residencial creció en {number(reuse, 1)} millones de "
                f"viviendas, y al menos el {percent(share, 0)} eran viviendas que ya existían con otros usos (p. 153). "
                f"El cálculo empieza el {_day(ind.GAP_FIRST)} sin brecha{start}. {chance} que la brecha haga subir el "
                "precio: el turismo, la renta o las compras de no residentes también cambian de una provincia a otra. "
                "El saldo migratorio cuenta personas, no hogares."),
        note=loaders.source_note("D01", "D02", "O03", "D03", "D05", "P03", treated=True, links=True, tables={
            "D01": tables_of(d01_rows), "O03": tables_of(o03_rows), "D03": tables_of(d03), "D05": tables_of(d05),
            "P03": tables_of(p03_rows)}),
        figures=tuple(f.items),
    )


# --- 6. El crédito (CAU-14 a CAU-16) ------------------------------------------------------------

def _peak_years(*periods: str) -> str:
    """Los años de los máximos, para leer: "2006–2010" o "2008"."""
    years = sorted({period[:4] for period in periods})
    return years[0] if len(years) == 1 else f"{years[0]}–{years[-1]}"


_RECORDS = {"hipotecas": "las hipotecas inscritas en 12 meses", "por_100": "las hipotecas por cada compraventa",
            "saldo": "el crédito para vivienda frente al PIB"}  # para el caso, hoy lejano, de una cifra en su máximo


def _credit_claim(price_rate: float, records: list[str], peaks: str) -> str:
    """El precio en el último año frente al crédito: "La subida del precio coincide con menos crédito que en sus
    máximos de 2006–2010..."; si alguna cifra del crédito está en su máximo, cuáles."""
    if records:
        names = loaders.spanish_list([_RECORDS[name] for name in records])
        plural = len(records) > 1 or names.startswith("las ")
        return f"{names[0].upper()}{names[1:]} {'están' if plural else 'está'} en su máximo de la serie."
    lead = {1: "La subida del precio coincide con", -1: "La bajada del precio coincide con",
            0: "El precio apenas cambia, con"}[_sign(price_rate)]
    return (f"{lead} menos crédito que en sus máximos de {peaks}: se inscriben menos hipotecas, hay menos por cada compraventa y la "
            "deuda para vivienda pesa menos frente al PIB.")


def _credit_limits(price_rate: float, records: list[str]) -> str:
    """Lo que no prueba la conclusión 6, con las palabras de su frase (`_credit_claim`)."""
    others = ("el tipo de interés (CAU-14) y el importe de cada hipoteca (CAU-15) también cambian lo que un hogar "
              "puede pagar.")
    if records:
        text = f"{others[0].upper()}{others[1:]} Que el crédito llegue a su máximo no dice qué mueve el precio."
    else:
        move = {1: "la subida del precio coincida", -1: "la bajada del precio coincida",
                0: "el precio apenas cambie"}[_sign(price_rate)]
        text = (f"Menos crédito no quiere decir que la financiación no cuente: {others} Que {move} con menos crédito "
                "que entonces no dice qué mueve el precio.")
    return (f"{text} Las hipotecas por cada 100 compraventas no son el % de compras con hipoteca: el INE no publica "
            "para qué se pide cada hipoteca.")


def credit() -> Conclusion:
    """El precio en el último año (P01, SIT-01) frente a las hipotecas sobre viviendas en 12 meses y por cada 100
    compraventas (F04 y F01, CAU-15) y al saldo del crédito para vivienda en % del PIB (F08, CAU-16), cada uno frente
    a su máximo."""
    f = _Figures()
    price_rate = ind.last_point(_ine_rates())
    boom, _ = ind.mortgage_boom(loaders.load_f04(), loaders.load_f01(), loaders.load_p09())
    table = boom.set_index("periodo")
    sums, ratio = table["hipotecas"].dropna(), table["por_100"].dropna()
    stock = ind.national_series(loaders.load_f08(), "T", medida=financiacion.CREDIT_LINES["saldo"].measure)
    stock = stock.astype(float).dropna()
    points = {name: (ind.last_point(values), ind.extreme(values))
              for name, values in (("hipotecas", sums), ("por_100", ratio), ("saldo", stock))}
    (last, peak), (last_ratio, peak_ratio), (last_stock, peak_stock) = points.values()
    records = [name for name, (now, top) in points.items() if now.period == top.period]
    claim = _credit_claim(price_rate.value, records, _peak_years(peak.period, peak_ratio.period, peak_stock.period))
    text = (f"En el último año (hasta el {f('SIT-01', period_text(price_rate.period))}), el precio de la vivienda "
            f"{rise(price_rate.value)}, según el INE. En los 12 meses hasta {f('CAU-15', period_text(last.period))} se "
            f"inscribieron {f('CAU-15', number(last.value))} hipotecas sobre viviendas")
    f("SIT-01", percent(abs(price_rate.value)))
    year_ago = ind.annual_change(sums).get(last.period)
    parts = [] if year_ago is None or pd.isna(year_ago) else [f"{f('CAU-15', more_less(year_ago))} un año antes"]
    if last.period != peak.period:
        parts.append(f"{f('CAU-15', more_less(ind.change(last.value, peak.value)))} en los 12 meses hasta "
                     f"{period_text(peak.period)}, el máximo")
    text += ", " + " y ".join(parts) if parts else ""
    text += ", el máximo de la serie" if last.period == peak.period else ""
    text += (f". Por cada 100 compraventas de viviendas registradas hubo {f('CAU-15', number(last_ratio.value, 1))} "
             f"hipotecas")
    text += (", el máximo de la serie" if last_ratio.period == peak_ratio.period else
             f", frente a {f('CAU-15', number(peak_ratio.value, 1))} en los 12 meses hasta "
             f"{period_text(peak_ratio.period)}")
    text += (f". En el {f('CAU-16', period_text(last_stock.period))}, el saldo del crédito a los hogares para comprar "
             f"vivienda equivale al {f('CAU-16', percent(last_stock.value))} del PIB")
    text += (", el máximo de la serie." if last_stock.period == peak_stock.period else
             f", frente al {f('CAU-16', percent(peak_stock.value))} del {period_text(peak_stock.period)}.")
    p01 = rows_of(loaders.load_p01(), nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_ANNUAL)
    f04 = rows_of(loaders.load_f04(), nivel="nacional", naturaleza=ind.F_HOMES)
    f01 = rows_of(loaders.load_f01(), nivel="nacional", regimen_estado=ind.F01_ALL)
    return Conclusion(
        key="credito",
        topic="El crédito",
        claim=claim,
        evidence=text,
        kinds=("dato", "cruce"),  # el precio frente al crédito, y las hipotecas frente a las compraventas
        charts=("CAU-15", "CAU-16", "CAU-14", "SIT-01"),
        limits=_credit_limits(price_rate.value, records),
        note=loaders.source_note("P01", "F04", "F01", "F08", treated=True, links=True, tables={
            "P01": tables_of(p01), "F04": tables_of(f04), "F01": tables_of(f01[f01["frecuencia"] == "M"])}),
        figures=tuple(f.items),
    )


# --- 7. Hasta 2041 (PRO-02 a PRO-04 y PRO-09) ---------------------------------------------------

def _course(path: pd.Series) -> str:
    """Lo que haría la brecha hasta el último 1 de enero de la senda, como lo cuenta PRO-03, por años: "crecería hasta
    2038 y seguiría abierta en 2041" (el máximo, el 1 de enero de 2038). Lee la forma de la senda por el signo de cada
    año, en viviendas: sube, baja, sube y baja, o baja y sube."""
    closed = esc.closing_year(path)
    end = str(path.index[-1])
    if closed is not None:  # `closing_year` da el primer año también si la brecha se cierra durante ese año
        return "ya estaría cerrada" if path.iloc[0] <= 0 else f"se cerraría durante {closed}"
    moves = [sign for sign in (_sign(step, 0) for step in path.diff().dropna()) if sign]
    turns = sum(before != after for before, after in zip(moves, moves[1:]))
    if not moves:
        return f"se quedaría igual hasta {end}"
    if turns == 0:
        return (f"seguiría creciendo hasta {end}" if moves[0] > 0 else
                f"bajaría desde el principio y seguiría abierta en {end}")
    if turns == 1:
        return (f"crecería hasta {path.idxmax()} y seguiría abierta en {end}" if moves[0] > 0 else
                f"bajaría hasta {path.idxmin()} y volvería a crecer hasta {end}")
    return f"subiría y bajaría, y seguiría abierta en {end}"


def _outlook_claim(path: pd.Series, fewer: bool, span: str) -> str:
    """Qué haría la brecha con los hogares que proyecta el INE si se terminaran al año tantas viviendas como en
    `span` (PRO-03). "Aunque" solo si, con menos hogares nuevos, la brecha crece algún año y no se cierra: que baje o
    se cierre es lo esperable, no un contraste (aprobado por el usuario, 2026-10-20)."""
    grows = any(_sign(step, 0) > 0 for step in path.diff().dropna())
    if fewer and grows and esc.closing_year(path) is None:
        lead = (f"Aunque el INE proyecta menos hogares nuevos que en {span}, si se terminaran al año tantas viviendas "
                "como entonces")
    elif fewer:
        lead = (f"Con menos hogares nuevos que en {span}, como proyecta el INE, y tantas viviendas terminadas al año "
                "como entonces")
    else:
        lead = f"Con los hogares nuevos que proyecta el INE y tantas viviendas terminadas al año como en {span}"
    return f"{lead}, la brecha {_course(path)}."


def _closing(path: pd.Series) -> str | None:
    """"se cerraría durante 2037", "ya estaría cerrada" o, si la brecha no llega a cero en la senda, None."""
    closed = esc.closing_year(path)
    if closed is None:
        return None
    return "ya estaría cerrada" if path.iloc[0] <= 0 else f"se cerraría durante {closed}"


def _from_permits(f: _Figures, defaults: hogares_brecha.PermitsDefaults, built: float, start: str, span: str) -> str:
    """El escenario de los visados (PRO-09, con sus valores por defecto): las viviendas que se terminarían al año,
    frente a las `built` al año de `span`. `start` es el primer año del escenario."""
    yearly = defaults.share / 100 * defaults.permits  # como el subtítulo de PRO-09
    after = f"{hogares_brecha.years_text(defaults.lag)} después" if defaults.lag else "el mismo año"
    since = f" desde {int(start) + defaults.lag}" if defaults.lag else ""
    return (f"Si cada año se visaran {f('PRO-09', number(defaults.permits))} viviendas de obra nueva, como en "
            f"{defaults.year}, y el {f('PRO-09', percent(defaults.share, 0))} se terminara {after}, se terminarían "
            f"{f('PRO-09', number(yearly))} al año{since}, {f('PRO-09', more_less(yearly / built * 100 - 100))} en "
            f"{span}.")


def _permits_gap(f: _Figures, permits: tuple[pd.Series, pd.Series], fixed: tuple[pd.Series, pd.Series],
                 span: str) -> str:
    """Lo que haría la brecha con las viviendas de los visados (PRO-09) frente a la de la construcción fija de `span`
    (PRO-03). `permits` y `fixed` llevan la brecha con las dos sendas de hogares: la proyección del INE y el ritmo de
    `span`. La construcción es la misma con las dos sendas, así que la diferencia entre los dos escenarios también."""
    ine, pace = "con la proyección del INE", f"con el ritmo de {span}"
    end = str(permits[0].index[-1])
    closing = [_closing(path) for path in permits]
    if closing[0] is None and closing[1] is None:
        size = {-1: "menor", 1: "mayor", 0: "igual"}[_sign(permits[0][end] - fixed[0][end], 0)]
        still = "tampoco se cerraría" if all(_closing(path) is None for path in fixed) else "no se cerraría"
        return (f"Con esas viviendas, la brecha del {_day(end)} sería de {f('PRO-09', number(permits[0][end]))} {ine} "
                f"y de {f('PRO-09', number(permits[1][end]))} {pace}: {size} que con la construcción de {span}, "
                f"{'pero' if size == 'menor' else 'y'} {still}.")
    if None not in closing:
        if closing[0] == closing[1]:
            return f"Con esas viviendas, la brecha {closing[0]} con las dos sendas de hogares."
        return f"Con esas viviendas, la brecha {closing[0]} {ine} y {closing[1]} {pace}."
    shut, opened = (0, 1) if closing[0] is not None else (1, 0)
    words = (ine, pace)
    return (f"Con esas viviendas, la brecha {closing[shut]} {words[shut]}; {words[opened]}, sería de "
            f"{f('PRO-09', number(permits[opened][end]))} el {_day(end)}.")


def outlook() -> Conclusion:
    """Los escenarios de 7.2 con la construcción por defecto: hogares nuevos del INE (PRO-02), brecha hasta 2041
    (PRO-03) y viviendas al año para cerrarla en 2041 (PRO-04). Y el de 7.4, con las viviendas que saldrían de los
    visados del último año (PRO-09): la construcción fija no es el único escenario de la app (revisión del
    2026-11-09, X4)."""
    f = _Figures()
    d01, y01, o03, o05 = loaders.load_d01(), loaders.load_y01(), loaders.load_o03(), loaders.load_o05()
    inputs = ind.gap_inputs(d01, y01, o03)
    built, recent = inputs.built, float(inputs.path_b.iloc[0])
    span = f"{inputs.recent[0]}–{inputs.recent[1]}"
    path_a = esc.gap_path(inputs.initial, inputs.path_a, built)
    path_b = esc.gap_path(inputs.initial, inputs.path_b, built)
    end = str(path_a.index[-1])
    need_a = float(esc.needed_construction(inputs.initial, inputs.path_a)[end])
    need_b = float(esc.needed_construction(inputs.initial, inputs.path_b)[end])
    spans = hogares_brecha.SPANS
    years = list(inputs.path_a.index)
    tramos = [(years[i], years[min(i + spans, len(years)) - 1], float(inputs.path_a.iloc[i:i + spans].mean()))
              for i in range(0, len(years), spans)]  # como PRO-02: tramos de cinco años
    (a_first, a_last, a_mean), (z_first, z_last, z_mean) = tramos[0], tramos[-1]
    text = (f"En {span} los hogares aumentaron en {f('PRO-02', number(recent))} al año de media; el INE proyecta "
            f"{f('PRO-02', number(a_mean))} al año en {a_first}–{a_last}")
    if len(tramos) > 1:
        text += f" y {f('PRO-02', number(z_mean))} en {z_first}–{z_last}"
    text += (f". Con {f('PRO-03', number(built))} viviendas terminadas al año, la media de {span}, la brecha pasaría "
             f"de {f('PRO-03', number(inputs.initial))} el {_day(inputs.start)} a {f('PRO-03', number(path_a[end]))} "
             f"el {_day(end)} con la proyección del INE, y a {f('PRO-03', number(path_b[end]))} si los hogares "
             f"siguieran aumentando al ritmo de {span}.")
    top = str(path_a.idxmax())
    if top not in (path_a.index[0], end) and esc.closing_year(path_a) is None:
        text += (f" Con la proyección del INE, llegaría a su máximo el {f('PRO-03', _day(top))} "
                 f"({f('PRO-03', number(path_a[top]))}).")
    text += (f" Para cerrarla el {_day(end)} habría que terminar {f('PRO-04', number(need_a))} viviendas al año con la "
             f"proyección del INE y {f('PRO-04', number(need_b))} con el ritmo de {span}: "
             f"{f('PRO-04', number(need_a / built, 1))} y {f('PRO-04', number(need_b / built, 1))} veces las que se "
             f"terminaron al año en {span}.")
    defaults = hogares_brecha.permits_defaults()
    homes = esc.built_from_permits(ind.annual_permits(o05), defaults.permits, defaults.share / 100, defaults.lag,
                                   inputs.path_a.index)  # las viviendas terminadas de cada año, como PRO-09
    permits = (esc.gap_path(inputs.initial, inputs.path_a, homes), esc.gap_path(inputs.initial, inputs.path_b, homes))
    text += (f" {_from_permits(f, defaults, built, inputs.start, span)}"
             f" {_permits_gap(f, permits, (path_a, path_b), span)}")
    d01_rows = rows_of(d01, nivel="nacional", tamano_hogar=ind.D01_TOTAL)
    y01_rows = rows_of(y01, nivel="nacional", tamano_hogar=ind.Y01_TOTAL)
    o03_rows = o03[(o03["nivel"] == "nacional") & o03["periodo"].isin(list(inputs.recent_built.index))]
    first, last = defaults.span
    return Conclusion(
        key="proyecciones",
        topic=f"Hasta {end}",
        claim=_outlook_claim(path_a, all(mean < recent for *_, mean in tramos), span),  # menos en cada tramo
        evidence=text,
        kinds=("escenario",),
        charts=("PRO-02", "PRO-03", "PRO-04", "PRO-09", "CAU-02"),  # la brecha de partida es la de CAU-02
        limits=(f"Son escenarios, no previsiones: la proyección del INE prolonga las tendencias, y el ritmo de {span} "
                f"repite cada año el aumento medio de hogares de esos años. En el escenario de los visados, el paso "
                f"de vivienda visada a vivienda terminada ({percent(defaults.share, 0)}) y el retardo "
                f"({hogares_brecha.years_text(defaults.lag)}) son supuestos propios, calculados con las series de "
                f"{first}–{last}, no datos oficiales; en {span} el paso fue del {percent(defaults.recent_share, 0)}. "
                f"La brecha de partida supone que el {_day(ind.GAP_FIRST)} no había brecha: cerrarla es volver a ese "
                f"punto, no cubrir una necesidad medida. {hogares_brecha.LIMITS}"),
        note=loaders.source_note("D01", "Y01", "O03", "O05", treated=True, links=True, tables={
            "D01": tables_of(d01_rows), "Y01": tables_of(y01_rows), "O03": tables_of(o03_rows),
            "O05": tables_of(rows_of(o05, nivel="nacional"))}),
        figures=tuple(f.items),
    )


BUILDERS = (price, access, rent, youth, supply, credit, outlook)  # en el orden de la página


@st.cache_data(show_spinner=False)
def conclusions() -> list[Conclusion]:
    """Las siete conclusiones, en orden: situación (1 a 4), causas (5 y 6) y proyecciones (7)."""
    return [build() for build in BUILDERS]
