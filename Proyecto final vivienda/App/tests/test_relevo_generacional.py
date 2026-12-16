"""Prueba los gráficos de la sección Relevo generacional de la página Proyecciones (`src/charts/relevo_generacional.py`,
T08b) con los datos de `data/processed/`. Las comprobaciones comunes a todo gráfico están en `tests/graficos.py`; el
modelo y sus valores de control, en `tests/test_relevo.py`.

Lo que sale de las proyecciones del INE y del Censo 2021 (hogares disueltos, parte del baby boom, extensión de los
hogares) son valores de control del modelo con la proyección de 2026 (7.5): cambian solo con una edición nueva. Lo
que sale de las series que se actualizan (viviendas terminadas, O03; parque, O06; hogares de la ECP, D01) se compara
con `tests/oraculo.py`. Con los datos de T08b: 93.645 terminadas al año en 2021–2025, brecha de 1.533.992 y
3.018.452 el 1 de enero de 2041, cruce de España en 2038 y 72,2 % del parque como vivienda principal en 2025.
"""
import pandas as pd
import pytest

from src.charts import relevo_generacional as rg
from src.charts.comun import RANKING_ENDS
from src.charts.estilo import BLUE, INK, NBSP, VERMILLION, display_name, number, percent
from src.data.ine import fold
from src.models import relevo
from tests import oraculo
from tests.graficos import check_chart, cited_tables, end_texts, needs_data

SHARES = (100.0, 72.2, 50.0, 0.0)
DISSOLVED_2026_2040 = 1_944_307  # hogares disueltos de 2026 a 2040: valor de control del modelo (test_relevo.py)
GAP_NAME = "brecha entre hogares nuevos y viviendas terminadas"


def _day(year: int | str) -> str:
    return f"1 de enero de {year}"


def _span() -> str:
    first, last = oraculo.gap().recent
    return f"{first}–{last}"


def _gap_ends() -> tuple[int, float, float]:
    """Último 1 de enero de la brecha de PRO-03 y su valor con las dos sendas (la del INE y la del ritmo reciente)."""
    gap = oraculo.gap()
    path_b = pd.Series(gap.mean_growth, index=gap.path_a.index)
    gap_a, gap_b = gap.path(gap.path_a, gap.mean_built), gap.path(path_b, gap.mean_built)
    end = int(gap_a.index[-1])
    return end, float(gap_a[end]), float(gap_b[end])


def _path_a() -> pd.Series:
    """Aumento anual de hogares del INE, indexado por año en texto, como lo usa el modelo."""
    path = oraculo.gap().path_a
    return pd.Series(path.to_numpy(), index=[str(year) for year in path.index])


def _cross() -> str | None:
    return relevo.first_below(_path_a(), oraculo.gap().mean_built)


def _cross_text(year: str | None) -> str:
    if year is None or pd.isna(year):
        return f"No antes de {_y01_end()}"
    return f"Ya en {year}" if int(year) == oraculo.gap().start else str(year)


def _y01_end() -> int:
    return int(oraculo.projected_households().index[-1])


def _provinces() -> pd.DataFrame:
    """La tabla de provincias de PRO-11 rehecha con el oráculo: nombre, hogares del primer año, terminadas (media, años
    con dato y los que faltan), año de cruce, año sin crecer y puesto."""
    increases, built = oraculo.province_increases(), oraculo.province_built()
    built = built.reindex(increases.index)
    years = relevo.crossing_years(increases, built["media"])
    households = oraculo.household_change("provincia").set_index("codigo")
    table = pd.DataFrame({"nombre": oraculo.province_names().reindex(increases.index).map(display_name),
                          "hogares": households["inicio"].reindex(increases.index), "media": built["media"],
                          "anos": built["anos"], "faltan": built["faltan"], "cruce": years["cruce"],
                          "sin_crecer": years["sin_crecer"]})
    order = table["cruce"].fillna(str(_y01_end())).astype(int)
    table["puesto"] = order.rank(method="min").astype(int)
    return table


def _names(rows: pd.DataFrame) -> str:
    from src.data import loaders
    return loaders.spanish_list(sorted(rows["nombre"], key=fold))


