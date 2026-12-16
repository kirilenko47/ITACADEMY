"""Gráficos de la sección Propiedad de la página Situación (T06d; `docs/PLAN-APP.md`, 5.6): SIT-24, SIT-26 y SIT-27.

Desde T16d (pedido del usuario, 2026-12-14), SIT-24 es un solo gráfico en lugar de dos (SIT-24 y SIT-25): las
viviendas de uso residencial de España (sin el País Vasco ni Navarra) y quién las tiene, en número y en %: las
personas físicas, según cuántas viviendas tienen (hasta 5, de 6 a 10 y más de 10), las personas jurídicas y otros
titulares. Desde T17a (pedido del usuario, 2026-12-15), ese reparto es una tarta, y la pestaña suma dos gráficos sobre
las personas jurídicas privadas (empresas y otras entidades), que es lo más cerca que llega el Catastro de los fondos
de inversión: SIT-26 da sus viviendas según cuántas tiene cada una, en el último año y en el primero, y SIT-27 su % de
las viviendas de cada provincia (mapa y ranking). El texto «¿Y los fondos de inversión?» de T17a salió el mismo día,
a petición del usuario (T17c).

Como en `consecuencias.py`, cada gráfico devuelve un `Chart` con el subtítulo calculado con los datos (regla 3), las
figuras, la tabla, los avisos y el pie. Usa la estadística de titularidad del Catastro (R14); los grupos y las cuentas
están en `src/data/indicadores.py` (`OWNER_GROUPS`, `owner_groups()`, `holdings_by_bracket()`, `holdings_by_type()` y
`holder_share_by_place()`), y las piezas comunes, en `src/charts/comun.py`.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.charts.comun import (MAP_HEIGHT, MAP_TABLE, NATIONAL, SPAIN, bar_figure, how_many, province_map,
                              ranking_figure, tables_of)
from src.charts.estilo import (CONTEXT, FONT, GREEN, INK, NBSP, SEQUENTIAL, VERMILLION, Chart, choropleth,
                               display_name, formatter, in_place, number, percent)
from src.data import indicadores as ind
from src.data import loaders

TITLES = {
    "SIT-24": "¿Quién tiene las viviendas?",
    "SIT-26": "¿Cuántas viviendas tienen las empresas y otras entidades privadas?",
    "SIT-27": "¿En qué provincias tienen más viviendas las empresas y otras entidades privadas?",
}
COMMON_REGIME = "España (sin el País Vasco ni Navarra)"  # la España de R14: el territorio de régimen común
METHOD = "https://www.catastro.hacienda.gob.es/documentos/estadisticas/metodologia_SujetosPasivos.pdf"
HOUSING_LAW = "https://www.boe.es/buscar/act.php?id=BOE-A-2023-12203#a3"  # Ley 12/2023, texto consolidado
CADASTRE_LAW = "https://www.boe.es/buscar/act.php?id=BOE-A-2004-4163#a6"  # texto refundido de la Ley del Catastro
UP_TO_5, FROM_6_TO_10, OVER_10, PRIVATE, PUBLIC, OTHERS = ind.OWNER_GROUPS  # los seis grupos, en su orden

# --- SIT-24: la tarta ---------------------------------------------------------------------------
# Porciones en el sentido de las agujas del reloj: nombre en la leyenda y color. Las personas físicas van en tres
# azules de un mismo tono, más oscuros cuantas más viviendas tiene cada una (rampa ordinal); las personas jurídicas
# privadas, en bermellón, como en SIT-26; las públicas, en verde, y los otros titulares, en gris. Otros va entre las
# privadas y las públicas porque su gris no se distingue lo bastante del primer azul, y la última porción toca a la
# primera (validador de paletas del skill de visualización: vecinos con daltonismo ≥ 11,0 y con visión normal ≥ 18,9).
# El nombre y la cifra de cada porción, y la tabla, hacen que el color no sea la única señal (regla 11).
SLICES = {
    UP_TO_5: ("Personas físicas con hasta 5 viviendas", SEQUENTIAL[2]),
    FROM_6_TO_10: ("Personas físicas con 6 a 10 viviendas", SEQUENTIAL[4]),
    OVER_10: ("Personas físicas con más de 10 viviendas", SEQUENTIAL[6]),
    PRIVATE: ("Empresas y otras personas jurídicas privadas", VERMILLION),
    OTHERS: ("Otros titulares", CONTEXT),
    PUBLIC: ("Administraciones y otras personas jurídicas públicas", GREEN),
}
PIE_HEIGHT, PIE_HOLE = 500, 0.45  # alto de la figura (con la leyenda debajo) y hueco del centro, con el total
INSIDE = 50.0  # % desde el que la cifra va dentro de su porción; las pequeñas la llevan fuera

# --- SIT-26: las viviendas de las personas jurídicas privadas, por tramo ---------------------------
BRACKET_NAMES = {"1": "Con 1 vivienda", "2 a 5": "Con 2 a 5", "6 a 10": "Con 6 a 10", "11 a 25": "Con 11 a 25",
                 "26 a 100": "Con 26 a 100", "Más de 100": "Con más de 100"}
TOP_BRACKET = ind.R14_BRACKETS[-1]  # más de 100 viviendas: lo más parecido a un gran inversor que da el Catastro
SIT_26_ROW, SIT_26_TOP = 40, 92  # alto de cada barra y sitio del título y la leyenda
LABEL_ROOM = 0.75  # sitio de las cifras de las barras ("260.983 (1,1 %)"), para que quepan en un móvil
FIRST_MARK = "line-ns-open"  # la marca del primer año sobre cada barra


@st.cache_data(show_spinner=False)
def _owners() -> pd.DataFrame:
    return loaders.load_r14()


def _rows() -> pd.DataFrame:
    """Las filas de R14 de España, de todos los años: el pie cita sus tablas."""
    rows = _owners()
    return rows[(rows["nivel"] == "nacional") & (rows["codigo"] == NATIONAL)]


def sit_24_years() -> list[str]:
    """Años de R14, del primero al último: las opciones del selector."""
    return sorted(_owners()["periodo"].unique(), key=ind.period_number)


def _groups(year: str) -> pd.DataFrame:
    """Los seis grupos de España en un año, indexados por su nombre (`indicadores.owner_groups`)."""
    groups = ind.owner_groups(_owners())
    if year not in set(groups["periodo"]):
        raise ValueError(f"R14 no tiene el año {year}")
    return groups[groups["periodo"] == year].set_index("grupo")


def _share(value: float) -> str:
    """"el 4,6 %", "menos del 0,1 %" (sin llegar a cero) o "el 0 %": un % detrás de un verbo."""
    if value == 0:
        return f"el {percent(0, 0)}"
    return f"menos del {percent(0.1)}" if round(value, 1) == 0 else f"el {percent(value)}"


def _short_share(value: float) -> str:
    """"4,6 %", "< 0,1 %" o "0 %": el % de la cifra de una porción o de una barra."""
    if value == 0:
        return percent(0, 0)
    return f"<{NBSP}{percent(0.1)}" if round(value, 1) == 0 else percent(value)


def _subtitle(year: str, groups: pd.DataFrame) -> str:
    """El total de viviendas y el % de cada grupo, con las personas jurídicas juntas y luego por separado."""
    share = groups["pct_viviendas"]
    companies = share[PRIVATE] + share[PUBLIC]
    return (f"En {year}, el Catastro cuenta {number(groups['viviendas'].sum())} viviendas de uso residencial "
            f"{in_place(COMMON_REGIME)}. Las personas físicas con hasta 5 viviendas cada una tienen "
            f"{_share(share[UP_TO_5])} de ellas; "
            f"las que tienen de 6 a 10, {_share(share[FROM_6_TO_10])}, y las que tienen más de 10, "
            f"{_share(share[OVER_10])}. Las personas jurídicas tienen {_share(companies)} "
            f"({_share(share[PRIVATE])} las privadas y {_share(share[PUBLIC])} las públicas), y otros titulares, "
            f"{_share(share[OTHERS])}.")


def _pie(year: str, groups: pd.DataFrame) -> go.Figure:
    """Una tarta con el % de las viviendas de cada grupo (en el orden de `SLICES`) y el total en el centro; al pasar
    por encima, también las viviendas y los titulares. La cifra de las porciones pequeñas va fuera."""
    rows = groups.loc[list(SLICES)]
    shares = rows["pct_viviendas"].tolist()
    fig = go.Figure(layout={"template": "none"})
    fig.add_pie(
        labels=[name for name, _ in SLICES.values()], values=rows["viviendas"].tolist(), sort=False,
        direction="clockwise", rotation=_rotation(shares), hole=PIE_HOLE, automargin=True,
        marker={"colors": [color for _, color in SLICES.values()], "line": {"color": "white", "width": 2}},
        text=[_short_share(value) for value in shares], textinfo="text",
        textposition=["inside" if value >= INSIDE else "outside" for value in shares],
        insidetextorientation="horizontal", textfont={"family": FONT, "size": 13, "color": INK},
        customdata=[(number(row.viviendas), _short_share(row.pct_viviendas), number(row.titulares))
                    for row in rows.itertuples()],
        # En una tarta, plotly.js pasa a la ventana la fila de cada porción dentro de una lista (una porción puede
        # juntar varios puntos): %{customdata[0]} es la fila entera, y cada cifra está en %{customdata[0][i]} (T17e).
        hovertemplate="<b>%{label}</b><br>%{customdata[0][0]} viviendas (%{customdata[0][1]})<br>"
                      "%{customdata[0][2]} titulares<extra></extra>",
    )
    fig.add_annotation(x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                       text=f"<b>{number(groups['viviendas'].sum())}</b><br>viviendas<br>en {year}",
                       font={"family": FONT, "size": 13, "color": INK})
    fig.update_layout(
        height=PIE_HEIGHT, separators=",.", paper_bgcolor="white", font={"family": FONT, "size": 13, "color": INK},
        margin={"l": 8, "r": 8, "t": 24, "b": 8}, showlegend=True,
        legend={"orientation": "h", "x": 0, "xanchor": "left", "y": -0.02, "yanchor": "top", "traceorder": "normal",
                "font": {"size": 13, "color": INK}, "itemclick": False, "itemdoubleclick": False},
        hoverlabel={"bgcolor": "white", "font": {"family": FONT, "size": 13, "color": INK}},
    )
    return fig


def _rotation(shares: list[float]) -> float:
    """Giro de la tarta para que las porciones pequeñas, que van detrás de la primera, queden a la derecha (a las 3),
    donde sus cifras de fuera tienen sitio. Plotly empieza en las 12 y gira en grados."""
    rest = 100 - shares[0]  # lo que no es la primera porción, en %
    return 90 + rest * 3.6 / 2 - 360


def _table(year: str, groups: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Los seis grupos y el total del año, con las personas jurídicas privadas y públicas por separado."""
    columns = {"viviendas": f"Viviendas en {year}", "pct_viviendas": f"Viviendas en {year} (%)",
               "titulares": f"Titulares en {year}"}
    table = groups[list(columns)].rename(columns=columns)
    table.loc["Total"] = [groups["viviendas"].sum(), 100.0, groups["titulares"].sum()]
    table = table.astype(float).rename_axis("Quién las tiene").reset_index()
    formats = {columns["viviendas"]: formatter(0), columns["pct_viviendas"]: formatter(1, "%"),
               columns["titulares"]: formatter(0)}
    return table, formats


