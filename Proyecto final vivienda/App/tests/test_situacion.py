"""Prueba los gráficos de precio y compraventas de la página Situación (`src/charts/situacion.py`, T06a) con los
datos de `data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`.
"""
import pandas as pd
import pytest

from src.charts import comun
from src.charts import situacion as sit
from src.charts.estilo import BLUE, GREEN, ORANGE, PURPLE, SKY, VERMILLION, euros, number, percent
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import fold, spanish_period
from tests.graficos import check_chart, cited_tables, end_texts, lines, needs_data, year_of

SIT_03_COLUMNS = {"valor": "Valor tasado (€/m²", "variacion": "Variación en un año", "m2_renta": "m² con un año"}


# --- SIT-01 -------------------------------------------------------------------------------------

@needs_data
def test_sit_01_compares_the_price_with_its_2007_2013_peak() -> None:
    chart = sit.sit_01()
    check_chart(chart, "SIT-01")
    assert lines(chart) == {sit.NOMINAL_NAME: BLUE, sit.REAL_NAME: VERMILLION}
    table = chart.table.set_index("Periodo")
    cycle = table[[2007 <= year_of(label) <= 2013 for label in table.index]]
    for column in ("IPV nominal", "IPV real"):
        values = table[column].dropna()
        gap = ind.change(values.iloc[0], cycle[column].max())  # la tabla va del último periodo al primero
        assert percent(abs(gap)) in chart.subtitle, (column, chart.subtitle)
    nominal = table["IPV nominal"]
    year_rate = ind.change(nominal.iloc[0], nominal.iloc[4])
    assert f"En el último año, sube un {percent(year_rate)}" in chart.subtitle if round(year_rate, 1) > 0 else (
        f"En el último año, baja un {percent(-year_rate)}" in chart.subtitle)
    assert chart.subtitle.startswith(f"En España, el precio de la vivienda en el {table.index[0]} ")


@needs_data
def test_sit_01_cites_the_cpi_table_of_the_place_it_shows() -> None:
    spain = sit.sit_01()
    assert cited_tables(spain.note) == {"79563", "76125"}  # IPV y el IPC de España
    madrid = sit.sit_01("13")
    assert cited_tables(madrid.note) == {"79563", "76136"}  # el IPC de las comunidades
    assert madrid.subtitle.startswith("En la Comunidad de Madrid, ")
    assert "el IPV entre el IPC de España, " in spain.warnings[1]
    assert "el IPV entre el IPC de la Comunidad de Madrid, " in madrid.warnings[1]


@needs_data
@pytest.mark.parametrize("view", ["General", sit.COMPARE])
def test_sit_01_end_labels_name_their_line(view: str) -> None:
    chart = sit.sit_01(view=view)
    texts = end_texts(chart)
    assert len(texts) == (4 if view == sit.COMPARE else 2)
    assert all(text.startswith(("Nominal: ", "Real: ")) for text in texts), texts


@needs_data
def test_sit_01_compare_view_puts_new_and_used_housing_side_by_side() -> None:
    chart = sit.sit_01(view=sit.COMPARE)
    check_chart(chart, "SIT-01")
    figure = chart.figure
    assert figure.layout.xaxis2 is not None and figure.layout.yaxis2.matches == "y"  # la misma escala en los dos
    assert [note.text for note in figure.layout.annotations[:2]] == ["Vivienda nueva", "Vivienda de segunda mano"]
    assert [trace.name for trace in figure.data if trace.showlegend] == [sit.NOMINAL_NAME, sit.REAL_NAME]
    assert "la vivienda nueva" in chart.subtitle and "la de segunda mano" in chart.subtitle
    assert {"Nueva: IPV nominal", "Nueva: IPV real", "Segunda mano: IPV nominal", "Segunda mano: IPV real"} <= set(
        chart.table.columns)


@needs_data
def test_sit_01_draws_every_place_and_view() -> None:
    places = sit.sit_01_places()
    assert list(places)[0] == sit.NATIONAL and len(places) == 20  # España, 17 comunidades, Ceuta y Melilla
    for territory in places:
        for view in sit.sit_01_views(territory):
            check_chart(sit.sit_01(territory, view), "SIT-01")
    assert sit.sit_01_views() == sit.SIT_01_VIEWS


