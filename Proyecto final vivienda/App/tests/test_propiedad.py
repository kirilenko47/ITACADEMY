"""Prueba el gráfico de propiedad de la página Situación (`src/charts/propiedad.py`: SIT-24, un solo gráfico desde
T16d) con los datos de `data/processed/`. Las cifras de control salen de `tests/oraculo.py`, calculadas con pandas sobre
el CSV de R14; las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.

T16d (pedido del usuario del 2026-12-14) sustituyó SIT-24 y SIT-25 por un solo gráfico: las viviendas de uso
residencial de España y su reparto entre personas físicas con hasta 5, de 6 a 10 y más de 10 viviendas, personas
jurídicas y otros titulares. El usuario aprobó en una tarjeta de decisión que estos tests sustituyeran a los de los dos
gráficos anteriores. La prueba con `monkeypatch` cambia el cargador de R14 para simular un solo año del Catastro.
"""
import re
from collections.abc import Iterator

import pandas as pd
import pytest

from src.charts import propiedad as pr
from src.charts.comun import how_many
from src.charts.estilo import CONTEXT, NBSP, VERMILLION, number, percent
from src.data import loaders
from tests import oraculo
from tests.graficos import check_chart, cited_tables, needs_data

PERSONS, PRIVATE, PUBLIC, OTHERS = "Persona física", "Persona jurídica privada", "Persona jurídica pública", "Otros"


@pytest.fixture
def fresh_caches() -> Iterator[None]:
    """Vacía la caché de R14 antes y después: con el cargador cambiado, el gráfico usa los datos de la prueba, y la
    prueba siguiente vuelve a los reales."""
    pr._owners.clear()
    yield
    pr._owners.clear()


def expected_groups(year: str) -> dict[str, tuple[float, float]]:
    """Titulares y viviendas de cada fila de la tabla, calculados por el oráculo."""
    return {
        "Personas físicas con hasta 5 viviendas": oraculo.owner_group(year, PERSONS, 1, 5),
        "Personas físicas con 6 a 10 viviendas": oraculo.owner_group(year, PERSONS, 6, 10),
        "Personas físicas con más de 10 viviendas": oraculo.owner_group(year, PERSONS, 11),
        "Personas jurídicas privadas": oraculo.owner_group(year, PRIVATE),
        "Personas jurídicas públicas": oraculo.owner_group(year, PUBLIC),
        "Otros titulares": oraculo.owner_group(year, OTHERS),
    }


def test_shares_read_as_text_after_a_verb() -> None:
    def spaced(text: str) -> str:  # el espacio antes de % no se parte (`estilo.percent`)
        return text.replace(" %", f"{NBSP}%").replace("< ", f"<{NBSP}")

    assert (pr._share(4.58), pr._share(0.04), pr._share(0)) == tuple(map(spaced, ("el 4,6 %", "menos del 0,1 %",
                                                                                  "el 0 %")))
    assert (pr._short_share(90.2), pr._short_share(0.004), pr._short_share(0)) == tuple(map(spaced, (
        "90,2 %", "< 0,1 %", "0 %")))


@needs_data
@pytest.mark.parametrize("year", oraculo.owner_years())
def test_sit_24_gives_the_homes_of_each_group_in_number_and_share(year: str) -> None:
    chart = pr.sit_24(year)
    check_chart(chart, "SIT-24")
    total = oraculo.residential_homes(year)
    table = chart.table.set_index("Quién las tiene")
    expected = expected_groups(year)
    assert table.index.tolist() == [*expected, "Total"]
    for name, (holders, homes) in expected.items():
        assert table.loc[name, f"Viviendas en {year}"] == homes, name
        assert table.loc[name, f"Titulares en {year}"] == holders, name
        assert table.loc[name, f"Viviendas en {year} (%)"] == pytest.approx(homes / total * 100), name
    assert table.loc["Total", f"Viviendas en {year}"] == total  # los grupos suman el total del fichero
    assert table.loc["Total", f"Viviendas en {year} (%)"] == 100.0
    share = {name: homes / total * 100 for name, (_, homes) in expected.items()}
    companies = share["Personas jurídicas privadas"] + share["Personas jurídicas públicas"]
    assert chart.subtitle == (
        f"En {year}, el Catastro cuenta {number(total)} viviendas de uso residencial en España (sin el País Vasco ni "
        f"Navarra). Las personas físicas con hasta 5 viviendas cada una tienen el "
        f"{percent(share['Personas físicas con hasta 5 viviendas'])} de ellas; las que tienen de 6 a 10, el "
        f"{percent(share['Personas físicas con 6 a 10 viviendas'])}, y las que tienen más de 10, el "
        f"{percent(share['Personas físicas con más de 10 viviendas'])}. Las personas jurídicas tienen el "
        f"{percent(companies)} (el {percent(share['Personas jurídicas privadas'])} las privadas y el "
        f"{percent(share['Personas jurídicas públicas'])} las públicas), y otros titulares, el "
        f"{percent(share['Otros titulares'])}.")


