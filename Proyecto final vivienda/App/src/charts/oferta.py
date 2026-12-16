"""Gráficos de la sección Oferta de la página Causas (T07b; `docs/PLAN-APP.md`, 6.3): CAU-07 a CAU-13.

Como en `demanda.py`: una función por gráfico (`cau_07()` … `cau_13()`) que devuelve un `Chart` con el subtítulo
calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. Muestran cuánto se construye, qué
anticipan los visados, el parque de viviendas frente a los hogares, las viviendas que no son residencia habitual, los
costes de construir, los certificados de fin de obra y la vivienda social en alquiler. Coinciden en el tiempo con la
subida del precio; los textos no dicen que la causen (regla 9). Los cálculos están en `src/data/indicadores.py`; las
piezas comunes, en `src/charts/comun.py`.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.charts.comun import (BUILT_NOTE, EPA_PRESS, MAP_HEIGHT, MAP_TABLE, PANEL_TOP, SPAIN, above_below,
                              bar_figure, built_gaps_note, date_of, date_range, epa_drop, fit_x, line_figure, more_less,
                              newest_first, panel_layout, period_text, province_map, ranking_figure, rows_of,
                              spanish_periods, tables_of, versus_peak)
from src.charts.estilo import (AXIS, BLUE, CONTEXT, GREEN, INK, MONTH, ORANGE, QUARTER, REFERENCE, VERMILLION, Chart,
                               EndLabel, choropleth, display_name, end_labels, euros, formatter, in_place, line,
                               marker, number, padded_range, percent, reference_line, style)
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import frequency

TITLES = {
    "CAU-07": "¿Cuánto se construye?",
    "CAU-08": "¿Qué anticipan los visados?",
    "CAU-09": "¿Hay viviendas para tantos hogares?",
    "CAU-10": "¿Cuántas viviendas no son residencia habitual?",
    "CAU-11": "¿Cuesta más construir?",
    "CAU-12": "¿Qué dicen los certificados de fin de obra?",
    "CAU-13": "¿Cuánta vivienda social en alquiler hay?",
}
YEAR = "%Y"  # el año en la etiqueta del cursor de las series anuales
YEAR_BAR = pd.Timedelta(days=292).total_seconds() * 1000  # ancho de una barra anual en el eje de fechas (ms)
BUILT_NAME, BUILT_COLOR = "Viviendas terminadas", VERMILLION  # O03, con el nombre y el color de CAU-01


def _sorted(table: pd.DataFrame) -> pd.DataFrame:
    """Tabla indexada por periodo, del primero al último."""
    return table.loc[sorted(table.index, key=ind.period_number)]


def _record_text(values: pd.Series) -> str:
    """", la cifra más alta desde mayo de 2009": el último dato frente a los anteriores de la serie, si no se veía
    desde hace más de un año (o nunca). Vacío si un dato igual o más extremo es de hace un año o menos."""
    last = ind.last_point(values)
    lag = ind.LAGS[frequency(last.period)]
    for highest, word in ((True, "alta"), (False, "baja")):
        since = ind.record_since(values, highest=highest)
        if since is None:
            first = min(values.dropna().index, key=ind.period_number)
            return f", la cifra más {word} de la serie, que empieza en {period_text(first)}"
        if ind.period_number(last.period) - ind.period_number(since) > lag:
            return f", la cifra más {word} desde {period_text(since)}"
    return ""


# --- CAU-07: viviendas iniciadas y terminadas ---------------------------------------------------

BDE_BUILT, BDE_BUILT_YEAR = 92_000, "2025"  # viviendas terminadas en 2025 según el Banco de España (IA 2025, p. 133)
BDE_BUILT_CHANGE = -9  # su variación frente al año anterior, en % (IA 2025, p. 133)
BDE_ROUNDING = 1_000  # el Banco de España da la cifra redondeada a miles
BDE_DATA_CLOSE = "2026-06-01"  # cierre de datos del Informe Anual 2025 del Banco de España
LINES_FROM = "2015M01"  # las sumas de 12 meses se dibujan desde aquí; la tabla da todas
CAU_07_LINES = {  # columna de `construction`: nombre, nombre corto de la etiqueta final y color
    "libres_iniciadas": ("Viviendas libres iniciadas", "Libres iniciadas", BLUE),
    "libres_terminadas": ("Viviendas libres terminadas", "Libres terminadas", ORANGE),
    "protegidas": ("Viviendas protegidas terminadas (calificaciones definitivas)", "Protegidas", GREEN),
}
CAU_07_COLUMNS = {"terminadas": "Viviendas terminadas", "libres_terminadas": "Libres terminadas",
                  "protegidas": "Protegidas terminadas (calificaciones definitivas)",
                  "libres_iniciadas": "Libres iniciadas"}
CAU_07_HEIGHT, CAU_07_GAP, CAU_07_RIGHT = 700, 0.16, 160
O02_ESTIMATED = "2003-2005: datos estimados"  # nota de la tabla 31306000 del MIVAU (calificaciones definitivas)


@st.cache_data(show_spinner=False)
def _construction() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Viviendas terminadas, libres terminadas, protegidas e iniciadas de España: años y sumas de 12 meses."""
    return ind.construction(loaders.load_o01(), loaders.load_o02(), loaders.load_o03())


def _cau_07_panels(months: pd.DataFrame) -> tuple[str, str]:
    first = months.loc[months["periodo"].map(ind.period_number) >= ind.period_number(LINES_FROM), "periodo"].iloc[0]
    return "Viviendas terminadas cada año", f"Suma de 12 meses, desde {period_text(first)}"


def _recent(months: pd.DataFrame) -> pd.DataFrame:
    """Las sumas de 12 meses que dibuja el gráfico: desde `LINES_FROM` y solo los meses con las cuatro."""
    return months[months["periodo"].map(ind.period_number) >= ind.period_number(LINES_FROM)].dropna()


def _cau_07_subtitle(years: pd.DataFrame, months: pd.DataFrame) -> str:
    """Con el último año y el último mes que tienen las cuatro series (si una se adelanta, se espera a las demás)."""
    table = years.dropna().set_index("periodo")
    year = table.index[-1]
    row = table.loc[year]
    text = (f"En {year} se terminaron {number(row['terminadas'])} viviendas: {number(row['libres_terminadas'])} libres "
            f"y {number(row['protegidas'])} protegidas")
    comparisons = []
    previous = str(int(year) - 1)
    if previous in table.index:
        comparisons.append(f"{more_less(ind.change(row['terminadas'], table.loc[previous, 'terminadas']))} en "
                           f"{previous}")
    peak = table["terminadas"].idxmax()
    if peak != year:
        comparisons.append(f"{more_less(ind.change(row['terminadas'], table.loc[peak, 'terminadas']))} en {peak}, "
                           f"el año con más ({number(table.loc[peak, 'terminadas'])})")
    text += (", " + " y ".join(comparisons) if comparisons else "") + "."
    sums = months.dropna().set_index("periodo")
    last = sums.index[-1]
    started = sums["libres_iniciadas"]
    if last == f"{year}M12":  # la suma de diciembre es el año de la frase anterior
        return text + f" Ese año se iniciaron {number(started[last])} viviendas libres{_record_text(started)}."
    built = sums.loc[last]
    return text + (f" En los 12 meses hasta {period_text(last)} se iniciaron {number(started[last])} viviendas "
                   f"libres{_record_text(started)}, y se terminaron {number(built['terminadas'])}: "
                   f"{number(built['libres_terminadas'])} libres y {number(built['protegidas'])} protegidas.")