@needs_data
def test_sit_01_offers_only_the_general_index_where_the_ine_does_not_split_it() -> None:
    for territory in ("18", "19"):  # Ceuta y Melilla
        assert sit.sit_01_views(territory) == ["General"]
        chart = sit.sit_01(territory)
        assert chart.warnings[-1].endswith("el INE solo publica el IPV general: no lo separa en vivienda nueva y de "
                                           "segunda mano.")
    assert len(sit.sit_01("13").warnings) == 2
    with pytest.raises(ValueError, match="sin datos"):
        sit.sit_01("18", "Vivienda nueva")


# --- SIT-03 -------------------------------------------------------------------------------------

@needs_data
@pytest.mark.parametrize("view", list(sit.SIT_03_VIEWS))
def test_sit_03_maps_and_ranks_the_provinces(view: str) -> None:
    chart = sit.sit_03(view)
    check_chart(chart, "SIT-03")
    assert len(chart.figures) == 2 and chart.columns == (3, 2)
    table = chart.table
    assert table.iloc[0]["Provincia"] == "España" and pd.isna(table.iloc[0]["Puesto"])
    provinces = table.iloc[1:].set_index("Provincia")
    assert len(provinces) == 52 and provinces["Puesto"].is_monotonic_increasing
    assert len([trace for trace in chart.figures[0].data if trace.fill == "toself"]) == 52
    assert len(chart.figures[1].data[0].y) == 2 * comun.RANKING_ENDS + 1  # las 10 primeras, un hueco y las 10 últimas
    column = next(c for c in table.columns if c.startswith(SIT_03_COLUMNS[view]))
    values = provinces[column]
    top, bottom = values.idxmax(), values.idxmin()
    assert top in chart.subtitle and bottom in chart.subtitle
    assert provinces.index[0] == (bottom if view == "m2_renta" else top)  # el puesto 1
    if view == "valor":
        assert euros(values.max()) in chart.subtitle and number(values.max() / values.min(), 1) in chart.subtitle
        assert chart.note.startswith("Fuente:")
    else:
        assert chart.note.startswith("Elaboración propia")
    assert "Líneas límite" in chart.note  # la atribución del IGN junto al mapa
    assert ("53689" in cited_tables(chart.note)) == (view == "m2_renta")  # la renta (R04), solo en su vista


def test_sit_03_ranking_and_hover_leave_out_provinces_without_data() -> None:
    view = sit.SIT_03_VIEWS["variacion"]
    provinces = pd.DataFrame({"nombre": ["A", "B", "C", "D"], "variacion": [5.0, -2.0, None, 1.0]})
    provinces["puesto"] = ind.ranks(provinces["variacion"])
    figure = sit._ranking(provinces, view, spain=2.0)
    assert list(figure.data[0].y) == ["1. A", "2. D", "3. B"]  # C no tiene dato: no sale
    assert figure.layout.xaxis.range[0] < -2.0 and figure.layout.xaxis.range[1] > 5.0
    periods = {"ultimo": "2026T2", "anterior": "2025T2", "renta": "2023"}
    empty = pd.Series({"valor": None, "variacion": None, "renta": None, "valor_anual": None, "m2_renta": None},
                      dtype=float)
    assert sit._map_hover("valor", empty, periods) == "Sin valor tasado en el 2T 2026"
    assert sit._map_hover("m2_renta", empty, periods) == "Sin dato de m² con un año de renta (2023)"
    assert sit._map_hover("variacion", empty.fillna({"valor": 2000.0}), periods) == f"{euros(2000.0)} en el 2T 2026"


# --- SIT-04 -------------------------------------------------------------------------------------