@needs_data
def test_sit_24_opens_on_the_last_year_and_cites_every_file() -> None:
    years = oraculo.owner_years()
    assert pr.sit_24_years() == years
    assert pr.sit_24().subtitle == pr.sit_24(years[-1]).subtitle
    note = pr.sit_24().note
    assert note.startswith("Elaboración propia") and "(R14)" in note and f"último periodo: {years[-1]}" in note
    assert len(cited_tables(note)) == len(years)  # un fichero de España por año
    with pytest.raises(ValueError, match="no tiene el año 1999"):
        pr.sit_24("1999")


@needs_data
def test_sit_24_warns_what_a_home_a_group_and_a_holder_are() -> None:
    warnings = pr.sit_24().warnings
    assert len(warnings) == 5
    homes, groups, holder, kinds, law = warnings
    assert "sin división horizontal es un solo inmueble" in homes and "inferido" in homes
    assert "Un cambio entre años no dice" in homes  # R14 tiene varios años
    assert "no corta en 3, y por eso el primer grupo llega a 5" in groups
    assert "Sin el País Vasco ni Navarra" in groups
    assert holder.startswith("Titular: el sujeto pasivo del IBI")
    assert "la metodología no dice cuántos titulares cuenta una vivienda con varios dueños" in holder
    assert not any("cuenta un titular" in text or "cuenta como un titular" in text for text in warnings)
    assert "no separa los fondos de inversión ni las SOCIMI" in kinds
    assert law.startswith("Más de 10 viviendas es el umbral de gran tenedor") and "boe.es" in law
    assert law.endswith("el gráfico no es el número legal de grandes tenedores.")


@needs_data
def test_one_year_of_the_catastro_has_no_change_note(monkeypatch: pytest.MonkeyPatch, fresh_caches: None) -> None:
    r14 = loaders.load_r14()
    last = max(r14["periodo"], key=int)
    monkeypatch.setattr(loaders, "load_r14", lambda: r14[r14["periodo"] == last].reset_index(drop=True))
    assert pr.sit_24_years() == [last]
    chart = pr.sit_24()
    check_chart(chart, "SIT-24")
    assert "Un cambio entre años" not in chart.warnings[0] and chart.warnings[0].endswith("inferido).")
    assert isinstance(chart.table, pd.DataFrame) and len(chart.table) == 7


# --- T17a (pedido del usuario del 2026-12-15): SIT-24 en tarta, SIT-26, SIT-27 y el texto de los fondos -------------

SLICE_ORDER = ("Personas físicas con hasta 5 viviendas", "Personas físicas con 6 a 10 viviendas",
               "Personas físicas con más de 10 viviendas", "Personas jurídicas privadas", "Otros titulares",
               "Personas jurídicas públicas")  # las porciones, en el sentido de las agujas del reloj


@needs_data
@pytest.mark.parametrize("year", oraculo.owner_years())
def test_sit_24_draws_a_pie_with_the_share_of_each_group(year: str) -> None:
    chart = pr.sit_24(year)
    assert len(chart.figures) == 1
    pie = chart.figure.data[0]
    assert pie.type == "pie" and len(chart.figure.data) == 1
    expected = expected_groups(year)
    total = oraculo.residential_homes(year)
    assert list(pie.values) == [expected[name][1] for name in SLICE_ORDER]
    assert pie.sort is False and pie.direction == "clockwise" and pie.hole > 0
    assert list(pie.labels) == [pr.SLICES[name][0] for name in SLICE_ORDER]  # el nombre de cada porción, en la leyenda
    shares = [expected[name][1] / total * 100 for name in SLICE_ORDER]
    assert list(pie.text) == [percent(value) if round(value, 1) else f"<{NBSP}{percent(0.1)}" for value in shares]
    assert pie.textinfo == "text"  # las cifras redondeadas como en la app, no las de Plotly
    assert list(pie.textposition) == ["inside" if value >= pr.INSIDE else "outside" for value in shares]
    colors = list(pie.marker.colors)
    assert len(set(colors)) == len(colors)  # un color por grupo
    assert colors[3] == VERMILLION and colors[4] == CONTEXT  # las privadas en bermellón, como SIT-26; otros, en gris
    assert [row[2] for row in pie.customdata] == [number(expected[name][0]) for name in SLICE_ORDER]
    assert "titulares" in pie.hovertemplate
    center = chart.figure.layout.annotations[0].text
    assert number(total) in center and year in center  # el total, en el hueco
    assert chart.figure.layout.showlegend