def _bank_mark(fig: go.Figure, years: pd.DataFrame) -> None:
    """La cifra del Banco de España para su año (contraste 2): un punto sobre la barra, con su texto."""
    if BDE_BUILT_YEAR not in years["periodo"].tolist():
        return
    x = date_of(BDE_BUILT_YEAR)
    marker(fig, x, BDE_BUILT, color=INK, size=8, row=1, col=1)
    fig.add_annotation(x=x, y=BDE_BUILT, text=f"Banco de España,<br>{BDE_BUILT_YEAR}: {number(BDE_BUILT)}",
                       showarrow=True, arrowhead=0, arrowwidth=1, arrowcolor=AXIS, ax=16, ay=-44, axref="pixel",
                       ayref="pixel", xanchor="left", yanchor="bottom", align="left", standoff=6,
                       font={"size": 12, "color": INK}, row=1, col=1)  # en el margen derecho: no tapa las barras


def _cau_07_figure(years: pd.DataFrame, months: pd.DataFrame) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, vertical_spacing=CAU_07_GAP, subplot_titles=_cau_07_panels(months))
    plot_height = panel_layout(fig, CAU_07_HEIGHT, legend=False)
    fig.update_layout(margin={"t": 40, "r": CAU_07_RIGHT})
    panel_height = (plot_height + PANEL_TOP - 40) * (1 - CAU_07_GAP) / 2
    # Panel 1: las viviendas terminadas de cada año (O03), desde 1991, y la cifra del Banco de España.
    x = [date_of(year) for year in years["periodo"]]
    fig.add_bar(x=x, y=years["terminadas"], name=BUILT_NAME, width=YEAR_BAR,
                marker={"color": BUILT_COLOR, "line": {"width": 0}},
                hovertemplate=f"{BUILT_NAME}: %{{y:,.0f}}<extra></extra>", row=1, col=1)
    _bank_mark(fig, years)
    fig.update_yaxes(range=[0, float(years["terminadas"].max()) * 1.08], title_text="Viviendas al año",
                     tickformat=",.0f", row=1, col=1)
    fig.update_xaxes(range=date_range(x[0], x[-1], before=0.02, after=0.02), hoverformat=YEAR, showspikes=False,
                     row=1, col=1)
    # Panel 2: sumas de 12 meses desde 2015 de las libres iniciadas y terminadas y de las protegidas terminadas.
    recent = _recent(months)
    days = [date_of(p) for p in recent["periodo"]]
    labels = []
    for column, (name, short, color) in CAU_07_LINES.items():
        line(fig, days, recent[column], name=name, color=color, value_format="%{y:,.0f}", legend=False, row=2, col=1)
        labels.append(EndLabel(days[-1], recent[column].iloc[-1], f"{short}: {number(recent[column].iloc[-1])}",
                               color))
    y_range = padded_range(recent[list(CAU_07_LINES)].stack(), include=[0], low=0, high=0.1)
    end_labels(fig, labels, y_range=y_range, plot_height=panel_height, row=2, col=1)
    fig.update_yaxes(range=list(y_range), title_text="Viviendas en 12 meses", tickformat=",.0f", row=2, col=1)
    fig.update_xaxes(range=date_range(days[0], days[-1]), hoverformat=MONTH, row=2, col=1)
    fig.update_yaxes(automargin=True)
    fig.update_xaxes(automargin=True)
    return fig


def _bank_text(built: pd.Series) -> str:
    """Las viviendas terminadas del Banco de España frente a las del MIVAU (contraste 2), cada una con su variación.
    Si la diferencia no pasa del redondeo del Banco de España (miles), coinciden."""
    mivau = built[BDE_BUILT_YEAR]
    previous = str(int(BDE_BUILT_YEAR) - 1)
    change = f" ({percent(ind.change(mivau, built[previous]), signed=True)})" if previous in built.index else ""
    text = (f"El Banco de España da {number(BDE_BUILT)} viviendas terminadas en {BDE_BUILT_YEAR} "
            f"({percent(BDE_BUILT_CHANGE, 0, signed=True)} frente a {previous}; Informe Anual 2025, p. 133, con cierre "
            f"de datos el {period_text(BDE_DATA_CLOSE)}), y el MIVAU, {number(mivau)}{change}")
    gap = mivau - BDE_BUILT
    if abs(gap) <= BDE_ROUNDING / 2:
        return text + ": coinciden al redondear a miles, como hace el Banco de España (contraste 2)."
    return (text + f", {number(abs(gap))} {'más' if gap > 0 else 'menos'}: no coinciden, y la causa de la diferencia "
            "no está verificada (contraste 2).")


def _cau_07_warnings(years: pd.DataFrame, months: pd.DataFrame) -> tuple[str, ...]:
    warnings = []
    built = years.set_index("periodo")["terminadas"].dropna()
    if BDE_BUILT_YEAR in built.index:
        warnings.append(_bank_text(built))
    first = months["periodo"].iloc[0]
    warnings += [
        BUILT_NOTE + " Las iniciadas son solo de vivienda libre (O01).",
        f"Las líneas suman los 12 meses que acaban en cada mes (la de diciembre es el año) y van desde "
        f"{period_text(_recent(months)['periodo'].iloc[0])}, para que se vean los cambios recientes; la tabla da todas "
        f"las sumas desde {period_text(first)} y, antes, los años de las tablas anuales.",
    ]
    gaps = built_gaps_note(years["periodo"], months=True)
    if gaps:
        warnings.append(gaps)
    warnings.append(f"La tabla anual de calificaciones definitivas del MIVAU (31306000) avisa: «{O02_ESTIMATED}».")
    return tuple(warnings)


def _cau_07_table(years: pd.DataFrame, months: pd.DataFrame) -> pd.DataFrame:
    """Sumas de 12 meses de cada mes desde la primera y, antes, cada año en la fila de su diciembre: la suma de 12
    meses que acaba en diciembre es el año."""
    first = ind.period_number(months["periodo"].iloc[0])
    earlier = years[[ind.period_number(f"{year}M12") < first for year in years["periodo"]]]
    rows = pd.concat([earlier.assign(periodo=earlier["periodo"] + "M12"), months], ignore_index=True)
    table = rows[["periodo", *CAU_07_COLUMNS]].rename(columns=CAU_07_COLUMNS)
    return spanish_periods(newest_first(table), label="12 meses hasta")


def _cau_07_note() -> str:
    o01 = rows_of(loaders.load_o01(), nivel="nacional")
    o02 = rows_of(loaders.load_o02(), nivel="nacional", calificacion=ind.O02_FINAL)
    o03 = rows_of(loaders.load_o03(), nivel="nacional")
    return loaders.source_note("O01", "O02", "O03", treated=True, links=True,
                               tables={"O01": tables_of(o01), "O02": tables_of(o02), "O03": tables_of(o03)})


def cau_07() -> Chart:
    """Viviendas terminadas de cada año desde 1991 (O03, barras) con la cifra del Banco de España (contraste 2), y
    sumas de 12 meses desde 2015 de las viviendas libres iniciadas y terminadas (O01) y de las calificaciones
    definitivas de vivienda protegida (O02)."""
    years, months = _construction()
    return Chart(
        chart_id="CAU-07",
        subtitle=_cau_07_subtitle(years, months),
        figures=(_cau_07_figure(years, months),),
        table=_cau_07_table(years, months),
        note=_cau_07_note(),
        warnings=_cau_07_warnings(years, months),
        formats={name: formatter(0) for name in CAU_07_COLUMNS.values()},
    )


# --- CAU-08: visados de dirección de obra nueva -------------------------------------------------

PERMITS_NAME, PERMITS_COLOR = "Viviendas con visado de obra nueva", BLUE
CAU_08_HEIGHT, CAU_08_RIGHT = 440, 170
CAU_08_COLUMNS = {"visados_mes": "Viviendas visadas en el mes", "visados": "Viviendas visadas en 12 meses",
                  "terminadas": "Viviendas terminadas en 12 meses"}
PERMITS_METHOD = ("https://www.transportes.gob.es/MFOM/LANG_CASTELLANO/ATENCION_CIUDADANO/INFORMACION_ESTADISTICA/"
                  "Construccion/ObrasEdificacion/ObrasEdificacion_Metodologia.htm")