@needs_data
def test_sit_04_gives_thirty_years_of_appraised_value_in_current_euros() -> None:
    chart = sit.sit_04()
    check_chart(chart, "SIT-04")
    assert len(lines(chart)) == 2
    table = chart.table
    newest, oldest = table.iloc[0], table.iloc[-1]
    assert oldest["Periodo"] == "1T 1995"
    real = next(column for column in table.columns if column.startswith("Valor tasado en euros del"))
    assert newest[real] == pytest.approx(newest["Valor tasado (€/m²)"])  # el último trimestre, en sus propios euros
    assert f"En el {newest['Periodo']}, el valor tasado medio" in chart.subtitle
    assert euros(newest["Valor tasado (€/m²)"]) in chart.subtitle
    assert "se aparta como mucho un" in chart.warnings[0]
    assert {"76125", "76134"} <= cited_tables(chart.note) and "76136" not in cited_tables(chart.note)
    assert len(chart.warnings) == 2 and end_texts(chart) == [euros(newest["Valor tasado (€/m²)"])]


@needs_data
def test_sit_04_uses_the_last_quarter_with_cpi_when_the_cpi_is_late(monkeypatch: pytest.MonkeyPatch) -> None:
    """Si el IPC no tiene aún los tres meses del último trimestre del valor tasado, los euros reales son los del
    trimestre anterior: el gráfico no se cae y lo dice."""
    p09 = loaders.load_p09()
    last = ind.last_point(ind.series_of(loaders.load_p03(), nivel="nacional", regimen=ind.P03_FREE,
                                        antiguedad=ind.P03_ALL_AGES)).period
    third_month = pd.Timestamp(ind.last_month_of(last).replace("M", "-") + "-01")
    monkeypatch.setattr(loaders, "load_p09", lambda: p09[p09["fecha"] < third_month])  # falta el tercer mes
    sit._appraisal_history.clear()
    try:
        chart = sit.sit_04()
    finally:
        sit._appraisal_history.clear()
    check_chart(chart, "SIT-04")
    number_before = ind.period_number(last) - 1
    base = spanish_period(f"{number_before // 4}T{number_before % 4 + 1}")
    real = f"Valor tasado en euros del {base} (€/m²)"
    table = chart.table.set_index("Periodo")
    assert real in table.columns and pd.isna(table.loc[spanish_period(last), real])
    assert table.loc[base, real] == pytest.approx(table.loc[base, "Valor tasado (€/m²)"])
    assert f"En euros del {base}, el máximo" in chart.subtitle and f"el valor del {base} queda" in chart.subtitle
    assert chart.warnings[-1] == (
        f"El valor real llega hasta el {base}: es el último trimestre con los tres meses del IPC.")
    assert len(end_texts(chart)) == 2 and f"En euros del {base}" in lines(chart)


# --- SIT-05 -------------------------------------------------------------------------------------

def test_country_colors_follow_the_country() -> None:
    first = sit.country_colors(["FR", "DE"], {})
    assert first == {"FR": ORANGE, "DE": PURPLE}
    assert sit.country_colors(["DE"], first) == {"DE": PURPLE}  # quitar Francia no repinta Alemania
    assert sit.country_colors(["DE", "IT"], {"DE": PURPLE}) == {"DE": PURPLE, "IT": ORANGE}
    assert sit.country_colors(["DE", "IT", "PT"], {"DE": PURPLE, "IT": ORANGE}) == {"DE": PURPLE, "IT": ORANGE,
                                                                                   "PT": SKY}


@needs_data
def test_sit_05_keeps_each_country_with_its_color() -> None:
    chart = sit.sit_05()
    check_chart(chart, "SIT-05")
    core = {"España": BLUE, "UE": VERMILLION, "Zona del euro": GREEN}
    assert lines(chart) == core
    spain = ind.series_of(loaders.load_p06(), codigo="ES")
    rate = ind.annual_change(spain).iloc[-1]
    verb = "sube" if round(rate, 1) > 0 else "baja" if round(rate, 1) < 0 else "varía"
    assert f"el precio de la vivienda {verb} un " in chart.subtitle
    mixed = verb == "varía"
    assert f"un {percent(rate if mixed else abs(rate), signed=mixed)} en España" in chart.subtitle
    names = sit.sit_05_countries()
    assert list(names.values()) == sorted(names.values(), key=fold)  # Bélgica antes que Bulgaria
    extra = list(names)[:3]
    colors = sit.country_colors(extra, {})
    more = sit.sit_05(extra, colors)
    check_chart(more, "SIT-05")
    assert lines(more) == core | {names[code]: colors[code] for code in extra}
    assert more.subtitle == chart.subtitle  # los países añadidos no cambian la respuesta


