"""Gráficos de la sección Demanda frente a oferta de la página Causas (T07a; `docs/PLAN-APP.md`, 6.1): CAU-01 a
CAU-03.

Como en `consecuencias.py`: una función por gráfico (`cau_01()` … `cau_03()`) que devuelve un `Chart` con el subtítulo
calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. Los cruces se leen con prudencia: los
textos dicen "va unido a" o "tienden a", no "causa" (regla 9), y la brecha entre hogares nuevos y viviendas terminadas
no es un número de viviendas que faltan (regla 13). Los cálculos están en `src/data/indicadores.py`; las piezas
comunes, en `src/charts/comun.py`.

Desde T15a (revisión exhaustiva del 2026-11-05, E2 y E3), CAU-02 dice cuánto cambia la brecha con otro año de partida
(`start_years()`, que la portada y las conclusiones también usan) y CAU-03 da el margen de su correlación: el intervalo
de confianza del 95 % detrás de la cifra (`margin_text()`) y un aviso con ese intervalo y una prueba de permutación.
"""
from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.charts.comun import (BUILT_NOTE, EPA_PRESS, built_gaps_note, date_of, period_text, points_text, rows_of,
                              tables_of, year_spans)
from src.charts.estilo import (AXIS, BLUE, GRID, INK, LOCALE, MUTED, REFERENCE, SEQUENTIAL, VERMILLION, Chart,
                               display_name, formatter, number, percent, style)
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import MONTH_NAMES

TITLES = {
    "CAU-01": "¿Se terminan tantas viviendas como hogares nuevos se forman?",
    "CAU-02": "¿Cuánto ha crecido la brecha desde 2021?",
    "CAU-03": "¿Suben más los precios donde la brecha es mayor?",
}
YEAR = "%Y"  # el año en la etiqueta del cursor de las series anuales
HOUSEHOLDS, BUILT = ("Aumento de hogares", BLUE), ("Viviendas terminadas", VERMILLION)  # nombre y color
GAP_NAME = "brecha entre hogares nuevos y viviendas terminadas"  # regla 13: nunca "viviendas que faltan"


def _d01_tables(level: str) -> set[str]:
    """Tablas de D01 con el total de hogares de España ("nacional") o de las provincias: las que cita el pie."""
    return tables_of(rows_of(loaders.load_d01(), nivel=level, tamano_hogar=ind.D01_TOTAL))


def _note_tables(o03_rows: pd.DataFrame, level: str) -> dict[str, set[str]]:
    return {"D01": _d01_tables(level), "O03": tables_of(o03_rows)}


def _o03_rows(level: str, periods: list[str]) -> pd.DataFrame:
    return loaders.load_o03().pipe(lambda o03: o03[(o03["nivel"] == level) & o03["periodo"].isin(periods)])


# --- CAU-01: aumento de hogares y viviendas terminadas por año ---------------------------------

CAU_01_FIRST = "2008"
CAU_01_HEIGHT = 420


@st.cache_data(show_spinner=False)
def _growth() -> pd.DataFrame:
    """Aumento de hogares (D02 hasta 2020, D01 desde 2021) y viviendas terminadas (O03) de cada año desde 2008, los
    años con los dos datos."""
    growth = ind.household_growth(loaders.load_d01(), loaders.load_d02(), CAU_01_FIRST)
    annual, _ = ind.built_homes(loaders.load_o03())
    growth["terminadas"] = growth["periodo"].map(annual)
    return growth.dropna(subset=["terminadas"]).reset_index(drop=True)


def _ratio_text(households: float, built: float) -> str:
    """": 2,6 hogares nuevos por cada vivienda terminada"; sin viviendas terminadas, nada."""
    if built <= 0:
        return ""
    ratio = households / built
    noun = "hogar nuevo" if round(ratio, 1) == 1 else "hogares nuevos"
    return f": {number(ratio, 1)} {noun} por cada vivienda terminada"


def _years_text(years: list[str], count: int) -> str:
    """"todos los años", "en ningún año" o "en 7 de 13 años (2008–2011, 2015, 2017, 2020)". Con "en ningún año", el
    verbo va negado ("no superan")."""
    if len(years) == count:
        return "todos los años"
    if not years:
        return "en ningún año"
    return f"en {number(len(years))} de {number(count)} años ({year_spans(years)})"


def _negated(verb: str, years: list[str]) -> str:
    return verb if years else f"no {verb}"


def _cau_01_subtitle(growth: pd.DataFrame) -> str:
    last = growth.iloc[-1]
    text = (f"En {last['periodo']}, los hogares aumentaron en {number(last['hogares'])} y se terminaron "
            f"{number(last['terminadas'])} viviendas{_ratio_text(last['hogares'], last['terminadas'])}.")
    ecp, epa = growth[growth["fuente"] == "D01"], growth[growth["fuente"] == "D02"]
    if len(ecp) > 1:
        more = ecp.loc[ecp["hogares"] > ecp["terminadas"], "periodo"].tolist()
        text += (f" Desde {ecp['periodo'].iloc[0]}, los hogares nuevos {_negated('superan', more)} a las viviendas "
                 f"terminadas {_years_text(more, len(ecp))}.")
    if len(epa) > 1:
        fewer = epa.loc[epa["terminadas"] > epa["hogares"], "periodo"].tolist()
        text += (f" De {epa['periodo'].iloc[0]} a {epa['periodo'].iloc[-1]}, con los hogares de la EPA, "
                 f"{_negated('se terminaron', fewer)} más viviendas que hogares nuevos {_years_text(fewer, len(epa))}.")
    return text


