"""Prueba los gráficos de la sección Hogares y brecha de la página Proyecciones (`src/charts/hogares_brecha.py`, T08 y
T08c) con los datos de `data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`; el
modelo, en `tests/test_escenarios.py`. Las cifras esperadas salen de `tests/oraculo.py` (calculadas sin `src/`) y del
modelo, probado aparte con cifras redondas: los tests no fijan las cifras de un día (las de T08 están en los docstrings).
"""
import numpy as np
import pandas as pd
import pytest

from src.charts import hogares_brecha as hb
from src.charts.estilo import BLUE, INK, VERMILLION, number, percent
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import spanish_period
from tests import oraculo
from tests.graficos import check_chart, cited_tables, end_texts, needs_data

D01_SPAIN, Y01_TABLE = "60135", "54562"
MIVAU_BUILT = {"tabla 32201000 del Boletín online del MIVAU", "tabla 31306000 del Boletín online del MIVAU"}
MITMS_PERMITS = "tabla 09010600 del Boletín estadístico online del MITMS"
# Visados (O05), por la clave de la columna `tabla`: el Banco de España publica la misma serie y da los meses que la
# tabla del MITMS aún no trae.
PERMITS_TABLES = {"09010600": MITMS_PERMITS, "si_1_5": "tabla 1.5 de la Síntesis de indicadores del Banco de España"}


def _inputs() -> ind.GapInputs:
    return ind.gap_inputs(loaders.load_d01(), loaders.load_y01(), loaders.load_o03())


def _ends(chart) -> list[str]:
    """Etiquetas finales con cifras: sin los textos de la raya de la proyección ("Observado", "Proyección")."""
    return [text for text in end_texts(chart) if any(c.isdigit() for c in text)]


def _day(year: int | str) -> str:
    return f"1 de enero de {year}"


def _span() -> str:
    first, last = oraculo.gap().recent
    return f"{first}–{last}"


def _millions(value: float) -> str:
    return f"{number(value / 1e6, 2)} millones"


def _end() -> int:
    """El último 1 de enero de la proyección (2041 con la de 2026)."""
    return int(oraculo.gap().path_a.index[-1]) + 1


def _closing_year(path: pd.Series) -> int | None:
    """Año en que la brecha llega a cero (el anterior al primer 1 de enero con 0 o menos), o el primero si ya lo es."""
    closed = [year for year, value in path.items() if value <= 0]
    if not closed:
        return None
    return closed[0] if closed[0] == path.index[0] else closed[0] - 1


def _course(path: pd.Series) -> str:
    """Lo que hace la brecha de una senda en PRO-03 (`_course` de la app, escrito aquí con las cifras del oráculo)."""
    closed = _closing_year(path)
    if closed is not None:
        return "ya está cerrada al principio" if closed == path.index[0] else f"se cerraría durante {closed}"
    top = int(path.idxmax())
    if top == path.index[-1]:
        return f"sigue creciendo hasta el {_day(top)}"
    if top == path.index[0]:
        return f"baja desde el principio sin llegar a cero antes del {_day(path.index[-1])}"
    return f"llega a su máximo el {_day(top)} ({number(path[top])}) y después baja"


def _closing(path: pd.Series) -> str:
    """Lo mismo en PRO-09, con el aviso de 7.4 si no se cierra."""
    closed = _closing_year(path)
    if closed is None:
        return f"no se cerraría antes del {_day(path.index[-1])}"
    return "ya está cerrada al principio" if closed == path.index[0] else f"se cerraría durante {closed}"


def _both(course_a: str, course_b: str) -> str:
    if course_a == course_b:
        return f" Con las dos sendas, la brecha {course_a}."
    return f" Con la proyección del INE, la brecha {course_a}; al ritmo de {_span()}, {course_b}."


def _last_above(values: pd.Series, value: float, what: str, verb: str, code: str) -> str:
    above = values[values >= value]
    if above.empty:
        return (f"Ningún año desde {values.index[0]} llegó a tantas viviendas {what}: el máximo es de "
                f"{number(values.max())}, en {values.idxmax()} ({code})")
    return f"{verb} {number(value)} viviendas o más en un año por última vez en {above.index[-1]} ({code})"