def _warnings(years: list[str]) -> tuple[str, ...]:
    homes = ("Viviendas: los inmuebles urbanos de uso residencial del Catastro, sean o no vivienda principal, en la "
             f"foto de primeros de octubre de cada año ([metodología del Catastro]({METHOD}), p. 2 y 5). Un edificio "
             "de un solo dueño sin división horizontal es un solo inmueble aunque tenga varias viviendas "
             f"([artículo 6 de la Ley del Catastro]({CADASTRE_LAW}); inferido)")
    if len(years) > 1:
        homes += (". Un cambio entre años no dice si las viviendas se vendieron, cambiaron de uso o de titular "
                  "fiscal")
    return (
        homes + ".",
        "Cada titular va en un grupo según cuántas viviendas tiene. El Catastro solo da los tramos de 1, de 2 a 5, de "
        "6 a 10, de 11 a 25, de 26 a 100 y de más de 100 viviendas: no corta en 3, y por eso el primer grupo llega a "
        "5. Sin el País Vasco ni Navarra, que tienen catastro propio: las viviendas que un titular tenga allí no "
        "cuentan para su grupo (inferido).",
        "Titular: el sujeto pasivo del IBI, quien figura como contribuyente por la propiedad u otro derecho sobre la "
        "vivienda, sin distinguir el derecho ni el porcentaje de participación (metodología, p. 1 y 2). No es el "
        "número de personas propietarias, y la metodología no dice cuántos titulares cuenta una vivienda con varios "
        "dueños.",
        "El tipo de titular sale de su NIF. Las personas jurídicas privadas son sociedades y otras entidades, y la "
        "estadística no separa los fondos de inversión ni las SOCIMI. Otros titulares son los que el Catastro no "
        "clasifica como personas físicas ni jurídicas.",
        f"Más de 10 viviendas es el umbral de gran tenedor de la [Ley 12/2023, artículo 3 k]({HOUSING_LAW}). La ley "
        "también cuenta a quien tiene más de 1.500 m² construidos de uso residencial y deja que una comunidad "
        "autónoma baje el umbral a cinco o más viviendas en un entorno de mercado residencial tensionado: el gráfico "
        "no es el número legal de grandes tenedores.",
    )