def _switch_line(fig: go.Figure, growth: pd.DataFrame) -> None:
    """La raya del cambio de fuente de los hogares, entre el último año de la EPA y el primero de la ECP."""
    sources = growth["fuente"].tolist()
    if "D02" not in sources or "D01" not in sources:
        return
    first = sources.index("D01")
    before, after = date_of(growth["periodo"].iloc[first - 1]), date_of(growth["periodo"].iloc[first])
    middle = before + (after - before) / 2
    fig.add_shape(type="line", x0=middle, x1=middle, y0=0, y1=1, yref="paper", line={"color": REFERENCE, "width": 1},
                  layer="below")
    fig.add_annotation(x=middle, y=1, yref="paper", yanchor="top", xanchor="right", showarrow=False, xshift=-4,
                       text=f"Hogares: EPA hasta {growth['periodo'].iloc[first - 1]},<br>ECP desde "
                            f"{growth['periodo'].iloc[first]}", font={"size": 12, "color": MUTED}, align="right")


def _cau_01_figure(growth: pd.DataFrame) -> go.Figure:
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=CAU_01_HEIGHT, y_title="Hogares o viviendas al año", y_format=",.0f", hover_period=YEAR)
    x = [date_of(p) for p in growth["periodo"]]
    for column, (name, color) in (("hogares", HOUSEHOLDS), ("terminadas", BUILT)):
        fig.add_bar(x=x, y=growth[column], name=name, marker={"color": color, "line": {"width": 0}},
                    hovertemplate=f"{name}: %{{y:,.0f}}<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.2, bargroupgap=0.05, legend={"traceorder": "normal"})
    _switch_line(fig, growth)
    top = float(growth[["hogares", "terminadas"]].max().max())
    fig.update_yaxes(range=[0, top * 1.08], automargin=True)
    fig.update_xaxes(tickformat=YEAR, showspikes=False, automargin=True)
    return fig


def _epa_since(growth: pd.DataFrame) -> str:
    """La EPA con la base nueva frente a la ECP en los mismos años: el aumento de hogares de cada año desde el segundo
    con la base del Censo 2021, de cuarto a cuarto trimestre, y el de la ECP. Vacío sin dos años."""
    epa = ind.series_of(loaders.load_d02().pipe(lambda d02: d02[d02["nivel"] == "nacional"]),
                        personas_hogar=ind.D02_TOTAL)
    ecp = growth[growth["fuente"] == "D01"].set_index("periodo")["hogares"]
    years = [int(year) for year in ecp.index if int(year) > ind.EPA_NEW_BASE and f"{year}T4" in epa.index
             and f"{int(year) - 1}T4" in epa.index]
    if len(years) < 2:
        return ""
    rises = pd.Series([(epa[f"{y}T4"] - epa[f"{y - 1}T4"]) * ind.D02_UNIT for y in years], index=years)
    same = ecp[[str(y) for y in years]]
    return (f" De {years[0]} a {years[-1]}, con la base nueva, la EPA da aumentos de {number(rises.min())} a "
            f"{number(rises.max())} hogares al año (de cuarto a cuarto trimestre), y la ECP, de {number(same.min())} a "
            f"{number(same.max())}.")


def _cau_01_warnings(growth: pd.DataFrame) -> tuple[str, ...]:
    epa = ind.series_of(loaders.load_d02().pipe(lambda d02: d02[d02["nivel"] == "nacional"]),
                        personas_hogar=ind.D02_TOTAL)
    epa_years = growth.loc[growth["fuente"] == "D02", "periodo"]
    ecp_years = growth.loc[growth["fuente"] == "D01", "periodo"]
    parts = ([f"hasta {epa_years.iloc[-1]}, Encuesta de Población Activa (D02), del cuarto trimestre del año anterior "
              "al del año"] if len(epa_years) else [])
    parts += ([f"desde {ecp_years.iloc[0]}, Estadística Continua de Población (ECP, D01), del 1 de enero al 1 de enero "
               "siguiente"] if len(ecp_years) else [])
    text = f"Aumento de hogares: {'; '.join(parts)}."
    if len(epa_years) and len(ecp_years):
        text += " Son operaciones distintas y no coinciden en nivel (contraste 4)."
    new = ind.EPA_NEW_BASE
    if len(epa_years) and f"{new}T1" in epa.index and f"{new - 1}T4" in epa.index:
        drop = (epa[f"{new - 1}T4"] - epa[f"{new}T1"]) * ind.D02_UNIT
        text += (f" La EPA usa la población del Censo 2021 desde el 1T {new} y mantiene la base anterior hasta "
                 f"{new - 1} ([nota de prensa del INE de 19/04/2024]({EPA_PRESS})): del 4T {new - 1} al 1T {new}, su "
                 f"serie de hogares {'baja' if drop > 0 else 'sube'} en {number(abs(drop))}. Por eso cada año va de "
                 "cuarto a cuarto trimestre y la EPA solo se usa hasta ese cambio.")
        text += _epa_since(growth)
    gaps = built_gaps_note(str(year) for year in growth["periodo"])
    return (text, BUILT_NOTE, gaps) if gaps else (text, BUILT_NOTE)


def _cau_01_table(growth: pd.DataFrame) -> pd.DataFrame:
    table = growth.assign(fuente=growth["fuente"].map({"D01": "ECP (D01)", "D02": "EPA (D02)"}))
    table["razon"] = table["hogares"] / table["terminadas"]
    table = table.iloc[::-1][["periodo", "hogares", "terminadas", "razon", "fuente"]]
    return table.rename(columns={"periodo": "Año", "hogares": "Aumento de hogares",
                                 "terminadas": "Viviendas terminadas", "razon": "Hogares nuevos por vivienda terminada",
                                 "fuente": "Fuente de los hogares"}).reset_index(drop=True)


def cau_01() -> Chart:
    """Aumento de hogares y viviendas terminadas de cada año desde 2008, en barras agrupadas, con la raya del cambio
    de fuente de los hogares (EPA hasta 2020, ECP desde 2021)."""
    growth = _growth()
    table = _cau_01_table(growth)
    years = growth["periodo"].tolist()
    note = loaders.source_note("D01", "D02", "O03", treated=True, links=True,
                               tables=_note_tables(_o03_rows("nacional", years), "nacional"))
    return Chart(
        chart_id="CAU-01",
        subtitle=_cau_01_subtitle(growth),
        figures=(_cau_01_figure(growth),),
        table=table,
        note=note,
        warnings=_cau_01_warnings(growth),
        formats={"Aumento de hogares": formatter(0), "Viviendas terminadas": formatter(0),
                 "Hogares nuevos por vivienda terminada": formatter(2)},
    )


# --- CAU-02: brecha acumulada desde 2021 --------------------------------------------------------

GAP_START = "2021"
BDE_GAP = 750_000  # déficit acumulado 2021–2025 según el Banco de España: "unas 750.000" (Informe Anual 2025, p. 157)
BDE_GAP_YEARS = ("2021", "2025")
BDE_REUSE = (1.2, 60)  # millones de viviendas más en uso residencial de 2021 a 2025 y % (mínimo) que ya existía, p. 153
STEP, TOTAL = BLUE, SEQUENTIAL[-2]  # colores: la brecha de cada año y la acumulada
CAU_02_HEIGHT = 440


@st.cache_data(show_spinner=False)
def _gap() -> pd.DataFrame:
    return ind.housing_gap(loaders.load_d01(), loaders.load_o03(), GAP_START)


def _month_span(end: str) -> str:
    """Los meses de un año en curso que acaban antes de `end` (un día 1): "enero a junio", "enero"."""
    last = int(end[5:7]) - 1
    return MONTH_NAMES[1] if last == 1 else f"{MONTH_NAMES[1]} a {MONTH_NAMES[last]}"


def _day_text(day: str) -> str:
    return period_text(day)  # "1 de julio de 2026"


def start_years() -> pd.Series:
    """La brecha hasta el último 1 de enero con el año completo según el año en que empieza el cálculo
    (`ind.gap_by_start`): la de CAU-02 desde `GAP_START` y, antes, con los hogares de la EPA, como CAU-01 (revisión
    exhaustiva del 2026-11-05, E2). Sin caché: es una suma corta, y así sigue a los cargadores en las pruebas."""
    return ind.gap_by_start(loaders.load_d01(), loaders.load_d02(), loaders.load_o03(), GAP_START)


def start_extremes(totals: pd.Series) -> tuple[str, str] | None:
    """Los años de partida anteriores a `GAP_START` con la brecha más baja y con la más alta; None si no hay dos."""
    earlier = totals[totals.index < GAP_START]
    if len(earlier) < 2:
        return None
    return str(earlier.idxmin()), str(earlier.idxmax())


def start_range(totals: pd.Series, *, first_note: bool = False) -> str:
    """"de −197.504 si el cálculo empezara en 2003 a 1.023.696 si empezara en 2011": de la brecha más baja a la más
    alta según el año de partida, antes de `GAP_START`. Con `first_note`, dice qué año es el primero con datos. Vacío si
    no hay dos años."""
    def named(year: str) -> str:  # "2003, el primer año con datos,"
        return f"{year}, el primer año con datos," if first_note and year == totals.index[0] else year

    extremes = start_extremes(totals)
    if extremes is None:
        return ""
    low, high = extremes
    return (f"de {number(totals[low])} si el cálculo empezara en {named(low)} a {number(totals[high])} si empezara "
            f"en {named(high)}").removesuffix(",")


def _between(first: int, last: int) -> str:
    return f"en {first}" if first == last else f"de {first} a {last}"  # "de 2003 a 2010", "en 2010"


def _start_warning(gap: pd.DataFrame, totals: pd.Series) -> str | None:
    """Cuánto pesa el año de partida (E2): la brecha hasta el último 1 de enero con el año completo, de la más baja a
    la más alta según el año en que empieza el cálculo, y lo que pasó entre los dos años. None sin dos años."""
    extremes = start_extremes(totals)
    if extremes is None:
        return None
    low, high = extremes
    complete = gap[gap["completo"]]
    text = (f"La cifra depende del año de partida. Con los hogares de la EPA para los años anteriores a "
            f"{GAP_START}, como en CAU-01, la brecha hasta el {_day_text(complete['fin'].iloc[-1])} iría "
            f"{start_range(totals, first_note=True)}: ")
    if int(low) < int(high):  # los años de en medio suman lo que va de la más baja a la más alta
        text += (f"{_between(int(low), int(high) - 1)} se terminaron {number(totals[high] - totals[low])} viviendas "
                 "más que hogares nuevos.")
    else:
        text += (f"{_between(int(high), int(low) - 1)} los hogares aumentaron en {number(totals[high] - totals[low])} "
                 "más que las viviendas terminadas.")
    return (f"{text} Por eso la cifra de este gráfico mide lo que pasó de {GAP_START} a "
            f"{complete['periodo'].iloc[-1]}, no todo lo acumulado antes.")


def _gap_labels(gap: pd.DataFrame) -> list[str]:
    """Etiqueta de cada barra en el eje: el año, o el año en curso con sus meses, abreviados para que quepan en el
    móvil ("2026<br>ene.–jun.")."""
    months = LOCALE["es"]["format"]["shortMonths"]

    def label(row: Any) -> str:  # una fila de `itertuples`
        if row.completo:
            return row.periodo
        last = int(row.fin[5:7]) - 2  # el mes anterior al día en que acaba, desde 0
        return f"{row.periodo}<br>{months[0]}." + (f"–{months[last]}." if last else "")
    return [label(row) for row in gap.itertuples()]


def _cau_02_subtitle(gap: pd.DataFrame) -> str:
    last = gap.iloc[-1]
    households, built = gap["hogares"].sum(), gap["terminadas"].sum()
    text = (f"Del {_day_text(gap['inicio'].iloc[0])} al {_day_text(last['fin'])}, los hogares de España aumentaron en "
            f"{number(households)} y se terminaron {number(built)} viviendas: la {GAP_NAME} suma "
            f"{number(last['acumulada'])}.")
    complete = gap[gap["completo"]]
    if not last["completo"] and len(complete):
        text += f" Hasta el {_day_text(complete['fin'].iloc[-1])} sumaba {number(complete['acumulada'].iloc[-1])}."
    if BDE_GAP_YEARS[1] in complete["periodo"].tolist():
        text += (f" El Banco de España calcula unas {number(BDE_GAP)} para {BDE_GAP_YEARS[0]}–{BDE_GAP_YEARS[1]} "
                 "(Informe Anual 2025, p. 157).")
    if len(complete) > 1:
        low, high = complete.loc[complete["brecha"].idxmin()], complete.loc[complete["brecha"].idxmax()]
        text += (f" La brecha de cada año completo va de {number(low['brecha'])} en {low['periodo']} a "
                 f"{number(high['brecha'])} en {high['periodo']}.")
    return text


def _cau_02_figure(gap: pd.DataFrame) -> go.Figure:
    labels = [*_gap_labels(gap), "Total"]
    bases = [*(gap["acumulada"] - gap["brecha"]).tolist(), 0.0]
    steps = [*gap["brecha"].tolist(), float(gap["acumulada"].iloc[-1])]
    partial = [not done for done in gap["completo"]] + [False]
    texts = [f"{'+' if value > 0 else ''}{number(value)}" for value in gap["brecha"]]
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=CAU_02_HEIGHT, y_title="Hogares", y_format=",.0f", legend=False)
    fig.add_bar(  # el año en curso va rayado
        x=labels, y=steps, base=bases, text=[*texts, ""], textposition="outside", cliponaxis=False,
        constraintext="none", textfont={"size": 12, "color": INK},
        marker={"color": [STEP] * len(gap) + [TOTAL], "line": {"width": 0},
                "pattern": {"shape": ["/" if part else "" for part in partial], "fillmode": "replace",
                            "fgcolor": STEP, "bgcolor": "white", "size": 9, "solidity": 0.45}},
        customdata=[*texts, number(steps[-1])], hovertemplate="%{x}: %{customdata}<extra></extra>")
    # La cifra del total va más alta: el último año acaba a su misma altura, y en el móvil las dos chocarían.
    fig.add_annotation(x=labels[-1], y=steps[-1], yanchor="bottom", yshift=18, showarrow=False, text=number(steps[-1]),
                       font={"size": 12, "color": INK})
    for i, level in enumerate(gap["acumulada"]):  # rayas finas de la cima de un año al arranque del siguiente
        fig.add_shape(type="line", x0=i + 0.36, x1=i + 0.64, y0=level, y1=level, xref="x", yref="y",
                      line={"color": AXIS, "width": 1})
    complete = gap[gap["completo"]]
    if BDE_GAP_YEARS[1] in complete["periodo"].tolist():
        fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=BDE_GAP, y1=BDE_GAP, yref="y",
                      line={"color": REFERENCE, "width": 1}, layer="below")
        fig.add_annotation(x=0, xref="paper", y=BDE_GAP, yref="y", xanchor="left", yanchor="top", showarrow=False,
                           text=f"Banco de España, {BDE_GAP_YEARS[0]}–{BDE_GAP_YEARS[1]}:<br>unas {number(BDE_GAP)}",
                           align="left", font={"size": 12, "color": MUTED})
    top = max(float(gap["acumulada"].max()), BDE_GAP)
    fig.update_layout(bargap=0.28, hovermode="closest")
    fig.update_yaxes(range=[0, top * 1.12], automargin=True)
    # Un cuarto de barra más a la izquierda: en el móvil, la cifra del primer año no pisa el eje y.
    fig.update_xaxes(type="category", range=[-0.75, len(labels) - 0.5], showspikes=False, automargin=True,
                     tickfont={"color": INK}, tickangle=0)
    return fig


