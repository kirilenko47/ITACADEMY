"""Prueba el margen de dos cifras de Causas (T15a; revisión exhaustiva del 2026-11-05, E2, E3 y E7).

E2: la brecha de CAU-02 (754.613 de 2021 a 2025) depende del año en que empieza el cálculo. `ind.gap_by_start` la da
para cada año de partida, con los hogares de la EPA antes de 2021, como CAU-01, y CAU-02, la portada (POR-04) y la
conclusión de los hogares dicen de cuánto a cuánto iría. E3: la correlación de CAU-03 lleva su intervalo de confianza
del 95 % (transformación de Fisher) y el p de una prueba de permutación, también en las conclusiones. E7: en CAU-17,
descontar la inflación bajaría todas las series «en la misma proporción».

Las cifras de control salen de `tests/oraculo.py` o de cuentas hechas aquí por otro camino (todos los repartos de siete
pares, otro sorteo, el cuantil de la normal escrito a mano), no del código de la app.
"""
import math
import re
from itertools import permutations

import numpy as np
import pandas as pd
import pytest

from src.charts import conclusiones as con
from src.charts import demanda_oferta as do
from src.charts import portada, precio_renta
from src.charts.comun import period_text
from src.charts.estilo import number
from src.data import indicadores as ind
from tests import oraculo
from tests.graficos import check_chart, cited_tables, needs_data

D02_TABLE = "65269"  # tabla de la EPA con los hogares (D02) que citan los pies
Z_975 = 1.959963984540054  # cuantil 0,975 de la normal estándar: el intervalo del 95 %
NBSP = " "  # entre la cifra y el %
WHOLE = re.compile(r"−?\d{1,3}(?:\.\d{3})+")  # una cifra con miles: "−197.504", "1.023.696"


# --- Cifras de control --------------------------------------------------------------------------

def _yearly_gaps() -> dict[int, float]:
    """Brecha de cada año natural: hogares nuevos menos viviendas terminadas (O03). Los hogares, con la EPA (D02, en
    miles, del cuarto trimestre del año anterior al del año) hasta 2020, y con la ECP (D01, del 1 de enero al 1 de enero
    siguiente) desde 2021."""
    epa = oraculo.national("D02", personas_hogar="Total")
    growth = {year: (epa[f"{year}T4"] - epa[f"{year - 1}T4"]) * 1000 for year in range(1990, oraculo.GAP_FIRST)
              if f"{year}T4" in epa.index and f"{year - 1}T4" in epa.index}
    households = oraculo.households_on_january()
    growth |= {year: households[year + 1] - households[year] for year in households.index
               if year >= oraculo.GAP_FIRST and year + 1 in households.index}
    built = {year: oraculo.completed(year) for year in growth}
    return {year: value - built[year] for year, value in growth.items() if built[year] is not None}


def _gap_by_start() -> pd.Series:
    """Brecha acumulada hasta el último año con dato según el año de partida: la suma de las brechas de ese año y de
    todos los siguientes, desde el primer año sin huecos hasta el final."""
    gaps = _yearly_gaps()
    last = first = max(gaps)
    while first - 1 in gaps:
        first -= 1
    return pd.Series({str(year): sum(gaps[later] for later in range(year, last + 1))
                      for year in range(first, last + 1)})


# --- E2: la brecha según el año de partida ------------------------------------------------------

@needs_data
def test_gap_by_start_adds_every_year_from_the_start_to_the_last_full_one() -> None:
    """Cada año de partida suma su brecha y la de los años siguientes; desde 2021, es la de CAU-02."""
    totals = do.start_years()
    expected = _gap_by_start()
    assert list(totals.index) == list(expected.index)
    assert np.allclose(totals.to_numpy(), expected.to_numpy(), rtol=0, atol=0.5)
    complete = do._gap()[do._gap()["completo"]]
    assert totals.index[-1] == complete["periodo"].iloc[-1]
    assert totals[do.GAP_START] == pytest.approx(complete["acumulada"].iloc[-1])  # 754.613 de 2021 a 2025
    assert totals.index[0] < do.GAP_START  # con la EPA, también antes de 2021


