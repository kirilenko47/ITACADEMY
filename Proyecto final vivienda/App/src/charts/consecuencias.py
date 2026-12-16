"""Gráficos de la sección Consecuencias de la página Situación (T06c; `docs/PLAN-APP.md`, 5.5): SIT-17 a SIT-23, sin
SIT-22, retirado de la app el 2026-12-14 (T16b).

Como en `alquiler.py` y `acceso.py`: una función por gráfico (`sit_17()` … `sit_23()`) que devuelve un `Chart` con el
subtítulo calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. La pestaña muestra lo que va
unido al mercado en la vida de las personas; los textos no estiman la causa (regla 9). Los cálculos están en
`src/data/indicadores.py`; las piezas comunes, en `src/charts/comun.py`.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.charts.comun import (EU, EU_NAME, MAP_HEIGHT, MAP_TABLE, NATIONAL, SPAIN, area_height,
                              bar_figure, between, date_of, fit_x, flags_text, line_figure, more_less, newest_first,
                              period_text, points_text, province_map, ranking_figure, rows_of, spanish_periods,
                              tables_of, when_text)
from src.charts.estilo import (ARTICLES, BLUE, CONTEXT, FONT, GREEN, INK, MUTED, QUARTER, REFERENCE, VERMILLION,
                               Chart, EndLabel, choropleth, display_name, end_labels, formatter, in_place, line,
                               number, of_place, padded_range, percent, sentence, style)
from src.data import indicadores as ind
from src.data import loaders

TITLES = {
    "SIT-17": "¿A qué edad se van de casa los jóvenes?",
    "SIT-18": "¿Cuántos desahucios hay?",
    "SIT-19": "¿Cuántos jóvenes viven todavía con sus padres?",
    "SIT-20": "¿Vive más gente en casas sin espacio suficiente?",
    "SIT-21": "¿Cuántos hogares tienen 15 m² o menos por persona?",
    "SIT-23": "¿Cuántas plazas hay para personas sin hogar?",
}
YEAR = "%Y"  # el año en la etiqueta del cursor de las series anuales
PLACES = {"ES": (SPAIN, BLUE), EU: (EU_NAME, VERMILLION)}  # España y la UE en Eurostat: nombre y color


def _place_name(code: str) -> str:
    return PLACES[code][0]


def _with_article(name: str) -> str:
    """"la Comunidad de Madrid", "el País Vasco", "Cataluña": el nombre con su artículo, para una enumeración."""
    article = ARTICLES.get(name.split(" ", 1)[0])
    return f"{article} {name}" if article else name


def _eu_start(values: pd.Series) -> str:
    return f"La serie de la UE (27 países) empieza en {values.dropna().index[0]}."


def _spain_first(rows: pd.DataFrame) -> pd.DataFrame:
    """Las filas de España antes que las de la UE: las marcas de Eurostat salen en ese orden."""
    return pd.concat([rows[rows["codigo"] == code] for code in PLACES])


# --- SIT-17: edad de emancipación (Eurostat, EU-LFS) --------------------------------------------

SIT_17_HEIGHT, SIT_17_RIGHT = 400, 130
LEAVING_NEWS = "https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20260915-1"


@st.cache_data(show_spinner=False)
def _leaving_age() -> dict[str, pd.Series]:
    d06 = loaders.load_d06()
    return {code: ind.series_of(rows_of(d06, codigo=code)) for code in PLACES}


def _years_later(gap: float) -> str:
    """"3,9 años más tarde que" / "0,5 años antes que" / "a la misma edad que"."""
    if round(gap, 1) > 0:
        return f"{number(gap, 1)} años más tarde que"
    if round(gap, 1) < 0:
        return f"{number(-gap, 1)} años antes que"
    return "a la misma edad que"


def _sit_17_subtitle(ages: dict[str, pd.Series]) -> str:
    """La edad de España y de la UE en el último año con las dos, la diferencia, y la de España al principio y en su
    mínimo. Si España tiene un año más, lo dice aparte."""
    spain, eu = ages["ES"], ages[EU]
    common = ind.last_common(spain, eu)
    text = (f"En {common}, los jóvenes de España dejan el hogar de sus padres a los {number(spain[common], 1)} años de "
            f"media, {_years_later(spain[common] - eu[common])} en la UE ({number(eu[common], 1)} años).")
    last = ind.last_point(spain)
    if last.period != common:
        text += f" En {last.period}, a los {number(last.value, 1)} en España."
    first, low = spain.dropna().index[0], ind.extreme(spain, highest=False)
    if low.period == first:
        return text + f" En {first}, a los {number(spain[first], 1)} años, la edad más baja de la serie de España."
    return (text + f" En {first}, a los {number(spain[first], 1)} años; la edad más baja de España fue de "
            f"{number(low.value, 1)} años, en {when_text(spain, low.value)}.")


def _sit_17_figure(ages: dict[str, pd.Series]) -> go.Figure:
    y_range = padded_range(pd.concat(list(ages.values())), low=0.15, high=0.15)
    fig = line_figure(SIT_17_HEIGHT, y_title="Edad (años)", y_format=".0f", y_range=y_range, right=SIT_17_RIGHT,
                      hover_period=YEAR)
    labels = []
    for code, (name, color) in PLACES.items():
        values = ages[code].dropna()
        line(fig, [date_of(p) for p in values.index], values, name=name, color=color, value_format="%{y:,.1f} años")
        last = ind.last_point(values)
        labels.append(EndLabel(date_of(last.period), last.value, f"{name}: {number(last.value, 1)} años", color))
    end_labels(fig, labels, y_range=y_range, plot_height=area_height(SIT_17_HEIGHT))
    fig.update_yaxes(dtick=1)
    return fit_x(fig)


def sit_17() -> Chart:
    """Edad media a la que los jóvenes dejan el hogar de sus padres, España y la UE, por año (Eurostat,
    yth_demo_030), con la diferencia en el último año con las dos."""
    ages = _leaving_age()
    columns = {code: f"{name} (años)" for code, (name, _) in PLACES.items()}
    table = pd.DataFrame({columns[code]: ages[code] for code in PLACES}).rename_axis("periodo").reset_index()
    rows = loaders.load_d06()
    warnings = [
        "Edad media estimada por Eurostat con la Encuesta de Población Activa de la UE (EU-LFS): la edad a la que la "
        "mitad de los jóvenes ya no vive en el hogar de sus padres, calculada con el % que vive con ellos a cada edad "
        f"de 15 a 34 años ([noticia de Eurostat]({LEAVING_NEWS})).",
        _eu_start(ages[EU]),
    ]
    flags = flags_text(_spain_first(rows), ["codigo"], _place_name)
    if flags:
        warnings.append(f"Marcas de Eurostat: {flags}.")
    return Chart(
        chart_id="SIT-17",
        subtitle=_sit_17_subtitle(ages),
        figures=(_sit_17_figure(ages),),
        table=spanish_periods(newest_first(table), label="Año"),
        note=loaders.source_note("D06", links=True),
        warnings=tuple(warnings),
        formats={name: formatter(1) for name in columns.values()},
    )


# --- SIT-19: jóvenes que viven con sus padres (Eurostat, EU-SILC) -------------------------------

D07_AGES = {"De 18 a 24 años": "18–24", "De 25 a 29 años": "25–29", "De 25 a 34 años": "25–34"}  # edad: nombre corto
SIT_19_DEFAULT = "De 25 a 29 años"  # el grupo del contraste 11
SIT_19_HEIGHT, SIT_19_RIGHT = 440, 200
YOUTH_HOUSING = "https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Young_people_-_housing_conditions"
ECH_2020 = "https://ine.es/prensa/ech_2020.pdf"
ECH_2020_YEAR, ECH_2020_VALUE = "2020", 55.0  # contraste 11: la ECH del INE, de 25 a 29 años (nota de prensa, p. 1 y 6)


@st.cache_data(show_spinner=False)
def _with_parents() -> pd.DataFrame:
    d07 = loaders.load_d07()
    return d07[d07["edad"].isin(D07_AGES) & d07["codigo"].isin(PLACES)]


def _d07_series(code: str, age: str) -> pd.Series:
    return ind.series_of(rows_of(_with_parents(), codigo=code, edad=age))


def _sit_19_subtitle(age: str) -> str:
    """España frente a la UE en el último año con las dos (y el último de España, si va por delante), y en el primer
    año con dato de la UE."""
    spain, eu = _d07_series("ES", age), _d07_series(EU, age)
    common = ind.last_common(spain, eu)
    text = (f"En {common}, el {percent(spain[common])} de las personas {age.lower()} de España vive con sus padres, "
            f"frente al {percent(eu[common])} en la UE: {points_text(spain[common] - eu[common])}.")
    last = ind.last_point(spain)
    if last.period != common:
        text += f" En {last.period}, el {percent(last.value)} en España."
    both = spain.dropna().index.intersection(eu.dropna().index)
    first = min(both, key=ind.period_number)
    if first != common:
        text += (f" En {first}, primer año con dato de la UE, eran el {percent(spain[first])} en España y el "
                 f"{percent(eu[first])} en la UE.")
    return text


def _sit_19_figure(age: str) -> go.Figure:
    y_range = (0.0, 100.0)
    fig = line_figure(SIT_19_HEIGHT, y_title="% de las personas de cada edad", y_format=".0f", y_range=y_range,
                      right=SIT_19_RIGHT, hover_period=YEAR)
    labels = []
    others = [other for other in D07_AGES if other != age]
    for other in others:  # las otras edades de España, en gris y debajo
        values = _d07_series("ES", other).dropna()
        line(fig, [date_of(p) for p in values.index], values, name=f"{SPAIN}, {other.lower()}", color=CONTEXT,
             value_format="%{y:,.1f} %", width=1.5, legend=False)
        last = ind.last_point(values)
        labels.append(EndLabel(date_of(last.period), last.value,
                               f"{SPAIN}, {D07_AGES[other]} años: {percent(last.value)}", CONTEXT))
    for code, (name, color) in PLACES.items():
        values = _d07_series(code, age).dropna()
        line(fig, [date_of(p) for p in values.index], values, name=f"{name}, {age.lower()}", color=color,
             value_format="%{y:,.1f} %")
        last = ind.last_point(values)
        labels.append(EndLabel(date_of(last.period), last.value,
                               f"{name}, {D07_AGES[age]} años: {percent(last.value)}", color))
    end_labels(fig, labels, y_range=y_range, plot_height=area_height(SIT_19_HEIGHT))
    fig.update_yaxes(dtick=20)
    return fit_x(fig)


def _sit_19_warnings(age: str) -> tuple[str, ...]:
    warnings = [
        "Encuesta de condiciones de vida de la UE (EU-SILC), de Eurostat. La encuesta cuenta a una persona en el "
        "hogar de sus padres si vive con ellos; si trabaja fuera de casa entre semana y normalmente vuelve el fin de "
        "semana; si estudia primaria o secundaria fuera de casa durante el curso; si vive fuera mucho tiempo por "
        "trabajo, pero aporta una parte importante de la renta del hogar y no vive habitualmente en otro hogar; o si "
        "estudia en la universidad fuera de casa, pero se beneficia de la renta del hogar y no vive habitualmente en "
        f"otro hogar ([Statistics Explained]({YOUTH_HOUSING})).",
    ]
    young = _d07_series("ES", SIT_19_DEFAULT)
    if ECH_2020_YEAR in young.dropna().index:
        warnings.append(
            f"Contraste: la Encuesta Continua de Hogares del INE daba el {percent(ECH_2020_VALUE)} de las personas de "
            f"25 a 29 años viviendo con sus padres en {ECH_2020_YEAR} ([nota de prensa]({ECH_2020}), p. 1 y 6), y "
            f"esta serie, el {percent(young[ECH_2020_YEAR])}. Son encuestas distintas, y la de Eurostat cuenta además "
            "a quien estudia o trabaja fuera de casa en los casos de arriba.")
    warnings.append(_eu_start(_d07_series(EU, age)))
    shown = _spain_first(_with_parents())
    shown = shown[(shown["codigo"] == "ES") | (shown["edad"] == age)]
    flags = flags_text(shown, ["codigo", "edad"], lambda code, group: f"{_place_name(code)}, {group.lower()}")
    if flags:
        warnings.append(f"Marcas de Eurostat: {flags}.")
    return tuple(warnings)


def sit_19(age: str = SIT_19_DEFAULT) -> Chart:
    """% de las personas de 18 a 24, de 25 a 29 y de 25 a 34 años que viven con sus padres en España, por año
    (Eurostat, ilc_lvps08), con la UE en el grupo elegido y los otros dos grupos de España en gris."""
    columns = {("ES", group): f"{SPAIN}, {group.lower()} (%)" for group in D07_AGES}
    columns[EU, age] = f"{EU_NAME}, {age.lower()} (%)"
    table = pd.DataFrame({name: _d07_series(code, group) for (code, group), name in columns.items()})
    table = table.rename_axis("periodo").reset_index()
    return Chart(
        chart_id="SIT-19",
        subtitle=_sit_19_subtitle(age),
        figures=(_sit_19_figure(age),),
        table=spanish_periods(newest_first(table), label="Año"),
        note=loaders.source_note("D07", links=True),
        warnings=_sit_19_warnings(age),
        formats={name: formatter(1) for name in columns.values()},
    )


# --- SIT-20: hacinamiento (Eurostat, EU-SILC) ---------------------------------------------------

@dataclass(frozen=True)
class _Group:
    label: str  # en el selector
    age: str  # `edad` de R09
    poverty: str  # `umbral_pobreza` de R09
    whom: str  # en el subtítulo: "el 9,5 % de la población de España"
    short: str  # en la leyenda y en la tabla


ALL, BELOW, ABOVE = "Total", "Por debajo del 60 % de la renta mediana", "Por encima del 60 % de la renta mediana"
SIT_20_VIEWS = {
    "total": _Group("Total", ALL, ALL, "de la población", "toda la población"),
    "jovenes": _Group("De 15 a 29 años", "De 15 a 29 años", ALL, "de los jóvenes de 15 a 29 años",
                      "jóvenes de 15 a 29 años"),
    "bajo": _Group("Bajo el umbral de pobreza", ALL, BELOW, "de las personas bajo el umbral de pobreza",
                   "bajo el umbral de pobreza"),
    "sobre": _Group("Sobre el umbral de pobreza", ALL, ABOVE, "de las personas sobre el umbral de pobreza",
                    "sobre el umbral de pobreza"),
}
SIT_20_HEIGHT, SIT_20_RIGHT = 440, 160
SIT_20_MIN_YEARS = 3  # años desde la última ruptura de la serie para dar su mínimo en el subtítulo
CONTEXT_LABEL = f"{SPAIN}, total"  # etiqueta final de España entera en las otras vistas ("Total" en el selector)
OVERCROWDING = "https://ec.europa.eu/eurostat/statistics-explained/SEPDF/cache/2137.pdf"


@st.cache_data(show_spinner=False)
def _overcrowding() -> pd.DataFrame:
    r09 = loaders.load_r09()
    groups = {(group.age, group.poverty) for group in SIT_20_VIEWS.values()}
    wanted = [(age, poverty) in groups for age, poverty in zip(r09["edad"], r09["umbral_pobreza"])]
    return r09[pd.Series(wanted, index=r09.index) & r09["codigo"].isin(PLACES)]


def _r09_series(code: str, group: _Group) -> pd.Series:
    return ind.series_of(rows_of(_overcrowding(), codigo=code, edad=group.age, umbral_pobreza=group.poverty))


def _sit_20_lines(view_key: str) -> list[tuple[str, _Group, str, str]]:
    """Las líneas de una vista: (código, grupo, nombre, color). Fuera de la vista total, España entera va en gris."""
    group = SIT_20_VIEWS[view_key]
    lines = [(code, group, f"{name}, {group.short}", color) for code, (name, color) in PLACES.items()]
    if view_key != "total":
        lines.insert(0, ("ES", SIT_20_VIEWS["total"], f"{SPAIN}, toda la población", CONTEXT))
    return lines


def _last_break(view_key: str) -> str | None:
    """Último año con ruptura de la serie (marca b de Eurostat) en las líneas de España de la vista: el grupo y, fuera
    de la vista total, toda la población, que salen de la misma encuesta. Sin rupturas, nada."""
    shown = pd.concat([rows_of(_overcrowding(), codigo=code, edad=group.age, umbral_pobreza=group.poverty)
                       for code, group, _, _ in _sit_20_lines(view_key) if code == "ES"])
    breaks = shown.loc[shown["bandera"] == "b", "periodo"]
    return max(breaks, key=ind.period_number) if len(breaks) else None


def _sit_20_subtitle(view_key: str) -> str:
    """El último año de España, con la UE si tiene ese año (como SIT-15), España entera de contexto en las otras
    vistas y el mínimo de España desde la última ruptura de la serie: antes, el dato no se compara (sin ruptura, el
    de toda la serie; con menos de `SIT_20_MIN_YEARS` años desde ella, ninguno)."""
    group = SIT_20_VIEWS[view_key]
    spain, eu = _r09_series("ES", group).dropna(), _r09_series(EU, group)
    last = ind.last_point(spain)
    eu_text = f" (UE: {percent(eu[last.period])})" if last.period in eu.dropna().index else ""
    text = (f"En {last.period}, el {percent(last.value)} {group.whom} de España vive en una vivienda hacinada"
            f"{eu_text}")
    total = _r09_series("ES", SIT_20_VIEWS["total"])
    if view_key != "total" and last.period in total.dropna().index:
        text += f"; en toda la población, el {percent(total[last.period])}"
    since = _last_break(view_key)
    if since is None:
        low = ind.extreme(spain, highest=False)
        return (text + f". El dato más bajo de esta serie en España fue del {percent(low.value)}, en "
                f"{when_text(spain, low.value)}.")
    recent = between(spain, since, last.period)
    if len(recent) < SIT_20_MIN_YEARS:
        return text + "."
    low = ind.extreme(recent, highest=False)
    return (text + f". Desde {since}, año de la última ruptura que Eurostat marca en las series de España, el dato más "
            f"bajo {group.whom} fue del {percent(low.value)}, en {when_text(recent, low.value)}.")


def _sit_20_figure(view_key: str) -> go.Figure:
    y_range = padded_range(_overcrowding()["valor"], include=[0], low=0, high=0.1)  # la misma escala en las vistas
    fig = line_figure(SIT_20_HEIGHT, y_title="% de la población", y_format=".0f", y_range=y_range,
                      right=SIT_20_RIGHT, hover_period=YEAR)
    labels = []
    for code, group, name, color in _sit_20_lines(view_key):
        values = _r09_series(code, group).dropna()
        context = color == CONTEXT
        line(fig, [date_of(p) for p in values.index], values, name=name, color=color, value_format="%{y:,.1f} %",
             width=1.5 if context else 2, legend=not context)
        last = ind.last_point(values)
        short = CONTEXT_LABEL if context else _place_name(code)
        labels.append(EndLabel(date_of(last.period), last.value, f"{short}: {percent(last.value)}", color))
    end_labels(fig, labels, y_range=y_range, plot_height=area_height(SIT_20_HEIGHT))
    return fit_x(fig)


def _sit_20_warnings(view_key: str) -> tuple[str, ...]:
    group = SIT_20_VIEWS[view_key]
    warnings = [
        "Eurostat llama hacinado a un hogar con menos habitaciones que este mínimo: una para el hogar; una por pareja; "
        "una por cada persona de 18 años o más sin pareja; una por cada dos personas de 12 a 17 años sin pareja y del "
        "mismo sexo; una por cada persona de 12 a 17 años sin pareja que no entre en el caso anterior, y una por cada "
        f"dos menores de 12 años ([glosario de Eurostat]({OVERCROWDING})). La tasa cuenta personas, no hogares.",
        "Cuenta habitaciones según quién vive en el hogar, no metros: no se compara con SIT-21.",
    ]
    if group.poverty != ALL:
        warnings.append("Umbral de riesgo de pobreza: el 60 % de la renta mediana equivalente.")
    warnings.append(_eu_start(_r09_series(EU, group)))
    shown = pd.concat([rows_of(_overcrowding(), codigo=code, edad=line_group.age, umbral_pobreza=line_group.poverty)
                       for code, line_group, _, _ in _sit_20_lines(view_key)])
    flags = flags_text(shown, ["codigo", "edad", "umbral_pobreza"], _r09_label)
    if flags:
        warnings.append(f"Marcas de Eurostat: {flags}.")
    since = _last_break(view_key)
    own = rows_of(_overcrowding(), codigo="ES", edad=group.age, umbral_pobreza=group.poverty)
    if since is not None and not ((own["periodo"] == since) & (own["bandera"] == "b")).any():
        warnings.append(f"Eurostat no marca la ruptura de {since} en la serie de {group.short} de España, que sale de "
                        "la misma encuesta (EU-SILC).")
    return tuple(warnings)


def _r09_label(code: str, age: str, poverty: str) -> str:
    group = next(g for g in SIT_20_VIEWS.values() if (g.age, g.poverty) == (age, poverty))
    return f"{_place_name(code)}, {group.short}"


def sit_20(view_key: str = "total") -> Chart:
    """Tasa de hacinamiento (% de la población en un hogar hacinado) de España y la UE, por año (Eurostat,
    ilc_lvho05a): toda la población, los jóvenes de 15 a 29 años, o las personas bajo y sobre el umbral de pobreza."""
    lines = _sit_20_lines(view_key)
    columns = {name: f"{name} (%)" for _, _, name, _ in lines}
    table = pd.DataFrame({columns[name]: _r09_series(code, group) for code, group, name, _ in lines})
    table = table.rename_axis("periodo").reset_index()
    return Chart(
        chart_id="SIT-20",
        subtitle=_sit_20_subtitle(view_key),
        figures=(_sit_20_figure(view_key),),
        table=spanish_periods(newest_first(table), label="Año"),
        note=loaders.source_note("R09", links=True),
        warnings=_sit_20_warnings(view_key),
        formats={name: formatter(1) for name in columns.values()},
    )


# --- SIT-21: hogares con 15 m² o menos por persona (Censo 2021, cálculo propio) -----------------

SIT_21_VIEWS = {"provincias": "Provincias", "tamano": "Tamaño del hogar"}
SIZE_NAMES = {"2 personas": "dos", "3 personas": "tres", "4 personas": "cuatro", "5 o más personas": "cinco o más"}
SIT_21_BARS_HEIGHT = 300
CENSUS_YEAR = "2021"


@st.cache_data(show_spinner=False)
def _small_space() -> pd.DataFrame:
    table = ind.small_space(loaders.load_r10())
    table["nombre"] = table["territorio"].map(display_name)
    return table


def _territories() -> pd.DataFrame:
    """España y las provincias, con todos los tamaños del hogar juntos."""
    table = _small_space()
    return table[table["tamano_hogar"] == ind.R10_ALL_SIZES]


def _spain_small_space() -> pd.Series:
    rows = _territories()
    return rows[rows["nivel"] == "nacional"].iloc[0]


def _sit_21_subtitle(view_key: str) -> str:
    spain = _spain_small_space()
    if view_key == "provincias":
        provinces = _territories()
        provinces = provinces[provinces["nivel"] == "provincia"]
        low = provinces.loc[provinces["porcentaje"].idxmin()]
        high = provinces.loc[provinces["porcentaje"].idxmax()]
        return (f"Según el Censo de {CENSUS_YEAR}, al menos {number(spain['poco_espacio'])} hogares de España, el "
                f"{percent(spain['porcentaje'])}, viven con 15 m² útiles o menos por persona. Por provincia, la cifra "
                f"va del {percent(low['porcentaje'])} de los hogares {in_place(low['nombre'])} al "
                f"{percent(high['porcentaje'])} {in_place(high['nombre'])}.")
    sizes = _sizes()
    parts = [f"de los de {SIZE_NAMES[row.tamano_hogar]}, el {percent(row.porcentaje)}"
             for row in sizes.iloc[::-1].iloc[1:].itertuples()]
    others = "; ".join(parts[:-1]) + f", y {parts[-1]}" if len(parts) > 1 else "".join(parts)  # cada parte lleva coma
    largest = sizes.iloc[-1]
    return (f"Según el Censo de {CENSUS_YEAR}, al menos el {percent(largest['porcentaje'])} de los hogares de "
            f"{SIZE_NAMES[largest['tamano_hogar']]} personas de España vive con 15 m² útiles o menos por persona; "
            f"{others}. En todos los hogares, al menos el {percent(spain['porcentaje'])}.")


def _sizes() -> pd.DataFrame:
    """España por tamaño del hogar, del más pequeño al más grande, sin los de una persona (sin tramo seguro)."""
    table = _small_space()
    rows = table[(table["nivel"] == "nacional") & table["tamano_hogar"].isin(SIZE_NAMES)]
    return rows.set_index("tamano_hogar").loc[list(SIZE_NAMES)].reset_index()


def _sit_21_warnings(view_key: str) -> tuple[str, ...]:
    spain = _spain_small_space()
    share = spain["sin_superficie"] / spain["hogares"] * 100
    no_area = (f"Las viviendas sin superficie en el censo (el {percent(share)} en España) están en el total de hogares "
               "y fuera de la cuenta.")
    if view_key == "provincias" and (ranged := _no_area_range()):
        no_area += f" {ranged}"
    warnings = [
        "Cota inferior: el censo da la superficie útil en tramos (menos de 30 m², de 30 a 45, de 46 a 60...), que se "
        "leen en m² enteros, y el tamaño del hogar de 1 a «5 o más» personas. Un hogar solo cuenta si todo su tramo da "
        "15 m² o menos por persona: 2 personas en menos de 30 m², 3 en 45 m² o menos, 4 en 60 o menos y 5 o más en 75 "
        "o menos. Los de una persona no se pueden contar (el tramo más pequeño llega a 29 m²), y los de seis o más "
        "cuentan como de cinco.",
        f"{no_area} Cada vivienda principal es un hogar; los alojamientos (chabolas, caravanas...) no entran.",
        f"Mide m² útiles por persona, no habitaciones: no se compara con el hacinamiento de SIT-20. Dato de "
        f"{CENSUS_YEAR} (1 de enero).",
    ]
    if view_key == "provincias":
        warnings.append("Canarias aparece desplazada, en su recuadro. Ceuta y Melilla, como puntos.")
    return tuple(warnings)


def _no_area_range() -> str:
    """"Por provincia, van de ninguna en Araba/Álava, Bizkaia y Gipuzkoa al 3,6 % de los hogares en Girona.": cuánto
    pesan las viviendas sin superficie, que la cota deja fuera, en la provincia con menos y en la que tiene más. Vacío
    si no falta la superficie en ninguna."""
    provinces = _territories()
    provinces = provinces[provinces["nivel"] == "provincia"]
    shares = provinces["sin_superficie"] / provinces["hogares"] * 100

    def where(share: float) -> str:
        names = sorted(provinces.loc[shares == share, "nombre"], key=_ascii)
        return f"en {loaders.spanish_list([_with_article(name) for name in names])}"

    low, high = shares.min(), shares.max()
    if high == 0:
        return ""
    start = "de ninguna" if low == 0 else f"del {percent(low)}"
    return f"Por provincia, van {start} {where(low)} al {percent(high)} de los hogares {where(high)}."


def _sit_21_hover(row: pd.Series, ranked: int) -> str:
    return (f"<b>{row['nombre']}</b><br>Al menos el {percent(row['porcentaje'])} de los hogares<br>"
            f"{number(row['poco_espacio'])} de {number(row['hogares'])} hogares<br>"
            f"Puesto {row['puesto']} de {ranked} (1 = el más alto)")


def _sit_21_table(view_key: str) -> tuple[pd.DataFrame, dict]:
    columns = {"hogares": "Hogares", "poco_espacio": "Con 15 m² o menos por persona (al menos)",
               "porcentaje": "% de los hogares (al menos)", "sin_superficie": "Sin superficie en el censo"}
    formats = {"Hogares": formatter(0), columns["poco_espacio"]: formatter(0), columns["porcentaje"]: formatter(1),
               columns["sin_superficie"]: formatter(0)}
    if view_key == "tamano":
        table = _small_space()
        rows = table[table["nivel"] == "nacional"]
        listing = rows[["tamano_hogar", *columns]].rename(columns={"tamano_hogar": "Tamaño del hogar", **columns})
        listing["Tamaño del hogar"] = listing["Tamaño del hogar"].replace({ind.R10_ALL_SIZES: "Todos los hogares"})
        return listing.reset_index(drop=True), formats
    provinces = _ranked_provinces()
    spain = _spain_small_space()
    spain_row = pd.DataFrame([{"puesto": pd.NA, "nombre": SPAIN, **{c: spain[c] for c in columns}}])
    listing = pd.concat([spain_row, provinces.sort_values(["puesto", "nombre"])[["puesto", "nombre", *columns]]],
                        ignore_index=True)
    return listing.rename(columns={"puesto": "Puesto", "nombre": "Provincia", **columns}), formats


def _ranked_provinces() -> pd.DataFrame:
    provinces = _territories()
    provinces = provinces[provinces["nivel"] == "provincia"].copy()
    provinces["puesto"] = ind.ranks(provinces["porcentaje"])
    return provinces


def _sit_21_figures(view_key: str) -> tuple[go.Figure, ...]:
    spain = float(_spain_small_space()["porcentaje"])
    if view_key == "tamano":
        sizes = _sizes()
        labels = [f"{size.replace(' o más personas', ' personas o más')}" for size in sizes["tamano_hogar"]]
        bars = bar_figure(labels, sizes["porcentaje"].tolist(), [percent(v) for v in sizes["porcentaje"]],
                          height=SIT_21_BARS_HEIGHT, reference=spain,
                          reference_text=f"Todos los hogares: {percent(spain)}")
        return (bars,)
    provinces = _ranked_provinces()
    ranked = int(provinces["porcentaje"].notna().sum())
    provinces["texto"] = [_sit_21_hover(row, ranked) for _, row in provinces.iterrows()]
    data = provinces[["codigo", "porcentaje", "texto"]].rename(columns={"porcentaje": "valor"})
    map_fig = choropleth(province_map(), "provincia", data,
                         colorbar_title=f"% de hogares con 15 m² o menos por persona (al menos), {CENSUS_YEAR}",
                         tick_format=",.0f", tick_suffix=" %", height=MAP_HEIGHT)
    return map_fig, ranking_figure(provinces, "porcentaje", percent, spain, SPAIN)


def _sit_21_note(view_key: str) -> str:
    r10 = loaders.load_r10()
    if view_key == "tamano":
        return loaders.source_note("R10", treated=True, links=True,
                                   tables={"R10": tables_of(r10[r10["nivel"] == "nacional"])})
    used = r10[r10["nivel"].isin(["nacional", "provincia"])]
    return loaders.source_note("R10", "G02", treated=True, links=True,
                               tables={"R10": tables_of(used), "G02": {MAP_TABLE}})


def sit_21(view_key: str = "provincias") -> Chart:
    """% de los hogares (viviendas principales) con 15 m² útiles o menos por persona, como mínimo, con los tramos del
    Censo 2021 (R10): por provincia (mapa y ranking) o en España por tamaño del hogar."""
    table, formats = _sit_21_table(view_key)
    return Chart(
        chart_id="SIT-21",
        subtitle=_sit_21_subtitle(view_key),
        figures=_sit_21_figures(view_key),
        table=table,
        note=_sit_21_note(view_key),
        warnings=_sit_21_warnings(view_key),
        formats=formats,
        columns=(3, 2) if view_key == "provincias" else (),
    )


# --- SIT-23: plazas para personas sin hogar (ECAPSH) --------------------------------------------

SIT_23_VIEWS = ("evolucion", "comunidades")  # España por edición y las comunidades en su último año
SIT_23_BARS = {"existentes": ("Plazas existentes", BLUE), "ocupadas": ("Plazas ocupadas", VERMILLION)}
SIT_23_HEIGHT, SIT_23_ROW, SIT_23_TOP = 420, 34, 72
ADULTS_SINCE = "2022"  # desde la ECAPSH de 2022, las plazas ocupadas son las de mayores de 18 años
MIGRANT_PLACES = "Número medio de plazas existentes en centros específicos para inmigrantes"
MIGRANT_YEAR = "2024"  # la edición de las dos cifras de abajo, que da su nota de prensa (la tabla no da 2022)
MIGRANT_GROWTH = 100.9  # % de 2022 a 2024 de las plazas en centros específicos para inmigrantes
MIGRANT_CENTRES = (26.2, 20.0)  # % de centros que atendieron solo a personas inmigrantes, en 2024 y en 2022
ECAPSH_2024 = "https://www.ine.es/dyngs/Prensa/ECAPSH2024.htm"
ECAPSH_2022 = "https://www.ine.es/prensa/ecapsh_2022.pdf"
R13_REGIONS_TABLE = "75682"


@st.cache_data(show_spinner=False)
def _places() -> pd.DataFrame:
    return ind.shelter_places(loaders.load_r13())


@st.cache_data(show_spinner=False)
def _regional_places() -> tuple[pd.DataFrame, str]:
    """Plazas existentes, ocupadas y ocupación que publica el INE por comunidad, en su último año, de más a menos
    plazas; y ese año."""
    r13 = loaders.load_r13()
    rows = r13[r13["nivel"] == "ccaa"]
    year = max(rows["periodo"], key=ind.period_number)
    wide = rows[rows["periodo"] == year].pivot_table(index=["codigo", "territorio"], columns="indicador",
                                                     values="valor", aggfunc="first").reset_index()
    wide = wide.rename(columns={ind.R13_PLACES: "existentes", ind.R13_USED: "ocupadas", ind.R13_RATIO: "ocupacion"})
    wide["nombre"] = wide["territorio"].map(display_name)
    wide = wide.sort_values(["existentes", "nombre"], ascending=[False, True]).reset_index(drop=True)
    return wide[["codigo", "nombre", "existentes", "ocupadas", "ocupacion"]], year


def sit_23_views() -> dict[str, str]:
    """Vistas del selector de SIT-23 con su nombre: el de las comunidades dice su año, que sale de los datos."""
    _, year = _regional_places()
    return dict(zip(SIT_23_VIEWS, ["Evolución en España", f"Comunidades en {year}"], strict=True))


def _migrant_places() -> float | None:
    """Plazas en centros específicos para inmigrantes en `MIGRANT_YEAR`, la edición de las cifras de su nota."""
    rows = rows_of(loaders.load_r13(), nivel="nacional", indicador=MIGRANT_PLACES, periodo=MIGRANT_YEAR)
    return float(rows["valor"].iloc[0]) if len(rows) else None


def _sit_23_subtitle(view_key: str) -> str:
    places = _places().set_index("periodo")
    last, first = places.index[-1], places.index[0]
    now = places.loc[last]
    if view_key == "comunidades":
        regions, year = _regional_places()
        top = regions.head(3)
        spain = places.loc[year, "existentes"] if year in places.index else None
        names = [f"{_with_article(row.nombre)} ({number(row.existentes)}{' plazas' if i == 0 else ''})"
                 for i, row in enumerate(top.itertuples())]
        share = f" suman el {percent(top['existentes'].sum() / spain * 100)} de las plazas de España" if spain else (
            " son las comunidades con más plazas")
        low = regions.loc[regions["ocupacion"].idxmin()]
        high = regions.loc[regions["ocupacion"].idxmax()]
        return (f"En {year}, {sentence(loaders.spanish_list(names))}{share}. La ocupación va del "
                f"{percent(low['ocupacion'])} {of_place(low['nombre'])} al {percent(high['ocupacion'])} "
                f"{of_place(high['nombre'])}.")
    compared = []
    if len(places) > 1:  # frente a la edición anterior y, si es otra, a la primera
        before = places.index[-2]
        compared.append(f"{more_less(ind.change(now['existentes'], places.loc[before, 'existentes']))} en {before}")
        if before != first:
            compared.append(f"{number(now['existentes'] / places.loc[first, 'existentes'], 1)} veces las de {first}")
    since = f", {loaders.spanish_list(compared)}" if compared else ""
    return (f"En {last}, la red de alojamiento para personas sin hogar tiene {number(now['existentes'])} plazas de "
            f"media al día{since}; están ocupadas {number(now['ocupadas'])}, el {percent(now['ocupacion'])}.")


def _sit_23_figure() -> go.Figure:
    places = _places()
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=SIT_23_HEIGHT, y_title="Plazas (media diaria)", y_format=",.0f", hover_period=YEAR)
    x = [date_of(p) for p in places["periodo"]]
    periods = list(places["periodo"])
    for column, (name, color) in SIT_23_BARS.items():  # sin cifras: en barras tan estrechas no se leen
        fig.add_bar(x=x, y=places[column], name=name, marker={"color": color},
                    hovertemplate=f"{name}: %{{y:,.0f}}<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.2, bargroupgap=0.05)
    if ADULTS_SINCE in periods and periods.index(ADULTS_SINCE) > 0:  # el cambio de método, entre dos ediciones
        before = date_of(periods[periods.index(ADULTS_SINCE) - 1])
        middle = before + (date_of(ADULTS_SINCE) - before) / 2
        fig.add_shape(type="line", x0=middle, x1=middle, y0=0, y1=1, yref="paper",
                      line={"color": REFERENCE, "width": 1}, layer="below")
        fig.add_annotation(x=middle, y=1, yref="paper", yanchor="top", xanchor="right", showarrow=False,
                           text=f"Desde {ADULTS_SINCE}, plazas ocupadas<br>por personas de 18 años o más",
                           font={"size": 12, "color": MUTED}, align="right", xshift=-4)
    fig.update_yaxes(range=[0, float(places["existentes"].max()) * 1.15], automargin=True)
    fig.update_xaxes(tickformat=YEAR, dtick="M24", showspikes=False, automargin=True)
    return fig


def _sit_23_regions_figure() -> go.Figure:
    regions, _ = _regional_places()
    fig = go.Figure(layout={"template": "none"})
    for column, (name, color) in SIT_23_BARS.items():
        fig.add_bar(x=regions[column], y=regions["nombre"], orientation="h", name=name, marker={"color": color},
                    texttemplate="%{x:,.0f}", textposition="outside", cliponaxis=False,
                    textfont={"size": 11, "color": INK}, hovertemplate=f"%{{y}}<br>{name}: %{{x:,.0f}}<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.22, bargroupgap=0.05, height=SIT_23_ROW * len(regions) + SIT_23_TOP,
                      separators=",.", paper_bgcolor="white", plot_bgcolor="white", hovermode="closest",
                      font={"family": FONT, "size": 13, "color": INK}, margin={"l": 8, "r": 64, "t": 40, "b": 8},
                      uniformtext={"minsize": 9, "mode": "hide"},
                      legend={"orientation": "h", "x": 0, "xanchor": "left", "xref": "container", "y": 1.0,
                              "yanchor": "bottom", "traceorder": "normal", "font": {"size": 13, "color": INK}},
                      hoverlabel={"bgcolor": "white", "font": {"family": FONT, "color": INK}})
    fig.update_yaxes(autorange="reversed", type="category", tickfont={"size": 12, "color": INK}, ticks="",
                     automargin=True, fixedrange=True)
    fig.update_xaxes(range=[0, float(regions["existentes"].max()) * 1.2], showgrid=False, showticklabels=False,
                     zeroline=True, zerolinecolor="#C3C8CF", fixedrange=True)
    return fig


def _sit_23_warnings(view_key: str) -> tuple[str, ...]:
    warnings = ["Cuenta plazas, no personas: la media de plazas existentes y ocupadas cada día del año."]
    if view_key == "comunidades":
        regions, year = _regional_places()
        places = _places().set_index("periodo")
        warnings.append("Las plazas ocupadas son las de personas de 18 años o más; la capacidad cuenta todas las "
                        f"plazas del centro ([nota de prensa de 2022]({ECAPSH_2022}), p. 3).")
        if year in places.index:
            sums, spain = regions[["existentes", "ocupadas"]].sum(), places.loc[year]
            if (sums != spain[["existentes", "ocupadas"]]).any():
                warnings.append(f"Las comunidades suman {number(sums['existentes'])} plazas existentes y "
                                f"{number(sums['ocupadas'])} ocupadas, y España, {number(spain['existentes'])} y "
                                f"{number(spain['ocupadas'])}: el INE redondea cada media (inferido).")
        return tuple(warnings)
    warnings.append(f"Desde {ADULTS_SINCE}, las plazas ocupadas son las de personas de 18 años o más, y la capacidad "
                    "cuenta todas las plazas del centro: la ocupación no se compara del todo con la de antes "
                    f"([nota de prensa de 2022]({ECAPSH_2022}), p. 3).")
    places = _places().set_index("periodo")
    migrants = _migrant_places()
    if migrants is not None and {ADULTS_SINCE, MIGRANT_YEAR} <= set(places.index):
        new = places.loc[MIGRANT_YEAR, "existentes"] - places.loc[ADULTS_SINCE, "existentes"]
        added = migrants - ind.value_before(migrants, MIGRANT_GROWTH)
        warnings.append(
            f"En {MIGRANT_YEAR}, el {percent(MIGRANT_CENTRES[0])} de los centros atendía solo a personas inmigrantes "
            f"(el {percent(MIGRANT_CENTRES[1])} en {ADULTS_SINCE}), y las plazas en centros específicos para "
            f"inmigrantes eran {number(migrants)}, un {percent(MIGRANT_GROWTH)} más que en {ADULTS_SINCE}: con esa "
            f"variación, de las {number(new)} plazas que la red ganó de {ADULTS_SINCE} a {MIGRANT_YEAR}, unas "
            f"{number(round(added, -2))} están en esos centros (cálculo propio; [nota de prensa de {MIGRANT_YEAR}]"
            f"({ECAPSH_2024})).")
    warnings.extend(_ratio_warning(places))
    return tuple(warnings)


def _ratio_warning(places: pd.DataFrame) -> list[str]:
    """La ocupación de la tabla es un cálculo; si la tabla del INE la da para el último año, el aviso las compara."""
    last = places.index[-1]
    published = rows_of(loaders.load_r13(), nivel="nacional", indicador=ind.R13_RATIO, periodo=last)
    if published.empty:
        return []
    ratio, own = float(published["valor"].iloc[0]), float(places.loc[last, "ocupacion"])
    same = ", la misma cifra" if round(ratio, 1) == round(own, 1) else f" (aquí, el {percent(own)})"
    return [f"La ocupación de la tabla es plazas ocupadas / existentes; en {last}, la tabla {R13_REGIONS_TABLE} del "
            f"INE da el {percent(ratio)}{same}."]


def _sit_23_table(view_key: str) -> tuple[pd.DataFrame, dict]:
    columns = {"existentes": "Plazas existentes (media diaria)", "ocupadas": "Plazas ocupadas (media diaria)",
               "ocupacion": "Ocupación (%)"}
    formats = {columns["existentes"]: formatter(0), columns["ocupadas"]: formatter(0),
               columns["ocupacion"]: formatter(1)}
    if view_key == "comunidades":
        regions, year = _regional_places()
        places = _places().set_index("periodo")
        spain = pd.DataFrame([{"nombre": SPAIN, **places.loc[year, list(columns)].to_dict()}]) if (
            year in places.index) else regions.iloc[:0]
        listing = pd.concat([spain, regions[["nombre", *columns]]], ignore_index=True)
        return listing.rename(columns={"nombre": "Comunidad", **columns}), formats
    table = newest_first(_places()[["periodo", *columns]]).rename(columns=columns)
    return spanish_periods(table, label="Año"), formats


def _sit_23_note(view_key: str) -> str:
    r13 = loaders.load_r13()
    if view_key == "comunidades":
        return loaders.source_note("R13", links=True, tables={"R13": {R13_REGIONS_TABLE}})
    used = rows_of(r13, nivel="nacional")
    used = used[used["indicador"].isin([ind.R13_PLACES, ind.R13_USED])]
    return loaders.source_note("R13", links=True, tables={"R13": tables_of(used)})


def sit_23(view_key: str = "evolucion") -> Chart:
    """Plazas de alojamiento para personas sin hogar existentes y ocupadas (media diaria) de la ECAPSH: en España por
    edición, de 2006 a 2024, o por comunidad en 2024 (R13)."""
    table, formats = _sit_23_table(view_key)
    figure = _sit_23_regions_figure() if view_key == "comunidades" else _sit_23_figure()
    return Chart(
        chart_id="SIT-23",
        subtitle=_sit_23_subtitle(view_key),
        figures=(figure,),
        table=table,
        note=_sit_23_note(view_key),
        warnings=_sit_23_warnings(view_key),
        formats=formats,
    )


# --- SIT-18: lanzamientos (CGPJ) ----------------------------------------------------------------

F09_TOTAL = "Lanzamientos practicados"
# Medida de F09: nombre en la leyenda, en el subtítulo y color.
F09_TYPES = {
    "Lanzamientos por ejecución hipotecaria": ("Ejecución hipotecaria", "por ejecución hipotecaria", BLUE),
    "Lanzamientos por la Ley de Arrendamientos Urbanos": ("Ley de Arrendamientos Urbanos",
                                                          "por la Ley de Arrendamientos Urbanos", VERMILLION),
    "Otros lanzamientos": ("Otras causas", "por otras causas", GREEN),
}
SIT_18_HEIGHT = 420
SIT_18_MIN_YEARS = 4  # años completos para hablar del tercer trimestre
LOPJ = "https://www.boe.es/buscar/act.php?id=BOE-A-1985-12666#a183"  # texto consolidado, artículo 183
F09_LEASE, F09_OTHER = "Lanzamientos por la Ley de Arrendamientos Urbanos", "Otros lanzamientos"
MADRID = "28"


@dataclass(frozen=True)
class PressNote:
    """Nota de prensa del CGPJ con lanzamientos de `NOTES_PERIOD` por la Ley de Arrendamientos Urbanos y por otras
    causas: el nombre de su territorio, su enlace y sus cifras."""
    place: str
    url: str
    lease: int
    other: int


# Las notas del 16/10/2026 sobre el 2T 2026 dan, por la LAU y por otras causas, otras cifras que la serie, publicada
# después con el mismo total (revisión independiente del 2026-11-02, H1; nota de F09 en `src/data/series_ficheros.py`).
# Las de la serie salen de los datos: si un libro nuevo las iguala a las de las notas, el aviso desaparece.
NOTES_PERIOD, NOTES_DATE = "2026T2", "16/10/2026"
PRESS_NOTES = {  # territorio de SIT-18 → nota
    NATIONAL: PressNote(SPAIN, "https://www.poderjudicial.es/cgpj/es/Poder-Judicial/En-Portada/Los-organos-judiciales-"
                               "practicaron-4-474-lanzamientos-en-el-segundo-trimestre--un-35-7---menos-que-en-el-"
                               "mismo-periodo-del-ano-pasado", 2244, 1121),
    MADRID: PressNote("Comunidad de Madrid", "https://www.poderjudicial.es/cgpj/es/Poder-Judicial/Tribunales-"
                                             "Superiores-de-Justicia/TSJ-Madrid/Oficina-de-Comunicacion/Archivo-de-"
                                             "notas-de-prensa/Los-organos-judiciales-de-Madrid-practicaron-778-"
                                             "lanzamientos-en-el-segundo-trimestre--un-10---mas-que-en-el-mismo-"
                                             "periodo-del-ano-pasado", 116, 540),
}
NOTES_BEFORE = 8  # trimestres de Madrid antes de `NOTES_PERIOD` que el aviso resume


@st.cache_data(show_spinner=False)
def _evictions() -> pd.DataFrame:
    f09 = loaders.load_f09()
    return f09[f09["nivel"].isin(["nacional", "provincia"]) & f09["medida"].isin([F09_TOTAL, *F09_TYPES])]


def _ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def sit_18_places() -> dict[str, str]:
    """Territorios del selector: España y las 50 provincias del CGPJ, por orden alfabético."""
    provinces = _evictions()
    provinces = provinces[provinces["nivel"] == "provincia"][["codigo", "territorio"]].drop_duplicates("codigo")
    names = {row.codigo: display_name(row.territorio) for row in provinces.itertuples()}
    return {NATIONAL: SPAIN} | dict(sorted(names.items(), key=lambda item: _ascii(item[1])))


def _sit_18_rows(territory: str) -> pd.DataFrame:
    """Lanzamientos de un territorio por trimestre: total y por tipo (columnas), del primero al último."""
    rows = _evictions()
    rows = rows[(rows["nivel"] == ("nacional" if territory == NATIONAL else "provincia"))
                & (rows["codigo"] == territory)]
    if rows.empty:
        raise ValueError(f"SIT-18 sin datos de {territory}")
    wide = rows.pivot_table(index="periodo", columns="medida", values="valor", aggfunc="first")
    wide = wide.reindex(columns=[F09_TOTAL, *F09_TYPES]).dropna(how="all")
    return wide.loc[sorted(wide.index, key=ind.period_number)]


def _evictions_text(value: float) -> str:
    """"1 lanzamiento", "8.031 lanzamientos"."""
    return "1 lanzamiento" if round(value) == 1 else f"{number(value)} lanzamientos"


def _sit_18_subtitle(name: str, wide: pd.DataFrame) -> str:
    total = wide[F09_TOTAL].dropna()
    last = ind.last_point(total)
    parts = [(wide.loc[last.period, measure], words) for measure, (_, words, _) in F09_TYPES.items()
             if wide.loc[last.period, measure] > 0]  # sin los tipos que no tienen ninguno
    ordered = [f"{number(value)} {words}" for value, words in sorted(parts, key=lambda part: -part[0])]
    split = f" ({loaders.spanish_list(ordered)})" if ordered else ""
    some = round(last.value) > 0  # una provincia pequeña puede pasar un trimestre sin ninguno
    text = (f"En el {period_text(last.period)} hubo {_evictions_text(last.value)} {in_place(name)}{split}" if some
            else f"En el {period_text(last.period)} no hubo lanzamientos {in_place(name)}")
    year_before = f"{int(last.period[:4]) - 1}{last.period[4:]}"
    if year_before in total.index:
        before, when = total[year_before], f"en el {period_text(year_before)}"
        if round(before) > 0:
            text += f", {more_less(ind.change(last.value, before))} {when}" if some else (
                f", frente a {number(before)} {when}")
        else:
            text += f", frente a ninguno {when}" if some else f", ni {when}"
    text += "."
    years = ind.calendar_years(total)
    if len(years) > 1:
        first, final = years.index[0], years.index[-1]
        text += f" En {final} hubo {number(years[final])}, frente a {number(years[first])} en {first}."
    return text


def _sit_18_figure(wide: pd.DataFrame) -> go.Figure:
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=SIT_18_HEIGHT, y_title="Lanzamientos por trimestre", y_format=",.0f", hover_period=QUARTER)
    x = [date_of(p) for p in wide.index]
    for measure, (name, _, color) in F09_TYPES.items():
        fig.add_bar(x=x, y=wide[measure], name=name, marker={"color": color, "line": {"width": 0}},
                    hovertemplate=f"{name}: %{{y:,.0f}}<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.15, legend={"traceorder": "normal"})
    fig.update_yaxes(rangemode="tozero", automargin=True)
    fig.update_xaxes(automargin=True)
    return fig


def _sit_18_warnings() -> tuple[str, ...]:
    warnings = [
        "Lanzamiento: el acto material de ejecución forzosa de la sentencia o resolución que dictamina el desahucio o "
        "la entrega de la posesión de un inmueble (definición del CGPJ). Se cuentan los practicados, por su causa: "
        "ejecución hipotecaria, Ley de Arrendamientos Urbanos (el CGPJ los llama de impago del alquiler) y otras. La "
        "definición habla de inmuebles: la serie no separa las viviendas de los locales.",
        "Ceuta y Melilla no tienen fila: sus juzgados dependen del Tribunal Superior de Justicia de Andalucía, y el "
        "libro del CGPJ no dice si cuentan en Cádiz y en Málaga (sin verificar). El CGPJ revisa la serie cada "
        "trimestre.",
    ]
    places = sit_18_places()
    notes = _press_notes_note({code: _sit_18_rows(code) for code in PRESS_NOTES if code in places})
    third = _third_quarter_note(ind.lowest_quarters(_sit_18_rows(NATIONAL)[F09_TOTAL].dropna()))
    return tuple(text for text in (*warnings, notes, third) if text)  # el del tercer trimestre, el último


def _noted_figures(wide: pd.DataFrame) -> tuple[float, float] | None:
    """Lanzamientos por la Ley de Arrendamientos Urbanos y por otras causas en `NOTES_PERIOD`, o None si falta uno."""
    if NOTES_PERIOD not in wide.index:
        return None
    lease, other = wide.loc[NOTES_PERIOD, F09_LEASE], wide.loc[NOTES_PERIOD, F09_OTHER]
    return None if pd.isna(lease) or pd.isna(other) else (float(lease), float(other))


def _between_text(values: pd.Series) -> str:
    """"entre 12 y 28", o "12" si todos son iguales."""
    low, high = values.min(), values.max()
    return number(low) if low == high else f"entre {number(low)} y {number(high)}"


def _press_notes_note(rows: dict[str, pd.DataFrame]) -> str:
    """El aviso de las notas de prensa del CGPJ si la serie da otras cifras por la LAU y por otras causas en
    `NOTES_PERIOD`; si las da iguales o le falta un territorio o un dato, vacío. `rows`: territorio de `PRESS_NOTES` →
    sus filas (`_sit_18_rows`)."""
    figures = {code: _noted_figures(rows[code]) if code in rows else None for code in PRESS_NOTES}
    if any(value is None for value in figures.values()) or all(
            figures[code] == (note.lease, note.other) for code, note in PRESS_NOTES.items()):
        return ""
    spain, madrid = PRESS_NOTES[NATIONAL], PRESS_NOTES[MADRID]
    (spain_lease, spain_other), (madrid_lease, madrid_other) = figures[NATIONAL], figures[MADRID]
    text = (f"En el {period_text(NOTES_PERIOD)}, las notas de prensa del CGPJ del {NOTES_DATE} ([{spain.place}]"
            f"({spain.url}) y [{madrid.place}]({madrid.url})) dan {number(spain.lease)} lanzamientos por la Ley de "
            f"Arrendamientos Urbanos y {number(spain.other)} por otras causas en España, y {number(madrid.lease)} y "
            f"{number(madrid.other)} en Madrid. La serie del gráfico, publicada después, da {number(spain_lease)} y "
            f"{number(spain_other)} en España, y {number(madrid_lease)} y {number(madrid_other)} en Madrid")
    same_total = all(sum(figures[code]) == note.lease + note.other for code, note in PRESS_NOTES.items())
    moved = spain_lease - spain.lease
    if same_total and moved and madrid_lease - madrid.lease == moved:
        start, end = ("otras causas", "la Ley de Arrendamientos Urbanos") if moved > 0 else (
            "la Ley de Arrendamientos Urbanos", "otras causas")
        text += f": el total es el mismo y {number(abs(moved))} lanzamientos de Madrid pasan de {start} a {end}"
    elif same_total:
        text += ": el total es el mismo"
    text += "."
    before = rows[MADRID][F09_OTHER].dropna()
    before = before[[ind.period_number(p) < ind.period_number(NOTES_PERIOD) for p in before.index]].tail(NOTES_BEFORE)
    if (madrid_lease, madrid_other) != (madrid.lease, madrid.other) and len(before) == NOTES_BEFORE:
        text += (f" Del {period_text(before.index[0])} al {period_text(before.index[-1])}, Madrid tuvo "
                 f"{_between_text(before)} lanzamientos por otras causas cada trimestre.")
    return text + " El CGPJ no explica la diferencia (sin verificar)."


def _third_quarter_note(lowest: pd.Series) -> str:
    """El aviso de agosto si el tercer trimestre es el más bajo del año en más de la mitad de los años completos, con
    `SIT_18_MIN_YEARS` años o más; si no, vacío. `lowest`: el trimestre más bajo de cada año completo."""
    years, third = len(lowest), int((lowest == 3).sum())
    if years < SIT_18_MIN_YEARS or third <= years / 2:
        return ""
    count = f"en los {years} años completos" if third == years else f"en {third} de los {years} años completos"
    return (f"En España, el tercer trimestre tiene menos lanzamientos que los otros tres {count} "
            f"({lowest.index[0]}–{lowest.index[-1]}): coincide con agosto, inhábil en los juzgados salvo para las "
            f"actuaciones urgentes ([artículo 183 de la Ley Orgánica del Poder Judicial]({LOPJ})).")


def sit_18(territory: str = NATIONAL) -> Chart:
    """Lanzamientos practicados por trimestre desde 2013, por tipo (ejecución hipotecaria, Ley de Arrendamientos
    Urbanos y otros), en España o en una provincia (CGPJ, F09)."""
    name = sit_18_places()[territory]
    wide = _sit_18_rows(territory)
    columns = {F09_TOTAL: "Lanzamientos", **{measure: spec[0] for measure, spec in F09_TYPES.items()}}
    table = wide.rename(columns=columns).rename_axis("periodo").reset_index()
    rows = _evictions()
    rows = rows[rows["codigo"].eq(territory) & rows["nivel"].eq("nacional" if territory == NATIONAL else "provincia")]
    return Chart(
        chart_id="SIT-18",
        subtitle=_sit_18_subtitle(name, wide),
        figures=(_sit_18_figure(wide),),
        table=spanish_periods(newest_first(table), label="Trimestre"),
        note=loaders.source_note("F09", links=True, tables={"F09": tables_of(rows)}),
        warnings=_sit_18_warnings(),
        formats={name: formatter(0) for name in columns.values()},
    )