@needs_data
def test_every_chart_keeps_the_common_rules() -> None:
    for share in SHARES:
        check_chart(rg.pro_10(share), "PRO-10")
    for view in rg.pro_11_views():
        check_chart(rg.pro_11(view), "PRO-11")


# --- PRO-10 -------------------------------------------------------------------------------------

@needs_data
def test_pro_10_answers_with_the_dissolved_households_and_the_baby_boom() -> None:
    chart = rg.pro_10()
    households = chart.table.set_index("Año")["Hogares de una persona que se disuelven"]
    built = oraculo.gap().mean_built
    above = households[households > built]
    if len(above) == len(households):
        compared = f"cada año, más que las {number(built)} viviendas terminadas al año en {_span()}."
    else:
        compared = (f"más que las {number(built)} viviendas terminadas al año en {_span()} en {number(len(above))} "
                    f"de los {number(len(households))} años.")
    end, gap_a, gap_b = _gap_ends()
    assert chart.subtitle == (
        "Con las defunciones que proyecta el INE y la proporción de cada edad que vivía sola en el Censo 2021, se "
        "disolverían 117.231 hogares de una persona en 2026, un máximo de 201.952 en 2067 y 193.527 en 2075: "
        f"{compared} Las generaciones del baby boom (1958–1977) serían el {percent(7.5)} de esos hogares en 2026 y más "
        f"de la mitad en 2048–2069, con un máximo del {percent(80.5)} en 2059. Si todas esas viviendas vuelven a ser "
        f"vivienda principal, la {GAP_NAME} de PRO-03 no cambia: el {_day(end)}, {number(gap_a)} con la proyección "
        f"del INE y {number(gap_b)} al ritmo de {_span()}.")


@needs_data
@pytest.mark.parametrize(("share", "text"), [
    (72.2, f"Si solo el 72,2{NBSP}% de esas viviendas vuelve a ser vivienda principal"),
    (50.0, f"Si solo el 50{NBSP}% de esas viviendas vuelve a ser vivienda principal"),
    (0.0, "Si ninguna de esas viviendas vuelve a ser vivienda principal"),
])
def test_pro_10_share_raises_the_gap_of_pro_03_on_both_paths(share: float, text: str) -> None:
    chart = rg.pro_10(share)
    effect = round((1 - share / 100) * DISSOLVED_2026_2040)  # los hogares disueltos de 2026 a 2040, acumulados
    end, gap_a, gap_b = _gap_ends()
    gaps = chart.table.set_index("Año").loc[str(end)]
    assert gaps["Brecha a 1 de enero, con la proyección del INE"] == pytest.approx(gap_a + effect, abs=1)
    assert gaps[f"Brecha a 1 de enero, al ritmo de {_span()}"] == pytest.approx(gap_b + effect, abs=1)
    assert text in chart.subtitle and f"sube en {effect:,}".replace(",", ".") in chart.subtitle
    lost = [trace for trace in chart.figure.data if trace.name and trace.name.startswith("No vuelven")]
    assert len(lost) == 1 and (lost[0].line.color, lost[0].line.dash) == (VERMILLION, "dot")
    assert lost[0].name.endswith(f"({rg.share_label(100 - share)})")


@needs_data
def test_pro_10_draws_light_bars_with_the_baby_boom_apart_and_the_projected_deaths() -> None:
    chart = rg.pro_10()
    bars = {trace.name: trace for trace in chart.figure.data if trace.type == "bar"}
    assert list(bars) == ["Generaciones del baby boom (1958–1977)", "Otras generaciones"]
    assert all(bar.marker.line.color == BLUE for bar in bars.values())  # escenario propio: relleno claro y borde
    assert {bar.marker.color for bar in bars.values()} == {rg.BOOM_FILL, rg.REST_FILL}
    assert (bars["Otras generaciones"].x[0], bars["Otras generaciones"].x[-1]) == ("2026", "2075")
    lines = {trace.name: trace for trace in chart.figure.data if trace.type == "scatter" and trace.name}
    assert (lines["Defunciones"].line.color, lines["Defunciones"].line.dash) == (BLUE, "dash")
    assert f"Terminadas al año en {_span()}: {number(oraculo.gap().mean_built)}" in lines
    assert any(name.startswith("Heredadas en ") for name in lines)
    assert not any(name.startswith("No vuelven") for name in lines)  # con el 100 %, no hay línea de la cuota
    peaks = [trace.text[0] for trace in chart.figure.data if getattr(trace, "mode", None) == "markers+text"]
    assert len(peaks) == 1 and peaks[0].endswith(" mil (2064)")  # el máximo de la nota de prensa del INE
    assert end_texts(chart)[-1].endswith(" mil")