def _frames(epa: dict[str, float], ecp: dict[str, float], built: dict[str, float]) -> tuple[pd.DataFrame, ...]:
    """D01, D02 y O03 de España con los valores dados y las columnas que leen los cálculos."""
    def frame(values: dict[str, float], **columns: str) -> pd.DataFrame:
        return pd.DataFrame({"periodo": list(values), "nivel": "nacional", **columns, "valor": list(values.values())})
    return frame(ecp, tamano_hogar=ind.D01_TOTAL), frame(epa, personas_hogar=ind.D02_TOTAL), frame(built)


EPA = {"2015T4": 18_000.0, "2016T4": 18_100.0, "2017T4": 18_250.0, "2018T4": 18_300.0, "2019T4": 18_450.0,
       "2020T4": 18_600.0, "2021T4": 17_000.0}  # miles; el 4T 2021 es de la base nueva de la EPA y no cuenta
ECP = {"2021-01-01": 18_700_000.0, "2022-01-01": 18_900_000.0, "2023-01-01": 19_000_000.0,
       "2023-07-01": 19_050_000.0}
BUILT = {"2016": 60_000.0, "2017": 70_000.0, "2019": 80_000.0, "2020": 90_000.0, "2021": 100_000.0, "2022": 110_000.0,
         **{f"2023M{month:02d}": 10_000.0 for month in range(1, 7)}}  # sin 2018: un hueco


def test_gap_by_start_stops_at_the_first_hole_and_leaves_out_the_year_in_course() -> None:
    d01, d02, o03 = _frames(EPA, ECP, BUILT)
    totals = ind.gap_by_start(d01, d02, o03, "2021")
    # brechas: 2019, 150.000 − 80.000; 2020, 150.000 − 90.000; 2021, 200.000 − 100.000; 2022, 100.000 − 110.000
    assert totals.to_dict() == {"2019": 220_000.0, "2020": 150_000.0, "2021": 90_000.0, "2022": -10_000.0}
    assert ind.gap_by_start(d01, d02, o03, "2022").to_dict() == totals.to_dict()  # 2021, con la ECP, como CAU-01
    with pytest.raises(ValueError, match="Sin un año completo"):  # 2023 solo tiene de enero a junio
        ind.gap_by_start(d01, d02, o03, "2023")


GAP = pd.DataFrame({"periodo": ["2021", "2022", "2023"], "completo": [True, True, False],
                    "fin": ["2022-01-01", "2023-01-01", "2023-07-01"]})


def test_the_start_warning_gives_the_range_and_what_the_years_between_add() -> None:
    """De la brecha más baja a la más alta según el año de partida, antes de 2021, y lo que suman los años de en medio:
    de 2017 a 2018 se terminaron más viviendas que hogares nuevos."""
    totals = pd.Series({"2017": -50_000.0, "2018": 120_000.0, "2019": 300_000.0, "2020": 250_000.0, "2021": 90_000.0,
                        "2022": -10_000.0})
    assert do.start_extremes(totals) == ("2017", "2019")
    assert do.start_range(totals) == "de −50.000 si el cálculo empezara en 2017 a 300.000 si empezara en 2019"
    assert do._start_warning(GAP, totals) == (
        "La cifra depende del año de partida. Con los hogares de la EPA para los años anteriores a 2021, como en "
        "CAU-01, la brecha hasta el 1 de enero de 2023 iría de −50.000 si el cálculo empezara en 2017, el primer año "
        "con datos, a 300.000 si empezara en 2019: de 2017 a 2018 se terminaron 350.000 viviendas más que hogares "
        "nuevos. Por eso la cifra de este gráfico mide lo que pasó de 2021 a 2022, no todo lo acumulado antes.")


