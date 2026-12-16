"""Prueba los gráficos de la sección Financiación de la página Causas (`src/charts/financiacion.py`, T07c) con los
datos de `data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las pruebas con `monkeypatch` cambian un cargador para simular datos que hoy no se dan (el Euríbor sin meses por
delante de las hipotecas, España sin una serie): el gráfico no se cae y sus textos siguen a los datos.
"""
from collections.abc import Iterator

import pandas as pd
import pytest

from src.charts import financiacion as fin
from src.charts.comun import above_below, date_of, period_text, when_text
from src.charts.estilo import BLUE, GREEN, ORANGE, VERMILLION, euros, number, percent
from src.data import indicadores as ind
from src.data import loaders
from tests.graficos import check_chart, cited_tables, end_texts, needs_data

BDE_TABLE = "tabla 1.5 de la Síntesis de indicadores"  # el nombre del fichero de F07 y F08 en el pie


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía las cachés de datos de los gráficos antes y después (como en `test_oferta.py`)."""
    caches = (fin._costs, fin._boom, fin._credit)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


def drawn_lines(figure) -> dict[str, str]:
    """Nombre y color de todas las líneas de una figura, también las que no van en la leyenda."""
    return {trace.name: trace.line.color for trace in figure.data if getattr(trace, "mode", None) == "lines"}


def months_until(loader, last: str):
    """El cargador, sin los meses posteriores a `last`."""
    data = loader()
    return lambda: data[[ind.period_number(period) <= ind.period_number(last) for period in data["periodo"]]]


# --- CAU-14 -------------------------------------------------------------------------------------

@needs_data
def test_cau_14_draws_the_euribor_the_mortgage_rate_and_the_fixed_share() -> None:
    chart = fin.cau_14()
    check_chart(chart, "CAU-14")
    figure = chart.figure
    assert drawn_lines(figure) == {fin.EURIBOR_NAME: BLUE, fin.RATE_NAME: VERMILLION, fin.FIXED_NAME: GREEN}
    assert [note.text for note in figure.layout.annotations[:2]] == list(fin.CAU_14_PANELS)
    costs = fin._costs().set_index("periodo")
    rates, fixed, euribor = (costs[column].dropna() for column in ("tipo", "fijo_pct", "euribor"))
    first = rates.index[0]
    assert all(trace.x[0] == date_of(first) for trace in figure.data if getattr(trace, "mode", None) == "lines")
    last, low = ind.last_point(rates), ind.extreme(rates, highest=False)
    newest = ind.last_point(euribor)
    assert chart.subtitle.startswith(
        f"Las hipotecas sobre viviendas inscritas en el registro en {period_text(last.period)} tenían un tipo de "
        f"interés medio al inicio del {fin.rate(last.value)}, {fin._points(last.value - low.value)} que su mínimo "
        f"({fin.rate(low.value)}, en {when_text(rates, low.value)}). El Euríbor a 12 meses estaba ese mes en el "
        f"{fin.rate(euribor[last.period])}, y en {period_text(newest.period)}, en el {fin.rate(newest.value)}.")
    year, mean = fin._first_full_year(fixed)
    assert chart.subtitle.endswith(f" El {percent(fixed[last.period])} de esas hipotecas era a tipo fijo, frente al "
                                   f"{percent(mean)} de media en {year}.")
    assert set(end_texts(chart)) == {f"Euríbor: {fin.rate(newest.value)}", f"Hipotecas: {fin.rate(last.value)}",
                                     percent(fixed.iloc[-1])}
    table = chart.table
    assert list(table.columns) == ["Mes", *fin.CAU_14_COLUMNS.values()]
    assert table["Mes"].iloc[0] == period_text(costs.index[-1]) and len(table) == len(costs)
    column = fin.CAU_14_COLUMNS
    assert chart.formats[column["euribor"]](3.247) == "3,247" and chart.formats[column["tipo"]](3.01) == "3,01"
    assert chart.note.startswith("Fuente: Sitio web del INE") and "(F05)" in chart.note and "(F06)" in chart.note
    assert cited_tables(chart.note) == {"24456", "24457", "dataset irt_st_m"}


@needs_data
def test_cau_14_explains_the_registry_the_euribor_and_the_bank_of_spain_rates() -> None:
    chart = fin.cau_14()
    registry, euribor, bank, start = chart.warnings
    assert registry.startswith(fin.MORTGAGE_NOTE) and f"({fin.MORTGAGE_METHOD})" in registry and "(p. 12)" in registry
    code, url, month, value = fin.EURIBOR_BOE
    assert f"(el de {period_text(month)}, {percent(value, 3)}, en el [{code}]({url}))." in euribor
    assert "European Money Markets Institute (EMMI), entidad privada" in euribor
    costs = fin._costs().set_index("periodo")
    means = ind.annual_mean(costs["tipo"].dropna())
    assert bank.startswith("El Banco de España da un tipo medio efectivo (TEDR) de las nuevas operaciones hipotecarias "
                           f"del {percent(3.3)} en 2024 y del {percent(2.75, 2)} en 2025")
    assert f"({fin.BDE_REPORT})" in bank
    assert f"es del {fin.rate(means['2024'])} en 2024 y del {fin.rate(means['2025'])} en 2025" in bank
    first_rate, first_euribor = costs["tipo"].first_valid_index(), costs["euribor"].first_valid_index()
    assert start == (f"Las líneas empiezan en {period_text(first_rate)}, el primer mes del tipo de las hipotecas; la "
                     f"tabla da el Euríbor desde {period_text(first_euribor)}.")


@needs_data
def test_cau_14_without_newer_euribor_months_gives_one_figure(monkeypatch: pytest.MonkeyPatch,
                                                              fresh_caches: None) -> None:
    last_rate = fin._costs()["tipo"].dropna().index[-1]
    last_month = fin._costs().loc[last_rate, "periodo"]
    monkeypatch.setattr(loaders, "load_f06", months_until(loaders.load_f06, last_month))
    fin._costs.clear()
    chart = fin.cau_14()
    check_chart(chart, "CAU-14")
    assert "El Euríbor a 12 meses estaba ese mes en el " in chart.subtitle and ", y en " not in chart.subtitle


def test_points_say_more_or_less_with_two_decimals() -> None:
    assert fin._points(1.254) == "1,25 puntos más" and fin._points(-0.4) == "0,40 puntos menos"
    assert fin._points(0.001) == "lo mismo"
    assert fin.rate(3.0) == percent(3.0, 2) == "3,00\u00a0%"


# --- CAU-15 -------------------------------------------------------------------------------------

@needs_data
def test_cau_15_sums_home_mortgages_and_compares_them_with_registered_sales() -> None:
    chart = fin.cau_15()
    check_chart(chart, "CAU-15")
    boom, base = fin._boom()
    table = boom.set_index("periodo")
    assert drawn_lines(chart.figure) == {fin.COUNT_NAME: GREEN, fin.NOMINAL_NAME: BLUE,
                                         fin._real_name(base): VERMILLION, fin.RATIO_NAME: ORANGE}
    sums, ratio = table["hipotecas"].dropna(), table["por_100"].dropna()
    last, peak = ind.last_point(sums), ind.extreme(sums)
    assert chart.subtitle.startswith(
        f"En los 12 meses hasta {period_text(last.period)} se inscribieron {number(last.value)} hipotecas sobre "
        "viviendas, un ")
    assert (f" en los 12 meses hasta {period_text(peak.period)}, el máximo ({number(peak.value)}). Su importe medio "
            f"fue de {euros(table.loc[last.period, 'importe_medio'], '€')}") in chart.subtitle
    ratio_peak = ind.extreme(ratio)
    assert chart.subtitle.endswith(
        f" Por cada 100 compraventas de viviendas registradas hubo {number(ratio.iloc[-1], 1)} hipotecas sobre "
        f"viviendas, frente a {number(ratio_peak.value, 1)} en los 12 meses hasta {period_text(ratio_peak.period)}, el "
        "máximo.")
    markers = [trace for trace in chart.figure.data if trace.mode == "markers+text"]
    assert [trace.text[0] for trace in markers] == [f"Máximo: {number(peak.value)}"]
    assert [shape.y0 for shape in chart.figure.layout.shapes if shape.y0 == shape.y1] == [100]  # la línea de 100
    assert [note.text for note in chart.figure.layout.annotations[:3]] == list(fin.CAU_15_PANELS)
    amounts = [note.text for note in chart.figure.layout.annotations if note.text.endswith("€")]
    assert amounts == [f"{fin.END_NAMES[column]}: {euros(table[column].dropna().iloc[-1], '€')}"
                       for column in ("importe_medio", "importe_real")]
    columns = fin._cau_15_columns(base)
    assert list(chart.table.columns) == ["Mes", *columns.values()]
    assert columns["importe_real"] == f"Importe medio en 12 meses, en euros de {period_text(base)} (€)"
    assert chart.formats[columns["por_100"]](73.51) == "73,5"
    assert chart.note.startswith("Elaboración propia") and cited_tables(chart.note) == {"13896", "6150", "76125"}


@needs_data
def test_cau_15_says_the_ratio_is_not_a_share_of_purchases_and_sets_it_against_the_bank() -> None:
    chart = fin.cau_15()
    boom, base = fin._boom()
    ratio = boom.set_index("periodo")["por_100"].dropna()
    registry, ratio_text, bank, amount, spans = chart.warnings
    assert registry == fin.MORTGAGE_NOTE
    assert "No es el % de compras con hipoteca" in ratio_text
    assert ". La línea gris marca 100: tantas hipotecas como compraventas; en " in ratio_text
    assert ratio_text.endswith(f"; en {fin._over_100(ratio)} hubo más hipotecas que compraventas.")
    ours = [f"{number(ratio[f'{year}M12'], 1)} en {year}" for year in fin.BDE_MORTGAGED if f"{year}M12" in ratio.index]
    assert f"; el cociente del gráfico da {loaders.spanish_list(ours)}. El Banco de España da también" in bank
    table = boom.set_index("periodo")
    count, total = (ind.change(table.loc["2025M12", column], table.loc["2024M12", column])
                    for column in ("hipotecas", "importe"))
    assert (f"un {percent(14, 0)} más de hipotecas y un {percent(27.5)} más de nuevo crédito hipotecario a los "
            "hogares para comprar vivienda; con el INE, en 2025 subió un "
            f"{percent(count)} el número de hipotecas sobre viviendas inscritas y un {percent(total)} su importe. "
            "Miden cosas distintas") in bank
    assert f"en torno al {percent(52, 0)} de las compras de vivienda se financiaron con hipoteca en 2025" in bank
    assert f"Nominal: en euros corrientes. Real: en euros de {period_text(base)}, con los precios medios de los 12 "\
           f"meses hasta {period_text(base)}" in amount and "regla" not in amount
    assert spans.endswith(f"y el cociente, desde {period_text(ratio.index[0])}, el primer mes con 12 meses de "
                          "compraventas registradas.")


def test_over_100_joins_consecutive_years() -> None:
    december = {f"{year}M12": value for year, value in
                {2006: 99.0, 2007: 160.0, 2008: 150.0, 2009: 101.0, 2010: 90.0, 2011: 120.0}.items()}
    ratio = pd.Series({**december, "2012M06": 130.0})  # solo cuentan los diciembres
    assert fin._over_100(ratio) == "2007–2009, 2011"
    assert fin._over_100(pd.Series({"2013M12": 60.0})) == ""


def boom_table(nominal: list[float], real: list[float]) -> pd.DataFrame:
    return pd.DataFrame({"periodo": ["2026M05", "2026M06", "2026M07"], "importe_medio": nominal,
                         "importe_real": real})


def test_amount_text_reads_records_in_current_and_constant_euros() -> None:
    record_now = fin._amount_text(boom_table([100.0, 110.0, 120.0], [150.0, 130.0, 120.0]), "2026M07")
    assert record_now == (f" Su importe medio fue de {euros(120, '€')}, el más alto de la serie en euros corrientes, "
                          f"pero en euros de julio de 2026 queda {above_below(-20)} del de los 12 meses hasta mayo de "
                          f"2026 ({euros(150, '€')}), su máximo descontada la inflación.")
    both = fin._amount_text(boom_table([100.0, 110.0, 120.0], [110.0, 115.0, 120.0]), "2026M07")
    assert both.endswith(", el más alto de la serie en euros corrientes y descontada la inflación.")
    neither = fin._amount_text(boom_table([130.0, 110.0, 120.0], [150.0, 130.0, 120.0]), "2026M07")
    assert neither.startswith(f" Su importe medio fue de {euros(120, '€')}; en euros de julio de 2026 queda ")


# --- CAU-16 -------------------------------------------------------------------------------------

@needs_data
@pytest.mark.parametrize("view_key", list(fin.CAU_16_VIEWS))
def test_cau_16_draws_each_view_with_every_figure_in_the_answer(view_key: str) -> None:
    chart = fin.cau_16(view_key)
    check_chart(chart, "CAU-16")
    view, credit = fin.CAU_16_VIEWS[view_key], fin._credit()
    specs = [fin.CREDIT_LINES[key] for key in view.lines]
    assert drawn_lines(chart.figure) == {spec.name: spec.color for spec in specs}
    assert chart.subtitle == fin.cau_16().subtitle  # las cifras de todas las vistas, en todas
    stock = ind.last_point(credit["saldo"])
    assert chart.subtitle.startswith(f"En el {period_text(stock.period)}, el saldo del crédito a los hogares para "
                                     f"comprar vivienda equivale al {percent(stock.value)} del PIB")
    rate = ind.last_point(credit["tipo"])
    assert f" es del {fin.rate(rate.value)} en {period_text(rate.period)}." in chart.subtitle
    assert list(chart.table.columns)[1:] == [f"{spec.name} ({spec.unit})" for spec in specs]
    assert chart.table.columns[0] == ("Mes" if all(spec.kind == "M" for spec in specs) else "Trimestre")
    for key, spec in zip(view.lines, specs):
        values = credit[key]
        assert chart.formats[f"{spec.name} ({spec.unit})"](values.iloc[-1]) == number(values.iloc[-1], spec.decimals)
    zero_lines = [shape for shape in chart.figure.layout.shapes if shape.y0 == 0 == shape.y1]
    assert len(zero_lines) == sum(credit[key].min() < 0 for key in view.lines)
    assert chart.note.startswith("Fuente: Banco de España") and "(F08)" in chart.note and "(F07)" in chart.note
    assert cited_tables(chart.note) == {BDE_TABLE}


@needs_data
def test_cau_16_explains_each_measure_with_its_methodology_entry() -> None:
    chart = fin.cau_16()
    stock, rate, doubtful, ltv = chart.warnings
    for text, entry in ((stock, "Crédito a los hogares para la adquisición de viviendas"),
                        (rate, "Tipo de interés de los nuevos préstamos vivienda"),
                        (doubtful, "Créditos dudosos a los hogares para la adquisición y rehabilitación de viviendas"),
                        (ltv, "Relación préstamo/Valor")):
        assert f"«{entry}»" in text and f"({fin.BDE_NOTE})" in text
    assert "«el mayor ritmo de amortizaciones en 2025»" in stock and f"({fin.BDE_REPORT})" in stock
    assert rate.endswith("que sea esta, sin verificar.")
    mean = ind.annual_mean(fin._credit()["ltv"])[fin.BDE_LTV_YEAR]
    assert ltv.endswith(f"la media de los cuatro trimestres de {fin.BDE_LTV_YEAR} de esta serie es del "
                        f"{percent(mean)}.")


@needs_data
def test_cau_16_reads_without_the_loan_to_value_ratio(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    f08 = loaders.load_f08()
    monkeypatch.setattr(loaders, "load_f08", lambda: f08[~f08["medida"].isin(
        [fin.CREDIT_LINES["ltv"].measure, fin.CREDIT_LINES["ltv80"].measure])])
    chart = fin.cau_16("saldo")
    check_chart(chart, "CAU-16")
    assert "valor de tasación" not in chart.subtitle
    assert "El Banco de España da un " not in chart.warnings[-1]
    with pytest.raises(ValueError, match="sin datos de la vista"):
        fin.cau_16("ltv")


def test_cau_16_refuses_an_unknown_view() -> None:
    with pytest.raises(ValueError, match="no tiene la vista"):
        fin.cau_16("hipotecas")


@needs_data
def test_cau_15_skips_the_bank_growth_without_a_december(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    f04 = loaders.load_f04()
    monkeypatch.setattr(loaders, "load_f04", lambda: f04[f04["periodo"] != "2025M12"])
    chart = fin.cau_15()
    check_chart(chart, "CAU-15")
    assert "El Banco de España da también" not in chart.warnings[2]


@needs_data
def test_cau_16_reads_without_the_stock(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    f08 = loaders.load_f08()
    monkeypatch.setattr(loaders, "load_f08", lambda: f08[f08["medida"] != fin.CREDIT_LINES["saldo"].measure])
    chart = fin.cau_16("tasa")
    check_chart(chart, "CAU-16")
    assert chart.subtitle.startswith("En ") and "del PIB" not in chart.subtitle