PERMITS_PAGE = ("https://www.transportes.gob.es/informacion-para-el-ciudadano/informacion-estadistica/construccion/"
                "obras-en-edificacion-visados-de-direccion-de-obra-de-los-colegios-de-arquitectos-tecnicos")
PERMITS_POSTPONED = "Las publicaciones se han pospuesto por incidencia técnica."  # aviso de `PERMITS_PAGE`
PERMITS_CHECKED = "2026-10-20"  # día en que se leyó el aviso por última vez (antes, el 2026-10-14, con abril)
PERMITS_LAST_SEEN = "2026M05"  # último mes de los visados (O05) ese día: con un mes nuevo, el aviso puede no seguir


@st.cache_data(show_spinner=False)
def _permits() -> pd.DataFrame:
    """Viviendas visadas cada mes (O05) y sus sumas de 12 meses, con las de las viviendas terminadas (O03), por mes."""
    monthly = ind.national_series(loaders.load_o05(), "M").astype(float)
    built = ind.national_series(loaders.load_o03(), "M").astype(float)
    table = pd.DataFrame({"visados_mes": monthly, "visados": ind.rolling_sum(monthly, 12),
                          "terminadas": ind.rolling_sum(built, 12)})
    return _sorted(table.dropna(how="all"))


def _ahead_text(permits: pd.DataFrame) -> str:
    """Visados frente a viviendas terminadas en el último mes con las dos sumas, y desde cuándo van por encima."""
    both = permits.dropna(subset=["visados", "terminadas"])
    if both.empty:
        return ""
    last = both.index[-1]
    row = both.loc[last]
    if row["visados"] <= row["terminadas"]:
        return (f" En los 12 meses hasta {period_text(last)}, los visados ({number(row['visados'])}) no llegan a las "
                f"viviendas terminadas ({number(row['terminadas'])}).")
    below = both.index[both["visados"] <= both["terminadas"]]
    since = (f"desde {period_text(both.index[both.index.get_loc(below[-1]) + 1])}" if len(below) else
             f"en todos los meses desde {period_text(both.index[0])}")
    return (f" Las sumas de 12 meses de los visados superan a las de las viviendas terminadas {since}: en "
            f"{period_text(last)}, {number(row['visados'])} frente a {number(row['terminadas'])}.")


def _cau_08_subtitle(permits: pd.DataFrame) -> str:
    sums = permits["visados"].dropna()
    last = ind.last_point(sums)
    text = (f"En los 12 meses hasta {period_text(last.period)} se visaron {number(last.value)} viviendas de obra "
            f"nueva{_record_text(sums)}")
    year_ago = ind.annual_change(sums).get(last.period)
    if year_ago is not None and not pd.isna(year_ago):
        text += f", {more_less(year_ago)} un año antes"
    text += "."
    peak = ind.extreme(sums)
    if peak.period != last.period:
        text += f" El máximo fue de {number(peak.value)}, en los 12 meses hasta {period_text(peak.period)}."
    return text + _ahead_text(permits)


def _cau_08_figure(permits: pd.DataFrame) -> go.Figure:
    sums, built = permits["visados"].dropna(), permits["terminadas"].dropna()
    y_range = padded_range([*sums, *built], include=[0], low=0, high=0.1)
    fig = line_figure(CAU_08_HEIGHT, y_title="Viviendas en 12 meses", y_format=",.0f", y_range=y_range,
                      right=CAU_08_RIGHT, hover_period=MONTH)
    days = [date_of(p) for p in sums.index]
    line(fig, days, sums, name=PERMITS_NAME, color=PERMITS_COLOR, value_format="%{y:,.0f}")
    built_days = [date_of(p) for p in built.index]
    line(fig, built_days, built, name=f"{BUILT_NAME} (referencia)", color=CONTEXT, value_format="%{y:,.0f}",
         width=1.5)
    fig.update_layout(legend={"traceorder": "normal"})
    labels = [EndLabel(days[-1], sums.iloc[-1], f"{period_text(sums.index[-1])}: {number(sums.iloc[-1])}",
                       PERMITS_COLOR),
              EndLabel(built_days[-1], built.iloc[-1], f"{period_text(built.index[-1])}: {number(built.iloc[-1])}",
                       CONTEXT)]
    end_labels(fig, labels, y_range=y_range, plot_height=CAU_08_HEIGHT - 40 - 8 - 30)
    return fit_x(fig)


def _cau_08_warnings(permits: pd.DataFrame) -> tuple[str, ...]:
    monthly = permits["visados_mes"].dropna()
    built = permits["terminadas"].dropna()
    warnings = [
        "El MITMS cuenta las viviendas de obra nueva con visado de encargo de dirección de obra, en el mes en que se "
        f"concede; la obra necesita el visado para ejecutarse ([nota metodológica]({PERMITS_METHOD})), así que el "
        "visado es anterior a la obra. Los datos son de los colegios de arquitectos técnicos.",
    ]
    if ind.period_number(monthly.index[-1]) < ind.period_number(built.index[-1]):
        behind = (f"Los visados llegan a {period_text(monthly.index[-1])} y las viviendas terminadas, a "
                  f"{period_text(built.index[-1])}")
        if monthly.index[-1] == PERMITS_LAST_SEEN:  # el aviso se leyó con los visados hasta ese mes
            behind += (f": el MITMS avisa en la [página de la estadística]({PERMITS_PAGE}) de que "
                       f"«{PERMITS_POSTPONED.rstrip('.')}» (consulta: {period_text(PERMITS_CHECKED)})")
        warnings.append(behind + ".")
    _, built_months = ind.built_homes(loaders.load_o03())
    warnings += [
        f"La suma de cada mes es la de los 12 meses que acaban en él. Los visados empiezan en "
        f"{period_text(monthly.index[0])}, y las viviendas terminadas de cada mes, en "
        f"{period_text(built_months.index[0])}.",
        f"En gris, de referencia, las viviendas terminadas. {BUILT_NOTE}",
    ]
    return tuple(warnings)


def _cau_08_table(permits: pd.DataFrame) -> pd.DataFrame:
    table = permits[list(CAU_08_COLUMNS)].rename(columns=CAU_08_COLUMNS).rename_axis("periodo").reset_index()
    return spanish_periods(newest_first(table), label="Mes")


def _cau_08_note() -> str:
    o05 = loaders.load_o05().pipe(lambda o05: o05[(o05["nivel"] == "nacional") & (o05["frecuencia"] == "M")])
    o03 = loaders.load_o03().pipe(lambda o03: o03[(o03["nivel"] == "nacional") & (o03["frecuencia"] == "M")])
    return loaders.source_note("O05", "O03", treated=True, links=True,
                               tables={"O05": tables_of(o05), "O03": tables_of(o03)})


def cau_08() -> Chart:
    """Viviendas con visado de dirección de obra nueva (O05), suma de 12 meses desde 1992, con su último mes, y las
    viviendas terminadas (O03) en gris, de referencia."""
    permits = _permits()
    return Chart(
        chart_id="CAU-08",
        subtitle=_cau_08_subtitle(permits),
        figures=(_cau_08_figure(permits),),
        table=_cau_08_table(permits),
        note=_cau_08_note(),
        warnings=_cau_08_warnings(permits),
        formats={name: formatter(0) for name in CAU_08_COLUMNS.values()},
    )


# --- CAU-09: parque de viviendas y hogares ------------------------------------------------------

STOCK_COLOR, HOUSEHOLDS_COLOR, RATIO_COLOR, OTHER_COLOR = VERMILLION, BLUE, GREEN, ORANGE
CAU_09_PANELS = ("Viviendas y hogares", "Viviendas por hogar", "Viviendas no principales (% del parque)")
CAU_09_HEIGHT, CAU_09_GAP, CAU_09_RIGHT = 780, 0.1, 150
CAU_09_COLUMNS = {"periodo": "Año", "parque": "Parque de viviendas (31 de diciembre)", "principales": "Principales",
                  "no_principales": "No principales", "hogares": "Hogares (EPA, 4T)",
                  "por_hogar": "Viviendas por hogar", "no_principales_pct": "No principales (%)"}