@needs_data
def test_pro_10_table_and_note_give_every_series() -> None:
    chart = rg.pro_10()
    table = chart.table.set_index("Año")
    assert table.index[0] == "2026" and table.index[-1] == "2075" and len(table) == 50
    assert table.loc["2026", "Hogares de una persona que se disuelven"] == pytest.approx(117_230.5, abs=1)
    households = table["Hogares de una persona que se disuelven"]
    assert table["De las generaciones del baby boom"].lt(households).all()
    assert table["Variante: proporción que vive sola del INE"].gt(households).all()
    assert table["Brecha a 1 de enero, con la proyección del INE"].last_valid_index() == "2041"
    assert (table["No vuelven a ser vivienda principal"] == 0).all()
    assert cited_tables(chart.note) >= {"36647", "36646", "59552", "59535", "6526", "6524", "36643", "54562", "60135",
                                        "6154", "tabla 33102000 del Boletín online del MIVAU"}
    assert "Proyección, no dato observado." in chart.note


@needs_data
def test_pro_10_warnings_explain_the_estimate_the_open_group_and_the_references() -> None:
    warnings = rg.pro_10().warnings
    assert warnings[0].startswith("Estimación propia, no es una previsión.")
    assert "no es una vivienda en venta" in warnings[0] and "no predice precios" in warnings[0]
    assert f"el {percent(2.4)} de los hombres y el {percent(4.7)} de las mujeres" in warnings[1]  # 7.5, punto 1
    assert ("la generación más antigua de cada año suma también las anteriores, y desde 2058 cae dentro del tramo"
            in warnings[2] and "34.686 defunciones en 2058 y 218 en 2075" in warnings[2])
    main, year = oraculo.main_share()
    assert f"El {percent(main)} del parque es vivienda principal (O06, {year})" in warnings[3]
    assert "La brecha no es un número de viviendas que faltan." in warnings[3]  # regla 13
    assert warnings[4].startswith("Variante (tabla de datos):") and "un " + percent(5.4) + " más" in warnings[4]


def test_pro_10_share_goes_from_0_to_100() -> None:
    with pytest.raises(ValueError, match="de 0 a 100"):
        rg.pro_10(101)
    assert rg.share_label(100.0) == f"100{NBSP}%" and rg.share_label(72.2) == f"72,2{NBSP}%"


@needs_data
def test_share_options_add_the_mark_of_main_residences() -> None:
    options, default, mark, year = rg.share_options()
    main, main_year = oraculo.main_share()
    assert default == 100.0 and mark == round(main, 1) and year == str(main_year)
    steps = [float(value) for value in range(0, 101, 5)]
    assert options == sorted({*steps, mark}) and len(options) == 21 + (mark not in steps)


# --- PRO-11 -------------------------------------------------------------------------------------

