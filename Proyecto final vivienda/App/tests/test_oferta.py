"""Prueba los gráficos de la sección Oferta de la página Causas (`src/charts/oferta.py`, T07b) con los datos de
`data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las pruebas con `monkeypatch` cambian un cargador o una constante para simular datos que hoy no se dan (una serie que
se adelanta a las demás, visados al día, una provincia o España sin dato, otra cifra de España en la OCDE): el gráfico
no se cae y sus textos siguen a los datos.
"""
from collections.abc import Callable, Iterator

import numpy as np
import pandas as pd
import pytest

from src.charts import oferta as of
from src.charts.comun import BUILT_NOTE, EPA_PRESS, SPAIN, above_below, date_of, period_text, rows_of, versus_peak
from src.charts.estilo import (BLUE, CONTEXT, GREEN, ORANGE, REFERENCE, VERMILLION, euros, in_place, number,
                               percent)
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import frequency
from tests.graficos import check_chart, cited_tables, end_texts, lines, needs_data

MIVAU = "tabla {} del Boletín online del MIVAU"
MITMS = "tabla {} del Boletín estadístico online del MITMS"
# Visados (O05), por la clave de la columna `tabla`: la tabla del MITMS y la 1.5 del Banco de España, que publica la
# misma serie y da los meses que la del MITMS aún no trae.
PERMITS_TABLES = {"09010600": MITMS.format("09010600"),
                  "si_1_5": "tabla 1.5 de la Síntesis de indicadores del Banco de España"}


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía las cachés de datos de los gráficos antes y después: con un cargador cambiado, el gráfico usa los datos
    de la prueba, y la prueba siguiente vuelve a los reales."""
    caches = (of._construction, of._permits, of._stock, of._non_habitual, of._costs, of._finished, of._social)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


def drawn_lines(chart: of.Chart) -> dict[str, str]:
    """Nombre y color de todas las líneas de la figura, también las que no van en la leyenda."""
    return {trace.name: trace.line.color for trace in chart.figure.data if getattr(trace, "mode", None) == "lines"}


def months_until(loader: Callable[[], pd.DataFrame], last: str) -> Callable[[], pd.DataFrame]:
    """El cargador, sin los meses posteriores a `last` (los años se quedan)."""
    data = loader()
    keep = [frequency(period) != "M" or ind.period_number(period) <= ind.period_number(last)
            for period in data["periodo"]]
    return lambda: data[keep]


def last_month(data: pd.DataFrame) -> str:
    return max((period for period in data["periodo"] if frequency(period) == "M"), key=ind.period_number)


# --- CAU-07 -------------------------------------------------------------------------------------

@needs_data
def test_cau_07_shows_completed_homes_by_year_and_twelve_month_sums() -> None:
    chart = of.cau_07()
    check_chart(chart, "CAU-07")
    years, months = of._construction()
    bars = chart.figure.data[0]
    assert (bars.name, bars.marker.color, len(bars.x)) == ("Viviendas terminadas", VERMILLION, len(years))
    assert drawn_lines(chart) == {name: color for name, _, color in of.CAU_07_LINES.values()}
    first_line = next(trace for trace in chart.figure.data if getattr(trace, "mode", None) == "lines")
    assert first_line.x[0] == date_of(of.LINES_FROM)
    table = years.dropna().set_index("periodo")
    assert np.allclose(table["terminadas"], table["libres_terminadas"] + table["protegidas"])  # O03 = O01 + O02
    year = table.index[-1]
    row = table.loc[year]
    assert chart.subtitle.startswith(f"En {year} se terminaron {number(row['terminadas'])} viviendas: "
                                     f"{number(row['libres_terminadas'])} libres y {number(row['protegidas'])} "
                                     "protegidas, ")
    sums = months.dropna().set_index("periodo")
    last = sums.index[-1]
    if last != f"{year}M12":
        latest = sums.loc[last]
        assert (f" En los 12 meses hasta {period_text(last)} se iniciaron {number(latest['libres_iniciadas'])} "
                "viviendas libres") in chart.subtitle
        assert chart.subtitle.endswith(f", y se terminaron {number(latest['terminadas'])}: "
                                       f"{number(latest['libres_terminadas'])} libres y "
                                       f"{number(latest['protegidas'])} protegidas.")
    assert {f"{short}: {number(sums.loc[last, column])}" for column, (_, short, _) in of.CAU_07_LINES.items()} \
        == set(end_texts(chart)) - {f"Banco de España,<br>{of.BDE_BUILT_YEAR}: {number(of.BDE_BUILT)}"}


@needs_data
def test_cau_07_table_gives_every_twelve_month_sum_and_the_years_before() -> None:
    """La suma de 12 meses que acaba en diciembre es el año: la tabla da los años antes de la primera suma."""
    chart = of.cau_07()
    years, months = of._construction()
    shown = chart.table.set_index("12 meses hasta")
    first = ind.period_number(months["periodo"].iloc[0])
    earlier = [year for year in years["periodo"] if ind.period_number(f"{year}M12") < first]
    assert len(shown) == len(earlier) + len(months)
    assert shown.index[0] == period_text(months["periodo"].iloc[-1])
    assert shown.index[-1] == period_text(f"{years['periodo'].iloc[0]}M12")
    by_year = years.set_index("periodo")
    for year in (earlier[-1], months["periodo"].iloc[0][:4], by_year.index[-1]):  # de las tablas anuales y de meses
        assert shown.loc[period_text(f"{year}M12"), "Viviendas terminadas"] == by_year.loc[year, "terminadas"]


@needs_data
def test_cau_07_marks_and_explains_the_bank_of_spain_figure() -> None:
    chart = of.cau_07()
    built = of._construction()[0].set_index("periodo")["terminadas"]
    gap = built[of.BDE_BUILT_YEAR] - of.BDE_BUILT
    assert f"Banco de España,<br>{of.BDE_BUILT_YEAR}: {number(of.BDE_BUILT)}" in [
        note.text for note in chart.figure.layout.annotations]
    assert any(list(trace.y) == [of.BDE_BUILT] for trace in chart.figure.data)  # el punto
    previous = str(int(of.BDE_BUILT_YEAR) - 1)
    assert chart.warnings[0].startswith(
        f"El Banco de España da {number(of.BDE_BUILT)} viviendas terminadas en {of.BDE_BUILT_YEAR} "
        f"({percent(of.BDE_BUILT_CHANGE, 0, signed=True)} frente a {previous}; Informe Anual 2025, p. 133, con "
        f"cierre de datos el 1 de junio de 2026), y el MIVAU, {number(built[of.BDE_BUILT_YEAR])} "
        f"({percent(ind.change(built[of.BDE_BUILT_YEAR], built[previous]), signed=True)})")
    if abs(gap) > of.BDE_ROUNDING / 2:
        assert chart.warnings[0].endswith(f", {number(abs(gap))} {'más' if gap > 0 else 'menos'}: no coinciden, y la "
                                          "causa de la diferencia no está verificada (contraste 2).")
    assert chart.warnings[1] == f"{BUILT_NOTE} Las iniciadas son solo de vivienda libre (O01)."
    assert f"«{of.O02_ESTIMATED}»" in chart.warnings[-1]
    assert chart.note.startswith("Elaboración propia")
    assert cited_tables(chart.note) == {MIVAU.format(table) for table in (
        "31205000", "31306000", "32100500", "32101000", "32200500", "32201000")}


def test_cau_07_bank_figure_coincides_within_its_rounding(monkeypatch: pytest.MonkeyPatch) -> None:
    """El Banco de España redondea a miles: una diferencia de 500 o menos no es una diferencia."""
    monkeypatch.setattr(of, "BDE_BUILT_YEAR", "2025")
    monkeypatch.setattr(of, "BDE_BUILT", 92_000)
    same = ": coinciden al redondear a miles, como hace el Banco de España (contraste 2)."
    for built in (92_000.0, 92_400.0, 91_500.0):
        change = percent(ind.change(built, 100_980.0), signed=True)
        assert of._bank_text(pd.Series({"2024": 100_980.0, "2025": built})).endswith(
            f", y el MIVAU, {number(built)} ({change}){same}")
    assert of._bank_text(pd.Series({"2024": 100_980.0, "2025": 92_501.0})).endswith(
        ", 501 más: no coinciden, y la causa de la diferencia no está verificada (contraste 2).")
    assert of._bank_text(pd.Series({"2024": 100_980.0, "2025": 91_000.0})).endswith(
        ", 1.000 menos: no coinciden, y la causa de la diferencia no está verificada (contraste 2).")
    assert of._bank_text(pd.Series({"2025": 92_000.0})).endswith(", y el MIVAU, 92.000" + same)  # sin el año anterior


@needs_data
def test_cau_07_without_the_bank_year_has_no_mark(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(of, "BDE_BUILT_YEAR", "1900")
    chart = of.cau_07()
    check_chart(chart, "CAU-07")
    assert not any(list(trace.y) == [of.BDE_BUILT] for trace in chart.figure.data)  # sin el punto
    assert not any("Banco de España" in (note.text or "") for note in chart.figure.layout.annotations)
    assert not any("Banco de España" in text for text in chart.warnings)


@needs_data
def test_cau_07_waits_for_the_four_series(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """Sin el último mes de las calificaciones definitivas (O02), el subtítulo y las líneas acaban en el mes anterior,
    y la tabla da lo que hay."""
    o02 = loaders.load_o02()
    last = last_month(o02)
    monkeypatch.setattr(loaders, "load_o02", lambda: o02[o02["periodo"] != last])
    chart = of.cau_07()
    check_chart(chart, "CAU-07")
    previous = of._construction()[1].dropna().iloc[-1]
    assert ind.period_number(previous["periodo"]) == ind.period_number(last) - 1
    assert f" En los 12 meses hasta {period_text(previous['periodo'])} se iniciaron " in chart.subtitle
    assert f"Protegidas: {number(previous['protegidas'])}" in end_texts(chart)
    newest = chart.table.iloc[0]
    assert newest["12 meses hasta"] == period_text(last)
    assert pd.isna(newest[of.CAU_07_COLUMNS["protegidas"]]) and not pd.isna(newest["Viviendas terminadas"])


@needs_data
def test_cau_07_reads_a_last_december_as_the_year(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    year = max((period for period in loaders.load_o03()["periodo"] if frequency(period) == "A"), key=int)
    for name in ("load_o01", "load_o02", "load_o03"):
        monkeypatch.setattr(loaders, name, months_until(getattr(loaders, name), f"{year}M12"))
    chart = of.cau_07()
    check_chart(chart, "CAU-07")
    started = of._construction()[1].set_index("periodo").loc[f"{year}M12", "libres_iniciadas"]
    assert f". Ese año se iniciaron {number(started)} viviendas libres" in chart.subtitle
    assert "En los 12 meses hasta" not in chart.subtitle


def test_record_text_says_since_when_or_that_it_is_a_record() -> None:
    def monthly(values: list[float]) -> pd.Series:
        return pd.Series(values, index=[f"{2024 + i // 12}M{i % 12 + 1:02d}" for i in range(len(values))])

    assert of._record_text(monthly([9.0] + [5.0] * 12 + [8.0])) == ", la cifra más alta desde enero de 2024"
    assert of._record_text(monthly([1.0] + [5.0] * 12 + [2.0])) == ", la cifra más baja desde enero de 2024"
    assert of._record_text(monthly([1.0, 2.0, 3.0])) == ", la cifra más alta de la serie, que empieza en enero de 2024"
    assert of._record_text(monthly([3.0, 2.0, 1.0])) == ", la cifra más baja de la serie, que empieza en enero de 2024"
    assert of._record_text(monthly([1.0, 9.0, 5.0])) == ""  # hace menos de un año hubo una más alta y una más baja


# --- CAU-08 -------------------------------------------------------------------------------------

@needs_data
def test_cau_08_compares_permits_with_completed_homes_in_twelve_months() -> None:
    chart = of.cau_08()
    check_chart(chart, "CAU-08")
    permits = of._permits()
    assert lines(chart) == {of.PERMITS_NAME: BLUE, "Viviendas terminadas (referencia)": CONTEXT}
    monthly, sums, built = (permits[column].dropna() for column in ("visados_mes", "visados", "terminadas"))
    last = ind.last_point(sums)
    assert monthly.iloc[-12:].sum() == last.value
    assert chart.subtitle.startswith(f"En los 12 meses hasta {period_text(last.period)} se visaron "
                                     f"{number(last.value)} viviendas de obra nueva")
    peak = ind.extreme(sums)
    if peak.period != last.period:
        assert (f" El máximo fue de {number(peak.value)}, en los 12 meses hasta {period_text(peak.period)}."
                in chart.subtitle)
    assert set(end_texts(chart)) == {f"{period_text(last.period)}: {number(last.value)}",
                                     f"{period_text(built.index[-1])}: {number(built.iloc[-1])}"}
    assert list(chart.table.columns) == ["Mes", *of.CAU_08_COLUMNS.values()]
    newest = max((monthly.index[-1], built.index[-1]), key=ind.period_number)
    assert chart.table["Mes"].iloc[0] == period_text(newest)
    o05 = loaders.load_o05()
    used = set(o05.loc[(o05["nivel"] == "nacional") & (o05["frecuencia"] == "M"), "tabla"])  # los meses del gráfico
    assert "09010600" in used
    assert cited_tables(chart.note) == {*(PERMITS_TABLES[table] for table in used), MIVAU.format("31205000"),
                                        MIVAU.format("32101000")}


@needs_data
def test_cau_08_explains_permits_and_why_they_end_earlier() -> None:
    chart = of.cau_08()
    permits = of._permits()
    monthly, built = permits["visados_mes"].dropna(), permits["terminadas"].dropna()
    assert f"([nota metodológica]({of.PERMITS_METHOD})), así que el visado es anterior a la obra." in chart.warnings[0]
    assert chart.warnings[0].endswith("Los datos son de los colegios de arquitectos técnicos.")
    behind = ind.period_number(monthly.index[-1]) < ind.period_number(built.index[-1])
    ends = [text for text in chart.warnings if text.startswith("Los visados llegan a")]
    assert len(ends) == behind
    if behind:
        assert ends[0].startswith(f"Los visados llegan a {period_text(monthly.index[-1])} y las viviendas terminadas, "
                                  f"a {period_text(built.index[-1])}")
        notice = (f"«Las publicaciones se han pospuesto por incidencia técnica» "
                  f"(consulta: {period_text(of.PERMITS_CHECKED)}).")
        assert (notice in ends[0]) == (monthly.index[-1] == of.PERMITS_LAST_SEEN)
    assert chart.warnings[-1] == f"En gris, de referencia, las viviendas terminadas. {BUILT_NOTE}"


@needs_data
def test_cau_08_gives_the_mitms_notice_only_with_the_month_it_was_read(monkeypatch: pytest.MonkeyPatch) -> None:
    """El aviso del MITMS se leyó con los visados hasta `PERMITS_LAST_SEEN`: con otro último mes puede no seguir, y
    el gráfico solo dice hasta dónde llega cada serie."""
    monkeypatch.setattr(of, "PERMITS_LAST_SEEN", "1900M01")
    chart = of.cau_08()
    check_chart(chart, "CAU-08")
    assert not any(of.PERMITS_PAGE in text for text in chart.warnings)
    permits = of._permits()
    monthly, built = permits["visados_mes"].dropna(), permits["terminadas"].dropna()
    if ind.period_number(monthly.index[-1]) < ind.period_number(built.index[-1]):
        assert (f"Los visados llegan a {period_text(monthly.index[-1])} y las viviendas terminadas, a "
                f"{period_text(built.index[-1])}.") in chart.warnings


@needs_data
def test_cau_08_drops_the_postponed_notice_when_permits_catch_up(monkeypatch: pytest.MonkeyPatch,
                                                                  fresh_caches: None) -> None:
    last = last_month(loaders.load_o05())
    monkeypatch.setattr(loaders, "load_o03", months_until(loaders.load_o03, last))
    chart = of.cau_08()
    check_chart(chart, "CAU-08")
    assert not any(of.PERMITS_PAGE in text for text in chart.warnings)
    assert chart.table["Mes"].iloc[0] == period_text(last)


def test_cau_08_says_since_when_permits_exceed_completed_homes() -> None:
    def permits(visados: list[float], terminadas: list[float]) -> pd.DataFrame:
        return pd.DataFrame({"visados": visados, "terminadas": terminadas}, index=["2026M01", "2026M02", "2026M03"])

    assert of._ahead_text(permits([5.0, 9.0, 12.0], [6.0, 8.0, 10.0])) == (
        " Las sumas de 12 meses de los visados superan a las de las viviendas terminadas desde febrero de 2026: en "
        "marzo de 2026, 12 frente a 10.")
    assert of._ahead_text(permits([7.0, 9.0, 12.0], [6.0, 8.0, 10.0])).startswith(
        " Las sumas de 12 meses de los visados superan a las de las viviendas terminadas en todos los meses desde "
        "enero de 2026:")
    assert of._ahead_text(permits([7.0, 9.0, 9.0], [6.0, 8.0, 10.0])) == (
        " En los 12 meses hasta marzo de 2026, los visados (9) no llegan a las viviendas terminadas (10).")
    assert of._ahead_text(permits([np.nan] * 3, [6.0, 8.0, 10.0])) == ""


# --- CAU-09 -------------------------------------------------------------------------------------

@needs_data
def test_cau_09_sets_the_housing_stock_against_households() -> None:
    chart = of.cau_09()
    check_chart(chart, "CAU-09")
    stock = of._stock()
    assert set(of.CAU_09_PANELS) <= {note.text for note in chart.figure.layout.annotations}
    assert drawn_lines(chart) == {"Parque de viviendas": VERMILLION, "Hogares (EPA)": BLUE,
                                  "Viviendas por hogar": GREEN}
    bars = [trace for trace in chart.figure.data if trace.type == "bar"]
    assert len(bars) == 1 and bars[0].marker.color == ORANGE and bars[0].x[0] == date_of(stock["periodo"].iloc[0])
    axis = chart.figure.layout.xaxis3  # de fechas: en uno de categorías, una etiqueta en «2025» iría a la posición 2025
    assert axis.type != "category" and pd.Timestamp(axis.range[1]) > date_of(stock["periodo"].iloc[-1])
    assert percent(stock["no_principales_pct"].iloc[-1]) in end_texts(chart)
    first, last = stock.iloc[0], stock.iloc[-1]
    start = stock.set_index("periodo").loc[str(ind.EPA_NEW_BASE)]  # el primer año con la base nueva de la EPA
    assert chart.subtitle.startswith(
        f"A 31 de diciembre de {last['periodo']}, el MIVAU estima {number(last['parque'])} viviendas en España, y la "
        f"EPA da {number(last['hogares'])} hogares en el 4T {last['periodo']}: {number(last['por_hogar'], 2)} "
        f"viviendas por hogar, frente a {number(start['por_hogar'], 2)} a finales de {ind.EPA_NEW_BASE}, el primer año "
        "con la base actual de la EPA.")
    assert (f" Desde entonces, los hogares aumentaron en {number(last['hogares'] - start['hogares'])}, y el parque, "
            f"en {number(last['parque'] - start['parque'])} (") in chart.subtitle
    assert last["parque"] - start["parque"] == pytest.approx(
        (last["principales"] - start["principales"]) + (last["no_principales"] - start["no_principales"]))
    assert chart.subtitle.endswith(f" (el {percent(first['no_principales_pct'])} en {first['periodo']}).")
    table = chart.table
    homes = table["Parque de viviendas (31 de diciembre)"]
    assert table["Año"].iloc[0] == last["periodo"] and table["Año"].iloc[-1] == first["periodo"]
    assert (table["Principales"] + table["No principales"] == homes).all()
    assert np.allclose(table["Viviendas por hogar"], homes / table["Hogares (EPA, 4T)"])
    assert np.allclose(table["No principales (%)"], table["No principales"] / homes * 100)
    ecp = {"60135"} if of._ecp_households(last["periodo"]) else set()  # D01, si el aviso de los hogares da su cifra
    assert cited_tables(chart.note) == {"65269", MIVAU.format("33102000"), *ecp}


@needs_data
def test_cau_09_explains_the_estimate_the_epa_and_the_principal_homes() -> None:
    chart = of.cau_09()
    assert f"([metodología de febrero de 2025]({of.STOCK_METHOD}), p. 3 a 5)" in chart.warnings[0]
    epa = ind.series_of(rows_of(loaders.load_d02(), nivel="nacional"), personas_hogar=ind.D02_TOTAL)
    new = ind.EPA_NEW_BASE
    drop = (epa[f"{new - 1}T4"] - epa[f"{new}T1"]) * ind.D02_UNIT
    assert (f"]({EPA_PRESS})): del 4T {new - 1} al 1T {new}, sus hogares {'bajan' if drop > 0 else 'suben'} en "
            f"{number(abs(drop))}.") in chart.warnings[1]
    last = of._stock().iloc[-1]
    d01 = ind.dated_series(rows_of(loaders.load_d01(), nivel="nacional"), tamano_hogar=ind.D01_TOTAL)
    day = f"{int(last['periodo']) + 1}-01-01"  # el día de la ECP más cercano al 31 de diciembre
    if day in d01.index:
        assert (f"que da otra cifra de hogares: {number(d01[day])} el {period_text(day)}, con los que saldrían "
                f"{number(last['parque'] / d01[day], 2)} viviendas por hogar (contraste 4).") in chart.warnings[1]
    assert chart.warnings[2].startswith("Vivienda principal: la que «es utilizada como residencia habitual de uno o "
                                        f"más hogares» ([metodología del MIVAU]({of.STOCK_METHOD}), p. 4)")
    gap = last["principales"] - last["hogares"]
    assert (f"El MIVAU estima {number(last['principales'])} principales en {last['periodo']}, {number(abs(gap))} "
            f"{'menos' if gap < 0 else 'más'} que hogares da la EPA") in chart.warnings[2]


def test_cau_09_principal_homes_cannot_outnumber_households() -> None:
    """La definición del MIVAU (residencia habitual de uno o más hogares) no deja tener más principales que hogares:
    el aviso lo dice si el MIVAU estima más."""
    def last(principales: float) -> pd.Series:
        return pd.Series({"periodo": "2025", "principales": principales, "hogares": 100.0})

    unverified = ": son estadísticas distintas y la causa de la diferencia no está verificada."
    assert ". Como cada vivienda principal aloja a uno o más hogares, no puede haber más principales que hogares. " \
        in of._principal_text(last(90.0))
    assert of._principal_text(last(90.0)).endswith(
        f"El MIVAU estima 90 principales en 2025, 10 menos que hogares da la EPA{unverified}")
    assert of._principal_text(last(110.0)).endswith(
        f"10 más que hogares da la EPA, aunque con esa definición no podría haber más{unverified}")
    assert of._principal_text(last(100.0)).endswith("El MIVAU estima 100 principales en 2025, tantas como hogares da "
                                                    "la EPA.")


@needs_data
def test_cau_09_gives_the_ecp_households_only_near_the_stock_date() -> None:
    """La ECP (D01) da hogares el día 1 de cada trimestre desde 2021: para el parque del 31 de diciembre de 2020 vale
    el 1 de enero de 2021; para 2019, ninguno queda a un trimestre."""
    d01 = ind.dated_series(rows_of(loaders.load_d01(), nivel="nacional"), tamano_hogar=ind.D01_TOTAL)
    assert of._ecp_households("2020") == ("2021-01-01", d01["2021-01-01"])
    assert of._ecp_households("2019") is None


def test_cau_09_compares_with_the_new_base_only_with_a_later_year() -> None:
    stock = pd.DataFrame({"periodo": ["2020", "2021", "2022"], "hogares": [10.0, 20.0, 26.0],
                          "parque": [30.0, 40.0, 43.0], "principales": [9.0, 19.0, 25.0],
                          "no_principales": [21.0, 21.0, 18.0], "por_hogar": [3.0, 2.0, 43 / 26]})
    assert of._since_new_base(stock) == (", frente a 2,00 a finales de 2021, el primer año con la base actual de la "
                                         "EPA. Desde entonces, los hogares aumentaron en 6, y el parque, en 3 (6 "
                                         "principales más y 3 no principales menos)")
    assert of._since_new_base(stock.iloc[:2]) == "" and of._since_new_base(stock.iloc[[0, 2]]) == ""


# --- CAU-10 -------------------------------------------------------------------------------------

CAU_10_TABLES = {"39364", "39365", "59531", "capa de provincias de la página de SERPAVI del MIVAU"}


@needs_data
@pytest.mark.parametrize("view_key", list(of.CAU_10_VIEWS))
def test_cau_10_maps_and_ranks_each_view(view_key: str) -> None:
    chart = of.cau_10(view_key)
    check_chart(chart, "CAU-10")
    view = of.CAU_10_VIEWS[view_key]
    table, period = of._non_habitual()
    spain = table[table["nivel"] == "nacional"].iloc[0]
    assert len(chart.figures) == 2 and chart.columns == (3, 2)
    assert chart.subtitle.startswith(
        f"El Censo 2021 contó {number(spain['vacias'])} viviendas vacías en España, el {percent(spain['vacias_pct'])} "
        f"de las {number(spain['viviendas'])} viviendas, y {number(spain['esporadico'])} de uso esporádico (el "
        f"{percent(spain['esporadico_pct'])}), según su consumo de electricidad. En {period_text(period)} había "
        f"{number(spain['turisticas'])} viviendas turísticas, el {percent(spain['turisticas_pct'])} de las viviendas "
        "del censo.")
    provinces = table[table["nivel"] == "provincia"]
    shown = provinces.dropna(subset=[view.share])
    low, high = shown.loc[shown[view.share].idxmin()], shown.loc[shown[view.share].idxmax()]
    assert chart.subtitle.endswith(
        f" Por provincia, las {view.name} van del {percent(low[view.share])} de las viviendas {in_place(low['nombre'])} "
        f"al {percent(high[view.share])} {in_place(high['nombre'])}.")
    listing = chart.table
    rank = f"Puesto ({view.label.lower()})"
    assert listing.columns[0] == rank and listing["Provincia"].iloc[0] == SPAIN and pd.isna(listing[rank].iloc[0])
    assert len(listing) == 1 + len(provinces) and listing[rank].iloc[1:].dropna().is_monotonic_increasing
    assert listing["Provincia"].iloc[1] == high["nombre"]
    assert chart.note.startswith("Fuente:" if view_key == "turisticas" else "Elaboración propia")
    assert cited_tables(chart.note) == CAU_10_TABLES


@needs_data
def test_cau_10_explains_the_census_and_the_tourist_homes() -> None:
    chart = of.cau_10()
    table, period = of._non_habitual()
    spain = table[table["nivel"] == "nacional"].iloc[0]
    assert f"([nota de prensa del INE de 30/06/2023]({of.CENSUS_PRESS}), p. 6 y 7)" in chart.warnings[0]
    assert f"([página de la estadística]({of.TOURIST_PAGE}))" in chart.warnings[1]
    assert chart.warnings[2] == (f"Fechas distintas: las vacías y las de uso esporádico son del 1 de enero de 2021, y "
                                 f"las turísticas, de {period_text(period)}. El gráfico no las suma.")
    empty, sporadic = of.CENSUS_PRESS_FIGURES
    press = [text for text in chart.warnings if text.startswith("La nota de prensa del censo")]
    assert len(press) == ((round(spain["vacias"]), round(spain["esporadico"])) != of.CENSUS_PRESS_FIGURES)
    if press:
        assert f"daba {number(empty)} viviendas vacías y {number(sporadic)} de uso esporádico (p. 1)" in press[0]


@needs_data
def test_cau_10_leaves_a_province_without_data_out_of_the_ranking(monkeypatch: pytest.MonkeyPatch,
                                                                   fresh_caches: None) -> None:
    o08 = loaders.load_o08()
    teruel = (o08["nivel"] == "provincia") & (o08["codigo"] == "44")
    monkeypatch.setattr(loaders, "load_o08", lambda: o08[~teruel])
    chart = of.cau_10("turisticas")
    check_chart(chart, "CAU-10")
    listing = chart.table
    assert listing["Provincia"].iloc[-1] == "Teruel" and pd.isna(listing["Puesto (turísticas)"].iloc[-1])
    assert next(trace for trace in chart.figures[0].data if trace.name == "44").text == "Sin dato"
    assert not any("Teruel" in label for label in chart.figures[1].data[0].y)


@needs_data
def test_cau_10_waits_for_both_tourist_tables(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """Si la tabla 39364 (número) llega a un periodo más que la 39365 (%), las turísticas siguen en el último periodo
    con las dos cifras de España, y las tres vistas se dibujan."""
    o08 = loaders.load_o08()
    _, period = of._non_habitual()
    newer = o08[(o08["periodo"] == period) & (o08["medida"] == ind.O08_COUNT)].assign(periodo="2099M05")
    monkeypatch.setattr(loaders, "load_o08", lambda: pd.concat([o08, newer], ignore_index=True))
    of._non_habitual.clear()
    for view_key in of.CAU_10_VIEWS:
        check_chart(of.cau_10(view_key), "CAU-10")
    assert of._non_habitual()[1] == period


@needs_data
def test_cau_10_reads_without_the_tourist_homes_of_spain(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    """Sin las turísticas de España, el subtítulo no las da y el ranking no lleva su línea de referencia."""
    o08 = loaders.load_o08()
    monkeypatch.setattr(loaders, "load_o08", lambda: o08[o08["nivel"] != "nacional"])
    chart = of.cau_10("turisticas")
    check_chart(chart, "CAU-10")
    assert " viviendas turísticas, el " not in chart.subtitle and " Por provincia, las viviendas turísticas van del " \
        in chart.subtitle
    ranking = chart.figures[1]
    assert not ranking.layout.shapes and not ranking.layout.annotations
    spain = chart.table.iloc[0]
    assert spain["Provincia"] == SPAIN and spain.filter(like="Turísticas").isna().all()


def test_cau_10_refuses_an_unknown_view() -> None:
    with pytest.raises(ValueError, match="no tiene la vista"):
        of.cau_10("ocupadas")


# --- CAU-11 -------------------------------------------------------------------------------------

@needs_data
def test_cau_11_indexes_land_costs_and_prices_to_2015() -> None:
    chart = of.cau_11()
    check_chart(chart, "CAU-11")
    costs = of._costs().set_index("periodo")
    assert lines(chart) == {name: color for name, _, color, _ in of.CAU_11_LINES.values()}
    assert any(shape.y0 == shape.y1 == 100 for shape in chart.figure.layout.shapes)  # la referencia
    base = costs[costs.index.str.startswith(of.COST_BASE)]
    assert len(base) == 4 and np.allclose(base[list(of.CAU_11_LINES)].mean(), 100)
    newest = max((ind.last_point(costs[column]).period for column in of.CAU_11_LINES), key=ind.period_number)
    same = all(ind.last_point(costs[column]).period == newest for column in of.CAU_11_LINES)
    start = f"En el {period_text(newest)}, " if same else f"Frente a la media de {of.COST_BASE}, "
    assert chart.subtitle.startswith(f"{start}el precio medio del suelo urbano estaba ")
    land = costs["suelo"].dropna()
    peak = ind.extreme(land)
    if peak.period != land.index[-1]:
        assert (f" El suelo {versus_peak(ind.change(land.iloc[-1], peak.value))}, del {period_text(peak.period)}: "
                f"{euros(land.iloc[-1])} frente a {euros(peak.value)}.") in chart.subtitle
    period = chart.table["Trimestre"]
    assert (period.iloc[0], period.iloc[-1]) == (period_text(costs.index[-1]), period_text(costs.index[0]))
    assert f"([metodología]({of.LAND_METHOD}), p. 3, 7 y 8)" in chart.warnings[0]
    first = min(loaders.load_o10()["periodo"], key=ind.period_number)
    assert (f"de la Síntesis de indicadores del Banco de España, con datos desde {period_text(first)}."
            in chart.warnings[1])
    assert f"([metodología de la base 2015]({of.COST_METHODS['2015']}), introducción)" in chart.warnings[1]
    assert f"([metodología de la base 2021]({of.COST_METHODS['2021']}), p. 2)" in chart.warnings[1]
    assert chart.warnings[1].endswith("no está verificado.")
    assert cited_tables(chart.note) == {"76125", "fichero VDP004_01 de datos abiertos del MIVAU",
                                        "tabla 1.5 de la Síntesis de indicadores del Banco de España"}


def test_cau_11_dates_a_series_that_ends_earlier() -> None:
    costs = pd.DataFrame({"periodo": ["2026T1", "2026T2"], "suelo": [200.0, 210.0], "suelo_100": [130.0, 140.0],
                          "costes_100": [120.0, np.nan], "ipc_100": [110.0, 111.0]})
    assert of._cau_11_subtitle(costs) == (
        f"Frente a la media de 2015, el precio medio del suelo urbano estaba {above_below(40.0)} en el 2T 2026, los "
        f"costes de construcción de edificios, {above_below(20.0)} en el 1T 2026, y el IPC general, "
        f"{above_below(11.0)} en el 2T 2026.")


def test_cau_11_dates_land_without_splitting_its_comparison() -> None:
    """Con el suelo y los costes un trimestre atrás del IPC, cada serie lleva su trimestre detrás de la cifra, y la frase
    no empieza con una fecha que no es la de todas (revisión final del 2026-10-22, aprobado por el usuario)."""
    costs = pd.DataFrame({"periodo": ["2026T2", "2026T3"], "suelo": [200.0, np.nan], "suelo_100": [135.9, np.nan],
                          "costes_100": [136.9, np.nan], "ipc_100": [131.0, 132.5]})
    assert of._cau_11_subtitle(costs) == (
        f"Frente a la media de 2015, el precio medio del suelo urbano estaba {above_below(35.9)} en el 2T 2026, los "
        f"costes de construcción de edificios, {above_below(36.9)} en el 2T 2026, y el IPC general, "
        f"{above_below(32.5)} en el 3T 2026.")


# --- CAU-12 -------------------------------------------------------------------------------------

@needs_data
def test_cau_12_compares_certificates_with_completed_homes() -> None:
    chart = of.cau_12()
    check_chart(chart, "CAU-12")
    finished = of._finished()
    assert {trace.name: trace.marker.color for trace in chart.figure.data} == dict(of.CAU_12_BARS.values())
    assert chart.figure.layout.barmode == "group"
    last = finished.iloc[-1]
    monthly = ind.national_series(loaders.load_o04(), "M")
    assert monthly[monthly.index.str.startswith(last["periodo"])].sum() == last["certificados"]
    assert chart.subtitle.startswith(
        f"En {last['periodo']}, los certificados de fin de obra dieron {number(last['certificados'])} viviendas, el "
        f"{percent(last['certificados_pct'])} de las {number(last['terminadas'])} viviendas terminadas que da el "
        "MIVAU.")
    fewer = int((finished["certificados"] < finished["terminadas"]).sum())
    assert (f" De {finished['periodo'].iloc[0]} a {last['periodo']}, dan menos viviendas en {number(fewer)} de los "
            f"{number(len(finished))} años, y van del ") in chart.subtitle
    table = chart.table
    assert table["Año"].iloc[0] == last["periodo"]
    assert np.allclose(table["Certificados / terminadas (%)"],
                       table["Viviendas con certificado de fin de obra"] / table["Viviendas terminadas"] * 100)
    assert chart.warnings[1] == BUILT_NOTE
    assert chart.warnings[2].endswith(f"la serie mensual empieza en {period_text(monthly.index[0])}.")
    assert cited_tables(chart.note) == {MITMS.format("09011600"), MIVAU.format("31306000"), MIVAU.format("32201000")}


# --- CAU-13 -------------------------------------------------------------------------------------

@needs_data
def test_cau_13_ranks_social_rental_housing_with_spain_highlighted() -> None:
    chart = of.cau_13()
    check_chart(chart, "CAU-13")
    social = of._social()
    spain = social.set_index("codigo").loc[of.O11_SPAIN]
    bars = chart.figure.data[0]
    colors = dict(zip(social["codigo"], bars.marker.color))
    assert colors.pop(of.O11_SPAIN) == VERMILLION
    assert {colors.pop(of.O11_OECD), colors.pop(of.O11_EU)} == {REFERENCE} and set(colors.values()) == {BLUE}
    assert f"<b>España ({spain['periodo']})</b>" in bars.y and "<b>Media de la OCDE</b>" in bars.y
    ties = of._spain_ties(social)
    decimals = of.SOCIAL_DECIMALS if ties else 1
    assert of._social_decimals(social) == decimals
    assert list(bars.text) == [percent(value, decimals) for value in social["valor"]]
    countries = social[social["nivel"] == "pais"]
    assert chart.subtitle.startswith(
        f"En España, el {percent(spain['valor'], decimals)} de las viviendas son vivienda social en alquiler (dato de "
        f"{spain['periodo']}), frente al ")
    assert f" España ocupa el puesto {spain['puesto']} de {len(countries)} países; el primero es " \
           f"{countries['territorio'].iloc[0]}, con el {percent(countries['valor'].iloc[0], decimals)}" in chart.subtitle
    tie_notes = [text for text in chart.warnings if text.startswith("Las cifras van con")]
    assert tie_notes == ([f"Las cifras van con dos decimales: con uno, España empataría con "
                          f"{loaders.spanish_list(ties)} ({percent(spain['valor'])})."] if ties else [])
    assert all(percent(value) == percent(spain["valor"]) for value in countries.set_index("territorio").loc[ties, "valor"])
    assert f"último periodo de España: {spain['periodo']}." in chart.note
    table = chart.table
    share = table["Vivienda social en alquiler (% de las viviendas)"]
    assert share.is_monotonic_decreasing and table["Puesto"].isna().sum() == 2
    averages = table["Puesto"].isna()
    assert set(table.loc[averages, "País"]) == set(of.AVERAGE_NAMES.values())
    assert table.loc[averages, "Año del dato"].isna().all() and table.loc[~averages, "Año del dato"].notna().all()
    assert chart.formats[share.name](spain["valor"]) == number(spain["valor"], decimals)
    assert cited_tables(chart.note) == {"Affordable Housing Database de la OCDE, indicador PH4.2 (gráfico PH4.2.1)"}


def test_cau_13_finds_the_countries_that_tie_with_spain_at_one_decimal() -> None:
    """Solo cuentan los países: una media con la misma cifra no quita el puesto a España."""
    social = pd.DataFrame({"nivel": ["pais", "agregado", "pais", "pais", "pais"],
                           "codigo": ["NL", of.O11_OECD, of.O11_SPAIN, "EE", "PT"],
                           "territorio": ["Países Bajos", "OCDE", "España", "Estonia", "Portugal"],
                           "valor": [34.07, 1.12, 1.13, 1.07, 1.04]})
    assert of._spain_ties(social) == ["Estonia"] and of._social_decimals(social) == of.SOCIAL_DECIMALS
    alone = social.assign(valor=[34.07, 1.12, 1.33, 1.07, 1.04])
    assert of._spain_ties(alone) == [] and of._social_decimals(alone) == 1


@needs_data
def test_cau_13_uses_one_decimal_without_a_tie(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    o11 = loaders.load_o11()
    countries = (o11["nivel"] == "pais") & (o11["codigo"] != of.O11_SPAIN)
    others = {percent(value) for value in o11.loc[countries, "valor"]}
    alone = next(tenth / 10 for tenth in range(1, 1000) if percent(tenth / 10) not in others)
    monkeypatch.setattr(loaders, "load_o11", lambda: o11.assign(valor=o11["valor"].where(o11["codigo"] != of.O11_SPAIN,
                                                                                          alone)))
    chart = of.cau_13()
    check_chart(chart, "CAU-13")
    assert chart.subtitle.startswith(f"En España, el {percent(alone)} de las viviendas")
    assert list(chart.figure.data[0].text) == [percent(value) for value in of._social()["valor"]]
    assert not any(text.startswith("Las cifras van con") for text in chart.warnings)


@needs_data
def test_cau_13_reads_without_an_average_and_needs_spain(monkeypatch: pytest.MonkeyPatch,
                                                         fresh_caches: None) -> None:
    o11 = loaders.load_o11()
    monkeypatch.setattr(loaders, "load_o11", lambda: o11[o11["codigo"] != of.O11_EU])
    chart = of.cau_13()
    check_chart(chart, "CAU-13")
    assert " de media en los países de la OCDE con dato. España ocupa" in chart.subtitle
    assert "la UE" not in chart.subtitle
    monkeypatch.setattr(loaders, "load_o11", lambda: o11[o11["codigo"] != of.O11_SPAIN])
    of._social.clear()
    with pytest.raises(ValueError, match="sin el dato de España"):
        of.cau_13()