def sit_24(year: str | None = None) -> Chart:
    """Viviendas de uso residencial de España (sin el País Vasco ni Navarra) en un año (el último, si no se dice) y su
    reparto, en % y en número, entre las personas físicas con hasta 5, de 6 a 10 y más de 10 viviendas, las personas
    jurídicas privadas y públicas y otros titulares (R14): una tarta, desde T17a."""
    years = sit_24_years()
    year = years[-1] if year is None else year
    groups = _groups(year)
    table, formats = _table(year, groups)
    return Chart(
        chart_id="SIT-24",
        subtitle=_subtitle(year, groups),
        figures=(_pie(year, groups),),
        table=table,
        note=loaders.source_note("R14", treated=True, links=True, tables={"R14": tables_of(_rows())}),
        warnings=_warnings(years),
        formats=formats,
    )


# --- SIT-26: viviendas de las personas jurídicas privadas, según cuántas tiene cada una ----------

def _companies() -> pd.DataFrame:
    """Personas jurídicas privadas de España por tramo y año (`indicadores.holdings_by_bracket`), con el % de sus
    viviendas sobre todas las de uso residencial del año (`pct_todas`)."""
    owners = _owners()
    rows = ind.holdings_by_bracket(owners, "nacional", NATIONAL, ind.R14_COMPANIES)
    homes = ind.holdings_by_type(owners, "nacional", NATIONAL).groupby("periodo")["viviendas"].sum()
    rows["pct_todas"] = rows["viviendas"] / rows["periodo"].map(homes) * 100
    return rows