@needs_data
def test_pro_11_spain_extends_the_households_of_the_ine_to_2076() -> None:
    chart = rg.pro_11()
    households = oraculo.projected_households()
    first, last = int(households.index[0]), int(households.index[-1])
    built = f"las viviendas terminadas al año en {_span()} ({number(oraculo.gap().mean_built)})"
    cross = _cross()
    crossing = (f" El aumento anual de hogares del INE no bajaría de {built} antes de {last}." if cross is None else
                f" El aumento anual de hogares del INE quedaría por debajo de {built} desde {cross}.")
    assert (oraculo.gap().path_a > 0).all()  # si no, la primera frase cambia (otra prueba de abajo)
    assert chart.subtitle == (
        f"Según el INE, los hogares de España crecerían cada año hasta el {_day(last)}: de "
        f"{number(households[first])} el {_day(first)} a {number(households[last])}. Con la extensión propia, que "
        "aplica el método del INE a su proyección de población hasta 2076 con las propensiones a vivir en cada tamaño "
        f"de hogar fijas desde {last}, llegarían a un máximo de 22.502.200 el 1 de enero de 2055 y bajarían a "
        f"21.988.236 el 1 de enero de 2076.{crossing}")
    traces = {trace.name: (trace.line.color, trace.line.dash) for trace in chart.figure.data
              if trace.mode == "lines" and trace.name}
    assert traces == {"Observados (ECP)": (INK, "solid"), "Proyección del INE": (BLUE, "dash"),
                      "Escenario propio (método del INE)": (VERMILLION, "dot")}  # regla 4
    assert end_texts(chart)[-1] == "21,99 millones" and "Escenario propio" in end_texts(chart)
    peak = [trace.text[0] for trace in chart.figure.data if trace.mode == "markers+text"]
    assert peak == ["Máximo: 22,50 millones (2055)"]


@needs_data
def test_pro_11_spain_table_gives_the_test_of_the_method() -> None:
    chart = rg.pro_11()
    table = chart.table.set_index("Fecha")
    assert table.index[0] == "1 de enero de 2021" and table.index[-1] == "1 de enero de 2076"
    day = table.loc["1 de enero de 2041"]
    assert day["Proyección del INE"] == pytest.approx(day["Escenario propio (método del INE)"])  # empalman
    test = table["Método del INE sin ajuste frente al INE (%)"]
    assert test["1 de enero de 2026"] == pytest.approx(-0.95, abs=0.01)
    assert pd.isna(table.loc["1 de enero de 2042", "Método del INE sin ajuste"])
    warnings = chart.warnings
    assert warnings[0].startswith("Hasta el 1 de enero de 2041 (línea discontinua), proyección del INE")
    assert "de 0,948 a 1,057" in warnings[1] and "4,48 en el de 4 o más" in warnings[1]
    assert f"188.161 hogares menos que el INE el 1 de enero de 2026 ({percent(-0.95, 2, signed=True)})" in warnings[2]
    start = oraculo.gap().start
    observed, projected = oraculo.households_on_january()[start], oraculo.projected_households()[start]
    join = projected - observed
    assert warnings[3].startswith(
        f"Unión de las dos fuentes, el {_day(start)}: la ECP da {number(observed)} hogares y la proyección del INE "
        f"parte de {number(projected)}, {number(abs(join))} {'más' if join > 0 else 'menos'}. ")
    assert warnings[3].endswith("(contraste 9).")
    cross = _cross()
    if cross is None:
        assert len(warnings) == 4
    else:
        end, gap_a, _ = _gap_ends()
        close = (f"No se cierra: el {_day(end)} sería de {number(gap_a)}." if gap_a > 0 else
                 f"Con esa construcción se cerraría antes del {_day(end)}.")
        assert warnings[4] == (
            f"Cruce: desde {cross}, el aumento de hogares del INE queda por debajo de las viviendas terminadas al año "
            f"en {_span()}, y con esa construcción la {GAP_NAME} de PRO-03 deja de crecer. {close}")
    assert cited_tables(chart.note) >= {"60135", "54562", "36643", "59552", "59535"}