def _built_above(value: float) -> str:
    return _last_above(oraculo.built_by_year(), value, "terminadas", "España terminó", "O03")


def _permits_above(value: float) -> str:
    return _last_above(oraculo.permits_by_year(), value, "visadas", "Se visaron", "O05")


def _gap_paths(built: float | pd.Series) -> tuple[pd.Series, pd.Series]:
    """Brecha a 1 de enero con las dos sendas (A: el INE; B: la media de 2021 al año anterior) y `built` terminadas."""
    gap = oraculo.gap()
    path_b = pd.Series(gap.mean_growth, index=gap.path_a.index)
    if isinstance(built, pd.Series):
        paths = []
        for increases in (gap.path_a, path_b):
            values = [gap.initial]
            for year, increase in increases.items():
                values.append(values[-1] + increase - built[str(year)])
            paths.append(pd.Series(values, index=[gap.start + k for k in range(len(values))]))
        return paths[0], paths[1]
    return gap.path(gap.path_a, built), gap.path(path_b, built)


def _traces(chart, index: int = 0) -> dict[str, tuple[str, str]]:
    """Nombre, color y trazo de las líneas de una figura."""
    return {trace.name: (trace.line.color, trace.line.dash) for trace in chart.figures[index].data
            if getattr(trace, "mode", None) == "lines" and trace.name}


@needs_data
def test_every_chart_keeps_the_common_rules() -> None:
    for chart_id in hb.TITLES:
        check_chart(getattr(hb, chart_id.lower().replace("-", "_"))(), chart_id)


# --- PRO-01 -------------------------------------------------------------------------------------

@needs_data
def test_pro_01_joins_observed_and_projected_households() -> None:
    """Con los datos de T08: 19.762.059 hogares observados el 1 de enero de 2026 y 21,94 millones en 2041."""
    gap = oraculo.gap()
    chart = hb.pro_01()
    traces = _traces(chart)
    assert traces["Observados (ECP)"] == (INK, "solid") and traces["Proyección del INE"] == (BLUE, "dash")
    assert traces[f"Ritmo de {_span()}"] == (VERMILLION, "dot")
    projected = oraculo.projected_households()
    first, last = projected.index[0], projected.index[-1]
    assert chart.subtitle.startswith(
        f"Según la proyección del INE, España pasaría de {number(projected[first])} hogares el {_day(first)} a "
        f"{number(projected[last])} el {_day(last)}: {number(projected[last] - projected[first])} más")
    observed = oraculo.households_on_january()[gap.start]
    pace = observed + (last - first) * gap.mean_growth  # senda B desde el dato observado del 1 de enero de partida
    assert f"({number(gap.mean_growth)} hogares más al año) serían {number(pace)}" in chart.subtitle
    table = chart.table.set_index("Fecha")
    assert table.loc[_day(first), "Observados (ECP)"] == pytest.approx(observed)
    assert table.loc[_day(first), "Proyección del INE"] == pytest.approx(projected[first])
    assert _ends(chart) == [_millions(projected[last]), _millions(pace)]
    assert cited_tables(chart.note) == {D01_SPAIN, Y01_TABLE}
    assert "Proyección, no dato observado." in chart.note


@needs_data
def test_pro_01_explains_the_join_of_contrast_9() -> None:
    """Con los datos de T08: la ECP da 19.762.059 y el INE parte de 19.759.349, 2.710 menos; la tabla de la ECP se
    actualizó el 6 de agosto de 2026, después que la proyección (17 de junio de 2026)."""
    gap = oraculo.gap()
    observed, projected = oraculo.households_on_january()[gap.start], oraculo.projected_households()[gap.start]
    chart = hb.pro_01()
    assert chart.warnings[0] == hb.INE_LABEL
    difference = projected - observed
    if round(difference) == 0:
        join = f"la proyección del INE parte del mismo dato que la ECP ({number(observed)})"
    else:
        join = (f"la ECP da {number(observed)} hogares y la proyección del INE parte de {number(projected)}, "
                f"{number(abs(difference))} {'más' if difference > 0 else 'menos'}")
    assert chart.warnings[1].startswith(f"Unión de las dos fuentes, el {_day(gap.start)}: {join}. ")
    assert "(contraste 9)" in chart.warnings[1]
    seen, made = loaders.table_day("D01", D01_SPAIN), loaders.table_day("Y01", Y01_TABLE)  # cabeceras de las descargas
    later = bool(seen and made and seen > made)
    assert ("La tabla de la ECP se actualizó el " in chart.warnings[1]) == later
    if later:
        assert (f"La tabla de la ECP se actualizó el {spanish_period(seen)}, después que la proyección "
                f"({spanish_period(made)}).") in chart.warnings[1]