@needs_data
def test_sit_05_says_when_eurostat_and_the_ine_give_spain_different_rates(monkeypatch: pytest.MonkeyPatch) -> None:
    spain = ind.series_of(loaders.load_p06(), codigo="ES")
    rate = float(ind.annual_change(spain).iloc[-1])
    published = ind.series_of(loaders.load_p01(), nivel="nacional", tipo_vivienda=ind.P01_GENERAL,
                              medida=ind.P01_ANNUAL)
    ine = published.get(spain.index[-1])
    differs = ine is not None and round(ine, 1) != round(rate, 1)
    chart = sit.sit_05()
    warned = [warning for warning in chart.warnings if "no coincide con la que publica el INE" in warning]
    assert bool(warned) == differs
    assert ("79563" in cited_tables(chart.note)) == differs  # el pie cita el IPV del INE solo si el aviso lo usa
    if differs:
        assert percent(rate, signed=True) in warned[0] and percent(ine, signed=True) in warned[0]
    monkeypatch.setattr(sit, "_ine_rate", lambda period: rate)  # las dos fuentes, de acuerdo
    same = sit.sit_05()
    assert not any("publica el INE" in warning for warning in same.warnings)
    assert same.note.startswith("Elaboración propia a partir de: Eurostat") and "79563" not in same.note
    monkeypatch.setattr(sit, "_ine_rate", lambda period: rate + 1)
    other = sit.sit_05()
    assert "79563" in cited_tables(other.note) and other.note.startswith("Elaboración propia con datos extraídos del")


@needs_data
def test_sit_05_names_the_countries_without_spains_last_quarter() -> None:
    p06, names = loaders.load_p06(), sit.sit_05_countries()
    spain = ind.last_point(ind.series_of(p06, codigo="ES")).period
    ends = {code: ind.last_point(ind.series_of(p06, codigo=code)).period for code in names}
    late = [code for code, period in ends.items() if period != spain][:2]
    if not late:
        pytest.skip("todos los países tienen el último trimestre de España")
    chart = sit.sit_05(late, sit.country_colors(late, {}))
    listed = loaders.spanish_list([f"{names[code]} (hasta el {spanish_period(ends[code])})" for code in late])
    assert f"Sin el último trimestre de España ({spanish_period(spain)}): {listed}." in chart.warnings


# --- SIT-06 -------------------------------------------------------------------------------------

@needs_data
def test_sit_06_ranks_the_large_municipalities_of_spain() -> None:
    chart = sit.sit_06()
    check_chart(chart, "SIT-06")
    table = chart.table
    value = next(column for column in table.columns if column.startswith("Valor tasado"))
    assert table["Puesto"].is_monotonic_increasing and table[value].is_monotonic_decreasing
    assert chart.subtitle.startswith("En España, en el ")
    assert table.iloc[0]["Municipio"] in chart.subtitle and table.iloc[-1]["Municipio"] in chart.subtitle
    assert chart.subtitle.endswith(
        f"El valor tasado mediano de los {number(len(table))} municipios es de {euros(table[value].median())}.")
    assert chart.warnings[0].endswith(f"el municipio con menos tiene {number(table['Tasaciones'].min())} tasaciones.")
    assert len(chart.figure.data[0].x) == sit.SHOWN


@needs_data
def test_sit_06_draws_every_region_and_order() -> None:
    regions = sit.sit_06_regions()
    assert next(iter(regions)) == sit.ALL_SPAIN
    for region in regions:
        orders = list(sit.SIT_06_ORDER) if sit.sit_06_needs_order(region) else ["caros"]
        for order in orders:
            chart = sit.sit_06(region, order)
            check_chart(chart, "SIT-06")
            value = next(column for column in chart.table.columns if column.startswith("Valor tasado"))
            values, bars = chart.table[value], chart.figure.data[0]
            assert len(bars.x) == min(len(values), sit.SHOWN)
            assert (bars.x[0] == values.max()) if order == "caros" else (bars.x[0] == values.min())
            assert chart.figure.layout.xaxis.range[1] > max(values.median(), max(bars.x))  # se ve la mediana


