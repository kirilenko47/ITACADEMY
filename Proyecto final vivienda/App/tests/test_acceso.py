"""Prueba los gráficos de acceso a la vivienda de la página Situación (`src/charts/acceso.py`, T06b) con los datos de
`data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las pruebas con `monkeypatch` cambian un cargador para simular series desalineadas (una sale antes que otra) o un
máximo repetido: el gráfico no se cae y sus textos usan el último dato de cada serie.
"""
from collections.abc import Iterator

import pandas as pd
import pytest

from src.charts import acceso as acc
from src.charts import comun
from src.charts.estilo import BLUE, VERMILLION, number, percent
from src.data import indicadores as ind
from src.data import loaders
from tests.graficos import check_chart, cited_tables, end_texts, lines, needs_data, year_of


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía las cachés de datos de los gráficos antes y después: con un cargador cambiado, el gráfico usa los datos
    de la prueba, y la prueba siguiente vuelve a los reales."""
    caches = (acc._affordability, acc._tenure, acc._overburden, acc._tenure_eu)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


def last_of(data: pd.DataFrame) -> str:
    return max(data["periodo"], key=ind.period_number)


# --- SIT-13 -------------------------------------------------------------------------------------

YEARS_COLUMN, EFFORT_COLUMN = "Precio entre renta bruta por hogar (años)", "Esfuerzo teórico anual sin deducciones (%)"


@needs_data
def test_sit_13_puts_years_of_income_and_effort_in_two_panels() -> None:
    chart = acc.sit_13()
    check_chart(chart, "SIT-13")
    figure = chart.figure
    assert figure.layout.yaxis2 is not None and figure.layout.xaxis.matches == "x2"  # el mismo eje x en los dos
    assert [note.text for note in figure.layout.annotations[:2]] == [spec[0] for spec in acc.SIT_13_PANELS.values()]
    table = chart.table.set_index("Trimestre")
    years, effort = table[YEARS_COLUMN], table[EFFORT_COLUMN]
    last = table.index[0]
    assert chart.subtitle.startswith(f"En el {last}, una vivienda cuesta {number(years.iloc[0], 1)} años ")
    assert f"se llevarían el {percent(effort.iloc[0])} de su renta disponible" in chart.subtitle
    cycle = table[[2007 <= year_of(label) <= 2013 for label in table.index]]
    assert f"frente a {number(cycle[YEARS_COLUMN].max(), 1)} en el {cycle[YEARS_COLUMN].idxmax()}" in chart.subtitle
    assert f"frente al {percent(cycle[EFFORT_COLUMN].max())} del {cycle[EFFORT_COLUMN].idxmax()}" in chart.subtitle
    before = table.index[4]  # la tabla va del último trimestre al primero
    assert before == f"{last[:3]}{year_of(last) - 1}"
    assert f"Un año antes, {number(years.iloc[4], 1)} años y el {percent(effort.iloc[4])}." in chart.subtitle
    assert table.index[-1] == "1T 1987" and years.notna().all() and effort.notna().all()
    assert sorted(end_texts(chart)) == sorted([f"{number(years.iloc[0], 1)} años", percent(effort.iloc[0])])
    assert cited_tables(chart.note) == {"tabla 1.5 de la Síntesis de indicadores"} and "(R01)" in chart.note
    assert "superficie media (93,75 m²" in chart.warnings[0] and f"({acc.R01_NOTE}), p. 6)." in chart.warnings[0]
    assert "Tinsa" in chart.warnings[1] and acc.R01_NOTE in chart.warnings[1]  # insumo privado: decisión del usuario


def test_sit_13_names_the_quarters_of_its_peak() -> None:
    assert acc._quarters_text(["2007T3"]) == "el 3T 2007"
    assert acc._quarters_text(["2007T3", "2007T4"]) == "el 3T 2007 y el 4T 2007"
    assert acc._quarters_text(["2007T3", "2007T4", "2008T1"]) == "3 trimestres entre el 3T 2007 y el 1T 2008"
    assert acc._of("el 3T 2008") == "del 3T 2008"
    assert acc._of("3 trimestres entre el 3T 2007 y el 1T 2008") == "de 3 trimestres entre el 3T 2007 y el 1T 2008"


@needs_data
def test_sit_13_gives_each_measure_its_own_last_quarter(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """Si el esfuerzo va un trimestre por detrás, el subtítulo dice de cuándo es y no compara con un año antes."""
    r01 = loaders.load_r01()
    last = last_of(r01)
    lagging = (r01["medida"] == acc.R01_EFFORT) & (r01["periodo"] == last)
    monkeypatch.setattr(loaders, "load_r01", lambda: r01[~lagging])  # el esfuerzo, un trimestre por detrás
    chart = acc.sit_13()
    check_chart(chart, "SIT-13")
    years, effort = acc._affordability()[acc.R01_YEARS], acc._affordability()[acc.R01_EFFORT]
    assert ind.period_number(effort.index[-1]) == ind.period_number(last) - 1
    assert chart.subtitle.startswith(f"En el {comun.period_text(last)}, una vivienda cuesta "
                                     f"{number(years.iloc[-1], 1)} años ")
    assert (f"se llevarían en el {comun.period_text(effort.index[-1])} el {percent(effort.iloc[-1])} de su renta "
            "disponible") in chart.subtitle
    assert "Un año antes" not in chart.subtitle
    table = chart.table.set_index("Trimestre")
    assert table.index[0] == comun.period_text(last) and pd.isna(table.iloc[0][EFFORT_COLUMN])
    assert sorted(end_texts(chart)) == sorted([f"{number(years.iloc[-1], 1)} años", percent(effort.iloc[-1])])


@needs_data
def test_sit_13_names_and_marks_every_quarter_of_a_repeated_peak(monkeypatch: pytest.MonkeyPatch,
                                                                 fresh_caches: None) -> None:
    """Un dato publicado con dos decimales puede repetir el máximo: el subtítulo nombra los dos trimestres y el
    gráfico marca los dos, con una sola etiqueta."""
    r01 = loaders.load_r01()
    years = ind.series_of(r01, medida=acc.R01_YEARS)
    peak = ind.extreme(years, *acc.PEAK)
    inside = list(comun.between(years, *acc.PEAK).index)
    at = inside.index(peak.period)
    twin = inside[at + 1] if at + 1 < len(inside) else inside[at - 1]
    tied = r01.copy()
    tied.loc[(tied["medida"] == acc.R01_YEARS) & (tied["periodo"] == twin), "valor"] = peak.value
    monkeypatch.setattr(loaders, "load_r01", lambda: tied)
    chart = acc.sit_13()
    check_chart(chart, "SIT-13")
    first, second = sorted([peak.period, twin], key=ind.period_number)
    assert (f"frente a {number(peak.value, 1)} en el {comun.period_text(first)} y el {comun.period_text(second)}, el "
            "máximo de 2007–2013") in chart.subtitle
    markers = [trace for trace in chart.figure.data if trace.mode in ("markers", "markers+text")
               and trace.marker.size == 9 and trace.yaxis == "y"]  # los del primer panel (las etiquetas finales, de 8)
    assert sorted(trace.x[0] for trace in markers) == [comun.date_of(first), comun.date_of(second)]
    assert [trace.text[0] for trace in markers if trace.text] == ["Máximo de 2007–2013"]


# --- SIT-14 -------------------------------------------------------------------------------------

@needs_data
@pytest.mark.parametrize("age", list(acc.AGES))
def test_sit_14_gives_the_tenure_of_households_by_age(age: str) -> None:
    chart = acc.sit_14(age)
    check_chart(chart, "SIT-14")
    assert lines(chart) == {name: color for name, color, _ in acc.SIT_14_LINES.values()}
    table = chart.table.set_index("Año")
    now, first = table.iloc[0], table.iloc[-1]
    market, below, owned = ("Alquiler a precio de mercado (%)", "Alquiler por debajo del precio de mercado (%)",
                            "En propiedad (%)")
    assert chart.subtitle.startswith(f"En {table.index[0]}, el {percent(now[market])} {acc._of_households(age)} ")
    assert f"por debajo de ese precio; en propiedad, el {percent(now[owned])}" in chart.subtitle
    assert (f"En {table.index[-1]} eran el {percent(first[market])}, el {percent(first[below])} y el "
            f"{percent(first[owned])}.") in chart.subtitle
    regimes = [f"{name} (%)" for name, _, _ in acc.SIT_14_LINES.values()]
    assert (table[regimes].sum(axis=1) - 100).abs().max() < 0.5  # los cuatro regímenes suman el 100 %
    split = table[[f"{name} (%)" for name in acc.MORTGAGE.values()]].sum(axis=1, min_count=2).dropna()
    assert len(split) and (split - table.loc[split.index, owned]).abs().max() < 0.5  # con y sin hipoteca: propiedad
    assert f"desde {split.index[-1]}: el INE no la separa antes" in chart.warnings[-1]
    assert ("16 a 29 años" in chart.subtitle) == (age in ("Total", acc.YOUNG))
    assert chart.figure.layout.yaxis.range == (0, 100)
    assert cited_tables(chart.note) == {acc.R06_TABLE} and "Mide hogares" in chart.warnings[0]


@needs_data
def test_sit_14_names_each_age_group_as_it_reads() -> None:
    assert acc._of_households("Total") == "de los hogares de España"
    assert acc._of_households("De 16 a 29 años") == "de los hogares con persona de referencia de 16 a 29 años"
    assert acc._of_households("65 y más años") == "de los hogares con persona de referencia de 65 años o más"
    young = acc.sit_14(acc.YOUNG).table.iloc[0]["Alquiler a precio de mercado (%)"]
    assert acc.sit_14().subtitle.endswith(f"de 16 a 29 años, el {percent(young)} vive de alquiler a precio de mercado.")


@needs_data
def test_sit_14_leaves_out_the_young_without_the_last_year(monkeypatch: pytest.MonkeyPatch,
                                                           fresh_caches: None) -> None:
    """Si el grupo de 16 a 29 años no tiene el último año, el subtítulo de todos los hogares no lo cita (no mezcla
    años) y el del grupo acaba en su último año."""
    r06 = loaders.load_r06()
    last = last_of(r06)
    missing = (r06["edad"] == acc.YOUNG) & (r06["periodo"] == last)
    monkeypatch.setattr(loaders, "load_r06", lambda: r06[~missing])
    total, young = acc.sit_14(), acc.sit_14(acc.YOUNG)
    check_chart(total, "SIT-14")
    check_chart(young, "SIT-14")
    assert total.subtitle.startswith(f"En {last}, ") and "16 a 29 años" not in total.subtitle
    assert young.subtitle.startswith(f"En {int(last) - 1}, el ")


# --- SIT-15 -------------------------------------------------------------------------------------

@needs_data
def test_sit_15_compares_the_overburden_of_spain_and_the_eu() -> None:
    chart = acc.sit_15()
    check_chart(chart, "SIT-15")
    assert lines(chart) == {comun.SPAIN: BLUE, acc.EU_NAME: VERMILLION}  # la leyenda, una vez para los dos paneles
    figure = chart.figure
    assert [note.text for note in figure.layout.annotations[:2]] == list(acc.SIT_15_PANELS.values())
    assert figure.layout.yaxis2.matches == "y"  # la misma escala en los dos paneles
    table = chart.table.set_index("Año")
    columns = {(tenure, place): f"{panel}: {name} (%)" for tenure, panel in acc.SIT_15_PANELS.items()
               for place, name in ((comun.SPAIN, comun.SPAIN), (acc.EU_NAME, acc.EU_NAME))}
    now = table.iloc[0]
    spain, eu = now[columns[acc.TOTAL, comun.SPAIN]], now[columns[acc.TOTAL, acc.EU_NAME]]
    tenants = table[columns[acc.MARKET_TENANTS, comun.SPAIN]]
    assert chart.subtitle.startswith(f"En {table.index[0]}, el {percent(spain)} de la población de España ")
    assert f"(UE: {percent(eu)})" in chart.subtitle
    assert f"el {percent(tenants.iloc[0])} (UE: {percent(now[columns[acc.MARKET_TENANTS, acc.EU_NAME]])})" in (
        chart.subtitle)
    assert f"el máximo de España fue del {percent(tenants.max())}, en {tenants.idxmax()}." in chart.subtitle
    eu_years = table[columns[acc.TOTAL, acc.EU_NAME]].dropna().index
    assert f"empieza en {eu_years[-1]}." in chart.warnings[1]
    assert cited_tables(chart.note) == {"dataset ilc_lvho07a", "dataset ilc_lvho07c"}
    assert "Mide personas, no hogares." in chart.warnings[0]


def test_sit_15_flags_join_consecutive_years() -> None:
    rows = pd.DataFrame({"codigo": ["ES", "ES", "ES", "ES", acc.EU], "tenencia": [acc.TOTAL] * 4 + [acc.MARKET_TENANTS],
                         "bandera": ["e", "e", "e", "b", "p"], "periodo": ["2014", "2015", "2017", "2008", "2025"]})
    assert acc._flags_text(rows, {"ES": "España", acc.EU: "UE"}) == (
        "estimado (España, toda la población, 2014–2015, 2017); ruptura de la serie (España, toda la población, 2008); "
        "provisional (UE, inquilinos a precio de mercado, 2025)")


@needs_data
def test_sit_15_gives_the_tenants_their_own_last_year(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """Los inquilinos salen de otro dataset de Eurostat: si va un año por detrás, su cifra dice de qué año es."""
    r08 = loaders.load_r08()
    last = last_of(r08[(r08["codigo"] == "ES") & (r08["tenencia"] == acc.TOTAL)])
    lagging = (r08["tenencia"] == acc.MARKET_TENANTS) & (r08["periodo"] == last)
    monkeypatch.setattr(loaders, "load_r08", lambda: r08[~lagging])  # los inquilinos, un año por detrás
    chart = acc.sit_15()
    check_chart(chart, "SIT-15")
    tenants, eu = acc._overburden_series("ES", acc.MARKET_TENANTS), acc._overburden_series(acc.EU, acc.MARKET_TENANTS)
    year = tenants.index[-1]
    assert ind.period_number(year) < ind.period_number(last) and chart.subtitle.startswith(f"En {last}, el ")
    eu_text = f" (UE: {percent(eu[year])})" if year in eu.index else ""
    assert f"Entre los inquilinos a precio de mercado, el {percent(tenants.iloc[-1])} en {year}{eu_text};" in (
        chart.subtitle)


# --- SIT-16 -------------------------------------------------------------------------------------

@needs_data
def test_sit_16_stacks_the_tenure_of_every_eu_country() -> None:
    chart = acc.sit_16()
    check_chart(chart, "SIT-16")
    table = chart.table.set_index("País")
    assert len(table) == 28 and {comun.SPAIN, acc.EU_NAME} <= set(table.index)  # 27 países y la UE
    owners = table["En propiedad (%)"]
    assert owners.is_monotonic_decreasing  # del país con más propietarios al de menos
    parts = [f"{name} (%)" for name, _, _ in acc.SIT_16_PARTS.values()]
    assert (table[parts].sum(axis=1) - 100).abs().max() < 0.5  # los cuatro tramos suman el 100 %
    owned = table[parts[:2]].sum(axis=1)
    assert (owned - owners).abs().max() < 0.2 and (table[parts[2:]].sum(axis=1) - table["De alquiler (%)"]).abs().max(
        ) < 0.2
    figure = chart.figure
    assert figure.layout.barmode == "stack" and [trace.name for trace in figure.data] == [
        name for name, _, _ in acc.SIT_16_PARTS.values()]
    assert {"<b>España</b>", "<b>UE</b>"} <= set(figure.data[0].y)  # España y la UE, en negrita
    countries = owners.drop(acc.EU_NAME)
    place = int((countries > countries[comun.SPAIN]).sum()) + 1
    scope = "" if len(countries) == acc.EU_MEMBERS else " con dato"
    assert (f"el {percent(owners[comun.SPAIN])} de la población de España vive en una vivienda en propiedad, frente al "
            f"{percent(owners[acc.EU_NAME])} en la UE; España ocupa el puesto {place} de los {len(countries)} países"
            f"{scope} por el % de población que vive en propiedad.") in chart.subtitle
    market = table["De alquiler a precio de mercado (%)"]
    assert f"vive el {percent(market[comun.SPAIN])} (UE: {percent(market[acc.EU_NAME])})." in chart.subtitle
    assert cited_tables(chart.note) == {"dataset ilc_lvho02"} and "SIT-14" in chart.warnings[0]


@needs_data
def test_sit_16_takes_the_last_year_with_spain_and_no_other_aggregate(monkeypatch: pytest.MonkeyPatch,
                                                                      fresh_caches: None) -> None:
    """Sin España en el último año de la UE, el gráfico pasa al anterior; un agregado que no es la UE (aquí, una
    zona del euro de prueba) no entra como país."""
    r07 = loaders.load_r07()
    last = last_of(r07[r07["codigo"] == acc.EU])
    before = str(int(last) - 1)
    assert {acc.EU, "ES"} <= set(r07.loc[r07["periodo"] == before, "codigo"])
    euro_area = r07[r07["codigo"] == acc.EU].assign(codigo="EA20", territorio="Zona del euro")  # nivel agregado
    patched = pd.concat([r07[~((r07["codigo"] == "ES") & (r07["periodo"] == last))], euro_area])
    monkeypatch.setattr(loaders, "load_r07", lambda: patched)
    chart = acc.sit_16()
    check_chart(chart, "SIT-16")
    countries = set(r07.loc[(r07["nivel"] == "pais") & (r07["periodo"] == before), "codigo"])
    assert chart.subtitle.startswith(f"En {before}, el ") and len(chart.table) == len(countries) + 1  # y la UE
    assert "Zona del euro" not in set(chart.table["País"]) and chart.figure.layout.xaxis.title.text.endswith(before)
