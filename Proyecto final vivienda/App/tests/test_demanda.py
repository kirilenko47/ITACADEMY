"""Prueba los gráficos de la sección Demanda de la página Causas (`src/charts/demanda.py`, T07a) con los datos de
`data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las pruebas con `monkeypatch` cambian un cargador para simular series desalineadas (el saldo migratorio o el registro
un periodo por detrás): el gráfico no se cae y sus textos usan el último dato de cada serie.
"""
from collections.abc import Iterator

import numpy as np
import pandas as pd
import pytest

from src.charts import demanda as dem
from src.charts.comun import period_text
from src.charts.estilo import BLUE, ORANGE, VERMILLION, number, percent
from src.data import indicadores as ind
from src.data import loaders
from tests.graficos import check_chart, cited_tables, end_texts, needs_data

REGISTRY, NOTARY, RESIDENTS, OTHERS = (f"{spec[1]} (%)" for spec in dem.CAU_06_LINES.values())
RISE, BALANCE, FOREIGN = dem.CAU_04_YEARLY


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía las cachés de datos de los gráficos antes y después: con un cargador cambiado, el gráfico usa los datos
    de la prueba, y la prueba siguiente vuelve a los reales."""
    caches = (dem._demography, dem._sources, dem._purchases)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


def first_provisional(data: pd.DataFrame, table: str) -> str:
    return min(data.loc[(data["nivel"] == "nacional") & (data["tabla"] == table), "periodo"])


# --- CAU-04 -------------------------------------------------------------------------------------

@needs_data
def test_cau_04_shows_the_population_the_migration_and_the_foreign_born() -> None:
    chart = dem.cau_04()
    check_chart(chart, "CAU-04")
    table = chart.table.set_index("Fecha")  # de la última fecha a la primera
    population, share = table["Población residente"], table["Nacida en el extranjero (%)"].dropna()
    assert population.index[-1] == "1 de enero de 2002" and population.notna().all()
    for day, rise in table[RISE].dropna().items():  # el aumento de un año va en la fila de su 1 de enero
        assert rise == population[f"1 de enero de {int(day[-4:]) + 1}"] - population[day]
    last = population.index[0]
    assert chart.subtitle.startswith(f"El {last}, España tenía {number(population.iloc[0])} habitantes, ")
    yearly = table.dropna(subset=[BALANCE])
    first_year, last_year = yearly.index[-1][-4:], yearly.index[0][-4:]
    assert (f" De {first_year} a {last_year}, la población aumentó en {number(yearly[RISE].sum())} personas y el "
            f"saldo migratorio exterior sumó {number(yearly[BALANCE].sum())}") in chart.subtitle
    assert f"; el de las personas de nacionalidad extranjera, {number(yearly[FOREIGN].sum())}." in chart.subtitle
    assert (f" El {percent(share.iloc[0])} de la población había nacido en el extranjero, frente al "
            f"{percent(share.iloc[-1])} del {share.index[-1]} y al {percent(share[f'1 de enero de {first_year}'])} "
            f"del 1 de enero de {first_year}.") in chart.subtitle
    bars = {trace.name: trace for trace in chart.figure.data if trace.type == "bar"}
    assert {name: bar.marker.color for name, bar in bars.items()} == {
        "Aumento de la población": BLUE, "Saldo migratorio exterior": VERMILLION}
    assert end_texts(chart) == [f"{number(population.iloc[0] / 1e6, 1)} millones", percent(share.iloc[0])]
    since = min(first_provisional(loaders.load_d03(), dem.D03_PROVISIONAL),
                first_provisional(loaders.load_d04(), dem.D04_PROVISIONAL))
    assert chart.warnings[-1] == f"Las cifras de población desde el {period_text(since)} son provisionales."
    assert cited_tables(chart.note) == {"56934", dem.D03_PROVISIONAL, "79276", dem.D04_PROVISIONAL, "69758"}


@needs_data
def test_cau_04_pairs_the_bars_of_the_years_with_migration(monkeypatch: pytest.MonkeyPatch,
                                                           fresh_caches: None) -> None:
    """Con el saldo migratorio un año por detrás, ese año lleva la barra del aumento sola y centrada."""
    d05 = loaders.load_d05()
    last = max(d05["periodo"])
    monkeypatch.setattr(loaders, "load_d05", lambda: d05[d05["periodo"] != last])
    chart = dem.cau_04()
    check_chart(chart, "CAU-04")
    bars = {trace.name: trace for trace in chart.figure.data if trace.type == "bar"}
    rise, balance = bars["Aumento de la población"], bars["Saldo migratorio exterior"]
    paired = {pd.Timestamp(x).year for x in balance.x}
    assert last not in {str(year) for year in paired}
    assert all(offset == (-dem.BAR if pd.Timestamp(x).year in paired else -dem.BAR / 2)
               for x, offset in zip(rise.x, rise.offset))
    assert f" a {int(last) - 1}, la población aumentó en " in chart.subtitle


# --- CAU-05 -------------------------------------------------------------------------------------

@needs_data
def test_cau_05_splits_the_household_increase_into_population_and_size() -> None:
    chart = dem.cau_05()
    check_chart(chart, "CAU-05")
    table = chart.table  # del último 1 de enero, sin aumento, al primero
    end, years, first = table.iloc[0], table.iloc[1:], table.iloc[-1]
    assert pd.isna(end["Aumento de hogares"]) and years["Aumento de hogares"].notna().all()
    households = table["Hogares el 1 de enero"].to_numpy()
    assert np.allclose(years["Aumento de hogares"], households[:-1] - households[1:])
    assert np.allclose(years["Efecto población"] + years["Efecto tamaño del hogar"], years["Aumento de hogares"])
    size = table["Personas por hogar el 1 de enero"]
    assert np.allclose(table["Población el 1 de enero"] / table["Hogares el 1 de enero"], size)
    change = "la bajada" if round(size.iloc[0], 2) < round(size.iloc[-1], 2) else "el cambio"
    assert chart.subtitle.startswith(
        f"Del 1 de enero de {first['Año']} al 1 de enero de {end['Año']}, los hogares aumentaron en "
        f"{number(years['Aumento de hogares'].sum())}: {number(years['Efecto población'].sum())} van con el aumento "
        f"de la población y {number(years['Efecto tamaño del hogar'].sum())} con {change} del número de personas por "
        f"hogar (de {number(size.iloc[-1], 2)} a {number(size.iloc[0], 2)}).")
    bars = [(trace.name, trace.marker.color) for trace in chart.figure.data if trace.type == "bar"]
    assert bars == [("Efecto población", BLUE), ("Efecto tamaño del hogar", ORANGE)]
    totals = next(trace for trace in chart.figure.data if trace.type == "scatter")
    assert list(totals.text) == [number(value) for value in years["Aumento de hogares"][::-1]]
    since = first_provisional(loaders.load_d03(), dem.D03_PROVISIONAL)
    provisional = [day for day in table["Año"] + ind.JANUARY if day >= since]
    if provisional == [f"{end['Año']}{ind.JANUARY}"]:
        assert chart.warnings[-1] == f"La población del 1 de enero de {end['Año']} es provisional."
    tables = {"56934", dem.D03_PROVISIONAL} if provisional else {"56934"}
    assert cited_tables(chart.note) == {"60135", "60136", *tables}  # hogares y tamaño medio del aviso
    official = ind.dated_series(loaders.load_d01(), nivel="nacional", tamano_hogar=dem.D01_SIZE)
    day = f"{end['Año']}{ind.JANUARY}"
    if day in official.index:
        assert f"({number(official[day], 2)} el 1 de enero de {end['Año']})" in chart.warnings[1]


# --- CAU-06 -------------------------------------------------------------------------------------

@needs_data
def test_cau_06_puts_the_registry_first_and_the_notaries_behind() -> None:
    chart = dem.cau_06()
    check_chart(chart, "CAU-06")
    table = chart.table  # del último trimestre al primero
    last = table.iloc[0]
    assert np.allclose(table[RESIDENTS] + table[OTHERS], table[NOTARY])
    flag = " (dato provisional)" if last["Dato del MIVAU"] == "provisional" else ""
    assert chart.subtitle.startswith(
        f"En el {last['Trimestre']}, los extranjeros hicieron el {percent(last[REGISTRY])} de las compras de "
        f"vivienda inscritas en el registro y el {percent(last[NOTARY])} de las escrituradas ante notario{flag}. "
        f"Ante notario, el {percent(last[RESIDENTS])} de las compras fueron de extranjeros residentes en España y el "
        f"{percent(last[OTHERS])}, de no residentes.")
    lines = {trace.name: trace.line.color for trace in chart.figure.data if trace.type == "scatter"
             and trace.mode == "lines"}
    assert lines == {spec[1]: spec[3] for spec in dem.CAU_06_LINES.values()}
    assert end_texts(chart) == [f"{spec[2]}: {percent(last[f'{spec[1]} (%)'])}" for spec in dem.CAU_06_LINES.values()]
    provisional = table.loc[table["Dato del MIVAU"] == "provisional", "Trimestre"].tolist()
    if provisional:
        assert any(text.startswith("El MIVAU da como provisional") and provisional[0] in text
                   for text in chart.warnings)
    registry = table.set_index("Trimestre")[REGISTRY]
    inside = registry.loc[registry.first_valid_index():registry.last_valid_index()][::-1]
    for quarter in inside.index[inside.isna()]:
        assert f"el {quarter}" in chart.warnings[-1] and chart.warnings[-1].endswith("la línea se corta.")
    assert cited_tables(chart.note) == {
        "tabla 340101d0 del Boletín online del MIVAU",
        "informes de la Estadística Registral Inmobiliaria (ERI) del Colegio de Registradores, cifras transcritas"}


@needs_data
def test_cau_06_names_the_last_registry_quarter_when_it_lags(monkeypatch: pytest.MonkeyPatch,
                                                             fresh_caches: None) -> None:
    f03 = loaders.load_f03()
    registry = f03["medida"] != ind.F03_NOTARY
    last = max(f03.loc[registry, "periodo"], key=ind.period_number)
    monkeypatch.setattr(loaders, "load_f03", lambda: f03[~(registry & (f03["periodo"] == last))])
    chart = dem.cau_06()
    check_chart(chart, "CAU-06")
    purchases = ind.foreign_purchases(loaders.load_f03()).set_index("periodo")
    before = purchases["registro"].dropna().index[-1]
    assert chart.subtitle.startswith(f"En el {period_text(last)}, los extranjeros hicieron el ")
    assert "de las compras de vivienda escrituradas ante notario" in chart.subtitle
    assert (f" El registro llega al {period_text(before)}: {percent(purchases.loc[before, 'registro'])} de las "
            "compras inscritas.") in chart.subtitle


@needs_data
def test_cau_06_leads_with_the_registry_when_the_notaries_lag(monkeypatch: pytest.MonkeyPatch,
                                                              fresh_caches: None) -> None:
    """El registro es la fuente elegida (contraste 5): si va un trimestre por delante, el subtítulo empieza por él."""
    f03 = loaders.load_f03()
    notary = f03["medida"] == ind.F03_NOTARY
    last = max(f03.loc[notary, "periodo"], key=ind.period_number)
    monkeypatch.setattr(loaders, "load_f03", lambda: f03[~(notary & (f03["periodo"] == last))])
    chart = dem.cau_06()
    check_chart(chart, "CAU-06")
    purchases = ind.foreign_purchases(loaders.load_f03()).set_index("periodo")
    before = purchases["notario"].dropna().index[-1]
    row = purchases.loc[before]
    flag = " (dato provisional)" if row["provisional"] else ""
    assert chart.subtitle.startswith(
        f"En el {period_text(last)}, los extranjeros hicieron el {percent(purchases.loc[last, 'registro'])} de las "
        f"compras de vivienda inscritas en el registro. Las escrituras ante notario llegan al {period_text(before)}: "
        f"el {percent(row['notario'])} de las compras fueron de extranjeros{flag}, el {percent(row['residentes'])} de "
        f"residentes en España y el {percent(row['no_residentes'])} de no residentes.")


def test_cau_06_says_which_source_gives_more() -> None:
    purchases = pd.DataFrame({"notario": [16.0, 15.0, 14.0], "registro": [14.0, 15.5, None]},
                             index=["2026T1", "2026T2", "2026T3"])
    assert dem._contrast_text(purchases) == (" En los 2 trimestres con las dos, las escrituras dan más que el "
                                             "registro en 1 de ellos; la causa de la diferencia no está verificada.")
    purchases["registro"] = [14.0, 14.5, None]
    assert dem._contrast_text(purchases) == (" En los 2 trimestres con las dos, las escrituras dan más que el "
                                             "registro en todos, de 0,5 a 2,0 puntos; la causa de la diferencia no "
                                             "está verificada.")
    purchases["registro"] = [None, None, 14.5]
    assert dem._contrast_text(purchases) == (" En el trimestre con las dos, el registro da más que las escrituras, "
                                             "0,5 puntos; la causa de la diferencia no está verificada.")
    purchases["registro"] = [None, None, None]
    assert dem._contrast_text(purchases) == ""


def test_cau_06_finds_the_quarters_missing_inside_a_series() -> None:
    values = pd.Series([1.0, None, 2.0, 3.0], index=["2021T4", "2022T1", "2022T2", "2022T4"])
    assert dem._missing_quarters(values) == ["2022T1", "2022T3"]