@needs_data
def test_the_pie_hover_shows_each_figure_of_its_slice() -> None:
    """T17e (2026-12-16): en una tarta, plotly.js pasa a la ventana del ratón la fila de cada porción dentro de una
    lista, porque una porción puede juntar varios puntos. Con %{customdata[0]}, la ventana daba la fila entera
    («21.948.243,90,2 %,16.559.040 viviendas (-)»); cada cifra está en %{customdata[0][i]}."""
    template = pr.sit_24().figure.data[0].hovertemplate
    for field in ("%{customdata[0][0]} viviendas", "(%{customdata[0][1]})", "%{customdata[0][2]} titulares"):
        assert field in template
    assert re.search(r"%\{customdata\[\d\]\}", template) is None  # ningún índice solo, que daría la fila entera


def test_the_pie_turns_its_small_slices_to_three_o_clock() -> None:
    """Las porciones de detrás de la primera quedan a la derecha, centradas a las 3 (90 grados desde las 12)."""
    rotation = pr._rotation([90.0, 4.0, 6.0])
    start = (rotation + 360) % 360  # donde empieza la primera porción, en grados desde las 12
    assert start - 10 * 3.6 / 2 == pytest.approx(90.0)


@needs_data
def test_sit_26_gives_the_companies_by_bracket_in_the_first_and_last_year() -> None:
    years = oraculo.owner_years()
    first, last = years[0], years[-1]
    chart = pr.sit_26()
    check_chart(chart, "SIT-26")
    table = chart.table.set_index("Viviendas de cada titular")
    assert table.index.tolist() == [*pr.BRACKET_NAMES.values(), "Total"]
    for year in years:
        companies = oraculo.company_brackets(year)
        total = oraculo.residential_homes(year)
        for bracket, name in pr.BRACKET_NAMES.items():
            holders, homes = companies[bracket]
            assert table.loc[name, f"Titulares en {year}"] == holders, (year, name)
            assert table.loc[name, f"Viviendas en {year}"] == homes, (year, name)
            assert table.loc[name, f"% de todas las viviendas en {year}"] == pytest.approx(homes / total * 100)
        assert table.loc["Total", f"Viviendas en {year}"] == sum(homes for _, homes in companies.values())
    now, then = oraculo.company_brackets(last), oraculo.company_brackets(first)
    homes_now = sum(homes for _, homes in now.values())
    homes_then = sum(homes for _, homes in then.values())
    top_holders, top_homes = now["Más de 100"]
    assert chart.subtitle == (
        f"En {last}, las personas jurídicas privadas (empresas y otras entidades) tienen {number(homes_now)} "
        f"viviendas, el {percent(oraculo.company_share(last))} de las de uso residencial en España (sin el País Vasco "
        f"ni Navarra); en {first}, {number(homes_then)} ({percent(oraculo.company_share(first))}). Las "
        f"{number(top_holders)} que tienen más de 100 viviendas cada una suman {number(top_homes)}, el "
        f"{percent(top_homes / oraculo.residential_homes(last) * 100)} de todas; en {first}, "
        f"{number(then['Más de 100'][0])} sumaban {number(then['Más de 100'][1])} "
        f"({percent(then['Más de 100'][1] / oraculo.residential_homes(first) * 100)}).")
    bars, marks = chart.figure.data
    assert bars.type == "bar" and list(bars.x) == [now[b][1] for b in pr.BRACKET_NAMES]
    assert list(bars.y) == list(pr.BRACKET_NAMES.values()) and bars.marker.color == VERMILLION
    assert marks.mode == "markers" and list(marks.x) == [then[b][1] for b in pr.BRACKET_NAMES]
    assert (bars.name, marks.name) == (f"En {last}", f"En {first}")
    texts = [note.text for note in chart.figure.layout.annotations]
    assert texts == [f"{number(now[b][1])} ({percent(now[b][1] / oraculo.residential_homes(last) * 100)})"
                     for b in pr.BRACKET_NAMES]  # la cifra de cada barra, detrás de la barra o de la marca
    assert [note.x for note in chart.figure.layout.annotations] == [max(now[b][1], then[b][1]) for b in pr.BRACKET_NAMES]