def _cau_02_warnings(gap: pd.DataFrame, totals: pd.Series | None = None) -> tuple[str, ...]:
    """Los avisos de CAU-02. Con `totals` (`start_years()`), el de cuánto pesa el año de partida va justo detrás del
    supuesto de partida."""
    warnings = [
        "La brecha no es un número de viviendas que faltan. El Banco de España la llama déficit (Informe Anual 2025, "
        "p. 157), y parte de los hogares nuevos ocupa viviendas ya construidas: según el mismo informe, de 2021 a 2025 "
        f"el parque en uso residencial creció en {number(BDE_REUSE[0], 1)} millones de viviendas, y al menos el "
        f"{percent(BDE_REUSE[1], 0)} eran viviendas que ya existían con otros usos (p. 153).",
        f"El cálculo empieza el {_day_text(gap['inicio'].iloc[0])} sin brecha: supone que ese día había tantas "
        "viviendas como hogares que las necesitaban. No descuenta las viviendas terminadas que van a segundas "
        "residencias, a uso turístico o a compradores no residentes, y un dato nacional no mide la tensión de cada "
        "ciudad.",
        "Hogares: Estadística Continua de Población (D01), el día 1 de cada trimestre. " + BUILT_NOTE,
    ]
    by_start = _start_warning(gap, totals) if totals is not None else None
    if by_start:
        warnings.insert(2, by_start)
    gaps = built_gaps_note(str(year) for year in gap["periodo"])
    if gaps:
        warnings.append(gaps)
    last = gap.iloc[-1]
    if not last["completo"]:
        start, end = _day_text(last["inicio"]), _day_text(last["fin"])
        if start.endswith(end[-4:]):
            start = start.removesuffix(f" de {end[-4:]}")  # "del 1 de enero al 1 de julio de 2026"
        warnings.append(f"El último tramo, {last['periodo']}, va del {start} al {end} en los hogares y de "
                        f"{_month_span(last['fin'])} en las viviendas terminadas: no es un año completo (barra "
                        "rayada).")
    return tuple(warnings)