# --- PRO-02 -------------------------------------------------------------------------------------

@needs_data
def test_pro_02_shows_observed_and_projected_growth_with_the_profile_by_span() -> None:
    """Con los datos de T08: 244.567 al año en 2021–2025, 204.831 en 2026–2030 (un 16,2 % menos) y 92.702 en
    2036–2040; desde 2038 el aumento del INE queda por debajo de las 93.645 viviendas terminadas al año."""
    gap = oraculo.gap()
    chart = hb.pro_02()
    bars = {trace.name: trace for trace in chart.figure.data if trace.type == "bar"}
    assert list(bars["Observados (ECP)"].x) == [str(year) for year in gap.growth.index]
    assert list(bars["Proyección del INE"].x) == [str(year) for year in gap.path_a.index]
    assert bars["Proyección del INE"].marker.color == hb.LIGHT_A  # relleno claro (regla 4)
    years = list(gap.path_a.index)
    tramos = [(years[i], years[min(i + 5, len(years)) - 1], gap.path_a.iloc[i:i + 5].mean())
              for i in range(0, len(years), 5)]
    first, last, mean = tramos[0]
    change = mean / gap.mean_growth * 100 - 100
    less_more = (f"un {percent(-change)} menos" if round(change, 1) < 0 else
                 f"un {percent(change)} más" if round(change, 1) > 0 else "lo mismo")
    text = (f"En {_span()} los hogares aumentaron en {number(gap.mean_growth)} al año de media. El INE proyecta "
            f"{number(mean)} al año en {first}–{last}, {less_more}")
    if len(tramos) > 1:
        text += f", y {number(tramos[-1][2])} al año en {tramos[-1][0]}–{tramos[-1][1]}"
    assert chart.subtitle.startswith(text + ".")
    above = [year for year, growth in gap.path_a.items() if growth >= gap.mean_built]  # 7.6
    rest = [year for year in years if not above or year > above[-1]]
    if rest:
        assert f" Desde {rest[0]}, el aumento anual de hogares del INE queda por debajo" in chart.subtitle
    else:
        assert " El aumento anual de hogares del INE no baja de las viviendas terminadas" in chart.subtitle
    names = [trace.name for trace in chart.figure.data if trace.type == "scatter" and trace.name]
    latest, (first_year, last_year) = gap.built.iloc[-1], gap.recent
    if abs(latest - gap.mean_built) <= hb.CLOSE_ENOUGH * gap.mean_built:  # una sola raya si difieren menos de un 1 %
        references = [f"Viviendas terminadas: {number(gap.mean_built)} al año<br>en {first_year}–{last_year} "
                      f"({number(latest)} en {last_year})"]
    else:
        references = [f"Viviendas terminadas: {number(gap.mean_built)} al año<br>en {first_year}–{last_year}",
                      f"Viviendas terminadas en {last_year}: {number(latest)}"]
    assert names == [f"Ritmo de {_span()}: {number(gap.mean_growth)}", *references]
    ticks = [str(gap.growth.index[0]), *(str(year) for year in [*gap.growth.index[1:], *years] if year % 5 == 0)]
    assert list(chart.figure.layout.xaxis.tickvals) == ticks
    assert cited_tables(chart.note) == {D01_SPAIN, Y01_TABLE, *MIVAU_BUILT}


@needs_data
def test_pro_02_splits_the_references_when_they_differ() -> None:
    inputs = _inputs()
    built = inputs.recent_built.copy()
    built["2025"] = built["2025"] * 1.5
    changed = ind.GapInputs(inputs.start, inputs.initial, inputs.path_a, inputs.path_b, inputs.recent_growth, built)
    references = hb._references(changed)
    assert [dash for _, _, dash in references] == ["solid", "dashdot"]
    assert references[1][0] == built["2025"]