# --- SIT-07 -------------------------------------------------------------------------------------

@needs_data
@pytest.mark.parametrize("kind", list(sit.SIT_07_TYPES))
def test_sit_07_sums_registered_and_notarial_sales(kind: str) -> None:
    chart = sit.sit_07(kind)
    check_chart(chart, "SIT-07")
    assert lines(chart) == {sit.REGISTRY_NAME: BLUE, sit.NOTARY_NAME: VERMILLION}
    f01 = loaders.load_f01()
    source = {name: key for key, name in ind.F01_TYPES.items()}[kind]
    monthly = ind.series_of(f01[(f01["nivel"] == "nacional") & (f01["frecuencia"] == "M")], regimen_estado=source)
    assert f"se inscribieron en el registro {number(monthly.iloc[-12:].sum())} compraventas" in chart.subtitle
    quarterly = ind.series_of(loaders.load_f02(), nivel="nacional", medida=ind.F02_COUNT, tipo_vivienda=kind)
    assert f"Ante notario se escrituraron {number(quarterly.iloc[-4:].sum())} en los cuatro" in chart.subtitle
    notary = next(trace for trace in chart.figure.data if trace.name == sit.NOTARY_NAME)
    assert {pd.Timestamp(x).month for x in notary.x} == {3, 6, 9, 12}  # cada suma, en el último mes del trimestre
    provisional = (chart.table["Escrituras con un trimestre provisional"] == "Sí").any()
    assert provisional == any("provisional" in warning for warning in chart.warnings)
    assert cited_tables(chart.note) >= {"6150"} and "6155" not in cited_tables(chart.note)  # solo la mensual
    assert [text.split(":")[0] for text in end_texts(chart)] == ["Registro", "Notarios"]


def test_sit_07_names_every_provisional_quarter() -> None:
    notary = pd.DataFrame({"suma_4t": [1.0, 2.0], "provisional": [True, True]}, index=["2026T1", "2026T2"])
    sales = sit._Sales(registry=pd.DataFrame(), notary=notary)
    flags = pd.DataFrame({"periodo": ["2025T4", "2026T1", "2026T2"],
                          "bandera": ["", ind.PROVISIONAL, ind.PROVISIONAL]})
    assert sit._sit_07_warnings(sales, flags)[-1] == (
        "El MIVAU da como provisionales el 1T 2026 y el 2T 2026 de las escrituras: pueden cambiar.")
    assert sit._sit_07_warnings(sales, flags.iloc[[0, 2]])[-1] == (
        "El MIVAU da como provisional el 2T 2026 de las escrituras: puede cambiar.")
    assert len(sit._sit_07_warnings(sales, flags.iloc[[0]])) == 1


# Hallazgo A1 de la auditoría del 2026-10-28: en las vistas Nueva y Segunda mano, la diferencia entre el registro y
# los notarios dura años enteros, y las dos fuentes definen distinto la vivienda nueva.

def _yearly_sales(registry: dict[str, float], notary: dict[str, float]) -> sit._Sales:
    """Compraventas de ejemplo: cada año, el mismo número cada mes (registro) y cada trimestre (notarios)."""
    months = {f"{year}M{month:02d}": total / 12 for year, total in registry.items() for month in range(1, 13)}
    quarters = {f"{year}T{quarter}": total / 4 for year, total in notary.items() for quarter in range(1, 5)}
    return sit._Sales(registry=pd.DataFrame({"mensual": months}),
                      notary=pd.DataFrame({"trimestral": quarters, "suma_4t": None, "provisional": False}))