STOCK_METHOD = ("https://www.mivau.gob.es/recursos_mfom/comodin/recursos/"
                "2025-02_metodologia_estimacion_del_parque_de_viviendas.pdf")
MILLION = 1_000_000
ECP_NEAR = pd.Timedelta(days=92)  # los hogares de la ECP (D01) solo se dan si su día queda a un trimestre del parque


@st.cache_data(show_spinner=False)
def _stock() -> pd.DataFrame:
    return ind.stock_per_household(loaders.load_o06(), loaders.load_d02())


def _more_fewer(change: float, noun: str) -> str:
    """"909.935 principales más" / "530.284 no principales menos"."""
    return f"{number(abs(change))} {noun} {'menos' if change < 0 else 'más'}"


def _since_new_base(stock: pd.DataFrame) -> str:
    """Las viviendas por hogar a finales del año en que la EPA cambia de base y, desde entonces, el aumento de hogares
    y del parque, con sus principales y no principales: todo con la base nueva de la EPA, porque los hogares de antes
    no se comparan del todo. Vacío si falta ese año o es el último."""
    table = stock.set_index("periodo")
    start, end = str(ind.EPA_NEW_BASE), table.index[-1]
    if start not in table.index or start == end:
        return ""
    change = table.loc[end] - table.loc[start]
    return (f", frente a {number(table.loc[start, 'por_hogar'], 2)} a finales de {start}, el primer año con la base "
            f"actual de la EPA. Desde entonces, los hogares aumentaron en {number(change['hogares'])}, y el parque, en "
            f"{number(change['parque'])} ({_more_fewer(change['principales'], 'principales')} y "
            f"{_more_fewer(change['no_principales'], 'no principales')})")


def _cau_09_subtitle(stock: pd.DataFrame) -> str:
    first, last = stock.iloc[0], stock.iloc[-1]
    text = (f"A 31 de diciembre de {last['periodo']}, el MIVAU estima {number(last['parque'])} viviendas en España, y "
            f"la EPA da {number(last['hogares'])} hogares en el 4T {last['periodo']}: "
            f"{number(last['por_hogar'], 2)} viviendas por hogar")
    text += _since_new_base(stock) + "."
    text += f" El {percent(last['no_principales_pct'])} de las viviendas no son la residencia habitual de ningún hogar"
    return text + (f" (el {percent(first['no_principales_pct'])} en {first['periodo']})." if len(stock) > 1 else ".")


