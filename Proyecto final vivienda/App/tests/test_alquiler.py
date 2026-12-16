"""Prueba los gráficos de alquiler de la página Situación (`src/charts/alquiler.py`, T06b) con los datos de
`data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las pruebas con `monkeypatch` cambian un cargador para simular series desalineadas (una sale antes que otra): el
gráfico no se cae y sus textos usan el último dato de cada serie.
"""
from collections.abc import Iterator

import pandas as pd
import pytest

from src.charts import alquiler as alq
from src.charts import comun
from src.charts.estilo import BLUE, CONTEXT, GREEN, VERMILLION, euros, number, percent
from src.data import indicadores as ind
from src.data import loaders
from tests.graficos import check_chart, cited_tables, end_texts, lines, needs_data


def first_in_legend(chart) -> str:
    """La primera línea de la leyenda: Plotly ordena por `legendrank` (1000 si no se da) y luego por orden."""
    shown = [trace for trace in chart.figure.data if trace.mode == "lines" and trace.showlegend is not False]
    return min(shown, key=lambda trace: 1000 if trace.legendrank is None else trace.legendrank).name


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía las cachés de datos de los gráficos antes y después: con un cargador cambiado, el gráfico usa los datos
    de la prueba, y la prueba siguiente vuelve a los reales."""
    caches = (alq._rent_and_purchase, alq._cpi_rates, alq._rents)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


# --- SIT-08 -------------------------------------------------------------------------------------

def purchase_last(territory: str = comun.NATIONAL) -> str:
    """Último año con la media anual del IPV (P02) del territorio."""
    level = "nacional" if territory == comun.NATIONAL else "ccaa"
    return ind.last_point(ind.series_of(loaders.load_p02(), nivel=level, codigo=territory,
                                        tipo_vivienda=ind.P01_GENERAL, medida=ind.P02_MEAN)).period


@needs_data
def test_sit_08_compares_rent_and_purchase_since_2015() -> None:
    chart = alq.sit_08()
    check_chart(chart, "SIT-08")
    assert lines(chart) == {name: color for name, color, _, _ in alq.SIT_08_LINES.values()}
    assert set(lines(chart).values()) == {BLUE, VERMILLION, GREEN}
    table = chart.table.set_index("Periodo")
    last, base = table.index[0], alq.BASE
    buy, rent = alq.SIT_08_LINES["compra"][3], alq.SIT_08_LINES["alquiler"][3]
    assert table.loc[base, buy] == pytest.approx(100.0) and table.loc[base, rent] == pytest.approx(100.0)
    assert chart.subtitle.startswith(f"De {base} a {last}, en España, ")
    assert percent(table.loc[last, buy] - 100) in chart.subtitle and percent(table.loc[last, rent] - 100) in (
        chart.subtitle)
    new, existing = table.loc[last, alq.SIT_08_RATES["var_nuevos"]], table.loc[last, alq.SIT_08_RATES["var_existentes"]]
    assert f"un {percent(abs(new))} en los contratos nuevos" in chart.subtitle
    assert f"un {percent(abs(existing))} en los que ya existían" in chart.subtitle
    assert cited_tables(chart.note) == {"59056", "59004", "79540"} and "Estadística experimental" in chart.note
    assert "alquileres de vivienda habitual declarados en el IRPF" in chart.warnings[0]
    newer = f"El IPV ya tiene la media de {purchase_last()}: el gráfico acaba en {last}, el último año del IPVA."
    assert (newer in chart.warnings) == (ind.period_number(purchase_last()) > ind.period_number(last))
    assert "territorio fiscal común" in chart.warnings[-1]  # España: el IPVA no cubre Navarra ni el País Vasco
    assert [text.split(":")[0] for text in end_texts(chart)] == ["Compra", "Alquiler", "Contratos nuevos"]


@needs_data
def test_sit_08_draws_every_region_with_rent_index() -> None:
    places = alq.sit_08_places()
    assert list(places)[0] == comun.NATIONAL and len(places) == 18  # España, 15 comunidades, Ceuta y Melilla
    assert "15" not in places and "16" not in places  # Navarra y el País Vasco: sin IPVA
    for territory in places:
        chart = alq.sit_08(territory)
        check_chart(chart, "SIT-08")
        assert any("territorio fiscal común" in text for text in chart.warnings) == (territory == comun.NATIONAL)
        # El aviso de la línea verde: el primer año de los contratos nuevos es el índice general del año anterior
        # por su variación anual (publicada con un decimal: de ahí la tolerancia).
        rows = alq._sit_08_rows(territory)
        first = rows["nuevos"].first_valid_index()
        before = str(int(first) - 1)
        chained = rows.loc[before, "alquiler"] * (1 + rows.loc[first, "var_nuevos"] / 100)
        assert rows.loc[first, "nuevos"] == pytest.approx(chained, rel=6e-4), territory
        assert f"desde {first}, y sus cifras muestran que ese índice parte del general de {before}:" in (
            chart.warnings[1])
    madrid = alq.sit_08("13").table.set_index("Periodo")  # la tabla va del último año al primero
    assert alq.sit_08("13").subtitle.startswith(f"De {alq.BASE} a {madrid.index[0]}, en la Comunidad de Madrid, ")


@needs_data
def test_sit_08_ends_in_the_last_year_of_the_ipva(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """El IPVA sale más tarde que el IPV: el gráfico acaba en el último año con los dos índices y dice que el IPV
    ya tiene uno más."""
    a01 = loaders.load_a01()
    last = max(a01["periodo"], key=ind.period_number)
    monkeypatch.setattr(loaders, "load_a01", lambda: a01[a01["periodo"] != last])  # el IPVA, un año por detrás
    chart = alq.sit_08()
    check_chart(chart, "SIT-08")
    before = str(int(last) - 1)
    assert chart.subtitle.startswith(f"De {alq.BASE} a {before}, en España, ") and chart.table.iloc[0]["Periodo"] == (
        before)
    assert f"El IPV ya tiene la media de {purchase_last()}: el gráfico acaba en {before}, el último año del IPVA." in (
        chart.warnings)


# --- SIT-09 -------------------------------------------------------------------------------------

@needs_data
def test_sit_09_gives_the_rent_cpi_against_the_general_cpi() -> None:
    chart = alq.sit_09()
    check_chart(chart, "SIT-09")
    assert lines(chart) == {alq.CPI_NAME: CONTEXT, alq.RENT_CPI_NAME: VERMILLION}
    assert first_in_legend(chart) == alq.RENT_CPI_NAME  # la serie del gráfico, antes que la referencia gris
    table = chart.table
    rent, cpi = table["Alquiler de vivienda: variación anual (%)"], table["IPC general: variación anual (%)"]
    newest = table.iloc[0]
    assert chart.subtitle.startswith(f"En {newest['Mes']}, en un año, ")
    assert percent(abs(rent.iloc[0])) in chart.subtitle and percent(abs(cpi.iloc[0])) in chart.subtitle
    series = alq._rent_cpi()
    assert list(series.round(1)) == list(rent.round(1))[::-1]  # la tabla, del último mes al primero
    assert f"como mucho un {percent(rent.max())} en un año ({comun.when_text(series, rent.max())})" in chart.subtitle
    assert f"({comun.when_text(series, rent.min())})." in chart.subtitle
    assert table.iloc[-1]["Mes"] == "enero de 2002" and cpi.notna().all()
    assert cited_tables(chart.note) == {"76127", "76125"} and chart.note.startswith("Fuente:")
    labels = [trace.text[0] for trace in chart.figure.data if trace.mode == "markers+text"]
    assert labels == [f"Máximo: {percent(rent.max(), signed=True)}", f"Mínimo: {percent(rent.min(), signed=True)}"]
    extremes = [trace.x[0] for trace in chart.figure.data if trace.mode in ("markers", "markers+text")
                and trace.marker.size == 9]  # los puntos de `estilo.marker` (las etiquetas finales, de 8)
    tied = series[(series == rent.max()) | (series == rent.min())].index
    assert sorted(extremes) == [comun.date_of(period) for period in tied]  # un punto en cada mes empatado


@needs_data
def test_sit_09_says_which_month_the_cpi_has_reached(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """Si el IPC general no tiene aún el último mes del alquiler, cada tasa va con su mes."""
    last = alq._rent_cpi().index[-1]
    p09 = loaders.load_p09()
    monkeypatch.setattr(loaders, "load_p09", lambda: p09[p09["periodo"] != last])  # el IPC, un mes por detrás
    chart = alq.sit_09()
    check_chart(chart, "SIT-09")
    rent, cpi = alq._rent_cpi(), alq._cpi_rates()
    assert ind.period_number(cpi.index[-1]) < ind.period_number(last)
    assert chart.subtitle.startswith(
        f"En {comun.period_text(last)}, el alquiler que pagan los inquilinos {comun.rise(rent.iloc[-1])} en un año; el "
        f"IPC general {comun.rise(cpi.iloc[-1])} en {comun.period_text(cpi.index[-1])}, su último dato. Desde ")
    assert pd.isna(chart.table.iloc[0]["IPC general: variación anual (%)"])
    assert sorted(end_texts(chart)) == sorted([f"Alquiler: {percent(rent.iloc[-1])}", f"IPC: {percent(cpi.iloc[-1])}"])


# --- SIT-10 -------------------------------------------------------------------------------------

SIT_10_COLUMNS = {"m2": "Alquiler mediano (€/m² al mes", "esfuerzo": "Esfuerzo (%"}


@needs_data
@pytest.mark.parametrize("view", list(alq.SIT_10_VIEWS))
def test_sit_10_maps_and_ranks_rent_by_province(view: str) -> None:
    chart = alq.sit_10(view)
    check_chart(chart, "SIT-10")
    assert len(chart.figures) == 2 and chart.columns == (3, 2)
    table = chart.table.set_index("Provincia")
    assert len(table) == 52 and table["Puesto"].dropna().is_monotonic_increasing
    assert len([trace for trace in chart.figures[0].data if trace.fill == "toself"]) == 52
    column = next(c for c in table.columns if c.startswith(SIT_10_COLUMNS[view]))
    values = table[column].dropna()
    top, bottom = values.idxmax(), values.idxmin()
    assert top in chart.subtitle and bottom in chart.subtitle and table.index[0] == top  # puesto 1, el más alto
    median = values.median()
    shown = euros(median, "€/m²", 1) if view == "m2" else percent(median)
    assert f"La mediana de las {len(values)} provincias" in chart.subtitle and shown in chart.subtitle
    ranking = chart.figures[1]
    assert len(ranking.data[0].y) == 2 * comun.RANKING_ENDS + 1
    assert ranking.layout.annotations[0].text == f"{alq.PROVINCES_MEDIAN}: {shown}"
    assert "SERPAVI no da la mediana de España" in " ".join(chart.warnings)
    assert "Líneas límite" in chart.note
    assert ("53689" in cited_tables(chart.note)) == (view == "esfuerzo")  # la renta (R04), solo en su vista
    if view == "esfuerzo":
        missing = sorted(table.index[table[column].isna()])
        if missing:  # con la renta de 2024, SERPAVI ya tiene Araba/Álava y Bizkaia: no falta ninguna
            assert f"Sin esfuerzo en {' y '.join(missing)}" in " ".join(chart.warnings)
        else:
            assert not any(text.startswith("Sin esfuerzo en ") for text in chart.warnings)
        row = table.loc[top]
        rent = next(c for c in table.columns if c.startswith("Alquiler mensual mediano") and c.endswith(
            f"{chart.subtitle[3:7]})"))
        income = next(c for c in table.columns if c.startswith("Renta neta"))
        assert row[column] == pytest.approx(row[rent] * 12 / row[income] * 100)


@needs_data
def test_sit_10_says_how_common_flats_are() -> None:
    year, share = ind.share_of_flats(alq.loaders.load_a04())
    assert 80 < share < 95  # los pisos son la gran mayoría de las viviendas alquiladas
    assert alq.sit_10().warnings[0].startswith(f"Alquiler de los pisos (vivienda colectiva), el {percent(share)} de "
                                               f"las viviendas alquiladas de SERPAVI en {year}")


def test_sit_10_hover_says_which_series_is_missing() -> None:
    periods = {"ultimo": "2024", "renta": "2023"}
    empty = pd.Series({"m2": None, "alquiler_ultimo": None, "alquiler": None, "renta": None, "esfuerzo": None},
                      dtype=float)
    assert alq._sit_10_hover("esfuerzo", empty, periods) == "Sin alquiler de 2023 en SERPAVI"
    assert alq._sit_10_hover("esfuerzo", empty.fillna({"alquiler": 600.0}), periods) == (
        "Sin renta de 2023 en el Atlas del INE")
    assert alq._sit_10_hover("m2", empty, periods) == "Sin dato en 2024"
    assert alq._sit_10_hover("m2", empty.fillna({"m2": 12.5}), periods) == f"{euros(12.5, '€/m²', 1)} al mes (2024)"


@needs_data
@pytest.mark.parametrize("view", list(alq.SIT_10_VIEWS))
def test_sit_10_table_when_income_reaches_the_last_rent_year(view: str, monkeypatch: pytest.MonkeyPatch,
                                                             fresh_caches: None) -> None:
    """Con la renta del último año de SERPAVI, el alquiler mensual sale en una sola columna (ejecución de datos
    40409888019: el Atlas del INE llegó al año de SERPAVI y la tabla repetía el nombre de la columna)."""
    r04 = loaders.load_r04()
    periods = ind.rent_effort(loaders.load_a04(), r04)[1]
    if periods["renta"] != periods["ultimo"]:  # con los datos de antes de octubre de 2026, la renta del año siguiente
        newest = r04[r04["periodo"] == periods["renta"]].assign(periodo=periods["ultimo"])
        monkeypatch.setattr(loaders, "load_r04", lambda: pd.concat([r04, newest], ignore_index=True))
    chart = alq.sit_10(view)
    check_chart(chart, "SIT-10")
    last = periods["ultimo"]
    assert [c for c in chart.table.columns if c.startswith("Alquiler mensual mediano")] == [
        f"Alquiler mensual mediano (€, {last})"]
    assert f"Esfuerzo (%, {last})" in chart.table.columns and set(chart.formats) <= set(chart.table.columns)


@needs_data
def test_sit_10_takes_the_last_year_with_rent_and_income(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """Sin la renta del último año común, el esfuerzo pasa al año anterior que tienen las dos series; sin la renta
    de una provincia (aquí, Madrid), el aviso y el cursor dicen que falta la renta, no el alquiler."""
    r04 = loaders.load_r04()
    year = ind.rent_effort(loaders.load_a04(), r04)[1]["renta"]
    madrid = (r04["nivel"] == "provincia") & (r04["codigo"] == "28")
    monkeypatch.setattr(loaders, "load_r04", lambda: r04[(r04["periodo"] != year) & ~madrid])
    chart = alq.sit_10("esfuerzo")
    check_chart(chart, "SIT-10")
    earlier = alq._rents()[1]["renta"]
    assert ind.period_number(earlier) < ind.period_number(year)
    assert chart.subtitle.startswith(f"En {earlier}, un año de alquiler mediano de un piso equivale al ")
    assert f"Esfuerzo (%, {earlier})" in chart.table.columns
    no_income = next(text for text in chart.warnings if text.endswith(f"el Atlas no tiene su renta de {earlier}."))
    assert no_income.startswith("Sin esfuerzo en ") and "Madrid" in no_income
    hover = next(trace.text for trace in chart.figures[0].data if trace.name == "28")
    assert f"Sin renta de {earlier} en el Atlas del INE" in hover


# --- SIT-11 -------------------------------------------------------------------------------------

@needs_data
@pytest.mark.parametrize("view", list(alq.SIT_11_VIEWS))
def test_sit_11_ranks_the_rent_rise_since_2015(view: str) -> None:
    chart = alq.sit_11(view)
    check_chart(chart, "SIT-11")
    table = chart.table
    change = next(c for c in table.columns if c.startswith("Variación"))
    assert table["Puesto"].is_monotonic_increasing and table[change].is_monotonic_decreasing
    assert (table[f"IPVA {alq.BASE}"].round(6) == 100).all()  # la base del índice
    first, last = table.iloc[0], table.iloc[-1]
    name = "Provincia" if view == "provincias" else "Municipio"
    assert f"{first[name]} ({percent(first[change], signed=True)})" in chart.subtitle
    assert f"{last[name]} ({percent(last[change], signed=True)})" in chart.subtitle
    down = int((table[change].round(1) < 0).sum())
    if down:  # "y baja en Berja" si baja solo uno; "y baja más en" si bajan varios
        assert f" y {'baja en' if down == 1 else 'baja más en'} {last[name]} (" in chart.subtitle
    assert chart.figure.layout.annotations[0].text.startswith(f"{comun.SPAIN}: +")
    low, high = chart.figure.layout.xaxis.range  # sitio para la cifra de las barras de los dos extremos
    assert low <= min(table[change].min(), 0.0) and high > table[change].max()
    if view == "provincias":
        assert len(table) == 48 and "con dato" in chart.subtitle  # 52 provincias menos las de Navarra y el País Vasco
        assert cited_tables(chart.note) == {"59058"}
    else:
        assert len(table) > 600 and "Provincia" in table.columns
        assert f"en los {number(len(table))} municipios de más de 10.000 habitantes" in chart.subtitle
        assert cited_tables(chart.note) == {"59060", alq.G01_PROVINCES}  # la provincia de cada municipio sale de G01
        assert "no tienen el de 2015 y no entran" in chart.warnings[-1]


@needs_data
@pytest.mark.parametrize("view", list(alq.SIT_11_VIEWS))
def test_sit_11_reads_well_when_every_place_rises_and_one_is_left_out(view: str,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    table, last, _ = alq._rent_changes(view)
    rising = table[table["variacion"].round(1) > 0]  # España sube: se queda
    monkeypatch.setattr(alq, "_rent_changes", lambda view_key: (rising, last, 1))
    chart = alq.sit_11(view)
    check_chart(chart, "SIT-11")
    noun = "provincia" if view == "provincias" else "municipio"
    assert chart.warnings[-1] == f"1 {noun} con dato de {last} no tiene el de {alq.BASE} y no entra."
    count = len(rising) - 1  # sin España
    everywhere = f"sube en las {count} provincias con dato" if view == "provincias" else "el alquiler sube en todos"
    assert everywhere in chart.subtitle and " y menos en " in chart.subtitle


# --- SIT-12 -------------------------------------------------------------------------------------

@needs_data
def test_sit_12_gives_the_update_index_with_two_decimals() -> None:
    chart = alq.sit_12()
    check_chart(chart, "SIT-12")
    assert lines(chart) == {alq.CPI_NAME: CONTEXT, alq.IRAV_NAME: BLUE} and first_in_legend(chart) == alq.IRAV_NAME
    table = chart.table
    irav, cpi = table["IRAV (%)"], table["IPC general: variación anual (%)"]
    assert table.iloc[-1]["Mes"] == "noviembre de 2024"
    assert f"es del {percent(irav.iloc[0], 2)}, frente al {percent(cpi.iloc[0])}" in chart.subtitle
    assert percent(irav.min(), 2) in chart.subtitle and percent(irav.max(), 2) in chart.subtitle
    assert (irav <= cpi + 0.05).all()  # el mínimo de tres tasas no pasa del IPC (redondeado a un decimal)
    assert "BOE-A-2024-26685" in chart.warnings[0] and cited_tables(chart.note) == {"72975", "76125"}
    assert sorted(end_texts(chart)) == [f"IPC: {percent(cpi.iloc[0])}", f"IRAV: {percent(irav.iloc[0], 2)}"]


@needs_data
def test_sit_12_leaves_out_the_cpi_of_a_month_it_lacks(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    last = alq._irav().index[-1]
    p09 = loaders.load_p09()
    monkeypatch.setattr(loaders, "load_p09", lambda: p09[p09["periodo"] != last])  # el IPC, un mes por detrás
    chart = alq.sit_12()
    check_chart(chart, "SIT-12")
    irav = alq._irav()
    assert chart.subtitle.startswith(f"En {comun.period_text(last)}, el índice para actualizar los contratos de "
                                     f"alquiler de vivienda (IRAV) es del {percent(irav.iloc[-1], 2)}. Desde ")
    assert pd.isna(chart.table.iloc[0]["IPC general: variación anual (%)"]) and len(end_texts(chart)) == 2