def _cau_02_table(gap: pd.DataFrame) -> pd.DataFrame:
    table = gap.assign(periodo=[f"{row.periodo} ({_month_span(row.fin)})" if not row.completo else row.periodo
                                for row in gap.itertuples()])
    table = table.iloc[::-1][["periodo", "hogares", "terminadas", "brecha", "acumulada"]]
    return table.rename(columns={"periodo": "Año", "hogares": "Aumento de hogares",
                                 "terminadas": "Viviendas terminadas", "brecha": "Brecha",
                                 "acumulada": "Brecha acumulada"}).reset_index(drop=True)


def cau_02() -> Chart:
    """Brecha entre hogares nuevos y viviendas terminadas desde el 1 de enero de 2021, en cascada por año y con el
    total acumulado; referencia del Banco de España para 2021–2025 (contraste 3) y un aviso con lo que daría otro año
    de partida (E2)."""
    gap = _gap()
    if gap.empty:
        raise ValueError("CAU-02 sin años con hogares y viviendas terminadas")
    totals = start_years()  # el aviso del año de partida usa también los hogares de la EPA (D02) y años anteriores
    years = sorted({*(str(year) for year in gap["periodo"]), *totals.index})
    o03_rows = loaders.load_o03().pipe(lambda o03: o03[(o03["nivel"] == "nacional")
                                                       & o03["periodo"].str[:4].isin(years)])
    return Chart(
        chart_id="CAU-02",
        subtitle=_cau_02_subtitle(gap),
        figures=(_cau_02_figure(gap),),
        table=_cau_02_table(gap),
        note=loaders.source_note("D01", "D02", "O03", treated=True, links=True,
                                 tables=_note_tables(o03_rows, "nacional")),
        warnings=_cau_02_warnings(gap, totals),
        formats={column: formatter(0) for column in ("Aumento de hogares", "Viviendas terminadas", "Brecha",
                                                     "Brecha acumulada")},
    )