@pytest.mark.parametrize(("path", "value", "expected"), [
    ([300.0, 200.0, 100.0], 150.0, "2028"),
    ([100.0, 200.0, 100.0], 150.0, "2028"),  # vuelve a superarlo en 2027: cuenta la última vez
    ([300.0, 200.0, 160.0], 150.0, None),
    ([100.0, 90.0, 80.0], 150.0, "2026"),
])
def test_first_below_needs_the_path_to_stay_below(path: list[float], value: float, expected: str | None) -> None:
    assert hb._first_below(pd.Series(path, index=["2026", "2027", "2028"]), value) == expected


# --- PRO-03 -------------------------------------------------------------------------------------

@needs_data
def test_pro_03_default_reproduces_the_plan() -> None:
    """Con los datos de T08: de 754.613 el 1 de enero de 2026 a 1.533.992 (senda A) o 3.018.452 (senda B) en 2041; la
    senda A llega a su máximo el 1 de enero de 2038 (1.562.370)."""
    gap, end = oraculo.gap(), _end()
    path_a, path_b = _gap_paths(gap.mean_built)
    chart = hb.pro_03()
    text = (f"Con {number(gap.mean_built)} viviendas terminadas al año, la media de {_span()}, la brecha entre hogares "
            f"nuevos y viviendas terminadas pasaría de {number(gap.initial)} el {_day(gap.start)} a "
            f"{number(path_a[end])} el {_day(end)} con la proyección del INE, y a {number(path_b[end])} al ritmo de "
            f"{_span()}.")
    if min(path_a[end], path_b[end]) < 0:
        text += hb._negative_gap()
    assert chart.subtitle == text + _both(_course(path_a), _course(path_b))
    table = chart.table.set_index("Fecha")
    assert table.loc[_day(oraculo.GAP_FIRST), "Brecha observada"] == 0
    assert table.loc[_day(gap.start), "Brecha observada"] == pytest.approx(gap.initial)
    assert table.loc[_day(gap.start), hb.WITH_INE] == pytest.approx(gap.initial)  # la brecha es un escenario propio
    assert {trace.name for trace in chart.figure.data} >= {hb.WITH_INE, f"Al ritmo de {_span()}"}
    band = chart.figure.data[0]
    assert band.fill == "toself" and band.name == "Entre las dos sendas"
    assert _ends(chart) == [_millions(path_a[end]), _millions(path_b[end])]
    assert chart.warnings[0].startswith(hb.OWN_LABEL) and chart.warnings[1] == hb.GAP_READING
    assert chart.warnings[2].startswith("La brecha de partida es la de CAU-02, que empieza el 1 de enero de 2021 sin "
                                        "brecha") and chart.warnings[2].endswith(hb.LIMITS)


@needs_data
def test_pro_03_follows_the_construction_chosen_by_the_user() -> None:
    """Con 250.000 viviendas al año, la brecha de la senda A se cerraba durante 2035 con los datos de T08."""
    end = _end()
    path_a, path_b = _gap_paths(250_000)
    chart = hb.pro_03(250_000)
    assert f"a {number(path_a[end])} el {_day(end)}" in chart.subtitle
    assert chart.subtitle.endswith(_both(_course(path_a), _course(path_b)))
    negative = ("Una brecha negativa quiere decir que desde 2021 se habrían terminado más viviendas que hogares "
                "nuevos.")
    assert (negative in chart.subtitle) == (min(path_a[end], path_b[end]) < 0)
    assert ", la media de" not in chart.subtitle
    nothing = hb.pro_03(0)
    zero_a, zero_b = _gap_paths(0)
    assert nothing.subtitle.endswith(_both(_course(zero_a), _course(zero_b)))
    assert _course(zero_b) == f"sigue creciendo hasta el {_day(end)}"  # sin construir, los hogares nuevos se suman


@needs_data
def test_built_options_go_from_zero_to_the_record_with_the_exact_default() -> None:
    built = oraculo.built_by_year()
    options, default = hb.built_options()
    year, record = hb.built_record()
    assert default == pytest.approx(oraculo.gap().mean_built) and default in options
    assert options[0] == 0 and options[-1] >= record and options[-1] - record < hb.BUILT_ROUND
    assert options == sorted(options) and (year, record) == (str(built.idxmax()), built.max())