def _company_year(rows: pd.DataFrame, year: str) -> pd.DataFrame:
    """Los seis tramos de un año, indexados por tramo, en el orden de `R14_BRACKETS`."""
    return rows[rows["periodo"] == year].set_index("tramo").loc[list(ind.R14_BRACKETS)]


def _sit_26_subtitle(rows: pd.DataFrame, years: list[str]) -> str:
    """Viviendas de las personas jurídicas privadas y su %, y las de las que tienen más de 100, en el último año y, si
    hay varios, en el primero."""
    first, last = years[0], years[-1]
    now = _company_year(rows, last)
    top = now.loc[TOP_BRACKET]
    text = (f"En {last}, las personas jurídicas privadas (empresas y otras entidades) tienen "
            f"{number(now['viviendas'].sum())} viviendas, {_share(now['pct_todas'].sum())} de las de uso residencial "
            f"{in_place(COMMON_REGIME)}")
    if first == last:
        return (f"{text}. Las {number(top['titulares'])} que tienen más de 100 viviendas cada una suman "
                f"{number(top['viviendas'])}, {_share(top['pct_todas'])} de todas.")
    then = _company_year(rows, first)
    before = then.loc[TOP_BRACKET]
    return (f"{text}; en {first}, {number(then['viviendas'].sum())} ({_short_share(then['pct_todas'].sum())}). "
            f"Las {number(top['titulares'])} que tienen más de 100 viviendas cada una suman "
            f"{number(top['viviendas'])}, {_share(top['pct_todas'])} de todas; en {first}, "
            f"{number(before['titulares'])} sumaban {number(before['viviendas'])} "
            f"({_short_share(before['pct_todas'])}).")