@needs_data
def test_pro_11_provinces_answer_with_the_crossing_and_the_fall_of_households() -> None:
    expected = _provinces()
    first, end = str(oraculo.gap().start), _y01_end()
    crossing = expected[expected["cruce"].notna()]
    text = (f"Con la proyección del INE, el aumento anual de hogares quedaría por debajo de las viviendas terminadas "
            f"al año en {_span()} antes de {end} en {number(len(crossing))} de {number(len(expected))} provincias "
            "(con Ceuta y Melilla)")
    already = crossing[crossing["cruce"] == first]
    if len(already):
        text += f": ya en {first} en {_names(already)}"
    largest = expected.sort_values("hogares", ascending=False).head(2)
    years = [_cross_text(year) for year in largest["cruce"]]
    if len(set(years)) == 1 and largest["cruce"].notna().all() and years[0] != f"Ya en {first}":
        text += f", y en {years[0]} en {_names(largest)}, las dos con más hogares"
    else:
        parts = [f"{name}, {year[:1].lower() + year[1:]}" for name, year in zip(largest["nombre"], years)]
        from src.data import loaders
        text += f". En las dos con más hogares: {loaders.spanish_list(parts)}"
    text += "."
    never = expected[expected["cruce"].isna()]
    if len(never):
        text += f" No pasaría antes de {end} en {number(len(never))}: {_names(never)}."
    stopping = expected[expected["sin_crecer"].notna()]
    if len(stopping):
        groups = [f"{'ya en' if year == first else 'desde'} {year} en {_names(rows)}"
                  for year, rows in stopping.groupby("sin_crecer", sort=True)]
        listed = groups[0] if len(groups) == 1 else f"{'; '.join(groups[:-1])}, y {groups[-1]}"
        text += f" Los hogares dejarían de crecer antes de {end} en {number(len(stopping))}: {listed}."
    else:
        text += f" En todas, los hogares crecerían hasta {end}."
    chart = rg.pro_11("provincias")
    assert chart.subtitle == text
    table = chart.table
    assert len(table) == 53 and table["Provincia"].iloc[0] == "España" and pd.isna(table["Puesto"].iloc[0])
    spain = table.iloc[0]
    assert spain["Aumento por debajo de la construcción desde"] == _cross_text(_cross())
    stop = relevo.stops_growing(_path_a())
    assert spain["Hogares sin crecer desde"] == (f"No antes de {end}" if stop is None else stop)
    assert (table["Aumento por debajo de la construcción desde"] == f"No antes de {end}").sum() == len(never)
    for missing, rows in expected[expected["faltan"] != ""].groupby("faltan"):
        assert (f"{_names(rows)}: O03 no tiene {missing}, y la media de viviendas terminadas usa los "
                f"{number(rows['anos'].iloc[0])} años con dato.") in chart.warnings
    assert cited_tables(chart.note) >= {"54562"} and "capa de provincias" in chart.note


@needs_data
def test_pro_11_crossing_follows_its_definition_in_every_province() -> None:
    """Regla del cruce (7.6): desde ese año, el aumento de hogares queda por debajo de las terminadas y no vuelve a
    superarlas; sin crecer: desde ese año, el aumento ya no es positivo."""
    increases, built = oraculo.province_increases(), oraculo.province_built()
    for code, row in _provinces().iterrows():
        growth = increases.loc[code]
        if pd.isna(row["cruce"]):
            assert pd.isna(row["media"]) or growth.iloc[-1] >= built.loc[code, "media"]
        else:
            assert (growth.loc[row["cruce"]:] < row["media"]).all()
            before = growth.loc[:row["cruce"]].iloc[:-1]
            assert before.empty or before.iloc[-1] >= row["media"]
        if pd.isna(row["sin_crecer"]):
            assert growth.iloc[-1] > 0
        else:
            assert (growth.loc[row["sin_crecer"]:] <= 0).all()
            before = growth.loc[:row["sin_crecer"]].iloc[:-1]
            assert before.empty or before.iloc[-1] > 0


