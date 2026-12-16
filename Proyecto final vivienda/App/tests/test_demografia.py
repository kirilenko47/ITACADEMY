"""Prueba los gráficos de la sección Demografía de la página Proyecciones (`src/charts/demografia.py`, T08) con los
datos de `data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

Las cifras de control salen de `tests/oraculo.py`, no de un día: con los datos de T08 (Y01 del 17 de junio de
2026), los hogares de 1 persona pasaban de 5.620.017 a 6.723.570 de 2026 a 2041, crecían más los de Tarragona
(+21,2 %), bajaban Palencia y Zamora, y la población llegaba a un máximo de 54.583.249 en 2052.
"""
import pytest

from src.charts import demografia as dm
from src.charts.estilo import BLUE, GREEN, ORANGE, VERMILLION, display_name, in_place, number, percent
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import spanish_period
from tests import oraculo
from tests.graficos import check_chart, cited_tables, end_texts, needs_data

Y01_TABLE = "54562"
D03_PROVISIONAL = "59583"
RANKING_NAMES = {"03": "Asturias", "13": "Madrid", "14": "Murcia", "15": "Navarra"}  # nombres cortos de PRO-06


def _day(year: int | str) -> str:
    return f"1 de enero de {year}"


def _ends() -> tuple[int, int]:
    years = oraculo.projected_households().index
    return int(years[0]), int(years[-1])


def _grow(rate: float) -> str:
    if round(rate, 1) > 0:
        return f"crecerían un {percent(rate)}"
    return f"bajarían un {percent(-rate)}" if round(rate, 1) < 0 else "no cambiarían"


def _spain_change() -> float:
    first, last = _ends()
    households = oraculo.projected_households()
    return float((households[last] / households[first] - 1) * 100)


def _pro_06_subtitle(level: str) -> str:
    first, last = _ends()
    lead, plural = (("Por provincia", "provincias") if level == "provincia" else
                    ("Por comunidad autónoma (con Ceuta y Melilla)", "territorios"))
    table = oraculo.household_change(level)
    names = [display_name(name) for name in table["territorio"]]
    top, bottom = table.iloc[0], table.iloc[-1]
    text = (f"Según el INE, del {_day(first)} al {_day(last)} los hogares de España {_grow(_spain_change())}. "
            f"{lead}, crecerían más {in_place(names[0])} ({percent(top['variacion'], signed=True)})")
    low = round(bottom["variacion"], 1)
    if low > 0:
        text += f" y menos {in_place(names[-1])} ({percent(bottom['variacion'], signed=True)})"
    elif low < 0:
        text += f" y bajarían más {in_place(names[-1])} ({percent(bottom['variacion'], signed=True)})"
    else:
        text += f" y no cambiarían {in_place(names[-1])}"
    falling = sorted(name for name, rate in zip(names, table["variacion"]) if round(rate, 1) < 0)
    if len(falling) > 1:
        text += f"; bajarían en {number(len(falling))} de {number(len(table))} {plural}"
        if len(falling) <= 3:
            text += f" ({loaders.spanish_list(falling)})"
    return text + "."


def _change_text(first: float, last: float) -> str:
    if round(last) < round(first):
        return "baja"
    return "sube" if round(last) > round(first) else "se queda"


def _pro_07_subtitle(end: int) -> str:
    population = oraculo.projected_population()
    population = population[population.index <= end]
    migration = oraculo.projected_migration()
    balance = migration.loc[migration.index < end, "saldo"]
    first, last, top = population.index[0], population.index[-1], int(population.idxmax())
    if top not in (first, last):
        text = (f"Según el INE, España pasaría de {number(population[first])} habitantes el {_day(first)} a un "
                f"máximo de {number(population[top])} el {_day(top)}, y tendría {number(population[last])} el "
                f"{_day(last)}.")
    else:
        text = (f"Según el INE, España pasaría de {number(population[first])} habitantes el {_day(first)} a "
                f"{number(population[last])} el {_day(last)} "
                f"({percent((population[last] / population[first] - 1) * 100, signed=True)}).")
    text += (f" El INE supone que el saldo migratorio exterior {_change_text(balance.iloc[0], balance.iloc[-1])} de "
             f"{number(balance.iloc[0])} personas en {balance.index[0]} a {number(balance.iloc[-1])} en "
             f"{balance.index[-1]}")
    observed = oraculo.observed_balance()
    if len(observed):
        text += f"; el último dato observado, de {observed.index[-1]}, es de {number(observed.iloc[-1])}"
    return text + "."


