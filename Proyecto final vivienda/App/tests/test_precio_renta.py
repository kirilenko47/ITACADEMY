"""Prueba los gráficos de la sección Precio frente a renta de la página Causas (`src/charts/precio_renta.py`, T07c)
con los datos de `data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las pruebas con `monkeypatch` cambian un cargador para simular datos que hoy no se dan (España sin un cociente de la
OCDE): el gráfico no se cae y sus textos siguen a los datos.
"""
from collections.abc import Iterator

import pandas as pd
import pytest

from src.charts import precio_renta as pr
from src.charts.comun import EPA_PRESS, above_below, epa_break, period_text
from src.charts.estilo import BLUE, GREEN, ORANGE, REFERENCE, VERMILLION, number, percent
from src.data import indicadores as ind
from src.data import loaders
from tests.graficos import check_chart, cited_tables, end_texts, lines, needs_data


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía las cachés de datos de los gráficos antes y después (como en `test_oferta.py`)."""
    caches = (pr._incomes, pr._ratios)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


# --- CAU-17 -------------------------------------------------------------------------------------

@needs_data
def test_cau_17_indexes_the_price_and_three_incomes_to_2015() -> None:
    chart = pr.cau_17()
    check_chart(chart, "CAU-17")
    assert lines(chart) == {name: color for name, _, color in pr.CAU_17_LINES.values()}
    assert {name: color for name, _, color in pr.CAU_17_LINES.values()} == {
        "Precio de la vivienda (IPV, media anual)": VERMILLION, "Renta disponible bruta por hogar": BLUE,
        "Renta neta media por hogar (ECV)": GREEN, "Ganancia media anual por trabajador": ORANGE}
    assert chart.figure.layout.yaxis.title.text == f"Índice, {pr.BASE} = 100"
    assert [shape.y0 for shape in chart.figure.layout.shapes] == [100]
    table = pr._incomes().set_index("periodo")
    first = table["ipv"].first_valid_index()
    starts = {trace.name: trace.x[0].year for trace in chart.figure.data if trace.mode == "lines"}
    assert min(starts.values()) == starts["Precio de la vivienda (IPV, media anual)"] == int(first)  # desde el IPV
    last, common = table["rdb_hogar"].last_valid_index(), table["renta_ecv"].last_valid_index()

    def rate(column: str, start: str, end: str) -> str:
        return f"un {percent(ind.change(table.loc[end, column], table.loc[start, column]))}"

    assert chart.subtitle.startswith(
        f"Entre {pr.BASE} y {last} subió {rate('ipv', pr.BASE, last)} el precio de la vivienda (IPV) y "
        f"{rate('rdb_hogar', pr.BASE, last)} la renta disponible bruta por hogar. Entre {pr.BASE} y {common}, el "
        f"último año con las cuatro series, subió {rate('ipv', pr.BASE, common)} el precio, ")
    assert (f"{rate('renta_ecv', pr.BASE, common)} la renta neta media por hogar (ECV) y "
            f"{rate('ganancia', pr.BASE, common)} la ganancia media por trabajador.") in chart.subtitle
    low = ind.extreme(table["ipv"].dropna(), highest=False)
    assert chart.subtitle.endswith(
        f" Entre {first}, el primer año del IPV, y {last} subió {rate('ipv', first, last)} el precio y "
        f"{rate('rdb_hogar', first, last)} la renta disponible bruta por hogar; de {first} a {low.period}, el precio "
        f"bajó un {percent(-ind.change(low.value, table.loc[first, 'ipv']))}.")
    survey = ind.last_point(table["renta_ecv_100"])
    assert f"Renta neta ({survey.period}): {number(survey.value, 1)}" in end_texts(chart)
    assert f"Precio: {number(table.loc[last, 'ipv_100'], 1)}" in end_texts(chart)
    assert list(chart.table.columns) == ["Año", *pr.CAU_17_COLUMNS.values()]
    assert chart.table["Año"].iloc[0] == last
    assert chart.formats[pr.CAU_17_COLUMNS["ipv"]](88.749) == "88,749"
    assert chart.note.startswith("Elaboración propia")
    assert cited_tables(chart.note) == {"79540", "62275", "65269", "9949", "28192"}


@needs_data
def test_cau_17_explains_the_income_per_household_and_the_epa_break() -> None:
    chart = pr.cau_17()
    income, epa, survey, wages, nominal = chart.warnings
    assert "ISFLSH" in income and "(R02, sin ajustar; la del año es la suma de sus cuatro trimestres)" in income
    households, share = epa_break()
    assert f"([nota de prensa del INE de 19/04/2024]({EPA_PRESS}))" in epa
    assert f"sus hogares bajan en {number(households)} (un {percent(share)})" in epa
    last = pr._incomes().set_index("periodo")["renta_ecv"].last_valid_index()
    assert survey.endswith(f"(la ECV {int(last) + 1} da la renta de {last}).")
    assert wages.startswith("Ganancia media anual por trabajador (R05") and nominal.startswith("Todas son nominales")


# --- CAU-18 -------------------------------------------------------------------------------------

@needs_data
def test_cau_18_ranks_spain_against_its_own_long_term_average_in_the_oecd() -> None:
    chart = pr.cau_18()
    check_chart(chart, "CAU-18")
    assert len(chart.figures) == 2 and chart.columns == (1, 1)
    ratios = pr._ratios()
    for figure, key in zip(chart.figures, pr.RATIOS):
        shown, quarter, _ = ratios[key]
        bars = figure.data[0]
        colors = dict(zip(shown["codigo"], bars.marker.color))
        assert colors.pop(ind.SPAIN_CODE) == VERMILLION
        aggregates = shown.loc[shown["nivel"] != "pais", "codigo"]
        assert {colors.pop(code) for code in aggregates} <= {REFERENCE} and set(colors.values()) == {BLUE}
        assert "<b>España</b>" in bars.y and list(bars.text) == [number(value, 1) for value in shown["valor"]]
        assert figure.layout.title.text == f"{pr.RATIOS[key][2]}, {period_text(quarter)}"
        assert figure.layout.shapes[0].x0 == 100
    income, quarter, _ = ratios["renta"]
    spain = income.set_index("codigo").loc[ind.SPAIN_CODE]
    countries = int((income["nivel"] == "pais").sum())
    assert chart.subtitle.startswith(
        f"En el {period_text(quarter)}, el precio de la vivienda en España frente a la renta disponible por habitante "
        f"está {above_below(spain['valor'] - 100)} de su media de largo plazo: el puesto {spain['puesto']} de "
        f"{countries} países de la OCDE con dato")
    history = pr._spain_history(ind.P07_INCOME)
    peak = ind.extreme(history)
    assert f" Frente a la renta, su máximo fue el del {period_text(peak.period)} " in chart.subtitle
    table = chart.table
    assert table.columns[0] == "País o zona" and table.iloc[:, 2].dropna().is_monotonic_decreasing
    assert set(table["País o zona"]) == {pr._name(row) for key in pr.RATIOS
                                         for _, row in ratios[key][0].iterrows()}
    assert f"último periodo de España: {period_text(quarter)}." in chart.note
    assert cited_tables(chart.note) == {"flujo DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES"}


@needs_data
def test_cau_18_lists_the_countries_without_the_quarter() -> None:
    chart = pr.cau_18()
    definition, own_average, *absent = chart.warnings
    assert f"({pr.HM12}), p. 2)" in definition and "la ficha no lo define" in definition
    assert own_average.endswith("sin verificar.")
    for text, key in zip(absent, pr.RATIOS):
        _, quarter, missing = pr._ratios()[key]
        assert text.endswith(f"(entre paréntesis, su último trimestre): {pr._missing_text(missing)}.")
        assert f"no tienen dato del {period_text(quarter)}" in text


def test_missing_text_groups_by_quarter_and_names_the_aggregates() -> None:
    missing = pd.DataFrame({"nivel": ["pais", "pais", "agregado", "pais"], "codigo": ["AU", "NZ", "OECD", "IL"],
                            "territorio": ["Australia", "Nueva Zelanda", "OCDE (total)", "Israel"],
                            "periodo": ["2026T1", "2026T1", "2025T3", "2016T4"]})
    assert pr._missing_text(missing) == ("Australia y Nueva Zelanda (1T 2026); el conjunto de la OCDE (3T 2025); "
                                         "Israel (4T 2016)")
    assert pr._listed(["Colombia", "Israel"]) == "Colombia e Israel"
    assert pr._listed(["Austria", "Hierro"]) == "Austria y Hierro" and pr._listed(["Italia"]) == "Italia"


@needs_data
def test_cau_18_reads_without_the_rent_ratio_of_spain_and_needs_spain(monkeypatch: pytest.MonkeyPatch,
                                                                       fresh_caches: None) -> None:
    p07 = loaders.load_p07()
    no_rent = (p07["codigo"] == ind.SPAIN_CODE) & (p07["medida"] == ind.P07_RENT)
    monkeypatch.setattr(loaders, "load_p07", lambda: p07[~no_rent])
    chart = pr.cau_18()
    check_chart(chart, "CAU-18")
    assert "Frente al alquiler" not in chart.subtitle
    monkeypatch.setattr(loaders, "load_p07", lambda: p07[p07["codigo"] != ind.SPAIN_CODE])
    pr._ratios.clear()
    with pytest.raises(ValueError, match="sin el dato de España"):
        pr.cau_18()


@needs_data
def test_cau_17_reads_without_the_base_year_of_a_series(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    r05 = loaders.load_r05()
    monkeypatch.setattr(loaders, "load_r05", lambda: r05[r05["periodo"].astype(str) != pr.BASE])
    chart = pr.cau_17()
    check_chart(chart, "CAU-17")
    assert "las cuatro series" not in chart.subtitle and chart.subtitle.startswith(f"Entre {pr.BASE} y ")


def test_cau_18_counts_the_countries_with_each_ratio() -> None:
    assert pr._published().endswith(" países")