# --- CAU-03: brecha y valor tasado por provincia ------------------------------------------------

PROVINCE_YEARS = ("2021", "2025")  # la brecha y la variación del valor tasado van de 2021 a 2025
CAU_03_HEIGHT = 480
PER = 10  # la pendiente se lee por cada 10 hogares de brecha por cada 1.000
# Lectura de |r| (convención de Cohen, 1988): por debajo de cada límite, la palabra.
STRENGTH = ((0.1, "casi nula"), (0.3, "débil"), (0.5, "moderada"), (float("inf"), "fuerte"))


@st.cache_data(show_spinner=False)
def _provinces() -> pd.DataFrame:
    table = ind.provincial_gap(loaders.load_d01(), loaders.load_o03(), loaders.load_p03(), *PROVINCE_YEARS)
    table["nombre"] = table["territorio"].map(display_name)
    return table


def _shown(table: pd.DataFrame) -> pd.DataFrame:
    return table.dropna(subset=["brecha_1000", "variacion"])


def _strength(r: float) -> str:
    return next(word for limit, word in STRENGTH if abs(r) < limit)


def margin_text(fit: ind.Fit) -> str:
    """", con un intervalo de confianza del 95 % de 0,19 a 0,64": el margen de la correlación, que va detrás de la
    cifra (revisión exhaustiva del 2026-11-05, E3). Vacío con tres provincias o menos, que no tienen intervalo."""
    interval = ind.correlation_interval(fit.r, fit.n)
    if interval is None:
        return ""
    return (f", con un intervalo de confianza del {percent(ind.CONFIDENCE * 100, 0)} de {number(interval[0], 2)} a "
            f"{number(interval[1], 2)}")