# --- PRO-04 -------------------------------------------------------------------------------------

@needs_data
def test_pro_04_gives_the_construction_needed_in_each_path() -> None:
    """Con los datos de T08: 195.911 y 294.875 viviendas al año para cerrarla el 1 de enero de 2041, 2,1 y 3,1 veces
    las 93.645 de 2021–2025."""
    gap, end = oraculo.gap(), _end()
    path_b = pd.Series(gap.mean_growth, index=gap.path_a.index)
    need_a, need_b = gap.needed(gap.path_a, end), gap.needed(path_b, end)
    chart = hb.pro_04()
    assert chart.subtitle == (
        f"Para cerrar la brecha entre hogares nuevos y viviendas terminadas el {_day(end)} habría que terminar "
        f"{number(need_a)} viviendas al año con la proyección del INE y {number(need_b)} al ritmo de {_span()}: "
        f"{number(need_a / gap.mean_built, 1)} y {number(need_b / gap.mean_built, 1)} veces las "
        f"{number(gap.mean_built)} al año de {_span()}. {_built_above(min(need_a, need_b))}.")
    bars = chart.figure.data[0]
    assert np.allclose(bars.x, [need_a, need_b])
    assert list(bars.y) == [hb.WITH_INE, f"Al ritmo de {_span()}"]
    assert list(chart.table.columns[2:]) == [hb.WITH_INE, f"Al ritmo de {_span()}"]
    assert chart.warnings[2].startswith("La brecha de partida es la de CAU-02")
    assert list(bars.marker.line.color) == [BLUE, VERMILLION]
    table = chart.table
    assert table["Cerrar la brecha el"].iloc[-1] == _day(end) and table["Años"].iloc[-1] == end - gap.start
    assert hb.target_years()[0] == str(gap.start + 1) and hb.target_years()[-1] == str(end)


@needs_data
def test_pro_04_other_years_and_bounds() -> None:
    gap = oraculo.gap()
    soon = str(gap.start + 2)
    need = gap.needed(gap.path_a, int(soon))
    chart = hb.pro_04(soon)
    assert f"el {_day(soon)} habría que terminar {number(need)} viviendas al año" in chart.subtitle
    assert "/ 2 años" in chart.warnings[0]
    with pytest.raises(ValueError):
        hb.pro_04(str(_end() + 1))


@needs_data
def test_last_above_says_when_construction_was_that_high() -> None:
    built = oraculo.built_by_year()
    middle = float(built.median())
    last = built[built >= middle].index[-1]
    assert hb._last_above(middle) == (f"España terminó {number(middle)} viviendas o más en un año por última vez en "
                                      f"{last} (O03)")
    assert hb._last_above(built.max() + 1) == (
        f"Ningún año desde {built.index[0]} llegó a tantas viviendas terminadas: el máximo es de "
        f"{number(built.max())}, en {built.idxmax()} (O03)")


# --- PRO-09 -------------------------------------------------------------------------------------