def test_the_start_warning_reads_a_highest_start_before_the_lowest() -> None:
    totals = pd.Series({"2018": 400_000.0, "2019": 100_000.0, "2020": 250_000.0, "2021": 90_000.0, "2022": -10_000.0})
    assert do.start_extremes(totals) == ("2019", "2018")
    assert do._start_warning(GAP, totals) == (
        "La cifra depende del año de partida. Con los hogares de la EPA para los años anteriores a 2021, como en "
        "CAU-01, la brecha hasta el 1 de enero de 2023 iría de 100.000 si el cálculo empezara en 2019 a 400.000 si "
        "empezara en 2018, el primer año con datos: en 2018 los hogares aumentaron en 300.000 más que las viviendas "
        "terminadas. Por eso la cifra de este gráfico mide lo que pasó de 2021 a 2022, no todo lo acumulado antes.")


def test_without_two_start_years_before_2021_there_is_no_range() -> None:
    totals = pd.Series({"2020": 250_000.0, "2021": 90_000.0, "2022": -10_000.0})
    assert do.start_extremes(totals) is None and do.start_range(totals) == ""
    assert do._start_warning(GAP, totals) is None


@needs_data
def test_cau_02_says_how_much_the_start_year_weighs() -> None:
    chart = do.cau_02()
    check_chart(chart, "CAU-02")
    totals = do.start_years()
    warning = chart.warnings[2]  # detrás del supuesto de partida
    assert chart.warnings[1].startswith(f"El cálculo empieza el 1 de enero de {do.GAP_START} sin brecha")
    assert warning == do._start_warning(do._gap(), totals)
    expected = _gap_by_start()
    earlier = expected[expected.index < do.GAP_START]
    low, high = earlier.idxmin(), earlier.idxmax()
    assert f"iría de {number(earlier[low])} si el cálculo empezara en {low}" in warning
    assert f" a {number(earlier[high])} si empezara en {high}" in warning
    assert number(abs(earlier[high] - earlier[low])) in warning
    assert warning.endswith(f"mide lo que pasó de {do.GAP_START} a {expected.index[-1]}, no todo lo acumulado antes.")
    assert D02_TABLE in cited_tables(chart.note)


@needs_data
def test_por_04_gives_the_range_of_start_years_of_cau_02() -> None:
    figure = portada.por_04()
    complete = do._gap()[do._gap()["completo"]]
    assert figure.warnings[2] == (
        f"La cifra depende del año de partida: con los hogares de la EPA antes de {ind.GAP_FIRST}, la brecha hasta el "
        f"{period_text(complete['fin'].iloc[-1])} iría {do.start_range(do.start_years())} (CAU-02).")
    shown = WHOLE.findall(figure.warnings[2])
    cau_02 = " ".join(do.cau_02().warnings)
    assert len(shown) == 2 and all(text in cau_02 for text in shown)
    assert D02_TABLE in cited_tables(figure.note)


# --- E3: el margen de la correlación de CAU-03 ---------------------------------------------------

@pytest.mark.parametrize(("r", "n"), [(0.45, 50), (0.3, 103), (-0.6, 12), (0.0, 30)])
def test_the_interval_is_symmetric_around_r_on_fishers_scale(r: float, n: int) -> None:
    low, high = ind.correlation_interval(r, n)
    assert low < r < high
    assert (math.atanh(low) + math.atanh(high)) / 2 == pytest.approx(math.atanh(r))
    assert (math.atanh(high) - math.atanh(low)) / 2 == pytest.approx(Z_975 / math.sqrt(n - 3))


def test_the_interval_needs_four_pairs_narrows_with_more_and_mirrors_negative_correlations() -> None:
    low, high = ind.correlation_interval(0.45, 50)
    assert (low, high) == pytest.approx((0.1962, 0.6473), abs=1e-4)
    assert ind.correlation_interval(0.45, 3) is None
    assert ind.correlation_interval(1.0, 10) == (1.0, 1.0) and ind.correlation_interval(-1.0, 10) == (-1.0, -1.0)
    assert ind.correlation_interval(-0.45, 50) == pytest.approx((-high, -low))
    narrow, wide = ind.correlation_interval(0.45, 50, level=0.9), ind.correlation_interval(0.45, 20)
    assert low < narrow[0] < narrow[1] < high and wide[0] < low and high < wide[1]