def p_text(p: float) -> str:
    """"p = 0,001", o "p < 0,001" si con tres decimales sería cero."""
    return f"p < {number(0.001, 3)}" if number(p, 3) == number(0, 3) else f"p = {number(p, 3)}"


def by_chance(p: float) -> bool:
    """Si la correlación podría ser casualidad: p de 0,05 o más (el umbral habitual) con los tres decimales que da el
    texto, para que la frase no contradiga a la cifra."""
    return round(p, 3) >= 0.05


def _interval_reading(low: float, high: float) -> str:
    """Qué dice el intervalo con las palabras de `STRENGTH`: "la correlación podría ir de débil a fuerte"."""
    if low <= 0 <= high:
        return "el intervalo incluye el cero, así que la correlación podría ser nula"
    near, far = sorted((low, high), key=abs)
    if _strength(near) == _strength(far):
        return f"la correlación sería {_strength(near)} en todo el intervalo"
    return f"la correlación podría ir de {_strength(near)} a {_strength(far)}"


def _margin_warning(fit: ind.Fit, p: float) -> str:
    """El margen de la correlación (E3): de dónde sale el intervalo y la prueba de permutación, con su lectura."""
    text = f"Margen de la correlación (de Pearson, con {number(fit.n)} provincias)."
    interval = ind.correlation_interval(fit.r, fit.n)
    if interval is not None:
        text += (f" El intervalo de confianza del {percent(ind.CONFIDENCE * 100, 0)} sale de la transformación de "
                 f"Fisher: {_interval_reading(*interval)}.")
    share = (f"en el {percent(p * 100, 1)}" if number(p * 100, 1) != number(0, 1)
             else f"en menos del {percent(0.1, 1)}")
    verdict = "podría ser casualidad" if by_chance(p) else "difícilmente es casualidad"
    assumption = "Las dos cuentas suponen" if interval is not None else "La prueba supone"
    return (f"{text} Una prueba de permutación reparte al azar {number(ind.PERMUTATIONS)} veces la variación del valor "
            f"tasado entre las provincias: una correlación tan lejos de cero como la de los datos sale {share} de los "
            f"repartos ({p_text(p)}), así que {verdict}. {assumption} provincias independientes entre sí.")


def _change_range(low: pd.Series, high: pd.Series) -> str:
    """"subió de un 6,5 % en Ciudad Real a un 47,4 % en Málaga"; con bajadas, "varió del −2,0 % en A al +47,4 % en
    B"."""
    if round(low["variacion"], 1) > 0:
        return (f"subió de un {percent(low['variacion'])} en {low['nombre']} a un {percent(high['variacion'])} en "
                f"{high['nombre']}")
    return (f"varió del {percent(low['variacion'], signed=True)} en {low['nombre']} al "
            f"{percent(high['variacion'], signed=True)} en {high['nombre']}")