@needs_data
def test_pro_09_defaults_come_from_the_data() -> None:
    """ROADMAP T08c y 7.4: los visados del último año completo, el retardo de la correlación más alta y el paso con
    ese retardo; el control de visados va de la media de los años recientes al máximo de la serie redondeado. Con los
    datos de T08: 139.016 (2025), 2 años (0,9731 en 1994–2025), 95 % (90 % en 2021–2025) y 865.561 en 2006."""
    oracle = oraculo.permits_defaults()
    defaults = hb.permits_defaults()
    assert (defaults.year, defaults.permits, defaults.lag, defaults.share) == (
        str(oracle.year), oracle.permits, oracle.lag, oracle.share)
    assert defaults.span == tuple(str(year) for year in oracle.span) and defaults.fit == pytest.approx(oracle.fit)
    assert defaults.recent_share == oracle.recent_share
    permits, (first, last) = oraculo.permits_by_year(), oraculo.gap().recent
    options, default = hb.permits_options()
    low = permits.loc[int(first):int(last)].mean()
    assert default == oracle.permits and default in options and options == sorted(options)
    assert options[0] == pytest.approx(low) and options[-1] == -(-int(permits.max()) // hb.BUILT_ROUND) * hb.BUILT_ROUND
    assert hb.permits_record() == (str(permits.idxmax()), permits.max())
    assert defaults.share in hb.share_options() and defaults.lag in hb.LAG_OPTIONS


def _pro_09_subtitle(permits: float, share: int, lag: int) -> str:
    """El subtítulo de PRO-09 escrito aquí con las cifras del oráculo (`_pro_09_subtitle` de la app)."""
    gap, end, defaults = oraculo.gap(), _end(), oraculo.permits_defaults()
    built = oraculo.built_from_permits(permits, share, lag)
    path_a, path_b = _gap_paths(built.rename(index=str))
    yearly = share / 100 * permits
    usual = f", como en {defaults.year}," if round(permits) == round(defaults.permits) else ""
    since = f" desde {gap.start + lag}" if lag else ""
    after = "el mismo año" if lag == 0 else f"{hb.years_text(lag)} después"
    change = yearly / gap.mean_built * 100 - 100
    more_less = (f"un {percent(change)} más que" if round(change, 1) > 0 else
                 f"un {percent(-change)} menos que" if round(change, 1) < 0 else "lo mismo que")
    text = (f"Si cada año se visan {number(permits)} viviendas de obra nueva{usual} y el {percent(share, 0)} se termina "
            f"{after}, se terminarían {number(yearly)} al año{since}: {more_less} las {number(gap.mean_built)} al año "
            f"de {_span()}. La brecha entre hogares nuevos y viviendas terminadas pasaría de {number(gap.initial)} el "
            f"{_day(gap.start)} a {number(path_a[end])} el {_day(end)} con la proyección del INE, y a "
            f"{number(path_b[end])} al ritmo de {_span()}.")
    if min(path_a[end], path_b[end]) < 0:
        text += hb._negative_gap()
    text += _both(_closing(path_a), _closing(path_b))
    path_b_demand = pd.Series(gap.mean_growth, index=gap.path_a.index)
    need_a, need_b = (max(oraculo.needed_permits(demand, share, lag, end), 0.0) for demand in (gap.path_a, path_b_demand))
    text += (f" Cerrarla el {_day(end)} pediría visar {number(need_a)} viviendas al año con la proyección del INE y "
             f"{number(need_b)} al ritmo de {_span()}.")
    if min(need_a, need_b) > 0:
        text += f" {_permits_above(min(need_a, need_b))}."
    return text


@needs_data
def test_pro_09_default_reproduces_the_plan() -> None:
    """Con los datos de T08: 139.016 visadas al año y el 95 % terminado 2 años después dan 132.065 terminadas al año
    desde 2028, y la brecha pasaría de 754.613 a 968.413 en 2041 con la proyección del INE."""
    gap, defaults = oraculo.gap(), oraculo.permits_defaults()
    permits, share, lag = defaults.permits, defaults.share, defaults.lag
    chart = hb.pro_09()
    assert chart.subtitle == _pro_09_subtitle(permits, share, lag)
    table = chart.table.set_index("Año")
    observed, built = oraculo.permits_by_year(), oraculo.built_from_permits(permits, share, lag)
    start = gap.start
    if lag:
        assert table.loc[str(start), "Viviendas terminadas"] == pytest.approx(share / 100 * observed[start - lag])
        assert table.loc[str(start), "De dónde salen las terminadas"] == (
            f"{percent(share, 0)} de las visadas en {start - lag}, ya concedidas")
    assert table.loc[str(start + lag), "Viviendas terminadas"] == pytest.approx(share / 100 * permits)
    assert np.allclose(table.loc[[str(year) for year in built.index], "Viviendas terminadas"], built)
    assert table.loc[str(defaults.year), "Viviendas visadas"] == permits
    assert table.loc[str(_end() - 1), "Viviendas visadas"] == permits
    assert table.loc[str(start), "Brecha a 1 de enero, observada"] == pytest.approx(gap.initial)
    path_a, _ = _gap_paths(built.rename(index=str))
    assert table.loc[str(_end()), "Brecha a 1 de enero, con la proyección del INE"] == pytest.approx(path_a[_end()])
    needed = table["Visadas al año para cerrarla ese día, con la proyección del INE"]
    assert needed[str(_end())] == pytest.approx(oraculo.needed_permits(gap.path_a, share, lag, _end()))
    assert needed[[str(start + k) for k in range(1, lag + 1)]].isna().all()  # antes, ningún visado nuevo se termina
    o05 = loaders.load_o05()
    permits = {PERMITS_TABLES[table] for table in o05.loc[o05["nivel"] == "nacional", "tabla"]}
    assert MITMS_PERMITS in permits
    assert cited_tables(chart.note) == {D01_SPAIN, Y01_TABLE, *MIVAU_BUILT, *permits}


@needs_data
def test_pro_09_draws_construction_and_gap_in_two_panels() -> None:
    gap, defaults = oraculo.gap(), oraculo.permits_defaults()
    chart = hb.pro_09()
    bars = {trace.name: trace for trace in chart.figure.data if trace.type == "bar"}
    lag, years = defaults.lag, len(gap.path_a)
    assert list(bars) == [hb.PAST_BUILT_NAME, *([hb.PIPELINE_NAME] if lag else []), hb.NEW_NAME]
    assert len(bars[hb.PAST_BUILT_NAME].x) == len(gap.built) and len(bars[hb.NEW_NAME].x) == years - lag
    if lag:
        assert len(bars[hb.PIPELINE_NAME].x) == lag and bars[hb.PIPELINE_NAME].marker.pattern.shape == "/"
    assert bars[hb.NEW_NAME].marker.color == hb.GRID and bars[hb.NEW_NAME].marker.line.color == hb.REFERENCE
    traces = {(trace.name, trace.yaxis): (trace.line.color, trace.line.dash) for trace in chart.figure.data
              if getattr(trace, "mode", None) == "lines" and trace.name and trace.name != "Entre las dos sendas"}
    for axis in ("y", "y2"):  # el mismo color y trazo en los dos paneles
        assert traces[(hb.OBSERVED_NAME, axis)] == (INK, "solid")
        assert traces[(hb.WITH_INE, axis)] == (BLUE, "dash")
        assert traces[(f"Al ritmo de {_span()}", axis)] == (VERMILLION, "dot")
    legend = [trace.name for trace in chart.figure.data if trace.showlegend is not False and trace.name]
    assert len(legend) == len(set(legend)) == (7 if lag else 6)  # una entrada por serie, aunque vaya en los dos paneles
    path_a, path_b = _gap_paths(oraculo.built_from_permits(defaults.permits, defaults.share, lag).rename(index=str))
    assert _ends(chart) == [_millions(path_a[_end()]), _millions(path_b[_end()])]
    assert chart.warnings[0].startswith(hb.OWN_LABEL)
    assert "el paso y el retardo son supuestos del usuario, no datos oficiales" in chart.warnings[0]
    first, last = defaults.span
    assert f"en {first}–{last} (correlación de {number(defaults.fit, 2)})" in chart.warnings[0]
    assert hb.PERMITS_METHOD in chart.warnings[1] and chart.warnings[1].endswith(hb.BUILT_NOTE)
    if lag:
        built_years = [str(gap.start + k) for k in range(lag)]
        sources = [str(gap.start + k - lag) for k in range(lag)]
        counts = [number(oraculo.permits_by_year()[int(year)]) for year in sources]
        assert chart.warnings[2].startswith(
            f"Las viviendas terminadas de {loaders.spanish_list(built_years)} salen de las visadas en "
            f"{loaders.spanish_list(sources)} ({loaders.spanish_list(counts)}), que el escenario no cambia.")
    assert chart.warnings[3] == hb.GAP_READING and chart.warnings[4].endswith(hb.LIMITS)


@needs_data
def test_pro_09_follows_the_controls() -> None:
    """Con 400.000 visadas, la brecha se cerraba durante 2032 y 2035 con los datos de T08."""
    gap, defaults = oraculo.gap(), oraculo.permits_defaults()
    more = hb.pro_09(400_000, 95, 2)
    assert more.subtitle == _pro_09_subtitle(400_000, 95, 2)
    assert ", como en" not in more.subtitle
    now = hb.pro_09(defaults.permits, 100, 0)
    assert now.subtitle == _pro_09_subtitle(defaults.permits, 100, 0)
    assert (f"y el {percent(100, 0)} se termina el mismo año, se terminarían {number(defaults.permits)} al año:"
            in now.subtitle)
    # todo el paso y sin retardo: las viviendas visadas que hacen falta son las terminadas de PRO-04
    path_b = pd.Series(gap.mean_growth, index=gap.path_a.index)
    need_a, need_b = gap.needed(gap.path_a, _end()), gap.needed(path_b, _end())
    if need_a > 0 and need_b > 0:
        assert (f"pediría visar {number(need_a)} viviendas al año con la proyección del INE y {number(need_b)} al "
                "ritmo") in now.subtitle
    assert hb.PIPELINE_NAME not in {trace.name for trace in now.figure.data}
    assert now.warnings[2].startswith("Las visadas desde 2026 son las del control; el último dato de visados (O05)"
                                      .replace("2026", str(gap.start)))
    late = hb.pro_09(defaults.permits, 95, 4)
    built_years = [str(gap.start + k) for k in range(4)]
    sources = [str(gap.start + k - 4) for k in range(4)]
    assert late.warnings[2].startswith(f"Las viviendas terminadas de {loaders.spanish_list(built_years)} salen de las "
                                       f"visadas en {loaders.spanish_list(sources)}")


@needs_data
def test_pro_09_table_gives_the_observed_permits_until_the_scenario_starts() -> None:
    """Las visadas de la tabla son las observadas (O05) hasta el año anterior al de partida y las del control desde
    él (con los datos de T08: hasta 2025, y desde 2026)."""
    gap, observed = oraculo.gap(), oraculo.permits_by_year()
    table = hb.pro_09(200_000, 95, 2).table.set_index("Año")
    for year in (gap.start - 2, gap.start - 1):
        assert table.loc[str(year), "Viviendas visadas"] == observed[year]
    assert (table.loc[str(gap.start):str(_end() - 1), "Viviendas visadas"] == 200_000).all()
    assert table.loc[str(gap.start + 1), "Viviendas terminadas"] == pytest.approx(0.95 * observed[gap.start - 1])
    assert table.loc[str(gap.start + 2), "Viviendas terminadas"] == pytest.approx(0.95 * 200_000)


def test_years_before_says_when_the_homes_finished_in_a_year_were_permitted() -> None:
    assert [hb.years_before(lag) for lag in (0, 1, 2)] == ["el mismo año", "1 año antes", "2 años antes"]


@needs_data
def test_pro_09_repeats_the_notice_of_the_mitms_only_with_the_data_it_was_read_with(monkeypatch) -> None:
    last = ind.national_series(loaders.load_o05(), "M").index[-1]
    monkeypatch.setattr(hb, "PERMITS_LAST_SEEN", last)
    assert "«Las publicaciones se han pospuesto por incidencia técnica» (consulta: " in hb.pro_09().warnings[2]
    monkeypatch.setattr(hb, "PERMITS_LAST_SEEN", "1990M01")
    assert "pospuesto" not in hb.pro_09().warnings[2]


def test_months_text_compares_the_year_so_far_with_the_same_months_before() -> None:
    periods = [f"{year}M{month:02d}" for year in (2025, 2026) for month in range(1, 13)]
    monthly = pd.Series([100.0] * 12 + [110.0] * 12, index=periods)
    assert hb._months_text(monthly.iloc[:15]) == (
        "el último dato de visados (O05) es de marzo de 2026: de enero a marzo de 2026 se visaron 330 viviendas, "
        f"un {percent(10.0)} más que en los mismos meses de 2025")
    assert hb._months_text(monthly.iloc[:13]).endswith(": en enero de 2026 se visaron 110 viviendas, "
                                                       f"un {percent(10.0)} más que en los mismos meses de 2025")
    assert hb._months_text(monthly) == "el último dato de visados (O05) es de diciembre de 2026"
    assert hb._months_text(monthly.iloc[12:15]) == "el último dato de visados (O05) es de marzo de 2026"  # sin 2025