SEVEN = (pd.Series([1.0, 2, 3, 4, 5, 6, 7]), pd.Series([3.1, 1.2, 4.5, 2.2, 5.0, 2.9, 4.1]))


def test_the_permutation_p_is_close_to_the_one_of_all_the_permutations() -> None:
    """Con siete pares hay 5.040 repartos: el p exacto es la parte de ellos con una correlación tan lejos de cero como
    la observada. El sorteo de 10.000 repartos queda a menos de cuatro errores típicos (0,02)."""
    x, y = (values.to_numpy() for values in SEVEN)
    observed = abs(np.corrcoef(x, y)[0, 1])
    exact = np.mean([abs(np.corrcoef(x, y[list(order)])[0, 1]) >= observed - 1e-12
                     for order in permutations(range(len(x)))])
    assert ind.permutation_p_value(*SEVEN) == pytest.approx(exact, abs=0.02)


def test_the_permutation_p_is_never_zero_is_two_sided_and_repeats() -> None:
    x = pd.Series(np.arange(20.0))
    assert ind.permutation_p_value(x, 2 * x + 1) == 1 / (ind.PERMUTATIONS + 1)  # ningún reparto llega a r = 1
    assert ind.permutation_p_value(*SEVEN) == ind.permutation_p_value(*SEVEN)  # semilla fija
    assert ind.permutation_p_value(SEVEN[0], -SEVEN[1]) == ind.permutation_p_value(*SEVEN)  # dos colas


def test_the_permutation_p_uses_only_the_pairs_with_both_values() -> None:
    x, y = SEVEN
    gappy_x = pd.concat([x, pd.Series([np.nan, 8.0])], ignore_index=True)
    gappy_y = pd.concat([y, pd.Series([2.0, np.nan])], ignore_index=True)
    assert ind.permutation_p_value(gappy_x, gappy_y) == ind.permutation_p_value(x, y)
    with pytest.raises(ValueError, match="tres pares"):
        ind.permutation_p_value(pd.Series([1.0, 2.0, np.nan]), pd.Series([1.0, np.nan, 3.0]))
    with pytest.raises(ValueError, match="constante"):
        ind.permutation_p_value(x, pd.Series([5.0] * len(x)))


@pytest.mark.parametrize(("p", "text", "chance"), [
    (0.0004, "p < 0,001", False), (0.0009, "p = 0,001", False), (0.0494, "p = 0,049", False),
    (0.0499, "p = 0,050", True), (0.3735, "p = 0,374", True)])
def test_the_p_reads_with_three_decimals_and_the_usual_threshold(p: float, text: str, chance: bool) -> None:
    assert do.p_text(p) == text and do.by_chance(p) is chance  # la frase sigue a la cifra que se lee


@pytest.mark.parametrize(("low", "high", "reading"), [
    (0.19, 0.64, "la correlación podría ir de débil a fuerte"),
    (-0.64, -0.19, "la correlación podría ir de débil a fuerte"),
    (0.32, 0.48, "la correlación sería moderada en todo el intervalo"),
    (-0.1, 0.3, "el intervalo incluye el cero, así que la correlación podría ser nula")])
def test_the_interval_reads_with_the_words_of_the_strength(low: float, high: float, reading: str) -> None:
    assert do._interval_reading(low, high) == reading