def _cau_03_subtitle(table: pd.DataFrame, fit: ind.Fit) -> str:
    shown = _shown(table)
    if fit.r >= 0.1:
        lead = f"las que tuvieron más {GAP_NAME} tienden a tener subidas mayores del valor tasado"
    elif fit.r <= -0.1:
        lead = f"las que tuvieron más {GAP_NAME} tienden a tener subidas menores del valor tasado"
    else:
        lead = f"la subida del valor tasado apenas va unida a la {GAP_NAME}"
    first, last = PROVINCE_YEARS
    narrow, wide = shown.loc[shown["brecha_1000"].idxmin()], shown.loc[shown["brecha_1000"].idxmax()]
    low, high = shown.loc[shown["variacion"].idxmin()], shown.loc[shown["variacion"].idxmax()]
    return (f"De {first} a {last}, en las {number(fit.n)} provincias con datos, {lead}: la correlación es "
            f"{_strength(fit.r)} ({number(fit.r, 2)}){margin_text(fit)}, y la recta de ajuste da "
            f"{points_text(PER * fit.slope)} de "
            f"subida por cada {PER} hogares más de brecha por cada 1.000. La brecha va de "
            f"{number(narrow['brecha_1000'], 1)} hogares por cada 1.000 en {narrow['nombre']} a "
            f"{number(wide['brecha_1000'], 1)} en {wide['nombre']}, y el valor tasado {_change_range(low, high)}.")


def _labelled(shown: pd.DataFrame) -> list[tuple[str, str]]:
    """Provincias con su nombre en el gráfico y dónde va: los extremos de cada eje y las dos con más hogares."""
    picks = {shown["variacion"].idxmax(): "top center", shown["variacion"].idxmin(): "bottom center",
             shown["brecha_1000"].idxmax(): "top center", shown["brecha_1000"].idxmin(): "top center"}
    for index in shown["hogares"].nlargest(2).index:
        picks.setdefault(index, "top center")
    return [(index, position) for index, position in picks.items()]