@needs_data
def test_pro_11_map_and_ranking_use_classes_of_years() -> None:
    map_fig, ranking = rg.pro_11("provincias").figures
    legend = [trace.name for trace in map_fig.data if trace.showlegend]
    assert legend == ["Ya en 2026", "2027–2030", "2031–2035", "2036–2040", "No antes de 2041"]
    expected = _provinces()
    colors = {trace.name: trace.fillcolor for trace in map_fig.data if trace.fill == "toself"}
    bounds = [(2026, 2026), (2027, 2030), (2031, 2035), (2036, 2040)]
    for code, year in expected["cruce"].items():
        index = len(bounds) if pd.isna(year) else next(k for k, (low, high) in enumerate(bounds)
                                                       if low <= int(year) <= high)
        assert colors[code] == rg.CLASS_COLORS[index], code
    ranked = expected.assign(clave=expected["nombre"].map(fold)).sort_values(["puesto", "clave"])
    labels = [f"{place}. {name}" for place, name in zip(ranked["puesto"], ranked["nombre"])]
    head = ranked["puesto"] <= ranked["puesto"].iloc[RANKING_ENDS - 1]
    tail = ranked["puesto"] >= ranked["puesto"].iloc[len(ranked) - RANKING_ENDS]
    shown = [label for label, keep in zip(labels, head | tail) if keep]
    if len(shown) < len(labels):
        shown.insert(int(head.sum()), " ")
    bars = ranking.data[0]
    assert list(bars.y) == shown
    texts = dict(zip(labels, (_cross_text(year) for year in ranked["cruce"])))
    assert list(bars.text) == [texts.get(label, "") for label in shown]
    assert bars.marker.color == rg.RANKING_FILL and bars.marker.line.color == BLUE  # proyección: relleno claro
    assert [note.text for note in ranking.layout.annotations] == [f"España: {_cross_text(_cross())}"]


def test_pro_11_rejects_unknown_views() -> None:
    with pytest.raises(ValueError, match="vista desconocida"):
        rg.pro_11("ccaa")


# --- Revisión de T08b ---------------------------------------------------------------------------

@needs_data
def test_pro_10_says_it_goes_past_2041_with_the_national_projection() -> None:
    first = rg.pro_10().warnings[0]
    assert ("Pasa de 2041 y llega a 2075 con la proyección nacional de defunciones del INE (Y06): continuidad de "
            "tendencias, no es una previsión." in first)


@needs_data
def test_pro_10_says_how_the_earlier_generations_are_estimated_and_where_it_leans() -> None:
    boom = rg.pro_10().warnings[2]
    assert "la mortalidad de toda la generación abierta (sus defunciones entre la población de 99 años o más)" in boom
    assert boom.endswith("la parte del baby boom de 2058 y los años siguientes puede salir algo alta.")


@needs_data
def test_pro_11_spain_says_every_year_only_if_households_grow_every_year(monkeypatch) -> None:
    from dataclasses import replace
    inputs = rg._gap_inputs()
    dipped = inputs.path_a.copy()
    dipped.iloc[5] = -1_000.0  # bajan un año y vuelven a crecer: el último aumento sigue siendo positivo
    monkeypatch.setattr(rg, "_gap_inputs", lambda: replace(inputs, path_a=dipped))
    subtitle = rg._pro_11_spain_subtitle(rg._households())
    households = oraculo.projected_households()
    first, last = households.index[0], households.index[-1]
    assert subtitle.startswith(f"Según el INE, los hogares de España pasarían de {number(households[first])} el "
                               f"{_day(first)} a {number(households[last])} el {_day(last)}. Con la extensión propia")


@needs_data
def test_pro_11_provinces_sort_ties_without_accents_and_warn_about_other_uses() -> None:
    chart = rg.pro_11("provincias")
    table = chart.table.iloc[1:]
    keys = list(zip(table["Puesto"].astype(int), table["Provincia"].map(fold)))
    assert keys == sorted(keys)  # por puesto y, en los empates, por nombre sin acentos ("Ávila" antes de "Gipuzkoa")
    assert table["Puesto"].duplicated().any()  # hay empates: al menos las que no cruzan antes del final
    assert any(warning.startswith("Como en CAU-03, las viviendas terminadas en una provincia no sirven siempre")
               for warning in chart.warnings)


@needs_data
def test_pro_10_says_the_census_shares_come_from_a_sample() -> None:
    """H15 de la revisión independiente: la proporción que vive sola sale de la muestra del 10 % del Censo 2021."""
    bias = rg.pro_10().warnings[1]
    assert f"de la muestra del {percent(10, 0)} de los microdatos del Censo 2021 (D08)" in bias
    assert "error de muestreo" in bias and "(contraste 13:" in bias