@needs_data
def test_sit_26_warns_that_the_catastro_does_not_separate_funds() -> None:
    warnings = pr.sit_26().warnings
    assert len(warnings) == 3
    kinds, bars, flows = warnings
    assert "no separa los fondos de inversión ni las SOCIMI" in kinds
    assert "cuenta como varios titulares" in kinds and "no dice cuántas viviendas tienen los grandes grupos" in kinds
    assert f"La marca negra de cada barra da las de {oraculo.owner_years()[0]}" in bars
    assert "no las que compran" in flows and "fondos de inversión?»" not in flows  # T17c: el texto salió


@needs_data
def test_sit_27_ranks_the_provinces_by_the_share_of_companies() -> None:
    years = oraculo.owner_years()
    first, last = years[0], years[-1]
    chart = pr.sit_27()
    check_chart(chart, "SIT-27")
    shares = oraculo.company_province_shares(last)
    table = chart.table
    assert table.iloc[0]["Provincia"] == "España"
    assert table.iloc[0][f"% en {last}"] == pytest.approx(oraculo.company_share(last))
    provinces = table.iloc[1:]
    assert len(provinces) == len(shares) == 48  # sin Álava, Gipuzkoa, Bizkaia ni Navarra
    assert sorted(provinces[f"% en {last}"]) == pytest.approx(sorted(shares))
    assert provinces[f"% en {last}"].is_monotonic_decreasing and provinces["Puesto"].tolist()[0] == 1
    before = oraculo.company_province_shares(first)
    assert sorted(provinces[f"% en {first}"]) == pytest.approx(sorted(before))
    assert (provinces[f"% en {last}"] - provinces[f"% en {first}"]).tolist() == pytest.approx(
        provinces["Cambio (puntos)"].tolist())
    spain = oraculo.company_share(last)
    above = int((shares.round(1) > round(spain, 1)).sum())
    low, high = provinces.iloc[-1], provinces.iloc[0]
    assert chart.subtitle.startswith(
        f"En {last}, las personas jurídicas privadas (empresas y otras entidades) tienen el {percent(spain)} de las "
        f"viviendas de uso residencial en España (sin el País Vasco ni Navarra). Por provincia, va del "
        f"{percent(low[f'% en {last}'])} en {low['Provincia']} al {percent(high[f'% en {last}'])} en "
        f"{high['Provincia']}, y pasa de la cifra de España en {number(above)} de las 48 provincias con dato.")
    change = (shares.round(1) - before.round(1)).round(1)  # con un decimal, como se lee
    assert chart.subtitle.endswith(
        f" De {first} a {last}, ese % {how_many(int((change > 0).sum()), int((change < 0).sum()), len(change))}.")
    assert len(chart.figures) == 2 and chart.columns == (3, 2)  # mapa y ranking
    note = chart.note
    assert "(R14)" in note and "(G02)" in note
    assert {f"{kind}, {year}" for kind in ("provincias", "España sin el País Vasco ni Navarra")
            for year in (first, last)} <= {text.rsplit(" uso residencial, ", 1)[-1] for text in cited_tables(note)}


@needs_data
def test_sit_27_warns_about_funds_scope_and_the_missing_provinces() -> None:
    warnings = pr.sit_27().warnings
    assert len(warnings) == 4
    assert "no separa los fondos de inversión ni las SOCIMI" in warnings[0]
    assert "se comparan entre sí" in warnings[1]
    assert "municipios y barrios" in warnings[2]
    assert warnings[3].startswith("Sin el País Vasco ni Navarra")


@needs_data
def test_one_year_of_the_catastro_drops_the_comparisons(monkeypatch: pytest.MonkeyPatch,
                                                        fresh_caches: None) -> None:
    r14 = loaders.load_r14()
    last = max(r14["periodo"], key=int)
    monkeypatch.setattr(loaders, "load_r14", lambda: r14[r14["periodo"] == last].reset_index(drop=True))
    companies = pr.sit_26()
    check_chart(companies, "SIT-26")
    assert "; en " not in companies.subtitle and len(companies.figure.data) == 1
    assert "La marca negra" not in companies.warnings[1]
    provinces = pr.sit_27()
    check_chart(provinces, "SIT-27")
    assert " De " not in provinces.subtitle and "Cambio (puntos)" not in provinces.table.columns
