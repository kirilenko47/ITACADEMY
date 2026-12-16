"""Gráficos de la sección Demografía de la página Proyecciones (T08; `docs/PLAN-APP.md`, 7.1): PRO-05 a PRO-07.

Como en `hogares_brecha.py`: una función por gráfico (`pro_05()` … `pro_07()`) que devuelve un `Chart` con el
subtítulo calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. Son proyecciones del INE (Y01,
Y02 e Y03): los textos van en condicional y cada gráfico avisa de que no son previsiones (regla 4). PRO-07 añade la
población y el saldo migratorio observados desde 2021 (D03 y D05) para ver de dónde parte la proyección: el dato
observado va en línea continua y la proyección, en discontinua, del mismo color.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.charts.comun import (MAP_HEIGHT, MAP_TABLE, PANEL_TOP, REGION_MAP_TABLE, SPAIN, date_of, panel_layout,
                              period_text, projection_divider, province_map, ranking_figure, region_map, rows_of,
                              tables_of, update_order)
from src.charts.demanda import D03_PROVISIONAL
from src.charts.estilo import (BLUE, GREEN, GRID, INK, MUTED, ORANGE, SEQUENTIAL, VERMILLION, Chart, EndLabel,
                               choropleth, display_name, end_labels, formatter, in_place, line, marker, number,
                               padded_range, percent, style)
from src.charts.hogares_brecha import INE_LABEL
from src.data import indicadores as ind
from src.data import loaders

TITLES = {
    "PRO-05": "¿Cómo serán los hogares?",
    "PRO-06": "¿Dónde crecerán más los hogares?",
    "PRO-07": "¿Cuánta población habrá?",
}
MILLION, THOUSAND = 1_000_000, 1_000
DAY = "%-d de %B de %Y"  # "1 de enero de 2026" en la etiqueta del cursor
YEAR = "%Y"


def _day(year: str) -> str:
    return period_text(f"{year}{ind.JANUARY}")  # "1 de enero de 2026"


def _grow(rate: float) -> str:
    """"crecerían un 11,1 %" / "bajarían un 2,0 %" / "no cambiarían"."""
    if round(rate, 1) > 0:
        return f"crecerían un {percent(rate)}"
    if round(rate, 1) < 0:
        return f"bajarían un {percent(-rate)}"
    return "no cambiarían"


def _y01_years() -> tuple[str, str]:
    """Primer y último año de la proyección de hogares (Y01): "2026" y "2041"."""
    years = ind.projected_households(loaders.load_y01()).index
    return str(years[0]), str(years[-1])


# --- PRO-05: hogares por tamaño ---------------------------------------------------------------

PRO_05_VIEWS = {"numero": "Número de hogares", "porcentaje": "% de los hogares"}
PRO_05_HEIGHT = 380
FIRST_FILL, LAST_FILL = SEQUENTIAL[0], SEQUENTIAL[2]  # barras proyectadas, claras (regla 4), con borde azul
RANKING_FILL = SEQUENTIAL[1]  # el ranking de PRO-06 también es de una proyección: relleno claro y borde azul


@st.cache_data(show_spinner=False)
def _sizes() -> tuple[pd.DataFrame, pd.Series]:
    """Hogares por tamaño en el primer y el último año de Y01, con su %, y el tamaño medio de cada año."""
    y01 = loaders.load_y01()
    first, last = _y01_years()
    return ind.households_by_size(y01, [first, last]), ind.projected_households(y01, ind.Y01_MEAN_SIZE)


def _pro_05_subtitle(sizes: pd.DataFrame, mean: pd.Series) -> str:
    first, last = _y01_years()
    rows = sizes.set_index("tamano_hogar")
    change = (rows[last] / rows[first] - 1) * 100
    top = str(change.idxmax())
    text = (f"Según el INE, del {_day(first)} al {_day(last)} los hogares que más crecerían son los de {top}: de "
            f"{number(rows.loc[top, first])} a {number(rows.loc[top, last])} "
            f"({percent(change[top], signed=True)}), del {percent(rows.loc[top, f'{first}_pct'])} al "
            f"{percent(rows.loc[top, f'{last}_pct'])} de los hogares.")
    falling = [size for size in change.index if round(change[size], 1) < 0]
    if falling:
        parts = [f"los de {size}, de {number(rows.loc[size, first])} a {number(rows.loc[size, last])} "
                 f"({percent(change[size], signed=True)})" for size in falling]
        text += f" Bajarían {loaders.spanish_list(parts)}."
    else:
        text += " No bajaría ningún tamaño."
    if first in mean.index and last in mean.index:
        text += (f" El tamaño medio pasaría de {number(mean[first], 2)} a {number(mean[last], 2)} personas por "
                 "hogar.")
    return text


def _pro_05_figure(sizes: pd.DataFrame, view: str) -> go.Figure:
    """Barras horizontales agrupadas: en vertical, las cifras de dos barras juntas se pisan en un móvil."""
    first, last = _y01_years()
    shares = view == "porcentaje"
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=PRO_05_HEIGHT, hover_period="")
    labels = list(sizes["tamano_hogar"])
    tops = []
    for year, fill in ((first, FIRST_FILL), (last, LAST_FILL)):
        values = sizes[f"{year}_pct"] if shares else sizes[year] / MILLION
        texts = [percent(v) for v in values] if shares else [number(v, 2) for v in values]
        hover = [f"{year}: {number(n)} hogares ({percent(p)})" for n, p in zip(sizes[year], sizes[f"{year}_pct"])]
        fig.add_bar(y=labels, x=list(values), name=year, orientation="h", text=texts, textposition="outside",
                    cliponaxis=False, textfont={"size": 12, "color": INK},
                    marker={"color": fill, "line": {"color": BLUE, "width": 1.5}},
                    customdata=hover, hovertemplate="%{customdata}<extra></extra>")
        tops.append(float(values.max()))
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.08, hovermode="y unified")
    fig.update_yaxes(type="category", autorange="reversed", tickfont={"color": INK}, showgrid=False, ticks="",
                     ticklabelstandoff=6, automargin=True, title={"text": ""})
    fig.update_xaxes(range=[0, max(tops) * 1.18], showgrid=True, gridcolor=GRID, zeroline=False, showline=False,
                     showspikes=False, tickformat=",.0f" if shares else ",.1f", automargin=True,
                     title={"text": "% de los hogares" if shares else "Millones de hogares",
                            "font": {"size": 12, "color": MUTED}})
    return fig


def _pro_05_table(sizes: pd.DataFrame) -> pd.DataFrame:
    first, last = _y01_years()
    return pd.DataFrame({
        "Tamaño del hogar": sizes["tamano_hogar"], f"Hogares, {first}": sizes[first],
        f"% de los hogares, {first}": sizes[f"{first}_pct"], f"Hogares, {last}": sizes[last],
        f"% de los hogares, {last}": sizes[f"{last}_pct"],
        f"Variación {first}–{last} (%)": (sizes[last] / sizes[first] - 1) * 100,
    })


def pro_05(view: str = "numero") -> Chart:
    """Hogares de España por tamaño en el primer y el último año de la proyección del INE (Y01): número o % del
    total, con el tamaño medio."""
    if view not in PRO_05_VIEWS:
        raise ValueError(f"PRO-05: vista desconocida {view!r}")
    sizes, mean = _sizes()
    table = _pro_05_table(sizes)
    y01 = loaders.load_y01()
    used = y01[(y01["nivel"] == "nacional") & y01["periodo"].isin(_y01_years())]
    return Chart(
        chart_id="PRO-05",
        subtitle=_pro_05_subtitle(sizes, mean),
        figures=(_pro_05_figure(sizes, view),),
        table=table,
        note=loaders.source_note("Y01", treated=True, links=True, tables={"Y01": tables_of(used)}),
        warnings=(INE_LABEL, "Hogares a 1 de enero de cada año. El % es de elaboración propia: los hogares de cada "
                             "tamaño entre el total del INE."),
        formats={column: formatter(1, signed=column.startswith("Variación")) if "%" in column else formatter(0)
                 for column in table.columns if column != "Tamaño del hogar"},
    )


# --- PRO-06: variación de los hogares por territorio ------------------------------------------

PRO_06_LEVELS = {"provincia": "Provincias", "ccaa": "Comunidades"}
LEVEL_TEXT = {"provincia": ("Por provincia", "provincias", MAP_TABLE),
              "ccaa": ("Por comunidad autónoma (con Ceuta y Melilla)", "territorios", REGION_MAP_TABLE)}
SHOWN_NAMES = 3  # si bajan en pocos territorios, el subtítulo los nombra
RANKING_NAMES = {"03": "Asturias", "13": "Madrid", "14": "Murcia", "15": "Navarra"}  # comunidades, sin el título largo


@st.cache_data(show_spinner=False)
def _change(level: str) -> tuple[pd.DataFrame, float]:
    """Variación de los hogares de cada territorio del primer al último año de Y01, con su puesto, y la de España."""
    y01 = loaders.load_y01()
    first, last = _y01_years()
    table = ind.household_change(y01, level, first, last)
    table["nombre"] = table["territorio"].map(display_name)
    table["puesto"] = ind.ranks(table["variacion"])
    spain = ind.projected_households(y01)
    return table, float((spain[last] / spain[first] - 1) * 100)


def _pro_06_subtitle(table: pd.DataFrame, spain: float, level: str) -> str:
    first, last = _y01_years()
    lead, plural, _ = LEVEL_TEXT[level]
    ranked = table.dropna(subset=["variacion"]).sort_values(["puesto", "nombre"])
    top, bottom = ranked.iloc[0], ranked.iloc[-1]
    text = (f"Según el INE, del {_day(first)} al {_day(last)} los hogares de España {_grow(spain)}. {lead}, "
            f"crecerían más {in_place(top['nombre'])} ({percent(top['variacion'], signed=True)})")
    low = round(bottom["variacion"], 1)
    if low > 0:
        text += f" y menos {in_place(bottom['nombre'])} ({percent(bottom['variacion'], signed=True)})"
    elif low < 0:
        text += f" y bajarían más {in_place(bottom['nombre'])} ({percent(bottom['variacion'], signed=True)})"
    else:
        text += f" y no cambiarían {in_place(bottom['nombre'])}"
    falling = ranked[ranked["variacion"].round(1) < 0]
    if len(falling) > 1:
        text += f"; bajarían en {number(len(falling))} de {number(len(ranked))} {plural}"
        if len(falling) <= SHOWN_NAMES:
            text += f" ({loaders.spanish_list(sorted(falling['nombre']))})"
    return text + "."


def _pro_06_hover(row: pd.Series, count: int) -> str:
    return (f"<b>{row['nombre']}</b><br>{percent(row['variacion'], signed=True)}<br>"
            f"De {number(row['inicio'])} a {number(row['fin'])} hogares<br>Puesto {row['puesto']} de {count} "
            "(1 = el que más crece)")


def _pro_06_figures(table: pd.DataFrame, spain: float, level: str) -> tuple[go.Figure, go.Figure]:
    first, last = _y01_years()
    shown = table.dropna(subset=["variacion"]).copy()
    shown["texto"] = [_pro_06_hover(row, len(shown)) for _, row in shown.iterrows()]
    data = shown[["codigo", "variacion", "texto"]].rename(columns={"variacion": "valor"})
    geojson = province_map() if level == "provincia" else region_map()
    map_fig = choropleth(geojson, level, data, colorbar_title=f"Variación de los hogares, {first}–{last}",
                         tick_format=",.0f", tick_suffix=" %", height=MAP_HEIGHT)
    if level == "ccaa":  # el nombre largo no cabe junto a su barra
        shown["nombre"] = shown["codigo"].map(RANKING_NAMES).fillna(shown["nombre"])
    ranking = ranking_figure(shown, "variacion", lambda v: percent(v, signed=True), spain, SPAIN,
                             color=RANKING_FILL, outline=BLUE)
    return map_fig, ranking


def _pro_06_table(table: pd.DataFrame, level: str) -> pd.DataFrame:
    first, last = _y01_years()
    y01 = loaders.load_y01()
    spain = ind.projected_households(y01)
    spain_row = pd.DataFrame([{"puesto": pd.NA, "nombre": SPAIN, "inicio": spain[first], "fin": spain[last],
                               "aumento": spain[last] - spain[first],
                               "variacion": (spain[last] / spain[first] - 1) * 100}])
    rows = pd.concat([spain_row, table.sort_values(["puesto", "nombre"])], ignore_index=True)
    place = "Provincia" if level == "provincia" else "Comunidad o ciudad autónoma"
    return pd.DataFrame({"Puesto": rows["puesto"].astype("Int64"), place: rows["nombre"],
                         f"Hogares, {first}": rows["inicio"].astype(float),
                         f"Hogares, {last}": rows["fin"].astype(float),
                         "Aumento": rows["aumento"].astype(float), "Variación (%)": rows["variacion"].astype(float)})


def pro_06(level: str = "provincia") -> Chart:
    """Variación de los hogares del primer al último año de la proyección del INE (Y01), por provincia o por
    comunidad autónoma: mapa y ranking, con España de referencia."""
    if level not in PRO_06_LEVELS:
        raise ValueError(f"PRO-06: nivel desconocido {level!r}")
    table, spain = _change(level)
    y01 = loaders.load_y01()
    used = y01[y01["nivel"].isin(["nacional", level]) & (y01["tamano_hogar"] == ind.Y01_TOTAL)
               & y01["periodo"].isin(_y01_years())]
    listing = _pro_06_table(table, level)
    return Chart(
        chart_id="PRO-06",
        subtitle=_pro_06_subtitle(table, spain, level),
        figures=_pro_06_figures(table, spain, level),
        table=listing,
        note=loaders.source_note("Y01", "G02", treated=True, links=True,
                                 tables={"Y01": tables_of(used), "G02": {LEVEL_TEXT[level][2]}}),
        warnings=(INE_LABEL, "Hogares a 1 de enero. La variación y el puesto son de elaboración propia con los "
                             "hogares del INE."),
        formats={f"Hogares, {_y01_years()[0]}": formatter(0), f"Hogares, {_y01_years()[1]}": formatter(0),
                 "Aumento": formatter(0, signed=True), "Variación (%)": formatter(1, signed=True)},
        columns=(3, 2),
    )


# --- PRO-07: población y migración ------------------------------------------------------------

OBSERVED_FROM = "2021"  # el dato observado de contexto: desde el primer año del saldo migratorio de D05
PRO_07_HEIGHT, PRO_07_RIGHT, PRO_07_GAP, PRO_07_TOP, PRO_07_LEGEND = 720, 96, 0.14, 40, 30
POPULATION, IMMIGRATION, EMIGRATION, BALANCE = BLUE, GREEN, ORANGE, VERMILLION
PRO_07_PANELS = ("Población residente (millones)", "Migración exterior (miles al año)")  # caben en un móvil


def _y02() -> pd.DataFrame:
    """Población proyectada de España (Y02), todas las edades y los dos sexos."""
    return rows_of(loaders.load_y02(), nivel="nacional", sexo=ind.Y02_TOTAL, edad=ind.Y02_ALL_AGES)


def pro_07_views() -> dict[str, str]:
    """Los dos horizontes de PRO-07: el de la proyección de hogares (2041) y el de la de población (2076)."""
    population = ind.national_series(_y02(), "A")
    return {"corto": f"Hasta {_y01_years()[1]}", "largo": f"Hasta {population.index[-1]}"}


def _horizon(view: str) -> str:
    return pro_07_views()[view].removeprefix("Hasta ")


@st.cache_data(show_spinner=False)
def _population() -> dict[str, pd.Series | pd.DataFrame]:
    """Población a 1 de enero observada desde 2021 (D03) y proyectada (Y02), migración proyectada (Y03) y saldo
    migratorio exterior observado (D05)."""
    d03 = loaders.load_d03()
    observed = ind.january_values(ind.dated_series(d03, nivel="nacional", sexo=ind.D03_TOTAL))
    balance = ind.migration_balance(loaders.load_d05()).set_index("periodo")["total"].astype(float)
    return {"observada": observed[observed.index >= OBSERVED_FROM],
            "proyectada": ind.national_series(_y02(), "A").astype(float),
            "migracion": ind.projected_migration(loaders.load_y03()).set_index("periodo"),
            "saldo": balance[balance.index >= OBSERVED_FROM]}


def _window(data: dict, view: str) -> tuple[pd.Series, pd.DataFrame]:
    """Población proyectada hasta el 1 de enero del horizonte y migración proyectada hasta el año anterior."""
    end = _horizon(view)
    population = data["proyectada"][data["proyectada"].index <= end]
    migration = data["migracion"][data["migracion"].index < end]
    return population, migration


def _middle_of(year: str) -> pd.Timestamp:
    """1 de julio: el flujo de todo un año va en el centro del año en el eje de fechas."""
    return pd.Timestamp(f"{year}-07-01")


def _change_text(first: float, last: float) -> str:
    """"baja de 615.376" / "sube de" / "se queda en"."""
    if round(last) < round(first):
        return "baja"
    return "sube" if round(last) > round(first) else "se queda"


def _pro_07_subtitle(data: dict, view: str) -> str:
    population, migration = _window(data, view)
    first, last = population.index[0], population.index[-1]
    top = str(population.idxmax())
    if top not in (first, last):
        text = (f"Según el INE, España pasaría de {number(population[first])} habitantes el {_day(first)} a un "
                f"máximo de {number(population[top])} el {_day(top)}, y tendría {number(population[last])} el "
                f"{_day(last)}.")
    else:
        text = (f"Según el INE, España pasaría de {number(population[first])} habitantes el {_day(first)} a "
                f"{number(population[last])} el {_day(last)} "
                f"({percent((population[last] / population[first] - 1) * 100, signed=True)}).")
    balance = migration["saldo"]
    text += (f" El INE supone que el saldo migratorio exterior {_change_text(balance.iloc[0], balance.iloc[-1])} de "
             f"{number(balance.iloc[0])} personas en {balance.index[0]} a {number(balance.iloc[-1])} en "
             f"{balance.index[-1]}")
    observed = data["saldo"]
    if len(observed):
        text += f"; el último dato observado, de {observed.index[-1]}, es de {number(observed.iloc[-1])}"
    return text + "."


def _pro_07_figure(data: dict, view: str) -> go.Figure:
    population, migration = _window(data, view)
    observed, balance = data["observada"], data["saldo"]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=PRO_07_GAP, subplot_titles=PRO_07_PANELS)
    plot_height = panel_layout(fig, PRO_07_HEIGHT) + PANEL_TOP - PRO_07_TOP - PRO_07_LEGEND
    panel_height = plot_height * (1 - PRO_07_GAP) / 2
    # La leyenda, de la migración, va debajo de su panel: arriba, en un móvil, sus cuatro entradas pisan el título
    # del primer panel. Fuera del área de dibujo, el margen de abajo crece lo que haga falta.
    fig.update_layout(margin={"r": PRO_07_RIGHT, "t": PRO_07_TOP},
                      legend={"yref": "paper", "y": -0.07, "yanchor": "top"})
    # Panel 1: población, observada y proyectada, en millones.
    observed_days = [date_of(f"{year}{ind.JANUARY}") for year in observed.index]
    days = [date_of(f"{year}{ind.JANUARY}") for year in population.index]
    line(fig, observed_days, observed / MILLION, name="Población observada", color=POPULATION, value_format="",
         legend=False, hover_text=[f"{number(v)} habitantes" for v in observed], row=1, col=1)
    line(fig, days, population / MILLION, name="Población, proyección del INE", color=POPULATION, value_format="",
         legend=False, dash="dash", hover_text=[f"{number(v)} habitantes" for v in population], row=1, col=1)
    top_range = padded_range([*(observed / MILLION), *(population / MILLION)], low=0.1, high=0.16)
    top = str(population.idxmax())
    if top not in (population.index[0], population.index[-1]):
        marker(fig, date_of(f"{top}{ind.JANUARY}"), population[top] / MILLION, color=POPULATION,
               text=f"Máximo: {number(population[top] / MILLION, 2)} millones ({top})", row=1, col=1)
    end_labels(fig, [EndLabel(days[-1], population.iloc[-1] / MILLION,
                              f"{number(population.iloc[-1] / MILLION, 2)} millones", POPULATION)],
               y_range=top_range, plot_height=panel_height, row=1, col=1)
    fig.update_yaxes(range=list(top_range), tickformat=",.0f", row=1, col=1)
    # Panel 2: inmigraciones, emigraciones y saldo de cada año, en el centro del año, en miles.
    middles = [_middle_of(year) for year in migration.index]
    labels = []
    for column, name, color in (("inmigraciones", "Inmigraciones", IMMIGRATION),
                                ("emigraciones", "Emigraciones", EMIGRATION), ("saldo", "Saldo", BALANCE)):
        values = migration[column]
        line(fig, middles, values / THOUSAND, name=name, color=color, value_format="", dash="dash",
             hover_text=[number(v) for v in values], row=2, col=1)
        labels.append(EndLabel(middles[-1], values.iloc[-1] / THOUSAND, f"{number(values.iloc[-1] / THOUSAND)} mil",
                               color))
    line(fig, [_middle_of(year) for year in balance.index], balance / THOUSAND, name="Saldo observado",
         color=BALANCE, value_format="", hover_text=[number(v) for v in balance], row=2, col=1)
    low_range = padded_range([*(migration.to_numpy().ravel() / THOUSAND), *(balance / THOUSAND)], include=[0],
                             low=0.04, high=0.1)
    end_labels(fig, labels, y_range=low_range, plot_height=panel_height, row=2, col=1)
    fig.update_yaxes(range=list(low_range), tickformat=",.0f", row=2, col=1)
    start = date_of(f"{population.index[0]}{ind.JANUARY}")
    projection_divider(fig, start, row=1, col=1)
    projection_divider(fig, start, labels=("", ""), row=2, col=1)
    first = min(observed_days[0], _middle_of(balance.index[0]) if len(balance) else observed_days[0])
    span = days[-1] - first
    fig.update_xaxes(range=[first - span * 0.01, days[-1] + span * 0.012], hoverformat=YEAR, automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _pro_07_table(data: dict, view: str) -> pd.DataFrame:
    population, migration = _window(data, view)
    years = sorted({*data["observada"].index, *population.index, *migration.index})
    return pd.DataFrame({
        "Año": years,
        "Población a 1 de enero, observada": data["observada"].reindex(years).to_numpy(),
        "Población a 1 de enero, proyección": population.reindex(years).to_numpy(),
        "Inmigraciones, proyección": migration["inmigraciones"].reindex(years).to_numpy(),
        "Emigraciones, proyección": migration["emigraciones"].reindex(years).to_numpy(),
        "Saldo migratorio, proyección": migration["saldo"].reindex(years).to_numpy(),
        "Saldo migratorio, observado": data["saldo"].reindex(years).to_numpy(),
    })


def _d03_rows() -> pd.DataFrame:
    d03 = rows_of(loaders.load_d03(), nivel="nacional", sexo=ind.D03_TOTAL)
    days = [f"{year}{ind.JANUARY}" for year in _population()["observada"].index]
    return d03[d03["periodo"].isin(days)]


def _y02_table(year: str) -> str:
    """La tabla de Y02 de la que sale la población de España de `year`."""
    y02 = _y02()
    return str(y02.loc[y02["periodo"] == year, "tabla"].iloc[0])


def _pro_07_warnings(data: dict) -> tuple[str, ...]:
    population, observed = data["proyectada"], data["observada"]
    first = population.index[0]
    warnings = [f"{INE_LABEL} El resultado depende de los supuestos de migración del INE."]
    if first in observed.index:
        gap = population[first] - observed[first]
        rows = _d03_rows()
        table = str(rows.loc[rows["periodo"] == f"{first}{ind.JANUARY}", "tabla"].iloc[0])
        source = "D03, cifra provisional" if table == D03_PROVISIONAL else "D03"
        order = update_order(("D03", table), ("Y02", _y02_table(first)))
        if round(gap) == 0:
            warnings.append(f"Unión de las dos fuentes, el {_day(first)}: la proyección del INE parte del dato de la "
                            f"Estadística Continua de Población ({number(observed[first])}, {source}).")
        else:
            warnings.append(
                f"Unión de las dos fuentes, el {_day(first)}: la Estadística Continua de Población da "
                f"{number(observed[first])} habitantes ({source}) y la proyección del INE parte de "
                f"{number(population[first])}, {number(abs(gap))} {'más' if gap > 0 else 'menos'}. {order}La causa "
                "de la diferencia no está verificada (contraste 12).")
    balance = data["saldo"]
    if len(balance):
        warnings.append(
            "Saldo migratorio exterior: inmigraciones del extranjero menos emigraciones al extranjero. El observado es "
            f"el de la Estadística de Migraciones y Cambios de Residencia (D05), de {balance.index[0]} a "
            f"{balance.index[-1]}; el proyectado, el de la proyección del INE (Y03). Cada flujo de un año va en el "
            "centro del año.")
    return tuple(warnings)


def pro_07(view: str = "corto") -> Chart:
    """Población de España proyectada por el INE (Y02) y migración exterior proyectada (Y03), con la población y el
    saldo observados desde 2021 (D03 y D05), hasta 2041 o hasta el final de la proyección (2076)."""
    if view not in pro_07_views():
        raise ValueError(f"PRO-07: vista desconocida {view!r}")
    data = _population()
    population, migration = _window(data, view)
    y02 = _y02()
    y03 = rows_of(loaders.load_y03(), nivel="nacional", sexo=ind.Y02_TOTAL)
    d05 = loaders.load_d05()
    tables = {"D03": tables_of(_d03_rows()), "D05": tables_of(d05[d05["nivel"] == "nacional"]),
              "Y02": tables_of(y02[y02["periodo"].isin(population.index)]),
              "Y03": tables_of(y03[y03["periodo"].isin(migration.index)])}
    table = _pro_07_table(data, view)
    return Chart(
        chart_id="PRO-07",
        subtitle=_pro_07_subtitle(data, view),
        figures=(_pro_07_figure(data, view),),
        table=table,
        note=loaders.source_note("D03", "D05", "Y02", "Y03", treated=True, links=True, tables=tables),
        warnings=_pro_07_warnings(data),
        formats={column: formatter(0) for column in table.columns if column != "Año"},
    )