def _cau_03_figure(table: pd.DataFrame, fit: ind.Fit) -> go.Figure:
    shown = _shown(table)
    first, last = PROVINCE_YEARS
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=CAU_03_HEIGHT, y_title=f"Variación del valor tasado, {first}–{last} (%)", y_format=",.0f")
    hover = [f"<b>{row.nombre}</b><br>Brecha: {number(row.brecha_1000, 1)} hogares por cada 1.000<br>Valor tasado: "
             f"{percent(row.variacion, signed=True)} ({number(row.valor_inicio)} → {number(row.valor_fin)} €/m²)"
             for row in shown.itertuples()]
    xs = [float(shown["brecha_1000"].min()), float(shown["brecha_1000"].max())]
    fig.add_scatter(x=shown["brecha_1000"], y=shown["variacion"], mode="markers", text=hover, name="Provincias",
                    hovertemplate="%{text}<extra></extra>",
                    marker={"color": BLUE, "size": 9, "opacity": 0.85, "line": {"color": "white", "width": 1}})
    fig.add_scatter(x=xs, y=[fit.intercept + fit.slope * x for x in xs], mode="lines", hoverinfo="skip",
                    line={"color": REFERENCE, "width": 1.5}, name=f"Recta de ajuste (r = {number(fit.r, 2)})")
    for index, position in _labelled(shown):
        row = shown.loc[index]
        fig.add_annotation(x=row["brecha_1000"], y=row["variacion"], text=row["nombre"], showarrow=False,
                           yshift=11 if position.startswith("top") else -11,
                           yanchor="bottom" if position.startswith("top") else "top",
                           font={"size": 12, "color": INK})
    if xs[0] < 0 < xs[1]:
        fig.add_vline(x=0, line={"color": AXIS, "width": 1}, layer="below")
    fig.update_layout(hovermode="closest", legend={"traceorder": "normal"})
    fig.update_xaxes(title={"text": f"Brecha {first}–{last} por cada 1.000 hogares de {first}",
                            "font": {"size": 12, "color": MUTED}}, showgrid=True, gridcolor=GRID, zeroline=False,
                     showspikes=False, automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _missing_reason(row: pd.Series) -> str:
    """Por qué una provincia no sale, con todos sus motivos: le faltan los hogares de un 1 de enero (D01), las
    viviendas terminadas de algún año (y si es por O01 o por O02) o trimestres del valor tasado de un año (P03)."""
    first, last = PROVINCE_YEARS
    code, reasons = row["codigo"], []
    households = rows_of(loaders.load_d01(), nivel="provincia", codigo=code, tamano_hogar=ind.D01_TOTAL)
    lacking = [year for year in (first, str(int(last) + 1)) if f"{year}{ind.JANUARY}" not in set(households["periodo"])]
    if lacking:
        reasons.append(f"el INE no da sus hogares del 1 de enero de {loaders.spanish_list(lacking)}")
    years = [str(year) for year in range(int(first), int(last) + 1)]
    built = rows_of(loaders.load_o03(), nivel="provincia", codigo=code)
    gaps = [year for year in years if year not in set(built["periodo"])]
    if gaps:
        o02 = rows_of(loaders.load_o02(), nivel="provincia", codigo=code, calificacion="Definitiva")
        parts = ("las calificaciones definitivas de vivienda protegida" if any(y not in set(o02["periodo"])
                                                                               for y in gaps)
                 else "las viviendas libres terminadas")
        reasons.append(f"el MIVAU no da {parts} de {loaders.spanish_list(gaps)}")
    short = [year for column, year in (("valor_inicio", first), ("valor_fin", last)) if pd.isna(row[column])]
    if short:
        reasons.append(f"le faltan trimestres del valor tasado de {loaders.spanish_list(short)}")
    return loaders.spanish_list(reasons)


def _cau_03_warnings(table: pd.DataFrame, margin: str | None = None) -> tuple[str, ...]:
    """Los avisos de CAU-03. `margin` (`_margin_warning()`) va detrás del primero, el de la causa."""
    first, last = PROVINCE_YEARS
    warnings = [
        "Es una asociación entre provincias, no prueba una causa: los precios y la construcción pueden influirse entre "
        "sí, y otras diferencias entre provincias pueden ir unidas a las dos.",
        *([margin] if margin else []),
        f"Brecha por cada 1.000 hogares: aumento de hogares del 1 de enero de {first} al 1 de enero de "
        f"{int(last) + 1} (D01) menos viviendas terminadas de {first} a {last} (O03), entre los hogares del 1 de enero "
        f"de {first}. Las viviendas terminadas en una provincia no sirven siempre a sus hogares nuevos: también van a "
        "segundas residencias, a uso turístico o a compradores de fuera.",
        f"Valor tasado de la vivienda libre (P03): media de las tasaciones, no precio de compraventa. La variación "
        f"compara la media de los cuatro trimestres de {first} con la de {last}.",
    ]
    missing = table[table[["brecha_1000", "variacion"]].isna().any(axis=1)]
    if len(missing):
        reasons: dict[str, list[str]] = {}
        for _, row in missing.iterrows():
            reasons.setdefault(_missing_reason(row), []).append(row["nombre"])
        parts = [f"{loaders.spanish_list(names)} ({reason})" for reason, names in reasons.items()]
        warnings.append(f"No sale{'n' if len(missing) > 1 else ''} en el gráfico: {'; '.join(parts)}.")
    return tuple(warnings)


def _cau_03_table(table: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    first, last = PROVINCE_YEARS
    columns = {"nombre": "Provincia", "hogares": f"Hogares (1 de enero de {first})", "aumento": "Aumento de hogares",
               "terminadas": "Viviendas terminadas", "brecha": "Brecha", "brecha_1000": "Brecha por cada 1.000 hogares",
               "valor_inicio": f"Valor tasado {first} (€/m²)", "valor_fin": f"Valor tasado {last} (€/m²)",
               "variacion": "Variación del valor tasado (%)"}
    ordered = table.sort_values(["brecha_1000", "nombre"], ascending=[False, True], na_position="last")
    listing = ordered[list(columns)].rename(columns=columns).reset_index(drop=True)
    formats = {name: formatter(0) for name in list(columns.values())[1:]}
    formats.update({columns["brecha_1000"]: formatter(1), columns["variacion"]: formatter(1),
                    columns["valor_inicio"]: formatter(1), columns["valor_fin"]: formatter(1)})
    return listing, formats


def _cau_03_note() -> str:
    first, last = PROVINCE_YEARS
    years = [str(year) for year in range(int(first), int(last) + 1)]
    o03_rows = _o03_rows("provincia", years)
    p03 = loaders.load_p03()
    p03_rows = p03[(p03["nivel"] == "provincia") & (p03["regimen"] == ind.P03_FREE)
                   & (p03["antiguedad"] == ind.P03_ALL_AGES) & p03["periodo"].str[:4].isin([first, last])]
    return loaders.source_note("D01", "O03", "P03", treated=True, links=True,
                               tables={**_note_tables(o03_rows, "provincia"), "P03": tables_of(p03_rows)})


def cau_03() -> Chart:
    """Dispersión por provincia: brecha de 2021 a 2025 por cada 1.000 hogares de 2021 (D01 y O03) frente a la
    variación del valor tasado de la vivienda libre de 2021 a 2025 (P03), con la recta de ajuste y su correlación, su
    intervalo de confianza del 95 % y el p de una prueba de permutación (E3)."""
    table = _provinces()
    fit = ind.linear_fit(table["brecha_1000"], table["variacion"])
    p = ind.permutation_p_value(table["brecha_1000"], table["variacion"])  # los mismos pares que la recta
    listing, formats = _cau_03_table(table)
    return Chart(
        chart_id="CAU-03",
        subtitle=_cau_03_subtitle(table, fit),
        figures=(_cau_03_figure(table, fit),),
        table=listing,
        note=_cau_03_note(),
        warnings=_cau_03_warnings(table, _margin_warning(fit, p)),
        formats=formats,
    )
