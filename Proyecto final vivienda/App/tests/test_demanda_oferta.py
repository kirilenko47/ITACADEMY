"""Prueba los gráficos de la sección Demanda frente a oferta de la página Causas (`src/charts/demanda_oferta.py`,
T07a) con los datos de `data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las pruebas con `monkeypatch` cambian un cargador para simular datos que hoy no se dan (los hogares sin año en curso):
el gráfico no se cae y sus textos siguen a los datos.
"""
from collections.abc import Iterator

import numpy as np
import pandas as pd
import pytest

from src.charts import demanda_oferta as do
from src.charts.comun import period_text
from src.charts.estilo import BLUE, VERMILLION, number
from src.data import indicadores as ind
from src.data import loaders
from tests.graficos import check_chart, cited_tables, needs_data

MIVAU_BUILT = {"tabla 32201000 del Boletín online del MIVAU", "tabla 31306000 del Boletín online del MIVAU"}
D01_SPAIN, D01_PROVINCES = "60135", "60133"  # tablas de D01 con el total de hogares (valores de control)


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía las cachés de datos de los gráficos antes y después: con un cargador cambiado, el gráfico usa los datos
    de la prueba, y la prueba siguiente vuelve a los reales."""
    caches = (do._growth, do._gap, do._provinces)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


# --- CAU-01 -------------------------------------------------------------------------------------

@needs_data
def test_cau_01_compares_household_growth_and_completed_homes_every_year() -> None:
    chart = do.cau_01()
    check_chart(chart, "CAU-01")
    assert {trace.name: trace.marker.color for trace in chart.figure.data} == {
        "Aumento de hogares": BLUE, "Viviendas terminadas": VERMILLION}
    table = chart.table.set_index("Año")  # del último año al primero
    assert table.index[-1] == do.CAU_01_FIRST
    sources = table["Fuente de los hogares"]
    epa, ecp = sources.index[sources == "EPA (D02)"], sources.index[sources == "ECP (D01)"]
    assert max(epa) == "2020" and min(ecp) == "2021" and len(epa) + len(ecp) == len(table)
    households, built = table["Aumento de hogares"], table["Viviendas terminadas"]
    assert np.allclose(table["Hogares nuevos por vivienda terminada"], households / built)
    last = table.index[0]
    assert chart.subtitle.startswith(
        f"En {last}, los hogares aumentaron en {number(households[last])} y se terminaron {number(built[last])} "
        f"viviendas: {number(households[last] / built[last], 1)} hogares nuevos por cada vivienda terminada. ")
    more = [year for year in ecp if households[year] > built[year]]
    assert f" Desde 2021, los hogares nuevos {do._negated('superan', more)} a las viviendas terminadas " \
           f"{do._years_text(sorted(more), len(ecp))}." in chart.subtitle
    fewer = sorted(year for year in epa if built[year] > households[year])
    assert chart.subtitle.endswith(f" De {do.CAU_01_FIRST} a 2020, con los hogares de la EPA, "
                                   f"{do._negated('se terminaron', fewer)} más viviendas que hogares nuevos "
                                   f"{do._years_text(fewer, len(epa))}.")
    switch = chart.figure.layout.shapes[0]  # la raya del cambio de fuente, entre 2020 y 2021
    assert pd.Timestamp("2020-01-01") < pd.Timestamp(switch.x0) < pd.Timestamp("2021-01-01")


@needs_data
def test_cau_01_explains_the_change_of_base_of_the_epa_with_its_drop() -> None:
    chart = do.cau_01()
    epa = ind.series_of(loaders.load_d02().pipe(lambda d02: d02[d02["nivel"] == "nacional"]),
                        personas_hogar=ind.D02_TOTAL)
    drop = (epa["2020T4"] - epa["2021T1"]) * ind.D02_UNIT
    assert f"]({do.EPA_PRESS})): del 4T 2020 al 1T 2021, su serie de hogares baja en {number(drop)}." \
        in chart.warnings[0]
    assert "con la base nueva, la EPA da aumentos de " in chart.warnings[0] and "y la ECP, de " in chart.warnings[0]
    assert chart.warnings[1] == do.BUILT_NOTE
    assert cited_tables(chart.note) == {D01_SPAIN, "65269", *MIVAU_BUILT}


@needs_data
def test_cau_01_stops_the_epa_at_its_change_of_base(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """Sin el 1 de enero de 2021 en la ECP, la EPA sigue acabando en 2020: su 2021 mezclaría las dos bases."""
    d01 = loaders.load_d01()
    first = f"{ind.EPA_NEW_BASE}{ind.JANUARY}"
    monkeypatch.setattr(loaders, "load_d01", lambda: d01[d01["periodo"] != first])
    chart = do.cau_01()
    check_chart(chart, "CAU-01")
    sources = chart.table.set_index("Año")["Fuente de los hogares"]
    assert max(sources.index[sources == "EPA (D02)"]) == str(ind.EPA_NEW_BASE - 1)
    assert min(sources.index[sources == "ECP (D01)"]) == str(ind.EPA_NEW_BASE + 1)
    assert chart.warnings[0].startswith(f"Aumento de hogares: hasta {ind.EPA_NEW_BASE - 1}, Encuesta de Población "
                                        f"Activa (D02), del cuarto trimestre del año anterior al del año; desde "
                                        f"{ind.EPA_NEW_BASE + 1}, Estadística Continua de Población (ECP, D01)")
    assert f" La EPA usa la población del Censo 2021 desde el 1T {ind.EPA_NEW_BASE} " in chart.warnings[0]


def test_cau_01_counts_the_years_and_negates_the_verb_when_there_are_none() -> None:
    assert do._years_text(["2021", "2022"], 2) == "todos los años"
    assert do._years_text(["2008", "2009", "2015"], 13) == "en 3 de 13 años (2008–2009, 2015)"
    assert do._years_text([], 13) == "en ningún año" and do._negated("superan", []) == "no superan"
    assert do._negated("superan", ["2021"]) == "superan"


# --- CAU-02 -------------------------------------------------------------------------------------

@needs_data
def test_cau_02_adds_the_yearly_gaps_up_to_the_last_day_with_data() -> None:
    chart = do.cau_02()
    check_chart(chart, "CAU-02")
    gap = do._gap()
    table = chart.table  # del último tramo al primero
    assert (table["Brecha"] == table["Aumento de hogares"] - table["Viviendas terminadas"]).all()
    assert np.allclose(table["Brecha acumulada"][::-1], table["Brecha"][::-1].cumsum())
    total = table["Brecha acumulada"].iloc[0]
    assert chart.subtitle.startswith(
        f"Del 1 de enero de {do.GAP_START} al {period_text(gap['fin'].iloc[-1])}, los hogares de España aumentaron en "
        f"{number(table['Aumento de hogares'].sum())} y se terminaron {number(table['Viviendas terminadas'].sum())} "
        f"viviendas: la brecha entre hogares nuevos y viviendas terminadas suma {number(total)}.")
    bars = chart.figure.data[0]
    assert list(bars.x)[-1] == "Total" and bars.y[-1] == total
    partial = not gap["completo"].iloc[-1]
    assert list(bars.marker.pattern.shape) == [""] * (len(gap) - 1) + ["/" if partial else "", ""]
    if partial:  # el año en curso: rayado, con su aviso y la brecha hasta el último 1 de enero
        complete = gap[gap["completo"]]
        assert f" Hasta el {period_text(complete['fin'].iloc[-1])} sumaba {number(complete['acumulada'].iloc[-1])}." \
            in chart.subtitle
        assert chart.warnings[-1].startswith(f"El último tramo, {gap['periodo'].iloc[-1]}, va del 1 de enero al ")
    assert " El Banco de España calcula unas 750.000 para 2021–2025 (Informe Anual 2025, p. 157)." in chart.subtitle
    assert any(shape.xref == "paper" and shape.y0 == do.BDE_GAP for shape in chart.figure.layout.shapes)
    assert chart.warnings[0].startswith("La brecha no es un número de viviendas que faltan.")
    assert cited_tables(chart.note) >= {D01_SPAIN, *MIVAU_BUILT}


@needs_data
def test_cau_02_without_a_year_in_course_has_no_hatched_bar(monkeypatch: pytest.MonkeyPatch,
                                                            fresh_caches: None) -> None:
    d01 = loaders.load_d01()
    last_january = max(day for day in d01["periodo"] if day.endswith(ind.JANUARY))
    monkeypatch.setattr(loaders, "load_d01", lambda: d01[d01["periodo"] <= last_january])
    chart = do.cau_02()
    check_chart(chart, "CAU-02")
    assert set(chart.figure.data[0].marker.pattern.shape) == {""}
    assert chart.table["Año"].iloc[0] == str(int(last_january[:4]) - 1)
    assert "Hasta el" not in chart.subtitle and not any("El último tramo" in text for text in chart.warnings)


def test_cau_02_names_the_months_of_the_year_in_course() -> None:
    gap = pd.DataFrame({"periodo": ["2025", "2026", "2027"], "completo": [True, False, False],
                        "fin": ["2026-01-01", "2026-07-01", "2027-02-01"]})
    assert do._gap_labels(gap) == ["2025", "2026<br>ene.–jun.", "2027<br>ene."]
    assert do._month_span("2026-07-01") == "enero a junio" and do._month_span("2027-02-01") == "enero"


# --- CAU-03 -------------------------------------------------------------------------------------

@needs_data
def test_cau_03_crosses_the_gap_and_the_appraisal_change_by_province() -> None:
    chart = do.cau_03()
    check_chart(chart, "CAU-03")
    table = chart.table  # de más brecha por cada 1.000 hogares a menos; las provincias sin dato, al final
    gap, change = "Brecha por cada 1.000 hogares", "Variación del valor tasado (%)"
    shown = table.dropna(subset=[gap, change])
    assert shown[gap].is_monotonic_decreasing and list(shown.index) == list(range(len(shown)))
    assert np.allclose(shown["Brecha"] / shown["Hogares (1 de enero de 2021)"] * 1000, shown[gap])
    assert np.allclose((shown["Valor tasado 2025 (€/m²)"] / shown["Valor tasado 2021 (€/m²)"] - 1) * 100, shown[change])
    fit = ind.linear_fit(shown[gap], shown[change])
    points, fit_line = chart.figure.data
    assert len(points.x) == fit.n == len(shown)
    assert fit_line.name == f"Recta de ajuste (r = {number(fit.r, 2)})"
    assert chart.subtitle.startswith(f"De 2021 a 2025, en las {number(fit.n)} provincias con datos, ")
    assert f"la correlación es {do._strength(fit.r)} ({number(fit.r, 2)})" in chart.subtitle
    wide, narrow = shown.iloc[0], shown.iloc[-1]
    assert (f" La brecha va de {number(narrow[gap], 1)} hogares por cada 1.000 en {narrow['Provincia']} a "
            f"{number(wide[gap], 1)} en {wide['Provincia']}, y el valor tasado ") in chart.subtitle
    missing = table.drop(shown.index)
    if len(missing):
        assert chart.warnings[-1].startswith("No sale")
        assert all(name in chart.warnings[-1] for name in missing["Provincia"])
    assert {D01_PROVINCES, "fichero VDP006_01 de datos abiertos del MIVAU"} <= cited_tables(chart.note)


@pytest.mark.parametrize(("r", "word"), [(0.05, "casi nula"), (-0.29, "débil"), (0.45, "moderada"), (-0.5, "fuerte")])
def test_cau_03_names_the_strength_of_the_correlation(r: float, word: str) -> None:
    assert do._strength(r) == word


def test_cau_03_reads_negative_correlations_and_falls() -> None:
    table = pd.DataFrame({"brecha_1000": [10.0, 30.0, 50.0], "variacion": [5.0, -2.0, 12.0],
                          "nombre": ["Ávila", "Burgos", "Cádiz"]})
    subtitle = do._cau_03_subtitle(table, ind.Fit(slope=-0.3, intercept=10.0, r=-0.25, n=3))
    assert subtitle == (
        "De 2021 a 2025, en las 3 provincias con datos, las que tuvieron más brecha entre hogares nuevos y viviendas "
        "terminadas tienden a tener subidas menores del valor tasado: la correlación es débil (−0,25), y la recta de "
        "ajuste da 3,0 puntos menos de subida por cada 10 hogares más de brecha por cada 1.000. La brecha va de 10,0 "
        "hogares por cada 1.000 en Ávila a 50,0 en "
        "Cádiz, y el valor tasado varió del −2,0 % en Burgos al +12,0 % en Cádiz.")


@needs_data
def test_cau_03_gives_every_reason_a_province_is_missing(monkeypatch: pytest.MonkeyPatch,
                                                         fresh_caches: None) -> None:
    """Una provincia sin los hogares del último 1 de enero (D01) y sin el valor tasado del último año (P03): el aviso
    da los dos motivos."""
    last = do.PROVINCE_YEARS[1]
    shown = do._shown(do._provinces())
    code, name = shown["codigo"].iloc[0], shown["nombre"].iloc[0]
    d01, p03 = loaders.load_d01(), loaders.load_p03()
    monkeypatch.setattr(loaders, "load_d01", lambda: d01[~((d01["codigo"] == code) & (d01["nivel"] == "provincia")
                                                           & (d01["periodo"] == f"{int(last) + 1}{ind.JANUARY}"))])
    monkeypatch.setattr(loaders, "load_p03", lambda: p03[~((p03["codigo"] == code) & (p03["nivel"] == "provincia")
                                                           & p03["periodo"].str.startswith(last))])
    do._provinces.clear()
    chart = do.cau_03()
    check_chart(chart, "CAU-03")
    assert name not in do._shown(do._provinces())["nombre"].tolist()
    assert (f"{name} (el INE no da sus hogares del 1 de enero de {int(last) + 1} y le faltan trimestres del valor "
            f"tasado de {last})") in chart.warnings[-1]