@needs_data
@pytest.mark.parametrize(("chart_id", "view"), [
    ("PRO-05", "numero"), ("PRO-05", "porcentaje"), ("PRO-06", "provincia"), ("PRO-06", "ccaa"),
    ("PRO-07", "corto"), ("PRO-07", "largo"),
])
def test_every_view_keeps_the_common_rules(chart_id: str, view: str) -> None:
    chart = getattr(dm, chart_id.lower().replace("-", "_"))(view)
    check_chart(chart, chart_id)
    assert chart.warnings[0].startswith(dm.INE_LABEL) and "Proyección, no dato observado." in chart.note


@pytest.mark.parametrize("chart", [dm.pro_05, dm.pro_06, dm.pro_07])
def test_an_unknown_view_is_an_error(chart) -> None:
    with pytest.raises(ValueError):
        chart("otra")


# --- PRO-05 -------------------------------------------------------------------------------------

@needs_data
def test_pro_05_names_the_sizes_that_grow_and_fall() -> None:
    first, last = _ends()
    start, end = oraculo.households_by_size(first), oraculo.households_by_size(last)
    change = (end["hogares"] / start["hogares"] - 1) * 100
    top = str(change.idxmax())
    expected = (f"Según el INE, del {_day(first)} al {_day(last)} los hogares que más crecerían son los de {top}: de "
                f"{number(start.loc[top, 'hogares'])} a {number(end.loc[top, 'hogares'])} "
                f"({percent(change[top], signed=True)}), del {percent(start.loc[top, 'pct'])} al "
                f"{percent(end.loc[top, 'pct'])} de los hogares.")
    falling = [size for size in change.index if round(change[size], 1) < 0]
    if falling:
        parts = [f"los de {size}, de {number(start.loc[size, 'hogares'])} a {number(end.loc[size, 'hogares'])} "
                 f"({percent(change[size], signed=True)})" for size in falling]
        expected += f" Bajarían {loaders.spanish_list(parts)}."
    else:
        expected += " No bajaría ningún tamaño."
    expected += (f" El tamaño medio pasaría de {number(start['medio'].iloc[0], 2)} a {number(end['medio'].iloc[0], 2)} "
                 "personas por hogar.")
    chart = dm.pro_05()
    assert chart.subtitle == expected
    table = chart.table
    total = oraculo.projected_households()
    for year in (first, last):
        assert abs(table[f"Hogares, {year}"].sum() - total[year]) <= 4  # los tamaños suman el total del INE
        assert table[f"% de los hogares, {year}"].sum() == pytest.approx(100, abs=0.01)
    assert cited_tables(chart.note) == {Y01_TABLE}


@needs_data
def test_pro_05_draws_light_projected_bars_in_both_views() -> None:
    first, last = (str(year) for year in _ends())
    for view, title in (("numero", "Millones de hogares"), ("porcentaje", "% de los hogares")):
        figure = dm.pro_05(view).figure
        bars = {trace.name: trace for trace in figure.data}
        assert list(bars) == [first, last]
        assert bars[first].marker.color == dm.FIRST_FILL and bars[last].marker.color == dm.LAST_FILL
        assert {trace.marker.line.color for trace in figure.data} == {BLUE}  # relleno claro y borde (regla 4)
        assert figure.layout.xaxis.title.text == title and all(trace.orientation == "h" for trace in figure.data)
    shares = dm.pro_05("porcentaje").figure.data[0]
    assert list(shares.text) == [percent(share) for share in oraculo.households_by_size(int(first))["pct"]]