def test_sit_07_gives_the_years_in_a_row_and_the_definitions() -> None:
    sales = _yearly_sales({"2023": 90, "2024": 120, "2025": 150}, {"2023": 100, "2024": 100, "2025": 100})
    assert sit._sit_07_gap(sales, "Nueva") == (
        "De 2024 a 2025, el registro da cada año más compraventas de vivienda nueva que los notarios: una diferencia "
        "que dura años enteros no se explica solo por el tiempo que pasa entre la escritura y la inscripción. "
        f"{sit.SIT_07_DEFINITIONS}")
    sales = _yearly_sales({"2024": 120, "2025": 80}, {"2024": 100, "2025": 100})
    assert sit._sit_07_gap(sales, "Segunda mano") == (
        "En 2025, los notarios dan más compraventas de vivienda de segunda mano que el registro. "
        f"{sit.SIT_07_DEFINITIONS}")
    assert sit._sit_07_gap(_yearly_sales({"2025": 100}, {"2025": 100}), "Nueva") is None  # empatan: sin aviso
    flags = pd.DataFrame({"periodo": ["2025T4"], "bandera": [""]})
    assert len(sit._sit_07_warnings(sales, flags, "Segunda mano")) == 2
    assert len(sit._sit_07_warnings(sales, flags, "Total")) == 1  # el total no lleva el aviso


@pytest.mark.parametrize(("registry", "notary", "larger"), [
    (100.0, 100.0, 0), (99.99999999999999, 100.0, 0), (100.00000000000001, 100.0, 0), (0.0, 0.0, 0),
    (100.0, 99.0, 1), (99.0, 100.0, -1), (431_287.0, 431_286.0, 1), (0.0, 1.0, -1),
])
def test_sit_07_takes_a_rounding_difference_between_two_sums_as_a_tie(registry: float, notary: float,
                                                                      larger: int) -> None:
    """Con pandas 3.1, doce meses de 100/12 suman 99,99999999999999: sigue siendo un empate con 100 (PR #27 de
    Dependabot). Una compraventa de diferencia, no."""
    assert sit._larger(registry, notary) == larger


def test_sit_07_definitions_follow_both_methodologies() -> None:
    """INE: informe metodológico estandarizado de la ETDP (18/02/2025), 3.4. MIVAU: metodología de la Estadística de
    Transacciones Inmobiliarias (diciembre de 2010), 4.4.A."""
    text = sit.SIT_07_DEFINITIONS
    assert "el INE llama nueva a la que se vende por primera vez, normalmente del promotor al primer comprador" in text
    assert "usada a la que tiene más de un año desde el final de la obra" in text
    assert "el MIVAU llama nueva a la de nueva construcción o en construcción" in text
    assert "de segunda mano a la que no es nueva" in text and text.endswith("su causa está sin verificar.")


@needs_data
@pytest.mark.parametrize("kind", ["Nueva", "Segunda mano"])
def test_sit_07_new_and_used_views_say_how_long_the_gap_lasts(kind: str) -> None:
    """Los años, recalculados con las tablas de `data/processed/`: sumas de años completos y la racha hasta el
    último año que tienen las dos fuentes."""
    f01 = loaders.load_f01()
    source = {name: key for key, name in ind.F01_TYPES.items()}[kind]
    monthly = ind.series_of(f01[(f01["nivel"] == "nacional") & (f01["frecuencia"] == "M")], regimen_estado=source)
    quarterly = ind.series_of(loaders.load_f02(), nivel="nacional", medida=ind.F02_COUNT, tipo_vivienda=kind)

    def years(values: pd.Series, per_year: int) -> pd.Series:
        groups = values.groupby(values.index.str[:4])
        return groups.sum()[groups.size() == per_year]

    registry, notary = years(monthly, 12), years(quarterly, 4)
    common = sorted(set(registry.index) & set(notary.index))
    registry_more = [registry[year] > notary[year] for year in common]
    first = next(common[i] for i in range(len(common)) if len(set(registry_more[i:])) == 1)
    more = "el registro da cada año más" if registry_more[-1] else "los notarios dan cada año más"
    chart = sit.sit_07(kind)
    gap = next(warning for warning in chart.warnings if sit.SIT_07_DEFINITIONS in warning)
    assert gap.startswith(f"De {first} a {common[-1]}, {more} compraventas de {sit.SIT_07_TYPES[kind]}")
    assert chart.warnings[0].startswith("El registro y la escritura miden momentos distintos")
    assert not any(sit.SIT_07_DEFINITIONS in warning for warning in sit.sit_07("Total").warnings)