def _sit_26_figure(rows: pd.DataFrame, years: list[str]) -> go.Figure:
    """Una barra por tramo con las viviendas del último año, en número y en % de todas; si hay varios años, una marca
    con las del primero. Al pasar por encima, también los titulares."""
    first, last = years[0], years[-1]
    now = _company_year(rows, last)
    labels = list(BRACKET_NAMES.values())
    texts = [f"{number(row.viviendas)} ({_short_share(row.pct_todas)})" for row in now.itertuples()]
    fig = bar_figure(labels, now["viviendas"].tolist(), texts, height=SIT_26_ROW * len(labels) + SIT_26_TOP,
                     title=f"Sus viviendas en {last}, según cuántas tiene cada titular", color=VERMILLION,
                     room=LABEL_ROOM)
    fig.update_traces(selector={"type": "bar"}, name=f"En {last}", showlegend=first != last, hoverinfo=None,
                      customdata=[(number(row.viviendas), _short_share(row.pct_todas), number(row.titulares))
                                  for row in now.itertuples()],
                      hovertemplate=f"%{{y}}, en {last}<br>%{{customdata[0]}} viviendas (%{{customdata[1]}} de "
                                    "todas)<br>%{customdata[2]} titulares<extra></extra>")
    if first != last:
        then = _company_year(rows, first)
        fig.add_scatter(x=then["viviendas"].tolist(), y=labels, mode="markers", name=f"En {first}",
                        marker={"symbol": FIRST_MARK, "size": 26, "color": INK, "line": {"color": INK, "width": 2.5}},
                        customdata=[(number(row.viviendas), number(row.titulares)) for row in then.itertuples()],
                        hovertemplate=f"%{{y}}, en {first}<br>%{{customdata[0]}} viviendas<br>"
                                      "%{customdata[1]} titulares<extra></extra>")
        fig.update_layout(showlegend=True, legend={"orientation": "h", "x": 0, "xanchor": "left", "y": 1,
                                                   "yanchor": "bottom", "font": {"size": 13, "color": INK},
                                                   "itemclick": False, "itemdoubleclick": False})
        # La cifra de cada barra va detrás de la barra o de la marca, la que llegue más lejos: así no la tapa la marca.
        ends = [max(a, b) for a, b in zip(now["viviendas"], then["viviendas"])]
        fig.update_traces(selector={"type": "bar"}, text=None, texttemplate=None)
        for label, end, text in zip(labels, ends, texts):
            fig.add_annotation(x=end, y=label, xanchor="left", xshift=8, text=text, showarrow=False,
                               font={"family": FONT, "size": 12, "color": INK})
        fig.update_xaxes(range=[0, max(ends) * (1 + LABEL_ROOM)])
    return fig


def _sit_26_table(rows: pd.DataFrame, years: list[str]) -> tuple[pd.DataFrame, dict]:
    """Titulares, viviendas y % de todas de cada tramo y del total, por año, del más reciente al primero."""
    table = pd.DataFrame(index=[*BRACKET_NAMES.values(), "Total"])
    formats = {}
    for year in reversed(years):
        part = _company_year(rows, year)
        columns = (f"Titulares en {year}", f"Viviendas en {year}", f"% de todas las viviendas en {year}")
        for column, values, fmt in zip(columns, (part["titulares"], part["viviendas"], part["pct_todas"]),
                                       (formatter(0), formatter(0), formatter(1, "%"))):
            table[column] = [*values.astype(float), float(values.sum())]
            formats[column] = fmt
    return table.rename_axis("Viviendas de cada titular").reset_index(), formats


def _sit_26_warnings(years: list[str]) -> tuple[str, ...]:
    marks = (f" La marca negra de cada barra da las de {years[0]}. Son fotos de primeros de octubre: un cambio no dice "
             "si las viviendas se vendieron, cambiaron de uso o de titular fiscal." if len(years) > 1 else "")
    return (
        "Empresas y otras entidades privadas: las personas jurídicas privadas del Catastro, según el NIF del titular. "
        "La estadística no separa los fondos de inversión ni las SOCIMI, y un grupo que reparta sus viviendas entre "
        "varias sociedades cuenta como varios titulares, cada uno en el tramo de las suyas: el tramo de más de 100 no "
        "dice cuántas viviendas tienen los grandes grupos.",
        "Cada barra suma las viviendas de los titulares de su tramo, y su % es sobre todas las viviendas de uso "
        f"residencial, también las de las personas físicas.{marks}",
        "El Catastro cuenta las viviendas que tienen, no las que compran. Sin el País Vasco ni Navarra, que tienen "
        "catastro propio.",
    )