# --- PRO-06 -------------------------------------------------------------------------------------

@needs_data
def test_pro_06_by_province_names_both_ends_and_the_ones_that_fall() -> None:
    chart = dm.pro_06()
    assert chart.subtitle == _pro_06_subtitle("provincia")
    table = chart.table
    assert len(table) == 53 and table["Provincia"].iloc[0] == "España" and table["Puesto"].isna().iloc[0]
    assert table["Puesto"].iloc[1:].tolist() == list(range(1, 53))
    first, last = _ends()
    households = oraculo.projected_households()
    spain = table.iloc[0]
    assert spain["Aumento"] == households[last] - households[first]
    assert spain["Variación (%)"] == pytest.approx(_spain_change(), abs=1e-9)
    assert cited_tables(chart.note) >= {Y01_TABLE}


@needs_data
def test_pro_06_ranking_keeps_the_figure_of_a_falling_province_off_its_name() -> None:
    ranking = dm.pro_06().figures[1]
    expected = oraculo.household_change("provincia")
    labels = [f"{place}. {display_name(name)}" for place, name in enumerate(expected["territorio"], start=1)]
    shown = [label for label in ranking.data[0].y if label.strip()]  # los primeros y los últimos, con un hueco
    assert shown[0] == labels[0] and shown[-1] == labels[-1]
    assert shown == [label for label in labels if label in shown]  # en el orden de la variación
    rates = dict(zip(labels, expected["variacion"]))
    texts = dict(zip(ranking.data[0].y, ranking.data[0].text))
    falling = [label for label in shown if rates[label] < 0]
    assert [texts[label] for label in falling] == [""] * len(falling)  # sus cifras, a la derecha del cero
    negative = {note.y: note.text for note in ranking.layout.annotations if note.x == 0}
    assert negative == {label: percent(rates[label], signed=True) for label in falling}
    bars = ranking.data[0].marker  # una proyección: relleno claro con borde (regla 4)
    assert bars.color == dm.RANKING_FILL and bars.line.color == BLUE


@needs_data
def test_pro_06_by_region_uses_short_names_only_in_the_ranking() -> None:
    chart = dm.pro_06("ccaa")
    assert chart.subtitle == _pro_06_subtitle("ccaa")
    expected = oraculo.household_change("ccaa")
    labels = list(chart.figures[1].data[0].y)  # 19 caben enteros
    assert labels == [f"{place}. {RANKING_NAMES.get(code, display_name(name))}" for place, (code, name)
                      in enumerate(zip(expected["codigo"], expected["territorio"]), start=1)]
    assert len(labels) == 19 and any(label.endswith(". Navarra") for label in labels)
    assert "Comunidad Foral de Navarra" in chart.table["Comunidad o ciudad autónoma"].tolist()
    assert any("Región de Murcia" in trace.text for trace in chart.figures[0].data if isinstance(trace.text, str))
    assert "capa de comunidades autónomas" in chart.note and "capa de provincias" in dm.pro_06().note


# --- PRO-07 -------------------------------------------------------------------------------------

@needs_data
def test_pro_07_up_to_2041() -> None:
    last = _ends()[1]
    chart = dm.pro_07()
    assert chart.subtitle == _pro_07_subtitle(last)
    table = chart.table.set_index("Año")
    observed, balance = oraculo.observed_population(), oraculo.observed_balance()
    assert table.index[0] == "2021" and table.index[-1] == str(last)
    for year, value in balance.items():
        assert table.loc[str(year), "Saldo migratorio, observado"] == pytest.approx(value)
    for year, value in observed.items():
        assert table.loc[str(year), "Población a 1 de enero, observada"] == pytest.approx(value)
    assert cited_tables(chart.note) >= {"69758", "36643", "36651"}
    assert cited_tables(chart.note) & {"56934", D03_PROVISIONAL}