def _cau_09_figure(stock: pd.DataFrame) -> go.Figure:
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=CAU_09_GAP, subplot_titles=CAU_09_PANELS)
    plot_height = panel_layout(fig, CAU_09_HEIGHT, legend=False)
    fig.update_layout(margin={"t": 40, "r": CAU_09_RIGHT})
    panel_height = (plot_height + PANEL_TOP - 40) * (1 - 2 * CAU_09_GAP) / 3
    years = [date_of(year) for year in stock["periodo"]]
    # Panel 1: parque y hogares, en millones.
    labels = []
    for column, name, short, color in (("parque", "Parque de viviendas", "Viviendas", STOCK_COLOR),
                                       ("hogares", "Hogares (EPA)", "Hogares", HOUSEHOLDS_COLOR)):
        millions = stock[column] / MILLION
        line(fig, years, millions, name=name, color=color, value_format="", legend=False,
             hover_text=[f"{name}: {number(value)}" for value in stock[column]], row=1, col=1)
        labels.append(EndLabel(years[-1], millions.iloc[-1], f"{short}: {number(millions.iloc[-1], 1)} millones",
                               color))
    top_range = padded_range((stock[["parque", "hogares"]] / MILLION).stack(), low=0.08, high=0.1)
    end_labels(fig, labels, y_range=top_range, plot_height=panel_height, row=1, col=1)
    fig.update_yaxes(range=list(top_range), title_text="Millones", tickformat=",.0f", row=1, col=1)
    # Panel 2: viviendas por hogar (cálculo propio).
    ratio = stock["por_hogar"]
    line(fig, years, ratio, name="Viviendas por hogar", color=RATIO_COLOR, value_format="%{y:,.2f} viviendas por hogar",
         legend=False, row=2, col=1)
    ratio_range = padded_range(ratio, low=0.15, high=0.15)
    end_labels(fig, [EndLabel(years[-1], ratio.iloc[-1], number(ratio.iloc[-1], 2), RATIO_COLOR)],
               y_range=ratio_range, plot_height=panel_height, row=2, col=1)
    fig.update_yaxes(range=list(ratio_range), title_text="Viviendas por hogar", tickformat=",.2f", row=2, col=1)
    # Panel 3: % de viviendas no principales, en barras, con la cifra del último año a su derecha (como las etiquetas
    # finales de los paneles de arriba; encima de la barra, en móvil, pisaría las de al lado).
    shares = stock["no_principales_pct"]
    fig.add_bar(x=years, y=shares, name="No principales", width=YEAR_BAR,
                marker={"color": OTHER_COLOR, "line": {"width": 0}},
                hovertemplate="No principales: %{y:,.1f} %<extra></extra>", row=3, col=1)
    fig.add_annotation(x=years[-1] + pd.Timedelta(milliseconds=YEAR_BAR / 2), y=float(shares.iloc[-1]),
                       text=percent(shares.iloc[-1]), xanchor="left", yanchor="middle", xshift=5, showarrow=False,
                       font={"size": 12, "color": INK}, row=3, col=1)
    fig.update_yaxes(range=[0, float(shares.max()) * 1.18], title_text="% del parque", tickformat=",.0f", row=3, col=1)
    fig.update_xaxes(range=date_range(years[0], years[-1], before=0.03, after=0.03), hoverformat=YEAR, showspikes=False,
                     automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _ecp_households(year: str) -> tuple[str, float] | None:
    """Hogares de la Estadística Continua de Población (D01) el día más cercano al 31 de diciembre de `year` (el 1 de
    enero siguiente, si está). None si ninguno queda a un trimestre o menos."""
    values = ind.dated_series(rows_of(loaders.load_d01(), nivel="nacional"), tamano_hogar=ind.D01_TOTAL).dropna()
    if values.empty:
        return None
    end = pd.Timestamp(f"{year}-12-31")
    day = min(values.index, key=lambda when: abs(pd.Timestamp(when) - end))
    return (day, float(values[day])) if abs(pd.Timestamp(day) - end) <= ECP_NEAR else None


def _cau_09_warnings(stock: pd.DataFrame) -> tuple[str, ...]:
    last = stock.iloc[-1]
    new = ind.EPA_NEW_BASE
    households = ("Hogares: Encuesta de Población Activa (D02) del cuarto trimestre, el más cercano al 31 de "
                  "diciembre. No se une con la Estadística Continua de Población (D01), que da otra cifra de hogares")
    ecp = _ecp_households(last["periodo"])
    if ecp is not None:
        day, count = ecp
        households += (f": {number(count)} el {period_text(day)}, con los que saldrían "
                       f"{number(last['parque'] / count, 2)} viviendas por hogar")
    households += " (contraste 4)."
    drop = epa_drop()
    if drop is not None:
        households += (f" La EPA usa la población del Censo 2021 desde el 1T {new} sin rehacer los trimestres "
                       f"anteriores ([nota de prensa del INE de 19/04/2024]({EPA_PRESS})): del 4T {new - 1} al 1T "
                       f"{new}, sus hogares {'bajan' if drop > 0 else 'suben'} en {number(abs(drop))}. Las viviendas "
                       f"por hogar hasta {new - 1} no se comparan del todo con las siguientes.")
    return (
        "Parque de viviendas: estimación del MIVAU a 31 de diciembre de cada año, con métodos indirectos. Parte de los "
        "censos de 2001, 2011 y 2021, suma las viviendas terminadas y las creadas por rehabilitación y resta las que "
        f"desaparecen ([metodología de febrero de 2025]({STOCK_METHOD}), p. 3 a 5): no es un recuento. La tabla "
        "33102000 dice «Datos provisionales» sin decir de qué años.",
        households,
        _principal_text(last),
    )


def _principal_text(last: pd.Series) -> str:
    """La definición de vivienda principal y lo que implica (no puede haber más que hogares), frente a lo que dan el
    MIVAU y la EPA del último año."""
    text = ("Vivienda principal: la que «es utilizada como residencia habitual de uno o más hogares» "
            f"([metodología del MIVAU]({STOCK_METHOD}), p. 4); las no principales son el resto del parque. Como cada "
            "vivienda principal aloja a uno o más hogares, no puede haber más principales que hogares. El MIVAU estima "
            f"{number(last['principales'])} principales en {last['periodo']}, ")
    gap = last["principales"] - last["hogares"]
    if round(gap) == 0:
        return text + "tantas como hogares da la EPA."
    more = "" if gap < 0 else ", aunque con esa definición no podría haber más"
    return text + (f"{number(abs(gap))} {'menos' if gap < 0 else 'más'} que hogares da la EPA{more}: son estadísticas "
                   "distintas y la causa de la diferencia no está verificada.")


def _cau_09_table(stock: pd.DataFrame) -> pd.DataFrame:
    return stock.iloc[::-1][list(CAU_09_COLUMNS)].rename(columns=CAU_09_COLUMNS).reset_index(drop=True)


def _cau_09_note(stock: pd.DataFrame) -> str:
    """Con D01 solo si el aviso de los hogares da su cifra (contraste 4)."""
    o06 = rows_of(loaders.load_o06(), nivel="nacional")
    d02 = rows_of(loaders.load_d02(), nivel="nacional", personas_hogar=ind.D02_TOTAL)
    d02 = d02[d02["periodo"].isin([f"{year}T4" for year in stock["periodo"]])]
    tables = {"O06": tables_of(o06[o06["periodo"].isin(stock["periodo"])]), "D02": tables_of(d02)}
    ecp = _ecp_households(stock["periodo"].iloc[-1])
    if ecp is None:
        return loaders.source_note("O06", "D02", treated=True, links=True, tables=tables)
    d01 = rows_of(loaders.load_d01(), nivel="nacional", tamano_hogar=ind.D01_TOTAL)
    return loaders.source_note("O06", "D02", "D01", treated=True, links=True,
                               tables={**tables, "D01": tables_of(d01[d01["periodo"] == ecp[0]])})


def cau_09() -> Chart:
    """Tres paneles por año desde 2002: parque de viviendas (O06, 31 de diciembre) y hogares (D02, EPA del 4T), en
    millones; viviendas por hogar (cálculo propio); y % de viviendas no principales (O06), en barras."""
    stock = _stock()
    if stock.empty:
        raise ValueError("CAU-09 sin años con parque y hogares")
    decimals = {"por_hogar": 3, "no_principales_pct": 1}
    return Chart(
        chart_id="CAU-09",
        subtitle=_cau_09_subtitle(stock),
        figures=(_cau_09_figure(stock),),
        table=_cau_09_table(stock),
        note=_cau_09_note(stock),
        warnings=_cau_09_warnings(stock),
        formats={name: formatter(decimals.get(column, 0)) for column, name in CAU_09_COLUMNS.items()
                 if column != "periodo"},
    )


# --- CAU-10: viviendas vacías, de uso esporádico y turísticas -----------------------------------

@dataclass(frozen=True)
class _UseView:
    """Una vista de CAU-10: lo que dice el selector y las columnas de `non_habitual` que pinta."""

    label: str
    share: str  # columna del % de las viviendas
    count: str  # columna del número de viviendas
    name: str  # cómo se nombran en los textos


CAU_10_VIEWS = {
    "vacias": _UseView("Vacías", "vacias_pct", "vacias", "viviendas vacías"),
    "esporadico": _UseView("De uso esporádico", "esporadico_pct", "esporadico", "viviendas de uso esporádico"),
    "turisticas": _UseView("Turísticas", "turisticas_pct", "turisticas", "viviendas turísticas"),
}
CENSUS_DAY = "2021-01-01"  # el día del Censo 2021: el consumo eléctrico es el del año anterior
CENSUS_PRESS = "https://www.ine.es/prensa/censo_2021_jun.pdf"  # nota de prensa del 30 de junio de 2023
CENSUS_PRESS_FIGURES = (3_837_328, 2_514_511)  # vacías y de uso esporádico en esa nota (p. 1), provisionales (p. 6)
TOURIST_PAGE = "https://www.ine.es/experimental/viv_turistica/experimental_viv_turistica.htm"


@st.cache_data(show_spinner=False)
def _non_habitual() -> tuple[pd.DataFrame, str]:
    table, period = ind.non_habitual(loaders.load_o07(), loaders.load_o08())
    table["nombre"] = [SPAIN if level == "nacional" else display_name(name)
                       for level, name in zip(table["nivel"], table["territorio"])]
    return table, period


def _spain_uses() -> pd.Series:
    table, _ = _non_habitual()
    return table[table["nivel"] == "nacional"].iloc[0]


def _ranked_uses(view_key: str) -> pd.DataFrame:
    table, _ = _non_habitual()
    provinces = table[table["nivel"] == "provincia"].copy()
    provinces["puesto"] = ind.ranks(provinces[CAU_10_VIEWS[view_key].share])
    return provinces


def _cau_10_subtitle(view_key: str) -> str:
    spain, (_, period) = _spain_uses(), _non_habitual()
    text = (f"El Censo 2021 contó {number(spain['vacias'])} viviendas vacías en España, el "
            f"{percent(spain['vacias_pct'])} de las {number(spain['viviendas'])} viviendas, y "
            f"{number(spain['esporadico'])} de uso esporádico (el {percent(spain['esporadico_pct'])}), según su consumo "
            "de electricidad.")
    if not pd.isna(spain["turisticas"]):
        text += (f" En {period_text(period)} había {number(spain['turisticas'])} viviendas turísticas, el "
                 f"{percent(spain['turisticas_pct'])} de las viviendas del censo.")
    view = CAU_10_VIEWS[view_key]
    provinces = _ranked_uses(view_key).dropna(subset=[view.share])
    if len(provinces) > 1:
        low = provinces.loc[provinces[view.share].idxmin()]
        high = provinces.loc[provinces[view.share].idxmax()]
        text += (f" Por provincia, las {view.name} van del {percent(low[view.share])} de las viviendas "
                 f"{in_place(low['nombre'])} al {percent(high[view.share])} {in_place(high['nombre'])}.")
    return text


def _cau_10_warnings() -> tuple[str, ...]:
    _, period = _non_habitual()
    spain = _spain_uses()
    empty, sporadic = CENSUS_PRESS_FIGURES
    warnings = [
        f"El Censo 2021 clasifica las viviendas por su consumo de electricidad en {int(CENSUS_DAY[:4]) - 1}: vacía, la "
        "que no tiene contrato de luz o gasta menos de lo que gastaría una vivienda media de su municipio ocupada 15 "
        "días al año; de uso esporádico, la que gasta de 251 a 750 kWh "
        f"([nota de prensa del INE de 30/06/2023]({CENSUS_PRESS}), p. 6 y 7). Vacía no significa disponible: el "
        "consumo no dice si la vivienda se vende, se alquila o está en mal estado.",
        "Viviendas turísticas: estadística experimental del INE, que cuenta las viviendas que se ofrecen en tres "
        "plataformas (con técnicas de web scraping), sin las repetidas y según la normativa de cada comunidad; el "
        f"porcentaje es sobre las viviendas del Censo 2021 ([página de la estadística]({TOURIST_PAGE})).",
        f"Fechas distintas: las vacías y las de uso esporádico son del {period_text(CENSUS_DAY)}, y las turísticas, de "
        f"{period_text(period)}. El gráfico no las suma.",
    ]
    if (round(spain["vacias"]), round(spain["esporadico"])) != CENSUS_PRESS_FIGURES:
        warnings.append(
            f"La nota de prensa del censo daba {number(empty)} viviendas vacías y {number(sporadic)} de uso esporádico "
            "(p. 1), como resultados provisionales (p. 6); el gráfico usa la tabla 59531 del INE, actualizada después "
            "(el pie da la fecha).")
    warnings.append("Canarias aparece desplazada, en su recuadro. Ceuta y Melilla, como puntos.")
    return tuple(warnings)


def _cau_10_hover(row: pd.Series, view: _UseView, ranked: int) -> str:
    return (f"<b>{row['nombre']}</b><br>{percent(row[view.share])} de las viviendas<br>"
            f"{number(row[view.count])} {view.name}<br>Puesto {row['puesto']} de {ranked} (1 = el más alto)")


def _cau_10_figures(view_key: str) -> tuple[go.Figure, ...]:
    view = CAU_10_VIEWS[view_key]
    _, period = _non_habitual()
    provinces = _ranked_uses(view_key)
    shown = provinces.dropna(subset=[view.share])  # sin dato, el mapa dice «Sin dato» y el ranking no la pone
    texts = [_cau_10_hover(row, view, len(shown)) for _, row in shown.iterrows()]
    data = shown[["codigo", view.share]].rename(columns={view.share: "valor"}).assign(texto=texts)
    when = "Censo 2021" if view_key != "turisticas" else period_text(period)
    map_fig = choropleth(province_map(), "provincia", data, colorbar_title=f"% de {view.name}, {when}",
                         tick_format=",.0f", tick_suffix=" %", height=MAP_HEIGHT)
    return map_fig, ranking_figure(provinces, view.share, percent, float(_spain_uses()[view.share]), SPAIN)


def _cau_10_table(view_key: str) -> tuple[pd.DataFrame, dict]:
    _, period = _non_habitual()
    when = period_text(period)
    columns = {"viviendas": "Viviendas (Censo 2021)", "vacias": "Vacías", "vacias_pct": "Vacías (%)",
               "esporadico": "De uso esporádico", "esporadico_pct": "De uso esporádico (%)",
               "turisticas": f"Turísticas ({when})", "turisticas_pct": f"Turísticas, {when} (%)"}
    provinces = _ranked_uses(view_key).sort_values(["puesto", "nombre"])
    spain = _spain_uses()
    spain_row = pd.DataFrame([{"puesto": pd.NA, "nombre": SPAIN, **{column: spain[column] for column in columns}}])
    listing = pd.concat([spain_row, provinces[["puesto", "nombre", *columns]]], ignore_index=True)
    listing = listing.rename(columns={"puesto": f"Puesto ({CAU_10_VIEWS[view_key].label.lower()})",
                                      "nombre": "Provincia", **columns})
    formats = {name: formatter(1 if column.endswith("_pct") else 0) for column, name in columns.items()}
    return listing, formats


def _cau_10_note(view_key: str) -> str:
    o07 = loaders.load_o07().pipe(lambda o07: o07[o07["nivel"].isin(["nacional", "provincia"])])
    _, period = _non_habitual()
    o08 = loaders.load_o08().pipe(lambda o08: o08[o08["nivel"].isin(["nacional", "provincia"])
                                                  & (o08["periodo"] == period)
                                                  & o08["medida"].isin([ind.O08_COUNT, ind.O08_SHARE])])
    # La vista de turísticas pinta el % que publica el INE; las otras, un cálculo propio (T06b, criterio del pie).
    return loaders.source_note("O07", "O08", "G02", treated=view_key != "turisticas", links=True,
                               tables={"O07": tables_of(o07), "O08": tables_of(o08), "G02": {MAP_TABLE}})


def cau_10(view_key: str = "vacias") -> Chart:
    """Viviendas vacías y de uso esporádico (Censo 2021, O07) y turísticas (último periodo, O08) en % de las
    viviendas: mapa y ranking de provincias de la vista elegida, con las cifras de España en el subtítulo."""
    if view_key not in CAU_10_VIEWS:
        raise ValueError(f"CAU-10 no tiene la vista {view_key!r}")
    table, formats = _cau_10_table(view_key)
    return Chart(
        chart_id="CAU-10",
        subtitle=_cau_10_subtitle(view_key),
        figures=_cau_10_figures(view_key),
        table=table,
        note=_cau_10_note(view_key),
        warnings=_cau_10_warnings(),
        formats=formats,
        columns=(3, 2),
    )


# --- CAU-11: suelo, costes de construcción e IPC ------------------------------------------------

COST_BASE = "2015"
CAU_11_LINES = {  # columna de `building_costs`: nombre, nombre corto de la etiqueta final, color y ancho
    "suelo_100": ("Precio medio del suelo urbano", "Suelo", BLUE, 2),
    "costes_100": ("Costes de construcción de edificios", "Costes", VERMILLION, 2),
    "ipc_100": ("IPC general", "IPC", CONTEXT, 1.5),
}
CAU_11_HEIGHT, CAU_11_RIGHT = 460, 120
CAU_11_COLUMNS = {"periodo": "Trimestre", "suelo": "Suelo urbano (€/m²)", "suelo_100": f"Suelo ({COST_BASE} = 100)",
                  "costes": "Costes de construcción (base 2021)", "costes_100": f"Costes ({COST_BASE} = 100)",
                  "ipc": "IPC (base 2025)", "ipc_100": f"IPC ({COST_BASE} = 100)"}
LAND_METHOD = "https://www.mivau.gob.es/recursos_mfom/pdf/A353415C-AD53-4D35-8450-00B3E150A47F/110886/MetPrecSuelo.pdf"
COST_METHODS = {"2015": "https://www.transportes.gob.es/recursos_mfom/comodin/recursos/metodologiaicscbase2015_0.pdf",
                "2021": "https://www.transportes.gob.es/recursos_mfom/comodin/recursos/metodologiaicscbase2021.pdf"}
COST_BASES = (("2015", "mayo de 2018"), ("2021", "febrero de 2024"))  # base del MITMS y primer mes publicado en ella


@st.cache_data(show_spinner=False)
def _costs() -> pd.DataFrame:
    return ind.building_costs(loaders.load_o09(), loaders.load_o10(), loaders.load_p09(), COST_BASE)


def _cau_11_subtitle(costs: pd.DataFrame) -> str:
    table = costs.set_index("periodo")
    lasts = {column: ind.last_point(table[column]) for column in CAU_11_LINES}
    newest = max((point.period for point in lasts.values()), key=ind.period_number)

    same = all(point.period == newest for point in lasts.values())

    def level(column: str) -> str:
        """La cifra y, si las series acaban en trimestres distintos, su trimestre (revisión final del 2026-10-22)."""
        point = lasts[column]
        return above_below(point.value - 100) + ("" if same else f" en el {period_text(point.period)}")

    land_text = f"el precio medio del suelo urbano estaba {level('suelo_100')}"
    start = (f"En el {period_text(newest)}, {land_text} de la media de {COST_BASE}" if same
             else f"Frente a la media de {COST_BASE}, {land_text}")
    text = (f"{start}, los costes de construcción de edificios, {level('costes_100')}, y el IPC general, "
            f"{level('ipc_100')}.")
    land = table["suelo"].dropna()
    peak, last = ind.extreme(land), ind.last_point(land)
    if peak.period != last.period:
        text += (f" El suelo {versus_peak(ind.change(last.value, peak.value))}, del {period_text(peak.period)}: "
                 f"{euros(last.value)} frente a {euros(peak.value)}.")
    return text


def _cau_11_figure(costs: pd.DataFrame) -> go.Figure:
    table = costs.set_index("periodo")
    y_range = padded_range(table[list(CAU_11_LINES)].stack(), low=0.08, high=0.1)
    fig = line_figure(CAU_11_HEIGHT, y_title=f"Índice, media de {COST_BASE} = 100", y_format=",.0f", y_range=y_range,
                      right=CAU_11_RIGHT, hover_period=QUARTER)
    labels = []
    for column, (name, short, color, width) in CAU_11_LINES.items():
        values = table[column].dropna()
        days = [date_of(p) for p in values.index]
        line(fig, days, values, name=name, color=color, value_format="%{y:,.1f}", width=width)
        labels.append(EndLabel(days[-1], values.iloc[-1], f"{short}: {number(values.iloc[-1], 1)}", color))
    days = [date_of(p) for p in table.index]
    reference_line(fig, 100, days[0], days[-1])
    end_labels(fig, labels, y_range=y_range, plot_height=CAU_11_HEIGHT - 40 - 8 - 30)
    fig.update_layout(legend={"traceorder": "normal"})
    return fit_x(fig)


def _cau_11_warnings() -> tuple[str, ...]:
    (old, old_from), (new, new_from) = COST_BASES
    first = min(loaders.load_o10()["periodo"], key=ind.period_number)  # el primer mes de la serie del Banco de España
    return (
        "Precio medio del suelo urbano (MIVAU): el de las compraventas de suelo urbano del trimestre que envía el "
        "Colegio de Registradores, en €/m², por tramos de superficie y de tamaño del municipio "
        f"([metodología]({LAND_METHOD}), p. 3, 7 y 8). Es una media de lo que se vende cada trimestre, en euros "
        "corrientes, no un índice de precios.",
        "Costes de construcción: índice de costes de la construcción de edificios del MITMS (sus componentes son la "
        f"mano de obra y los consumos intermedios), en base {new}, de la Síntesis de indicadores del Banco de España, "
        f"con datos desde {period_text(first)}. El MITMS publica la base {old} desde {old_from} "
        f"([metodología de la base {old}]({COST_METHODS[old]}), introducción) y la base {new} desde {new_from} "
        f"([metodología de la base {new}]({COST_METHODS[new]}), p. 2): cómo se enlazan las bases anteriores no está "
        "verificado.",
        f"Las tres series, con su media de {COST_BASE} = 100: el gráfico compara cuánto cambian, no sus niveles. El "
        "IPC y los costes son mensuales: cada trimestre es la media de sus tres meses, y un trimestre sin los tres no "
        "sale.",
    )


def _cau_11_table(costs: pd.DataFrame) -> pd.DataFrame:
    table = costs[list(CAU_11_COLUMNS)].rename(columns={k: v for k, v in CAU_11_COLUMNS.items() if k != "periodo"})
    return spanish_periods(newest_first(table), label=CAU_11_COLUMNS["periodo"])


def _cau_11_note(costs: pd.DataFrame) -> str:
    months = [f"{p[:4]}M{3 * (int(p[5]) - 1) + k:02d}" for p in costs["periodo"] for k in (1, 2, 3)]
    p09 = rows_of(loaders.load_p09(), nivel="nacional", medida=ind.P09_INDEX)
    o09 = rows_of(loaders.load_o09(), nivel="nacional", tamano_municipio=ind.O09_ALL)
    return loaders.source_note("O09", "O10", "P09", treated=True, links=True,
                               tables={"O09": tables_of(o09), "O10": tables_of(loaders.load_o10()),
                                       "P09": tables_of(p09[p09["periodo"].isin(months)])})


def cau_11() -> Chart:
    """Precio medio del suelo urbano (O09), costes de construcción de edificios (O10) e IPC general (P09), por
    trimestre desde 2005, con la media de 2015 = 100."""
    costs = _costs()
    formats = {name: formatter(1 if column.endswith("_100") else 2) for column, name in CAU_11_COLUMNS.items()
               if column != "periodo"}
    return Chart(
        chart_id="CAU-11",
        subtitle=_cau_11_subtitle(costs),
        figures=(_cau_11_figure(costs),),
        table=_cau_11_table(costs),
        note=_cau_11_note(costs),
        warnings=_cau_11_warnings(),
        formats=formats,
    )


# --- CAU-12: certificados de fin de obra frente a viviendas terminadas --------------------------

CAU_12_BARS = {"certificados": ("Certificados de fin de obra (MITMS)", BLUE),
               "terminadas": (f"{BUILT_NAME} (MIVAU)", BUILT_COLOR)}
CAU_12_HEIGHT = 440
CAU_12_COLUMNS = {"periodo": "Año", "certificados": "Viviendas con certificado de fin de obra",
                  "terminadas": "Viviendas terminadas", "certificados_pct": "Certificados / terminadas (%)"}


@st.cache_data(show_spinner=False)
def _finished() -> pd.DataFrame:
    return ind.finished_homes(loaders.load_o04(), loaders.load_o03())


def _cau_12_subtitle(finished: pd.DataFrame) -> str:
    last = finished.iloc[-1]
    text = (f"En {last['periodo']}, los certificados de fin de obra dieron {number(last['certificados'])} viviendas, "
            f"el {percent(last['certificados_pct'])} de las {number(last['terminadas'])} viviendas terminadas que da "
            "el MIVAU.")
    if len(finished) > 1:
        fewer = int((finished["certificados"] < finished["terminadas"]).sum())
        low = finished.loc[finished["certificados_pct"].idxmin()]
        high = finished.loc[finished["certificados_pct"].idxmax()]
        text += (f" De {finished['periodo'].iloc[0]} a {last['periodo']}, dan menos viviendas en {number(fewer)} de "
                 f"los {number(len(finished))} años, y van del {percent(low['certificados_pct'])} de las terminadas "
                 f"en {low['periodo']} al {percent(high['certificados_pct'])} en {high['periodo']}.")
    return text


def _cau_12_figure(finished: pd.DataFrame) -> go.Figure:
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=CAU_12_HEIGHT, y_title="Viviendas al año", y_format=",.0f", hover_period=YEAR)
    x = [date_of(p) for p in finished["periodo"]]
    for column, (name, color) in CAU_12_BARS.items():
        fig.add_bar(x=x, y=finished[column], name=name, marker={"color": color, "line": {"width": 0}},
                    hovertemplate=f"{name}: %{{y:,.0f}}<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.2, bargroupgap=0.05, legend={"traceorder": "normal"})
    top = float(finished[list(CAU_12_BARS)].max().max())
    fig.update_yaxes(range=[0, top * 1.08], automargin=True)
    fig.update_xaxes(tickformat=YEAR, showspikes=False, automargin=True)
    return fig


def _cau_12_warnings() -> tuple[str, ...]:
    monthly = ind.national_series(loaders.load_o04(), "M")
    return (
        "Dos estadísticas de las viviendas que se terminan, que no coinciden (contraste 2): los certificados de fin de "
        "obra que recogen los colegios de arquitectos técnicos (MITMS, O04), con la fecha en que acaba la obra "
        f"([nota metodológica]({PERMITS_METHOD})), y las viviendas terminadas del MIVAU (O03). La causa de la "
        "diferencia no está verificada.",
        BUILT_NOTE,
        f"Cada año de los certificados es la suma de sus 12 meses, y un año sin los 12 no sale; la serie mensual "
        f"empieza en {period_text(monthly.index[0])}.",
    )


def _cau_12_table(finished: pd.DataFrame) -> pd.DataFrame:
    return finished.iloc[::-1][list(CAU_12_COLUMNS)].rename(columns=CAU_12_COLUMNS).reset_index(drop=True)


def _cau_12_note(finished: pd.DataFrame) -> str:
    years = finished["periodo"].tolist()
    o04 = loaders.load_o04().pipe(lambda o04: o04[(o04["nivel"] == "nacional") & (o04["frecuencia"] == "M")
                                                  & o04["periodo"].str[:4].isin(years)])
    o03 = loaders.load_o03().pipe(lambda o03: o03[(o03["nivel"] == "nacional") & o03["periodo"].isin(years)])
    return loaders.source_note("O04", "O03", treated=True, links=True,
                               tables={"O04": tables_of(o04), "O03": tables_of(o03)})


def cau_12() -> Chart:
    """Viviendas con certificado de fin de obra (O04, años completos) frente a viviendas terminadas (O03), en barras
    agrupadas por año desde 1992."""
    finished = _finished()
    if finished.empty:
        raise ValueError("CAU-12 sin años con certificados y viviendas terminadas")
    decimals = {"certificados_pct": 1}
    return Chart(
        chart_id="CAU-12",
        subtitle=_cau_12_subtitle(finished),
        figures=(_cau_12_figure(finished),),
        table=_cau_12_table(finished),
        note=_cau_12_note(finished),
        warnings=_cau_12_warnings(),
        formats={name: formatter(decimals.get(column, 0)) for column, name in CAU_12_COLUMNS.items()
                 if column != "periodo"},
    )


# --- CAU-13: vivienda social en alquiler, España y la OCDE --------------------------------------

O11_OECD, O11_EU = "OECD", "EU"  # `codigo` de las medias de O11
O11_SPAIN = "ES"
AVERAGE_NAMES = {O11_OECD: "Media de la OCDE", O11_EU: "Media de la UE"}
SOCIAL_DECIMALS, SOCIAL_DECIMALS_TEXT = 2, "dos"  # si España empata a un decimal con otro país (hoy, 1,1 %):
# excepción a la regla 10
SOCIAL_PDF = "https://webfs.oecd.org/Els-com/Affordable_Housing_Database/PH4-2-Social-rental-housing-stock.pdf"
CAU_13_ROW, CAU_13_PAD = 21, 40  # píxeles por barra y de margen


@st.cache_data(show_spinner=False)
def _social() -> pd.DataFrame:
    """Países y medias de O11, del valor más alto al más bajo, con su puesto entre los países."""
    o11 = loaders.load_o11()
    table = o11[["nivel", "codigo", "territorio", "periodo", "valor"]].sort_values("valor", ascending=False)
    table = table.reset_index(drop=True)
    countries = table["nivel"] == "pais"
    table["puesto"] = pd.Series(pd.NA, index=table.index, dtype="Int64")
    table.loc[countries, "puesto"] = ind.ranks(table.loc[countries, "valor"])
    return table


def _spain_ties(social: pd.DataFrame) -> list[str]:
    """Los países con la misma cifra que España a un decimal: con ellos no se vería su puesto."""
    countries = social[social["nivel"] == "pais"]
    spain = percent(countries.set_index("codigo").loc[O11_SPAIN, "valor"])
    return [row["territorio"] for _, row in countries.iterrows()
            if row["codigo"] != O11_SPAIN and percent(row["valor"]) == spain]


def _social_decimals(social: pd.DataFrame) -> int:
    """Un decimal (regla 10), o `SOCIAL_DECIMALS` si España empata a un decimal con otro país."""
    return SOCIAL_DECIMALS if _spain_ties(social) else 1


def _social_share(value: float, social: pd.DataFrame) -> str:
    return percent(value, _social_decimals(social))


def _social_label(row: pd.Series) -> str:
    if row["nivel"] != "pais":
        return f"<b>{AVERAGE_NAMES.get(row['codigo'], row['territorio'])}</b>"
    name = f"{row['territorio']} ({row['periodo']})"
    return f"<b>{name}</b>" if row["codigo"] == O11_SPAIN else name


def _cau_13_subtitle(social: pd.DataFrame) -> str:
    rows = social.set_index("codigo")
    spain = rows.loc[O11_SPAIN]
    countries = social[social["nivel"] == "pais"]
    averages = [f"al {_social_share(rows.loc[code, 'valor'], social)} de media en los países de "
                f"{'la OCDE' if code == O11_OECD else 'la UE'} con dato" for code in (O11_OECD, O11_EU)
                if code in rows.index]
    text = (f"En España, el {_social_share(spain['valor'], social)} de las viviendas son vivienda social en alquiler "
            f"(dato de {spain['periodo']})")
    text += f", frente {loaders.spanish_list(averages)}." if averages else "."
    top = countries.iloc[0]
    text += f" España ocupa el puesto {spain['puesto']} de {len(countries)} países"
    if top["codigo"] != O11_SPAIN:
        text += f"; el primero es {top['territorio']}, con el {_social_share(top['valor'], social)} ({top['periodo']})"
    return text + "."


def _cau_13_figure(social: pd.DataFrame) -> go.Figure:
    colors = [VERMILLION if code == O11_SPAIN else REFERENCE if level != "pais" else BLUE
              for code, level in zip(social["codigo"], social["nivel"])]
    labels = [_social_label(row) for _, row in social.iterrows()]
    return bar_figure(labels, social["valor"].tolist(), [_social_share(v, social) for v in social["valor"]],
                      height=len(social) * CAU_13_ROW + CAU_13_PAD, color=colors)


def _cau_13_warnings(social: pd.DataFrame) -> tuple[str, ...]:
    countries = social[social["nivel"] == "pais"]
    spain = social.set_index("codigo").loc[O11_SPAIN]
    years = countries["periodo"].astype(int)
    warnings = [
        "Vivienda social en alquiler (OCDE): la que se alquila por debajo del precio de mercado y se asigna con reglas "
        f"propias ([ficha del indicador de la OCDE]({SOCIAL_PDF}), p. 1), en % del total de viviendas (p. 2).",
        f"Cada país da su último año con dato, de {years.min()} a {years.max()}; el de España es {spain['periodo']}. "
        "La OCDE avisa de que las diferencias de año limitan la comparación (p. 4). Las medias son las que da la OCDE "
        "con los países que tienen dato, sin un año propio.",
        "Para España, la OCDE avisa de que la cifra puede incluir otras viviendas de alquiler reducido, como las que "
        "da el empleador, y de que sale de rondas anteriores de su cuestionario (notas 4 y 9, p. 2).",
    ]
    ties = _spain_ties(social)
    if ties:
        warnings.append(f"Las cifras van con {SOCIAL_DECIMALS_TEXT} decimales: con uno, España empataría con "
                        f"{loaders.spanish_list(ties)} ({percent(spain['valor'])}).")
    return tuple(warnings)


def _cau_13_table(social: pd.DataFrame) -> pd.DataFrame:
    """Las medias no tienen año: la OCDE promedia el último dato de cada país."""
    table = social.assign(territorio=[AVERAGE_NAMES.get(code, name) if level != "pais" else name
                                      for code, name, level in zip(social["codigo"], social["territorio"],
                                                                   social["nivel"])],
                          periodo=social["periodo"].where(social["nivel"] == "pais"))
    table = table[["puesto", "territorio", "periodo", "valor"]]
    return table.rename(columns={"puesto": "Puesto", "territorio": "País", "periodo": "Año del dato",
                                 "valor": "Vivienda social en alquiler (% de las viviendas)"})


def _cau_13_note(social: pd.DataFrame) -> str:
    """El pie da el año de España, no el último periodo de la serie: cada país tiene el suyo (`docs/PLAN-APP.md`)."""
    meta = loaders.load_metadata()
    spain = social.set_index("codigo").loc[O11_SPAIN, "periodo"]
    note = loaders.source_note("O11", links=True, meta={**meta, "O11": {**meta["O11"], "ultimo_periodo": spain}})
    return note.replace("último periodo:", "último periodo de España:", 1)


def cau_13() -> Chart:
    """Vivienda social en alquiler en % de las viviendas (O11, OCDE): los países con dato y las medias de la OCDE y de
    la UE, en barras horizontales, con España destacada."""
    social = _social()
    if O11_SPAIN not in social["codigo"].tolist():
        raise ValueError("CAU-13 sin el dato de España")
    return Chart(
        chart_id="CAU-13",
        subtitle=_cau_13_subtitle(social),
        figures=(_cau_13_figure(social),),
        table=_cau_13_table(social),
        note=_cau_13_note(social),
        warnings=_cau_13_warnings(social),
        formats={"Vivienda social en alquiler (% de las viviendas)": formatter(_social_decimals(social))},
    )