def sit_26() -> Chart:
    """Viviendas de las personas jurídicas privadas de España (sin el País Vasco ni Navarra), según cuántas tiene cada
    titular (los seis tramos del Catastro), en el último año de R14 y en el primero, con su % de todas las viviendas
    de uso residencial (T17a)."""
    years = sit_24_years()
    rows = _companies()
    table, formats = _sit_26_table(rows, years)
    return Chart(
        chart_id="SIT-26",
        subtitle=_sit_26_subtitle(rows, years),
        figures=(_sit_26_figure(rows, years),),
        table=table,
        note=loaders.source_note("R14", treated=True, links=True, tables={"R14": tables_of(_rows())}),
        warnings=_sit_26_warnings(years),
        formats=formats,
    )


# --- SIT-27: % de las viviendas de cada provincia que tienen las personas jurídicas privadas ------

def _provinces() -> pd.DataFrame:
    """Provincias de R14 en cada año (`indicadores.holder_share_by_place`), con su nombre para leer."""
    rows = ind.holder_share_by_place(_owners(), "provincia")
    return rows.assign(nombre=rows["territorio"].map(display_name))


def _spain_share(year: str) -> float:
    """% de las viviendas de uso residencial de España que tienen las personas jurídicas privadas en un año."""
    types = ind.holdings_by_type(_owners(), "nacional", NATIONAL)
    row = types[(types["periodo"] == year) & (types["tipo_titular"] == ind.R14_COMPANIES)]
    return float(row["pct_viviendas"].item())


def _ranked(year: str) -> pd.DataFrame:
    """Las provincias de un año con su puesto (1 = el % más alto)."""
    rows = _provinces()
    rows = rows[rows["periodo"] == year].copy()
    rows["puesto"] = ind.ranks(rows["pct_viviendas"])
    return rows


def _sit_27_subtitle(years: list[str]) -> str:
    """El % de España, las provincias de los extremos, cuántas pasan de España y, con varios años, en cuántas sube o
    baja (con un decimal, como se lee)."""
    first, year = years[0], years[-1]
    rows = _ranked(year)
    spain = _spain_share(year)
    low = rows.loc[rows["pct_viviendas"].idxmin()]
    high = rows.loc[rows["pct_viviendas"].idxmax()]
    above = int((rows["pct_viviendas"].round(1) > round(spain, 1)).sum())
    text = (f"En {year}, las personas jurídicas privadas (empresas y otras entidades) tienen {_share(spain)} de las "
            f"viviendas de uso residencial {in_place(COMMON_REGIME)}. Por provincia, va del "
            f"{percent(low['pct_viviendas'])} {in_place(low['nombre'])} al {percent(high['pct_viviendas'])} "
            f"{in_place(high['nombre'])}, y pasa de la cifra de España en {number(above)} de las "
            f"{number(len(rows))} provincias con dato.")
    if first == year:
        return text
    change = _changes(years)
    return (f"{text} De {first} a {year}, ese % "
            f"{how_many(int((change > 0).sum()), int((change < 0).sum()), len(change))}.")


def _changes(years: list[str]) -> pd.Series:
    """Cambio del % de cada provincia del primer año al último, en puntos y con un decimal, por código."""
    rows = _provinces()
    shares = rows.pivot_table(index="codigo", columns="periodo", values="pct_viviendas").round(1)
    return (shares[years[-1]] - shares[years[0]]).round(1).dropna()


def _sit_27_hover(row: pd.Series, ranked: int) -> str:
    return (f"<b>{row['nombre']}</b><br>{percent(row['pct_viviendas'])} de las viviendas de uso residencial<br>"
            f"{number(row['viviendas'])} de {number(row['total'])}<br>"
            f"Puesto {row['puesto']} de {ranked} (1 = el más alto)")