@needs_data
def test_pro_07_up_to_2076_names_the_peak() -> None:
    population = oraculo.projected_population()
    end, top = int(population.index[-1]), int(population.idxmax())
    chart = dm.pro_07("largo")
    assert chart.subtitle == _pro_07_subtitle(end)
    peak = [trace.text[0] for trace in chart.figure.data if trace.mode == "markers+text"]
    if top in (population.index[0], end):
        assert peak == []
    else:
        assert peak == [f"Máximo: {number(population[top] / 1_000_000, 2)} millones ({top})"]
    assert dm.pro_07_views() == {"corto": f"Hasta {_ends()[1]}", "largo": f"Hasta {end}"}


@needs_data
def test_pro_07_keeps_every_flow_in_view_with_its_colour() -> None:
    figure = dm.pro_07().figure
    traces = {trace.name: (trace.line.color, trace.line.dash, trace.yaxis) for trace in figure.data
              if trace.mode == "lines"}
    assert traces == {
        "Población observada": (BLUE, "solid", "y"), "Población, proyección del INE": (BLUE, "dash", "y"),
        "Inmigraciones": (GREEN, "dash", "y2"), "Emigraciones": (ORANGE, "dash", "y2"),
        "Saldo": (VERMILLION, "dash", "y2"), "Saldo observado": (VERMILLION, "solid", "y2")}
    migration = ind.projected_migration(loaders.load_y03())
    low, high = figure.layout.yaxis2.range
    assert low < 0 and high > migration["inmigraciones"].max() / 1_000  # las inmigraciones caben en el panel
    assert (migration["inmigraciones"] - migration["emigraciones"] - migration["saldo"]).abs().max() < 1
    last = _ends()[1]
    flows = oraculo.projected_migration()
    flows = flows[flows.index < last].iloc[-1]
    ends = [text for text in end_texts(dm.pro_07()) if any(c.isdigit() for c in text)]  # sin "Proyección"
    assert ends == [f"{number(oraculo.projected_population()[last] / 1_000_000, 2)} millones",
                    *(f"{number(flows[flow] / 1_000)} mil" for flow in ("inmigraciones", "emigraciones", "saldo"))]


@needs_data
def test_pro_07_explains_the_join_and_the_balance() -> None:
    warnings = dm.pro_07().warnings
    projected, observed = oraculo.projected_population(), oraculo.observed_population()
    first = int(projected.index[0])
    d03 = oraculo.read("D03")
    table = d03.loc[(d03["nivel"] == "nacional") & (d03["sexo"] == "Total") & (d03["periodo"] == f"{first}-01-01"),
                    "tabla"].iloc[0]
    source = "D03, cifra provisional" if table == D03_PROVISIONAL else "D03"
    gap = projected[first] - observed[first]
    if round(gap) == 0:
        assert warnings[1] == (f"Unión de las dos fuentes, el {_day(first)}: la proyección del INE parte del dato de "
                               f"la Estadística Continua de Población ({number(observed[first])}, {source}).")
    else:
        assert warnings[1].startswith(
            f"Unión de las dos fuentes, el {_day(first)}: la Estadística Continua de Población da "
            f"{number(observed[first])} habitantes ({source}) y la proyección del INE parte de "
            f"{number(projected[first])}, {number(abs(gap))} {'más' if gap > 0 else 'menos'}. ")
        assert warnings[1].endswith("La causa de la diferencia no está verificada (contraste 12).")
        seen, made = loaders.table_day("D03", table), loaders.table_day("Y02", "36643")  # cabeceras de las descargas
        if seen and made and seen > made:
            assert (f"La tabla de la ECP se actualizó el {spanish_period(seen)}, después que la proyección "
                    f"({spanish_period(made)}).") in warnings[1]
    balance = oraculo.observed_balance()
    assert warnings[2].startswith("Saldo migratorio exterior: inmigraciones del extranjero menos emigraciones")
    assert f"de {balance.index[0]} a {balance.index[-1]}" in warnings[2]
