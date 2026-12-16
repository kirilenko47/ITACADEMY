"""Prueba los gráficos de consecuencias de la página Situación (`src/charts/consecuencias.py`, T06c) con los datos de
`data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las pruebas con `monkeypatch` cambian un cargador para simular series desalineadas (la UE un año por detrás de España,
un trimestre que falta) o datos que hoy no se dan (marcas de Eurostat en otro orden, sin la edición anterior): el
gráfico no se cae y sus textos usan el último dato de cada serie.
"""
from collections.abc import Iterator

import pandas as pd
import pytest

from src.charts import comun
from src.charts import consecuencias as con
from src.charts.estilo import BLUE, CONTEXT, VERMILLION, in_place, number, of_place, percent
from src.data import indicadores as ind
from src.data import loaders, transcritas
from tests.graficos import check_chart, cited_tables, end_texts, lines, needs_data


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía las cachés de datos de los gráficos antes y después: con un cargador cambiado, el gráfico usa los datos
    de la prueba, y la prueba siguiente vuelve a los reales."""
    caches = (con._leaving_age, con._with_parents, con._overcrowding, con._small_space, con._places,
              con._regional_places, con._evictions)  # sin `_homeless` ni `_shacks`, de SIT-22 (retirado en T16b)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


def without_eu_last_year(data: pd.DataFrame) -> pd.DataFrame:
    """Los datos sin el último año de la UE, que es también el de España: España va un año por delante."""
    eu, spain = data["codigo"] == comun.EU, data["codigo"] == "ES"
    last = max(data.loc[eu, "periodo"], key=ind.period_number)
    assert last == max(data.loc[spain, "periodo"], key=ind.period_number)
    return data[~(eu & (data["periodo"] == last))]


def year_before(period: str) -> str:
    return str(int(period) - 1)


# --- SIT-17 -------------------------------------------------------------------------------------

@needs_data
def test_sit_17_compares_the_leaving_age_of_spain_and_the_eu() -> None:
    chart = con.sit_17()
    check_chart(chart, "SIT-17")
    assert lines(chart) == {comun.SPAIN: BLUE, comun.EU_NAME: VERMILLION}
    table = chart.table.set_index("Año")  # del último año al primero
    spain, eu = table["España (años)"].dropna(), table["UE (años)"].dropna()
    now = spain.index[0]
    assert now == eu.index[0]
    assert chart.subtitle.startswith(
        f"En {now}, los jóvenes de España dejan el hogar de sus padres a los {number(spain[now], 1)} años de media, "
        f"{con._years_later(spain[now] - eu[now])} en la UE ({number(eu[now], 1)} años). ")
    first, low = spain.index[-1], spain.min()
    if spain[first] == low:
        assert chart.subtitle.endswith(f" En {first}, a los {number(low, 1)} años, la edad más baja de la serie de "
                                       "España.")
    else:
        assert chart.subtitle.endswith(f" En {first}, a los {number(spain[first], 1)} años; la edad más baja de España "
                                       f"fue de {number(low, 1)} años, en {comun.when_text(spain, low)}.")
    assert end_texts(chart) == [f"España: {number(spain[now], 1)} años", f"UE: {number(eu[now], 1)} años"]
    assert con.LEAVING_NEWS in chart.warnings[0] and "la mitad de los jóvenes" in chart.warnings[0]
    assert chart.warnings[1] == f"La serie de la UE (27 países) empieza en {eu.index[-1]}."
    assert cited_tables(chart.note) == {"dataset yth_demo_030"} and "(D06)" in chart.note


def test_sit_17_reads_the_gap_in_years() -> None:
    assert con._years_later(3.94) == "3,9 años más tarde que"
    assert con._years_later(-0.46) == "0,5 años antes que"
    assert con._years_later(0.04) == "a la misma edad que"


@needs_data
def test_sit_17_gives_spain_its_own_last_year(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    d06 = loaders.load_d06()
    monkeypatch.setattr(loaders, "load_d06", lambda: without_eu_last_year(d06))
    chart = con.sit_17()
    check_chart(chart, "SIT-17")
    last = ind.last_point(ind.series_of(comun.rows_of(d06, codigo="ES")))
    assert chart.subtitle.startswith(f"En {year_before(last.period)}, los jóvenes de España ")
    assert f"años). En {last.period}, a los {number(last.value, 1)} en España. En " in chart.subtitle


@needs_data
def test_sit_17_names_the_flags_of_spain_before_those_of_the_eu(monkeypatch: pytest.MonkeyPatch,
                                                                fresh_caches: None) -> None:
    """Las marcas van en el orden de las líneas (España, la UE), aunque los datos traigan antes las de la UE, y los
    años seguidos se juntan."""
    d06 = loaders.load_d06()
    flagged = pd.concat([d06[d06["codigo"] == comun.EU], d06[d06["codigo"] != comun.EU]]).assign(bandera="")
    flagged.loc[(flagged["codigo"] == comun.EU) & flagged["periodo"].isin(["2010", "2011", "2012"]), "bandera"] = "e"
    flagged.loc[(flagged["codigo"] == "ES") & flagged["periodo"].isin(["2005", "2021"]), "bandera"] = "b"
    monkeypatch.setattr(loaders, "load_d06", lambda: flagged)
    assert con.sit_17().warnings[-1] == (
        "Marcas de Eurostat: ruptura de la serie (España, 2005, 2021); estimado (UE, 2010–2012).")


# --- SIT-19 -------------------------------------------------------------------------------------

@needs_data
@pytest.mark.parametrize("age", list(con.D07_AGES))
def test_sit_19_highlights_the_chosen_age_in_spain_and_the_eu(age: str) -> None:
    chart = con.sit_19(age)
    check_chart(chart, "SIT-19")
    group = age.lower()
    assert lines(chart) == {f"España, {group}": BLUE, f"UE, {group}": VERMILLION}
    context = [trace for trace in chart.figure.data if trace.line.color == CONTEXT]  # las otras edades, en gris
    others = [other for other in con.D07_AGES if other != age]
    assert [trace.name for trace in context] == [f"España, {other.lower()}" for other in others]
    assert all(trace.showlegend is False for trace in context)
    table = chart.table.set_index("Año")
    assert list(table.columns) == [f"España, {each.lower()} (%)" for each in con.D07_AGES] + [f"UE, {group} (%)"]
    spain, eu = table[f"España, {group} (%)"].dropna(), table[f"UE, {group} (%)"].dropna()
    now = spain.index[0]
    assert now == eu.index[0]
    assert chart.subtitle.startswith(
        f"En {now}, el {percent(spain[now])} de las personas {group} de España vive con sus padres, frente al "
        f"{percent(eu[now])} en la UE: {comun.points_text(spain[now] - eu[now])}.")
    first = min(spain.index.intersection(eu.index), key=int)
    assert chart.subtitle.endswith(f" En {first}, primer año con dato de la UE, eran el {percent(spain[first])} en "
                                   f"España y el {percent(eu[first])} en la UE.")
    ends = {f"España, {short} años: {percent(table[f'España, {each.lower()} (%)'].dropna().iloc[0])}"
            for each, short in con.D07_AGES.items()}
    assert set(end_texts(chart)) == ends | {f"UE, {con.D07_AGES[age]} años: {percent(eu.iloc[0])}"}
    young = table[f"España, {con.SIT_19_DEFAULT.lower()} (%)"]
    assert any(f"esta serie, el {percent(young[con.ECH_2020_YEAR])}." in text and con.ECH_2020 in text
               for text in chart.warnings)  # el contraste 11, con la cifra de la serie en 2020
    assert f"La serie de la UE (27 países) empieza en {eu.index[-1]}." in chart.warnings
    flags = next((text for text in chart.warnings if text.startswith("Marcas de Eurostat")), "")
    assert not any(f"UE, {other.lower()}" in flags for other in others)  # solo las de las líneas que se ven
    assert cited_tables(chart.note) == {"dataset ilc_lvps08"}


@needs_data
def test_sit_19_gives_spain_its_own_last_year(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    d07 = loaders.load_d07()
    monkeypatch.setattr(loaders, "load_d07", lambda: without_eu_last_year(d07))
    chart = con.sit_19()
    check_chart(chart, "SIT-19")
    last = ind.last_point(ind.series_of(comun.rows_of(d07, codigo="ES", edad=con.SIT_19_DEFAULT)))
    assert chart.subtitle.startswith(f"En {year_before(last.period)}, el ")
    assert f" En {last.period}, el {percent(last.value)} en España. En " in chart.subtitle


# --- SIT-20 -------------------------------------------------------------------------------------

@needs_data
@pytest.mark.parametrize("view", list(con.SIT_20_VIEWS))
def test_sit_20_gives_the_overcrowding_of_each_group(view: str) -> None:
    chart = con.sit_20(view)
    check_chart(chart, "SIT-20")
    group = con.SIT_20_VIEWS[view]
    assert lines(chart) == {f"España, {group.short}": BLUE, f"UE, {group.short}": VERMILLION}
    context = [trace.name for trace in chart.figure.data if trace.line.color == CONTEXT]
    assert context == ([] if view == "total" else ["España, toda la población"])  # España entera, de contexto
    assert (view == "total") != any(text.startswith(f"{con.CONTEXT_LABEL}: ") for text in end_texts(chart))
    table = chart.table.set_index("Año")
    spain, eu = table[f"España, {group.short} (%)"].dropna(), table[f"UE, {group.short} (%)"].dropna()
    now = spain.index[0]
    text = f"En {now}, el {percent(spain[now])} {group.whom} de España vive en una vivienda hacinada"
    text += f" (UE: {percent(eu[now])})"
    if view != "total":
        text += f"; en toda la población, el {percent(table.loc[now, 'España, toda la población (%)'])}"
    # el mínimo, desde la última ruptura de las series de España: antes, el dato no se compara
    since = con._last_break(view)
    flags = next(text for text in chart.warnings if text.startswith("Marcas de Eurostat"))
    assert since is not None and "ruptura de la serie (España, toda la población, " in flags and since in flags
    recent = spain[[int(year) >= int(since) for year in spain.index]]
    low = recent.min()
    assert chart.subtitle == (f"{text}. Desde {since}, año de la última ruptura que Eurostat marca en las series de "
                              f"España, el dato más bajo {group.whom} fue del {percent(low)}, en "
                              f"{comun.when_text(recent, low)}.")
    own = comun.rows_of(loaders.load_r09(), codigo="ES", edad=group.age, umbral_pobreza=group.poverty)
    marked = ((own["periodo"] == since) & (own["bandera"] == "b")).any()
    assert any(text.startswith(f"Eurostat no marca la ruptura de {since} ") for text in chart.warnings) != marked
    assert chart.warnings[0].startswith("Eurostat llama hacinado a un hogar con menos habitaciones que este mínimo: ")
    assert "no se compara con SIT-21" in chart.warnings[1]
    assert any("Umbral de riesgo de pobreza" in text for text in chart.warnings) == (group.poverty != con.ALL)
    assert f"La serie de la UE (27 países) empieza en {eu.index[-1]}." in chart.warnings
    assert cited_tables(chart.note) == {"dataset ilc_lvho05a"}


@needs_data
def test_sit_20_gives_the_lowest_value_only_with_comparable_years(monkeypatch: pytest.MonkeyPatch,
                                                                   fresh_caches: None) -> None:
    """Sin rupturas, el mínimo es el de toda la serie; con la última en el penúltimo año, no hay mínimo que dar."""
    r09 = loaders.load_r09()
    monkeypatch.setattr(loaders, "load_r09", lambda: r09.assign(bandera=""))
    chart = con.sit_20()
    spain = ind.series_of(comun.rows_of(r09, codigo="ES", edad=con.ALL, umbral_pobreza=con.ALL)).dropna()
    low = spain.min()
    assert chart.subtitle.endswith(f"). El dato más bajo de esta serie en España fue del {percent(low)}, en "
                                   f"{comun.when_text(spain, low)}.")
    assert not any(text.startswith(("Marcas de Eurostat", "Eurostat no marca")) for text in chart.warnings)
    late = year_before(ind.last_point(spain).period)
    monkeypatch.setattr(loaders, "load_r09", lambda: r09.assign(bandera=r09["bandera"].mask(r09["periodo"] == late,
                                                                                              "b")))
    con._overcrowding.clear()
    chart = con.sit_20()
    check_chart(chart, "SIT-20")
    assert chart.subtitle.endswith(")."), chart.subtitle  # termina con el dato de la UE
    assert "más bajo" not in chart.subtitle


@needs_data
def test_sit_20_keeps_one_scale_in_every_view() -> None:
    """Al cambiar de grupo, el eje y no cambia: las vistas se comparan a simple vista."""
    ranges = {tuple(con.sit_20(view).figure.layout.yaxis.range) for view in con.SIT_20_VIEWS}
    assert len(ranges) == 1 and next(iter(ranges))[0] == 0


@needs_data
def test_sit_20_leaves_out_the_eu_without_the_last_year(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    r09 = loaders.load_r09()
    monkeypatch.setattr(loaders, "load_r09", lambda: without_eu_last_year(r09))
    chart = con.sit_20("jovenes")
    check_chart(chart, "SIT-20")
    young = con.SIT_20_VIEWS["jovenes"]
    last = ind.last_point(ind.series_of(comun.rows_of(r09, codigo="ES", edad=young.age, umbral_pobreza=young.poverty)))
    assert chart.subtitle.startswith(f"En {last.period}, el {percent(last.value)} de los jóvenes de 15 a 29 años de "
                                     "España vive en una vivienda hacinada; en toda la población, el ")


# --- SIT-21 -------------------------------------------------------------------------------------

SHARE, FEW = "% de los hogares (al menos)", "Con 15 m² o menos por persona (al menos)"


@needs_data
def test_sit_21_maps_the_households_with_little_space_by_province() -> None:
    chart = con.sit_21()
    check_chart(chart, "SIT-21")
    assert len(chart.figures) == 2 and chart.columns == (3, 2)  # el mapa y el ranking
    spain, provinces = chart.table.iloc[0], chart.table.iloc[1:]
    assert spain["Provincia"] == comun.SPAIN and pd.isna(spain["Puesto"]) and len(provinces) == 52
    # las provincias suman España: los hogares y los que tienen poco espacio (el censo da cifras enteras)
    assert provinces["Hogares"].sum() == spain["Hogares"] and provinces[FEW].sum() == spain[FEW]
    assert spain[SHARE] == pytest.approx(spain[FEW] / spain["Hogares"] * 100)
    assert list(provinces["Puesto"]) == sorted(provinces["Puesto"]) and provinces[SHARE].is_monotonic_decreasing
    low, high = provinces.iloc[-1], provinces.iloc[0]
    assert chart.subtitle == (
        f"Según el Censo de 2021, al menos {number(spain[FEW])} hogares de España, el {percent(spain[SHARE])}, viven "
        f"con 15 m² útiles o menos por persona. Por provincia, la cifra va del {percent(low[SHARE])} de los hogares "
        f"{in_place(low['Provincia'])} al {percent(high[SHARE])} {in_place(high['Provincia'])}.")
    assert chart.formats[SHARE](spain[SHARE]) == number(spain[SHARE], 1)  # un decimal, como el subtítulo
    ranking = chart.figures[1]
    assert ranking.layout.annotations[0].text == f"España: {percent(spain[SHARE])}"
    without = spain["Sin superficie en el censo"] / spain["Hogares"] * 100
    assert f"(el {percent(without)} en España)" in chart.warnings[1] and "Canarias" in chart.warnings[-1]
    shares = provinces["Sin superficie en el censo"] / provinces["Hogares"] * 100  # lo que la cota deja fuera
    most = provinces.loc[shares.idxmax(), "Provincia"]
    assert f" al {percent(shares.max())} de los hogares {in_place(most)}. " in chart.warnings[1]
    assert "m² enteros" in chart.warnings[0] and "de 1 a «5 o más» personas" in chart.warnings[0]
    assert chart.note.startswith("Elaboración propia") and "(G02)" in chart.note
    assert {"59519", "59524"} <= cited_tables(chart.note)


@needs_data
def test_sit_21_compares_the_household_sizes() -> None:
    chart = con.sit_21("tamano")
    check_chart(chart, "SIT-21")
    table = chart.table.set_index("Tamaño del hogar")
    every = table.loc["Todos los hogares"]
    sizes = table.loc[list(con.SIZE_NAMES), SHARE]
    assert pd.isna(table.loc["1 persona", SHARE])  # sin un tramo que dé seguro 15 m² o menos por persona
    parts = table.drop(index="Todos los hogares")
    assert parts["Hogares"].sum() == every["Hogares"] and parts[FEW].sum() == every[FEW]
    (bars,) = chart.figures
    assert list(bars.data[0].x) == list(sizes) and bars.layout.annotations[0].text == (
        f"Todos los hogares: {percent(every[SHARE])}")
    two, three, four, five = sizes
    assert chart.subtitle == (
        f"Según el Censo de 2021, al menos el {percent(five)} de los hogares de cinco o más personas de España vive "
        f"con 15 m² útiles o menos por persona; de los de cuatro, el {percent(four)}; de los de tres, el "
        f"{percent(three)}, y de los de dos, el {percent(two)}. En todos los hogares, al menos el "
        f"{percent(every[SHARE])}.")
    assert "(G02)" not in chart.note and cited_tables(chart.note) == {"59519"}
    assert not any("Canarias" in text or "Por provincia" in text for text in chart.warnings)


# --- SIT-23 -------------------------------------------------------------------------------------

EXISTING, USED, OCCUPANCY = "Plazas existentes (media diaria)", "Plazas ocupadas (media diaria)", "Ocupación (%)"


@needs_data
def test_sit_23_shows_the_places_of_every_edition() -> None:
    chart = con.sit_23()
    check_chart(chart, "SIT-23")
    table = chart.table.set_index("Año").iloc[::-1]  # del primer año al último
    existing, used, occupancy = table[EXISTING], table[USED], table[OCCUPANCY]
    assert (occupancy - used / existing * 100).abs().max() < 1e-9  # la ocupación, calculada
    first, before, last = table.index[0], table.index[-2], table.index[-1]
    assert chart.subtitle == (
        f"En {last}, la red de alojamiento para personas sin hogar tiene {number(existing[last])} plazas de media al "
        f"día, {comun.more_less(ind.change(existing[last], existing[before]))} en {before} y "
        f"{number(existing[last] / existing[first], 1)} veces las de {first}; están ocupadas {number(used[last])}, el "
        f"{percent(occupancy[last])}.")
    figure = chart.figure
    assert figure.layout.barmode == "group" and [trace.name for trace in figure.data] == [
        name for name, _ in con.SIT_23_BARS.values()]
    assert all(trace.text is None for trace in figure.data)  # sin cifras en las barras: el cursor y la tabla
    assert [trace.hovertemplate for trace in figure.data] == [
        f"{name}: %{{y:,.0f}}<extra></extra>" for name, _ in con.SIT_23_BARS.values()]  # el cursor dice cada barra
    line = pd.Timestamp(figure.layout.shapes[0].x0)  # el cambio de método, entre 2020 y 2022
    assert pd.Timestamp("2020-01-01") < line < pd.Timestamp(f"{con.ADULTS_SINCE}-01-01")
    assert any(note.text == f"Desde {con.ADULTS_SINCE}, plazas ocupadas<br>por personas de 18 años o más"
               for note in figure.layout.annotations)
    migrants = con._migrant_places()
    added = migrants - ind.value_before(migrants, con.MIGRANT_GROWTH)
    new = existing[con.MIGRANT_YEAR] - existing[con.ADULTS_SINCE]
    assert any(f"de las {number(new)} plazas que la red ganó de {con.ADULTS_SINCE} a {con.MIGRANT_YEAR}, unas "
               f"{number(round(added, -2))} están en esos centros" in text for text in chart.warnings)
    assert chart.warnings[-1] == (f"La ocupación de la tabla es plazas ocupadas / existentes; en {last}, la tabla "
                                  f"{con.R13_REGIONS_TABLE} del INE da el {percent(occupancy[last])}, la misma cifra.")


@needs_data
def test_sit_23_takes_the_migrant_figures_from_the_press_release() -> None:
    """Las plazas en centros para inmigrantes (R13) y su variación (`MIGRANT_GROWTH`) son las de la cita transcrita de
    la nota de prensa de `MIGRANT_YEAR`."""
    quotes = pd.read_csv(transcritas.FOLDER / "r13.csv", dtype=str)
    quote = quotes.loc[(quotes["periodo"] == con.MIGRANT_YEAR) & (quotes["indicador"] == con.MIGRANT_PLACES), "cita"]
    assert len(quote) == 1
    assert f"fue de {number(con._migrant_places())}, " in quote.iloc[0]
    assert f"un aumento del {number(con.MIGRANT_GROWTH, 1)}% respecto a {con.ADULTS_SINCE}" in quote.iloc[0]


@needs_data
def test_sit_23_compares_the_regions() -> None:
    chart = con.sit_23("comunidades")
    check_chart(chart, "SIT-23")
    table = chart.table.set_index("Comunidad")
    spain, regions = table.iloc[0], table.iloc[1:]
    assert table.index[0] == comun.SPAIN and len(regions) == 19  # 17 comunidades, Ceuta y Melilla
    existing, occupancy = regions[EXISTING], regions[OCCUPANCY]
    assert existing.is_monotonic_decreasing
    assert (occupancy - regions[USED] / existing * 100).abs().max() < 0.2  # la que publica el INE, con un decimal
    _, year = con._regional_places()
    top = existing.head(3)
    assert chart.subtitle.startswith(f"En {year}, {con._with_article(top.index[0])} ({number(top.iloc[0])} plazas), ")
    assert f"suman el {percent(top.sum() / spain[EXISTING] * 100)} de las plazas de España." in chart.subtitle
    assert chart.subtitle.endswith(f"La ocupación va del {percent(occupancy.min())} {of_place(occupancy.idxmin())} al "
                                   f"{percent(occupancy.max())} {of_place(occupancy.idxmax())}.")
    sums = regions[[EXISTING, USED]].sum()
    differ = (sums != spain[[EXISTING, USED]]).any()
    assert any(text.startswith("Las comunidades suman") for text in chart.warnings) == differ
    assert cited_tables(chart.note) == {con.R13_REGIONS_TABLE}


@needs_data
def test_sit_23_names_the_year_of_the_regions() -> None:
    _, year = con._regional_places()
    assert con.sit_23_views() == {"evolucion": "Evolución en España", "comunidades": f"Comunidades en {year}"}


@needs_data
def test_sit_23_keeps_the_year_of_the_2024_note_with_a_new_edition(monkeypatch: pytest.MonkeyPatch,
                                                                   fresh_caches: None) -> None:
    """Con una edición nueva (2026, de prueba), las cifras de la nota de 2024 siguen diciendo su año, y la ocupación
    que el INE publica para 2024 no se compara con la de 2026."""
    r13 = loaders.load_r13()
    last = r13[(r13["nivel"] == "nacional") & r13["indicador"].isin([ind.R13_PLACES, ind.R13_USED])
               & (r13["periodo"] == con.MIGRANT_YEAR)]
    monkeypatch.setattr(loaders, "load_r13", lambda: pd.concat([r13, last.assign(periodo="2026",
                                                                                 valor=last["valor"] * 1.1)]))
    chart = con.sit_23()
    check_chart(chart, "SIT-23")
    assert chart.subtitle.startswith("En 2026, ") and f"{comun.more_less(10.0)} en {con.MIGRANT_YEAR}" in (
        chart.subtitle)
    assert any(text.startswith(f"En {con.MIGRANT_YEAR}, el ") and f"de {con.ADULTS_SINCE} a {con.MIGRANT_YEAR}" in text
               for text in chart.warnings)
    assert not any(text.startswith("La ocupación de la tabla") for text in chart.warnings)


# --- SIT-18 -------------------------------------------------------------------------------------

@needs_data
def test_sit_18_stacks_the_evictions_by_cause() -> None:
    chart = con.sit_18()
    check_chart(chart, "SIT-18")
    wide = con._sit_18_rows(comun.NATIONAL)
    total = wide[con.F09_TOTAL]
    assert (wide[list(con.F09_TYPES)].sum(axis=1) - total).abs().max() <= 1  # el CGPJ: en el 4T 2022, 1 de diferencia
    figure = chart.figure
    assert figure.layout.barmode == "stack" and [(trace.name, trace.marker.color) for trace in figure.data] == [
        (name, color) for name, _, color in con.F09_TYPES.values()]
    last = ind.last_point(total)
    before = f"{int(last.period[:4]) - 1}{last.period[4:]}"
    parts = sorted(((wide.loc[last.period, measure], words) for measure, (_, words, _) in con.F09_TYPES.items()),
                   key=lambda part: -part[0])
    split = loaders.spanish_list([f"{number(value)} {words}" for value, words in parts if value > 0])
    assert chart.subtitle.startswith(
        f"En el {comun.period_text(last.period)} hubo {number(last.value)} lanzamientos en España ({split}), "
        f"{comun.more_less(ind.change(last.value, total[before]))} en el {comun.period_text(before)}. ")
    years = ind.calendar_years(total)
    assert chart.subtitle.endswith(f" En {years.index[-1]} hubo {number(years.iloc[-1])}, frente a "
                                   f"{number(years.iloc[0])} en {years.index[0]}.")
    lowest = ind.lowest_quarters(total)
    assert chart.warnings[-1] == con._third_quarter_note(lowest)
    assert f" de los {len(lowest)} años completos ({lowest.index[0]}–" in chart.warnings[-1]
    assert con.LOPJ in chart.warnings[-1] and "coincide con agosto" in chart.warnings[-1]
    assert [trace.hovertemplate for trace in figure.data] == [
        f"{name}: %{{y:,.0f}}<extra></extra>" for name, _, _ in con.F09_TYPES.values()]
    assert list(chart.table.columns) == ["Trimestre", "Lanzamientos", *[name for name, _, _ in con.F09_TYPES.values()]]
    assert chart.table.iloc[0]["Trimestre"] == comun.period_text(last.period)


def test_sit_18_notes_the_third_quarter_with_enough_years() -> None:
    def note(quarters: list[int]) -> str:
        return con._third_quarter_note(pd.Series(quarters, index=[str(2013 + i) for i in range(len(quarters))]))

    assert note([3, 3, 3]) == ""  # pocos años completos
    assert note([3, 2, 2, 3]) == ""  # no más de la mitad
    assert "que los otros tres en 3 de los 4 años completos (2013–2016): coincide con agosto" in note([3, 3, 2, 3])
    assert "que los otros tres en los 4 años completos (2013–2016): " in note([3, 3, 3, 3])


@needs_data
def test_sit_18_lists_spain_and_the_provinces_in_order() -> None:
    places = con.sit_18_places()
    assert next(iter(places.items())) == (comun.NATIONAL, comun.SPAIN) and len(places) == 51  # Ceuta y Melilla, no
    names = list(places.values())[1:]
    assert names == sorted(names, key=con._ascii) and names.index("Ávila") < names.index("Badajoz")


@needs_data
def test_sit_18_redraws_a_province() -> None:
    chart = con.sit_18("28")
    check_chart(chart, "SIT-18")
    wide = con._sit_18_rows("28")
    assert " lanzamientos en Madrid (" in chart.subtitle
    assert chart.table.iloc[0]["Lanzamientos"] == wide[con.F09_TOTAL].iloc[-1]
    assert chart.warnings == con.sit_18().warnings  # el aviso del tercer trimestre habla de España


def test_sit_18_reads_quarters_without_evictions() -> None:
    def subtitle(before: float, now: float) -> str:
        wide = pd.DataFrame({con.F09_TOTAL: [before, now], **{measure: [0.0, 0.0] for measure in con.F09_TYPES}},
                            index=["2025T3", "2026T3"])
        wide.iloc[1, 2] = now  # todos, por la Ley de Arrendamientos Urbanos
        return con._sit_18_subtitle("Soria", wide)

    assert subtitle(5, 0) == "En el 3T 2026 no hubo lanzamientos en Soria, frente a 5 en el 3T 2025."
    assert subtitle(0, 0) == "En el 3T 2026 no hubo lanzamientos en Soria, ni en el 3T 2025."
    assert subtitle(0, 2) == ("En el 3T 2026 hubo 2 lanzamientos en Soria (2 por la Ley de Arrendamientos Urbanos), "
                              "frente a ninguno en el 3T 2025.")
    assert subtitle(4, 2) == ("En el 3T 2026 hubo 2 lanzamientos en Soria (2 por la Ley de Arrendamientos Urbanos), "
                              f"un {percent(50.0)} menos que en el 3T 2025.")
    assert subtitle(3, 1) == ("En el 3T 2026 hubo 1 lanzamiento en Soria (1 por la Ley de Arrendamientos Urbanos), "
                              f"{comun.more_less(ind.change(1, 3))} en el 3T 2025.")


@needs_data
def test_sit_18_skips_the_comparison_without_the_year_before(monkeypatch: pytest.MonkeyPatch,
                                                             fresh_caches: None) -> None:
    f09 = loaders.load_f09()
    national = f09["nivel"] == "nacional"
    last = max(f09.loc[national, "periodo"], key=ind.period_number)
    before = f"{int(last[:4]) - 1}{last[4:]}"
    monkeypatch.setattr(loaders, "load_f09", lambda: f09[~(national & (f09["periodo"] == before))])
    chart = con.sit_18()
    check_chart(chart, "SIT-18")
    first_sentence = chart.subtitle.split(". ")[0]
    assert first_sentence.startswith(f"En el {comun.period_text(last)} hubo ") and " que en el " not in first_sentence
    assert f" En {before[:4]} hubo " not in chart.subtitle  # ese año ya no está completo


# Las notas de prensa del CGPJ del 2T 2026 frente a la serie (revisión independiente del 2026-11-02, H1).
QUARTERS = [f"{year}T{quarter}" for year in (2024, 2025, 2026) for quarter in (1, 2, 3, 4)][1:-2]  # 2T 2024 … 2T 2026
MADRID_BEFORE = [21.0, 21.0, 23.0, 20.0, 22.0, 28.0, 14.0, 12.0]  # otras causas en Madrid, del 2T 2024 al 1T 2026


def wide_rows(lease: float, other: float, other_before: list[float]) -> pd.DataFrame:
    """Filas de un territorio (`con._sit_18_rows`) que acaban en el 2T 2026: en él, `lease` por la Ley de
    Arrendamientos Urbanos y `other` por otras causas; antes, `other_before` por otras causas."""
    others = [*other_before, other]
    leases = [100.0] * len(other_before) + [lease]
    mortgages = [50.0] * len(others)
    return pd.DataFrame({con.F09_TOTAL: [sum(parts) for parts in zip(leases, mortgages, others)],
                         "Lanzamientos por ejecución hipotecaria": mortgages,
                         con.F09_LEASE: leases, con.F09_OTHER: others}, index=QUARTERS[-len(others):])


def press_rows(spain: tuple[float, float], madrid: tuple[float, float]) -> dict[str, pd.DataFrame]:
    """España y Madrid con estas cifras (Ley de Arrendamientos Urbanos, otras causas) en el 2T 2026."""
    return {comun.NATIONAL: wide_rows(*spain, [400.0] * 8), con.MADRID: wide_rows(*madrid, MADRID_BEFORE)}


def test_sit_18_shows_the_press_notes_when_the_series_differs() -> None:
    note = con._press_notes_note(press_rows((2774, 591), (646, 10)))  # la serie del 30/10/2026
    assert note.startswith(f"En el 2T 2026, las notas de prensa del CGPJ del 16/10/2026 ([España]("
                           f"{con.PRESS_NOTES[comun.NATIONAL].url}) y [Comunidad de Madrid]("
                           f"{con.PRESS_NOTES[con.MADRID].url})) dan 2.244 lanzamientos por la Ley de Arrendamientos "
                           "Urbanos y 1.121 por otras causas en España, y 116 y 540 en Madrid. ")
    assert ("La serie del gráfico, publicada después, da 2.774 y 591 en España, y 646 y 10 en Madrid: el total es el "
            "mismo y 530 lanzamientos de Madrid pasan de otras causas a la Ley de Arrendamientos Urbanos. ") in note
    assert " Del 2T 2024 al 1T 2026, Madrid tuvo entre 12 y 28 lanzamientos por otras causas cada trimestre. " in note
    assert note.endswith(" El CGPJ no explica la diferencia (sin verificar).") and "  " not in note


def test_sit_18_explains_the_press_notes_only_with_what_the_data_say() -> None:
    back = con._press_notes_note(press_rows((2144, 1221), (16, 640)))
    assert "100 lanzamientos de Madrid pasan de la Ley de Arrendamientos Urbanos a otras causas." in back
    elsewhere = con._press_notes_note(press_rows((2300, 1065), (116, 540)))  # cambia otra provincia, con el mismo total
    assert "en Madrid: el total es el mismo. El CGPJ no explica" in elsewhere and " pasan de " not in elsewhere
    assert " Madrid tuvo " not in elsewhere  # Madrid da lo mismo que su nota
    other_total = con._press_notes_note(press_rows((2774, 600), (646, 10)))
    assert "y 646 y 10 en Madrid. Del 2T 2024" in other_total and "el total es el mismo" not in other_total
    short = press_rows((2774, 591), (646, 10))
    short[con.MADRID] = short[con.MADRID].iloc[1:]  # siete trimestres antes del 2T 2026, no ocho
    assert " Madrid tuvo " not in con._press_notes_note(short)
    assert con._between_text(pd.Series([12.0, 12.0])) == "12"


def test_sit_18_skips_the_press_notes_when_the_series_agrees_or_lacks_the_quarter() -> None:
    assert con._press_notes_note(press_rows((2244, 1121), (116, 540))) == ""
    without_quarter = {code: rows.iloc[:-1] for code, rows in press_rows((2774, 591), (646, 10)).items()}
    assert con._press_notes_note(without_quarter) == ""
    assert con._press_notes_note({comun.NATIONAL: press_rows((2774, 591), (646, 10))[comun.NATIONAL]}) == ""
    missing = press_rows((2774, 591), (646, 10))
    missing[con.MADRID].loc["2026T2", con.F09_OTHER] = float("nan")
    assert con._press_notes_note(missing) == ""


@needs_data
def test_sit_18_warns_about_the_press_notes_with_the_figures_of_the_series() -> None:
    chart = con.sit_18()
    rows = {code: con._sit_18_rows(code) for code in con.PRESS_NOTES}
    note = con._press_notes_note(rows)
    figures = {code: con._noted_figures(wide) for code, wide in rows.items()}
    noted = {code: (press.lease, press.other) for code, press in con.PRESS_NOTES.items()}
    assert bool(note) == (None not in figures.values() and figures != noted)
    assert [text for text in chart.warnings if "notas de prensa del CGPJ" in text] == ([note] if note else [])
    if note:
        assert chart.warnings[2] == note  # tras los dos avisos fijos y antes del del tercer trimestre
        (spain_lease, spain_other), (madrid_lease, madrid_other) = figures[comun.NATIONAL], figures[con.MADRID]
        assert (f"da {number(spain_lease)} y {number(spain_other)} en España, y {number(madrid_lease)} y "
                f"{number(madrid_other)} en Madrid") in note