def _sit_27_figures(year: str) -> tuple[go.Figure, go.Figure]:
    rows = _ranked(year)
    rows["texto"] = [_sit_27_hover(row, len(rows)) for _, row in rows.iterrows()]
    data = rows[["codigo", "pct_viviendas", "texto"]].rename(columns={"pct_viviendas": "valor"})
    map_fig = choropleth(province_map(), "provincia", data,
                         colorbar_title=f"% de viviendas de personas jurídicas privadas, {year}", tick_format=",.0f",
                         tick_suffix=" %", height=MAP_HEIGHT)
    return map_fig, ranking_figure(rows, "pct_viviendas", percent, _spain_share(year), SPAIN)


def _sit_27_table(years: list[str]) -> tuple[pd.DataFrame, dict]:
    """España y las provincias del último año, por puesto: viviendas, las de las personas jurídicas privadas, su % y,
    con varios años, el % del primero y el cambio en puntos."""
    first, last = years[0], years[-1]
    rows = _ranked(last)
    types = ind.holdings_by_type(_owners(), "nacional", NATIONAL)
    now = types[types["periodo"] == last]
    spain = {"puesto": pd.NA, "codigo": NATIONAL, "nombre": SPAIN, "total": now["viviendas"].sum(),
             "viviendas": now.loc[now["tipo_titular"] == ind.R14_COMPANIES, "viviendas"].item(),
             "pct_viviendas": _spain_share(last)}
    table = pd.concat([pd.DataFrame([spain]), rows.sort_values(["puesto", "nombre"])], ignore_index=True)
    names = {"puesto": "Puesto", "nombre": "Provincia", "total": f"Viviendas de uso residencial en {last}",
             "viviendas": f"De personas jurídicas privadas en {last}", "pct_viviendas": f"% en {last}"}
    formats = {names["total"]: formatter(0), names["viviendas"]: formatter(0),
               names["pct_viviendas"]: formatter(1, "%")}
    if first != last:
        before = _provinces()
        before = before[before["periodo"] == first].set_index("codigo")["pct_viviendas"]
        table["antes"] = [_spain_share(first), *table["codigo"].iloc[1:].map(before)]
        table["cambio"] = table["pct_viviendas"] - table["antes"]
        names.update({"antes": f"% en {first}", "cambio": "Cambio (puntos)"})
        formats.update({names["antes"]: formatter(1, "%"), names["cambio"]: formatter(1, signed=True)})
    table = table[list(names)].rename(columns=names)
    numbers = [name for key, name in names.items() if key not in ("puesto", "nombre")]
    table[numbers] = table[numbers].astype(float)
    return table, formats


def _sit_27_warnings() -> tuple[str, ...]:
    return (
        "Personas jurídicas privadas: sociedades y otras entidades, según el NIF del titular. La estadística no separa "
        "los fondos de inversión ni las SOCIMI.",
        "El % es el de las viviendas de uso residencial de cada provincia que tienen. Las viviendas de las provincias "
        "suman las de España, y por eso se comparan entre sí; los titulares no, porque quien tiene viviendas en dos "
        "provincias cuenta en las dos.",
        "Una provincia puede esconder diferencias grandes entre municipios y barrios, que la app no muestra.",
        "Sin el País Vasco ni Navarra, que tienen catastro propio (en gris). Canarias aparece desplazada, en su "
        "recuadro. Ceuta y Melilla, como puntos.",
    )


def _sit_27_note(years: list[str]) -> str:
    owners = _owners()
    used = owners[(owners["nivel"].isin(["nacional", "provincia"])) & owners["periodo"].isin({years[0], years[-1]})]
    return loaders.source_note("R14", "G02", treated=True, links=True,
                               tables={"R14": tables_of(used), "G02": {MAP_TABLE}})


def sit_27() -> Chart:
    """% de las viviendas de uso residencial de cada provincia que tienen las personas jurídicas privadas en el último
    año de R14 (mapa y ranking), con España de referencia y, en la tabla, el cambio desde el primer año (T17a)."""
    years = sit_24_years()
    table, formats = _sit_27_table(years)
    return Chart(
        chart_id="SIT-27",
        subtitle=_sit_27_subtitle(years),
        figures=_sit_27_figures(years[-1]),
        table=table,
        note=_sit_27_note(years),
        warnings=_sit_27_warnings(),
        formats=formats,
        columns=(3, 2),
    )