def test_the_margin_reads_the_interval_and_the_p() -> None:
    fit = ind.Fit(slope=0.2, intercept=1.0, r=0.45, n=50)
    assert do.margin_text(fit) == f", con un intervalo de confianza del 95{NBSP}% de 0,20 a 0,65"
    shuffle = ("Una prueba de permutación reparte al azar 10.000 veces la variación del valor tasado entre las "
               "provincias: una correlación tan lejos de cero como la de los datos sale")
    assert do._margin_warning(fit, 0.0009) == (
        f"Margen de la correlación (de Pearson, con 50 provincias). El intervalo de confianza del 95{NBSP}% sale de la "
        f"transformación de Fisher: la correlación podría ir de débil a fuerte. {shuffle} en el 0,1{NBSP}% de los "
        "repartos (p = 0,001), así que difícilmente es casualidad. Las dos cuentas suponen provincias independientes "
        "entre sí.")
    assert f"{shuffle} en menos del 0,1{NBSP}% de los repartos (p < 0,001), así" in do._margin_warning(fit, 1 / 10_001)
    few = ind.Fit(slope=0.2, intercept=1.0, r=0.45, n=3)  # sin intervalo
    assert do.margin_text(few) == ""
    assert do._margin_warning(few, 0.25) == (
        f"Margen de la correlación (de Pearson, con 3 provincias). {shuffle} en el 25,0{NBSP}% de los repartos "
        "(p = 0,250), así que podría ser casualidad. La prueba supone provincias independientes entre sí.")


@needs_data
def test_cau_03_gives_the_interval_and_the_permutation_p_of_its_correlation() -> None:
    chart = do.cau_03()
    check_chart(chart, "CAU-03")
    table = do._provinces()
    fit = ind.linear_fit(table["brecha_1000"], table["variacion"])
    low, high = ind.correlation_interval(fit.r, fit.n)
    assert low < fit.r < high
    assert (f"({number(fit.r, 2)}), con un intervalo de confianza del 95{NBSP}% de {number(low, 2)} a "
            f"{number(high, 2)}, y la recta de ajuste da ") in chart.subtitle
    p = ind.permutation_p_value(table["brecha_1000"], table["variacion"])
    assert chart.warnings[1] == do._margin_warning(fit, p)  # detrás del de la causa
    assert f"({do.p_text(p)})" in chart.warnings[1]
    # otro sorteo, hecho aquí por otro camino (el orden de una muestra al azar), da casi el mismo p
    shown = do._shown(table)
    x, y = shown["brecha_1000"].to_numpy(dtype=float), shown["variacion"].to_numpy(dtype=float)
    draws = 20_000
    shuffled = y[np.random.default_rng(7).random((draws, len(y))).argsort(axis=1)]
    a, b = x - x.mean(), shuffled - shuffled.mean(axis=1, keepdims=True)
    r_draws = (b @ a) / np.sqrt((b * b).sum(axis=1) * (a @ a))
    reference = (np.count_nonzero(np.abs(r_draws) >= abs(fit.r) - 1e-12) + 1) / (draws + 1)
    error = math.sqrt(reference * (1 - reference) * (1 / ind.PERMUTATIONS + 1 / draws))
    assert p == pytest.approx(reference, abs=5 * error + 0.001)


@needs_data
def test_the_households_conclusion_gives_the_margins_of_cau_02_and_cau_03() -> None:
    item = con.supply()
    cau_03 = do.cau_03()
    table = do._provinces()
    fit = ind.linear_fit(table["brecha_1000"], table["variacion"])
    margin = do.margin_text(fit)
    assert margin and f"({number(fit.r, 2)}){margin}." in item.evidence and margin in cau_03.subtitle
    p = re.search(r"\((p [=<] \d,\d{3})\)", cau_03.warnings[1])
    assert p and f"({p[1]} en una prueba de permutación)" in item.limits
    assert ("podría ser casualidad" in cau_03.warnings[1]) == ("podría ser casualidad" in item.limits)
    assert f"iría {do.start_range(do.start_years())} (CAU-02)." in item.limits
    assert D02_TABLE in cited_tables(item.note)


# --- E7: la inflación en CAU-17 -----------------------------------------------------------------

@needs_data
def test_cau_17_says_inflation_would_lower_every_series_in_the_same_proportion() -> None:
    warnings = precio_renta.cau_17().warnings
    assert any("descontar la inflación las bajaría a todas en la misma proporción y no cambiaría la comparación."
               in text for text in warnings)
    assert not any("por igual" in text for text in warnings)
