"""Gráficos de la sección Acceso a la vivienda de la página Situación (T06b; `docs/PLAN-APP.md`, 5.4): SIT-13 a SIT-16.

Como en `situacion.py` y `alquiler.py`: una función por gráfico (`sit_13()` … `sit_16()`) que devuelve un `Chart`
con el subtítulo calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. Las piezas comunes
están en `src/charts/comun.py`.
"""
from __future__ import annotations

from collections.abc import Mapping

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.charts.comun import (EU, EU_NAME, EUROSTAT_FLAGS, PANEL_TOP, SPAIN, area_height, between, date_of, fit_x,
                              flags_text, line_figure, newest_first, panel_layout, period_text, rows_of,
                              spanish_periods, tables_of, when_text)
from src.charts.estilo import (AXIS, BLUE, FONT, GREEN, INK, MUTED, ORANGE, SKY, VERMILLION, Chart, EndLabel,
                               end_labels, formatter, line, marker, number, padded_range, percent, reference_line)
from src.data import indicadores as ind
from src.data import loaders

TITLES = {
    "SIT-13": "¿Cuántos años de renta cuesta una vivienda?",
    "SIT-14": "¿Qué hogares viven de alquiler?",
    "SIT-15": "¿Cuántas personas dedican demasiado a la vivienda?",
    "SIT-16": "Propietarios e inquilinos en la UE",
}
YEAR = "%Y"
EU_MEMBERS = 27  # países de EU27_2020


# --- SIT-13: años de renta y esfuerzo para comprar (Banco de España) ----------------------------

PEAK = ("2007T1", "2013T4")  # como SIT-01: el máximo del ciclo anterior
R01_YEARS, R01_EFFORT = "Precio entre renta bruta por hogar", "Esfuerzo teórico anual sin deducciones"
# Medida de R01: título del panel, color, formato de la cifra, unidad del eje y nombre corto.
SIT_13_PANELS = {
    R01_YEARS: ("Precio de la vivienda entre la renta del hogar", BLUE, 1, "Años de renta", "años"),
    R01_EFFORT: ("Esfuerzo: cuotas del primer año de la hipoteca", VERMILLION, 1, "% de la renta", "%"),
}
SIT_13_HEIGHT, SIT_13_RIGHT, SIT_13_GAP = 560, 96, 0.14
R01_NOTE = "https://www.bde.es/webbe/es/estadisticas/compartido/docs/s15-nm.pdf"


@st.cache_data(show_spinner=False)
def _affordability() -> dict[str, pd.Series]:
    r01 = loaders.load_r01()
    return {measure: ind.series_of(r01, medida=measure) for measure in SIT_13_PANELS}


def _r01_value(measure: str, value: float) -> str:
    return f"{number(value, 1)} años" if measure == R01_YEARS else percent(value)


def _peak_quarters(values: pd.Series, peak: float) -> list[str]:
    """Los trimestres de 2007–2013 en que la serie toma su máximo de ese periodo (más de uno si se repite)."""
    inside = between(values, *PEAK)
    return sorted(inside.index[inside == peak], key=ind.period_number)


def _quarters_text(quarters: list[str]) -> str:
    """"el 3T 2007", "el 3T 2007 y el 4T 2007" o "3 trimestres entre el 3T 2007 y el 1T 2008"."""
    texts = [f"el {period_text(q)}" for q in quarters]
    return " y ".join(texts) if len(texts) <= 2 else f"{len(texts)} trimestres entre {texts[0]} y {texts[-1]}"


def _of(text: str) -> str:
    """"de" delante de `text`, con contracción: "del 3T 2008", "de 3 trimestres entre..."."""
    return f"del {text[3:]}" if text.startswith("el ") else f"de {text}"


def _sit_13_subtitle(series: Mapping[str, pd.Series]) -> str:
    """Cada medida con su último trimestre (si una va por detrás, dice cuál) y su máximo de 2007–2013."""
    years, effort = series[R01_YEARS], series[R01_EFFORT]
    last, last_effort = ind.last_point(years), ind.last_point(effort)
    peak_years, peak_effort = ind.extreme(years, *PEAK), ind.extreme(effort, *PEAK)
    effort_when = "" if last_effort.period == last.period else f" en el {period_text(last_effort.period)}"
    effort_peak = _quarters_text(_peak_quarters(effort, peak_effort.value))
    text = (f"En el {period_text(last.period)}, una vivienda cuesta {number(last.value, 1)} años de la renta bruta del "
            f"hogar mediano, frente a {number(peak_years.value, 1)} en "
            f"{_quarters_text(_peak_quarters(years, peak_years.value))}, el máximo de 2007–2013. Las cuotas del primer "
            f"año de la hipoteca se llevarían{effort_when} el {percent(last_effort.value)} de su renta disponible, "
            f"frente al {percent(peak_effort.value)} {_of(effort_peak)}.")
    before = f"{int(last.period[:4]) - 1}{last.period[4:]}"
    if not effort_when and before in years.index and before in effort.index:
        text += f" Un año antes, {number(years[before], 1)} años y el {percent(effort[before])}."
    return text


def _sit_13_figure(series: Mapping[str, pd.Series]) -> go.Figure:
    titles = [spec[0] for spec in SIT_13_PANELS.values()]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=SIT_13_GAP, subplot_titles=titles)
    plot_height = panel_layout(fig, SIT_13_HEIGHT, legend=False)
    fig.update_layout(margin={"t": 40, "r": SIT_13_RIGHT})
    panel_height = (plot_height + PANEL_TOP - 40) * (1 - SIT_13_GAP) / 2
    for row, (measure, (_, color, decimals, unit, _)) in enumerate(SIT_13_PANELS.items(), start=1):
        values = series[measure]
        x = [date_of(p) for p in values.index]
        y_range = padded_range(values, high=0.18)
        line(fig, x, values, name=measure, color=color, value_format=f"%{{y:,.{decimals}f}}", legend=False, row=row,
             col=1)
        peak, last = ind.extreme(values, *PEAK), ind.last_point(values)
        reference_line(fig, peak.value, date_of(peak.period), date_of(last.period), row=row, col=1)
        quarters = _peak_quarters(values, peak.value)  # si el máximo se repite, se marcan todos sus trimestres
        for n, quarter in enumerate(quarters):
            text = ("" if n else f"Máximo de 2007–2013, {period_text(quarter)}" if len(quarters) == 1 else
                    "Máximo de 2007–2013")
            marker(fig, date_of(quarter), peak.value, color=color, row=row, col=1, text=text)
        end_labels(fig, [EndLabel(date_of(last.period), last.value, _r01_value(measure, last.value), color)],
                   y_range=y_range, plot_height=panel_height, row=row, col=1)
        fig.update_yaxes(range=list(y_range), title_text=unit, tickformat=",.0f", automargin=True, row=row, col=1)
    fig.update_xaxes(automargin=True, hoverformat="%qT %Y")
    return fit_x(fig)


def sit_13() -> Chart:
    """Precio de la vivienda entre la renta bruta del hogar mediano (años) y esfuerzo teórico del primer año (%),
    trimestral desde 1987 (Banco de España), cada uno en su panel y con su máximo de 2007–2013."""
    series = _affordability()
    table = pd.DataFrame({"Precio entre renta bruta por hogar (años)": series[R01_YEARS],  # todos los trimestres
                          "Esfuerzo teórico anual sin deducciones (%)": series[R01_EFFORT]})
    table = table.rename_axis("periodo").reset_index()
    return Chart(
        chart_id="SIT-13",
        subtitle=_sit_13_subtitle(series),
        figures=(_sit_13_figure(series),),
        table=spanish_periods(newest_first(table), label="Trimestre"),
        note=loaders.source_note("R01", links=True),
        warnings=(
            "Elaboración del Banco de España: precio medio de una vivienda libre de superficie media (93,75 m² al "
            "principio de la serie y, desde 2004, la de las viviendas vendidas en los tres últimos años, según el "
            "Colegio de Registradores) entre la renta bruta del hogar mediano. El esfuerzo son las cuotas del primer "
            "año de un préstamo por el 80 % del valor de la vivienda, en % de la renta disponible del hogar mediano, "
            f"sin deducciones fiscales ([nota metodológica]({R01_NOTE}), p. 6).",
            "Para 2005 y 2006, el Banco de España calcula el precio por m² con el índice de Tinsa, una tasadora "
            "privada; antes, con el valor tasado del Ministerio de Fomento, y desde 2007, con el IPV del INE "
            f"([nota metodológica]({R01_NOTE}), p. 7).",
        ),
        formats={"Precio entre renta bruta por hogar (años)": formatter(2),
                 "Esfuerzo teórico anual sin deducciones (%)": formatter(1)},
    )


# --- SIT-14: régimen de tenencia de los hogares por edad (ECV) ----------------------------------

AGES = {"Total": "Todas las edades", "De 16 a 29 años": "De 16 a 29 años", "De 30 a 44 años": "De 30 a 44 años",
        "De 45 a 64 años": "De 45 a 64 años", "65 y más años": "65 años o más"}  # edad de R06: nombre en el selector
YOUNG = "De 16 a 29 años"
OWNED, MARKET, BELOW, FREE = ("Propiedad", "Alquiler a precio de mercado", "Alquiler inferior al precio de mercado",
                              "Cesión")
# Régimen de R06: nombre en la leyenda, color y nombre corto en la etiqueta final.
SIT_14_LINES = {
    OWNED: ("En propiedad", BLUE, "Propiedad"),
    MARKET: ("Alquiler a precio de mercado", VERMILLION, "Alquiler de mercado"),
    BELOW: ("Alquiler por debajo del precio de mercado", ORANGE, "Alquiler reducido"),
    FREE: ("Cesión gratuita", GREEN, "Cesión"),
}
MORTGAGE = {"Propiedad con hipoteca": "En propiedad, con hipoteca", "Propiedad sin hipoteca":
            "En propiedad, sin hipoteca"}
R06_TABLE = "9994"  # hogares por régimen de tenencia, edad y sexo de la persona de referencia: nacional
ECV_QUESTIONNAIRE = "https://www.ine.es/metodologia/t25/ecv_hog24.pdf"
SIT_14_HEIGHT, SIT_14_RIGHT = 440, 170


@st.cache_data(show_spinner=False)
def _tenure(age: str) -> pd.DataFrame:
    """% de hogares por régimen de tenencia y año para un grupo de edad de la persona de referencia (España)."""
    rows = rows_of(loaders.load_r06(), nivel="nacional", sexo="Ambos sexos", edad=age, tabla=R06_TABLE)
    wide = rows.pivot_table(index="periodo", columns="regimen", values="valor", aggfunc="first")
    wide.columns.name = None
    return wide.loc[sorted(wide.index, key=ind.period_number)]


def _of_households(age: str) -> str:
    """"de los hogares de España", "de los hogares con persona de referencia de 65 años o más"."""
    if age == "Total":
        return "de los hogares de España"
    return f"de los hogares con persona de referencia {'de ' if age[0].isdigit() else ''}{AGES[age].lower()}"


def _sit_14_subtitle(age: str, tenure: pd.DataFrame) -> str:
    last, first = tenure.index[-1], tenure.index[0]
    now, then = tenure.loc[last], tenure.loc[first]
    text = (f"En {last}, el {percent(now[MARKET])} {_of_households(age)} vive de alquiler a precio de mercado y el "
            f"{percent(now[BELOW])}, por debajo de ese precio; en propiedad, el {percent(now[OWNED])}. En {first} eran "
            f"el {percent(then[MARKET])}, el {percent(then[BELOW])} y el {percent(then[OWNED])}.")
    young = _tenure(YOUNG)
    if age == "Total" and last in young.index and pd.notna(young.loc[last, MARKET]):
        text += (f" Entre los hogares con persona de referencia de 16 a 29 años, el {percent(young.loc[last, MARKET])} "
                 "vive de alquiler a precio de mercado.")
    return text


def _sit_14_figure(tenure: pd.DataFrame) -> go.Figure:
    y_range = (0.0, 100.0)
    fig = line_figure(SIT_14_HEIGHT, y_title="% de hogares", y_format=".0f", y_range=y_range, right=SIT_14_RIGHT,
                      hover_period=YEAR)
    labels = []
    for regime, (name, color, short) in SIT_14_LINES.items():
        values = tenure[regime].dropna()
        line(fig, [date_of(p) for p in values.index], values, name=name, color=color, value_format="%{y:,.1f} %")
        last = ind.last_point(values)
        labels.append(EndLabel(date_of(last.period), last.value, f"{short}: {percent(last.value)}", color))
    end_labels(fig, labels, y_range=y_range, plot_height=area_height(SIT_14_HEIGHT))
    fig.update_yaxes(dtick=20)
    return fit_x(fig)


def sit_14(age: str = "Total") -> Chart:
    """% de hogares en propiedad, de alquiler (a precio de mercado y por debajo) y en cesión gratuita, por año, de
    todos los hogares o de un grupo de edad de la persona de referencia (ECV del INE, tabla 9994)."""
    tenure = _tenure(age)
    columns = {regime: f"{name} (%)" for regime, (name, _, _) in SIT_14_LINES.items()}
    columns |= {regime: f"{name} (%)" for regime, name in MORTGAGE.items()}
    table = tenure.reindex(columns=list(columns)).rename(columns=columns).rename_axis("periodo").reset_index()
    rows = rows_of(loaders.load_r06(), nivel="nacional", sexo="Ambos sexos", edad=age, tabla=R06_TABLE)
    split = min((tenure[regime].first_valid_index() for regime in MORTGAGE if regime in tenure), key=ind.period_number,
                default=None)
    return Chart(
        chart_id="SIT-14",
        subtitle=_sit_14_subtitle(age, tenure),
        figures=(_sit_14_figure(tenure),),
        table=spanish_periods(newest_first(table), label="Año"),
        note=loaders.source_note("R06", links=True, tables={"R06": tables_of(rows)}),
        warnings=(
            "Encuesta de Condiciones de Vida del INE. Mide hogares: la edad es la de la persona de referencia del "
            "hogar.",
            "Según el cuestionario de la encuesta (pregunta HA3), el alquiler por debajo del precio de mercado incluye "
            "las viviendas de renta antigua, y la cesión gratuita es la vivienda que el hogar usa sin pagar alquiler "
            "porque se la facilita un familiar u otra persona de fuera del hogar, una institución o una empresa "
            f"([cuestionario de 2024]({ECV_QUESTIONNAIRE}), p. 2).",
            *([f"La propiedad con y sin hipoteca va solo en la tabla de datos, desde {split}: el INE no la separa "
               f"antes en la tabla {R06_TABLE}."] if split else []),
        ),
        formats={name: formatter(1) for name in columns.values()},
    )


# --- SIT-15: sobrecarga del coste de la vivienda (Eurostat) -------------------------------------

TOTAL, MARKET_TENANTS = "Total", "Inquilinos a precio de mercado"
SIT_15_PANELS = {TOTAL: "Toda la población", MARKET_TENANTS: "Inquilinos a precio de mercado"}
SIT_15_PLACES = {"ES": (SPAIN, BLUE), EU: (EU_NAME, VERMILLION)}
SIT_15_HEIGHT, SIT_15_RIGHT, SIT_15_GAP = 420, 110, 0.16
OVERBURDEN = "https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Glossary:Housing_cost_overburden_rate"


@st.cache_data(show_spinner=False)
def _overburden() -> pd.DataFrame:
    r08 = loaders.load_r08()
    return r08[r08["codigo"].isin(SIT_15_PLACES) & r08["tenencia"].isin(SIT_15_PANELS)]


def _overburden_series(code: str, tenure: str) -> pd.Series:
    return ind.series_of(rows_of(_overburden(), codigo=code, tenencia=tenure))


def _sit_15_subtitle() -> str:
    spain, eu = _overburden_series("ES", TOTAL), _overburden_series(EU, TOTAL)
    tenants, eu_tenants = _overburden_series("ES", MARKET_TENANTS), _overburden_series(EU, MARKET_TENANTS)
    last, last_tenants = ind.last_point(spain), ind.last_point(tenants)  # dos datasets: pueden ir desfasados
    peak = ind.extreme(tenants)

    def eu_value(values: pd.Series, period: str) -> str:
        return f" (UE: {percent(values[period])})" if period in values.index else ""

    when = "" if last_tenants.period == last.period else f" en {last_tenants.period}"
    return (f"En {last.period}, el {percent(last.value)} de la población de España vive en hogares que dedican a la "
            f"vivienda más del 40 % de su renta disponible{eu_value(eu, last.period)}. Entre los inquilinos a precio "
            f"de mercado, el {percent(last_tenants.value)}{when}{eu_value(eu_tenants, last_tenants.period)}; el máximo "
            f"de España fue del {percent(peak.value)}, en {when_text(tenants, peak.value)}.")


def _flags_text(rows: pd.DataFrame, names: Mapping[str, str]) -> str:
    """"estimado (UE, toda la población, 2014–2018)..." con los años seguidos juntos, o vacío si no hay marcas."""
    return flags_text(rows, ["codigo", "tenencia"],
                      lambda code, tenure: f"{names[code]}, {SIT_15_PANELS.get(tenure, tenure).lower()}")


def _sit_15_figure() -> go.Figure:
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=SIT_15_GAP,
                        subplot_titles=list(SIT_15_PANELS.values()))
    plot_height = panel_layout(fig, SIT_15_HEIGHT)
    fig.update_layout(margin={"r": SIT_15_RIGHT}, hovermode="x unified")
    values = _overburden()["valor"]
    y_range = padded_range(values, include=[0], low=0, high=0.12)
    for col, tenure in enumerate(SIT_15_PANELS, start=1):
        labels = []
        for code, (name, color) in SIT_15_PLACES.items():
            series = _overburden_series(code, tenure)
            line(fig, [date_of(p) for p in series.index], series, name=name, color=color,
                 value_format="%{y:,.1f} %", legend=col == 1, row=1, col=col)
            last = ind.last_point(series)
            labels.append(EndLabel(date_of(last.period), last.value, f"{name}: {percent(last.value)}", color))
        end_labels(fig, labels, y_range=y_range, plot_height=plot_height, row=1, col=col)
    fig.update_yaxes(range=list(y_range), automargin=True, tickformat=".0f")
    fig.update_yaxes(title_text="% de la población", col=1)
    fig.update_xaxes(automargin=True, hoverformat=YEAR)
    return fit_x(fig)


def sit_15() -> Chart:
    """% de la población con sobrecarga del coste de la vivienda (más del 40 % de la renta disponible), en toda la
    población y entre los inquilinos a precio de mercado, España y la UE, por año (Eurostat)."""
    rows = _overburden()
    table = rows.pivot_table(index="periodo", columns=["tenencia", "codigo"], values="valor", aggfunc="first")
    columns = {(tenure, code): f"{SIT_15_PANELS[tenure]}: {SIT_15_PLACES[code][0]} (%)"
               for tenure in SIT_15_PANELS for code in SIT_15_PLACES}
    table = table.reindex(columns=list(columns))
    table.columns = list(columns.values())
    table = table.rename_axis("periodo").reset_index()
    warnings = [
        "Sobrecarga: el coste total de la vivienda pasa del 40 % de la renta disponible del hogar, los dos netos de "
        f"ayudas a la vivienda ([glosario de Eurostat]({OVERBURDEN})). Mide personas, no hogares.",
    ]
    eu_start = _overburden_series(EU, TOTAL).index[0]
    warnings.append(f"La serie de la UE (27 países) empieza en {eu_start}.")
    flags = _flags_text(rows, {code: name for code, (name, _) in SIT_15_PLACES.items()})
    if flags:
        warnings.append(f"Marcas de Eurostat: {flags}.")
    return Chart(
        chart_id="SIT-15",
        subtitle=_sit_15_subtitle(),
        figures=(_sit_15_figure(),),
        table=spanish_periods(newest_first(table), label="Año"),
        note=loaders.source_note("R08", links=True, tables={"R08": tables_of(rows)}),
        warnings=tuple(warnings),
        formats={name: formatter(1) for name in columns.values()},
    )


# --- SIT-16: propietarios e inquilinos en la UE (Eurostat) --------------------------------------

# Régimen de R07: nombre en la leyenda, color y color de la cifra dentro de la barra. Los dos de propiedad en azules,
# los dos de alquiler en cálidos; cada tramo lleva su cifra si cabe (el color no es la única señal, regla 11).
SIT_16_PARTS = {
    "Propietarios sin hipoteca ni préstamo": ("En propiedad, sin hipoteca", BLUE, "white"),
    "Propietarios con hipoteca o préstamo": ("En propiedad, con hipoteca", SKY, INK),
    "Inquilinos a precio de mercado": ("De alquiler a precio de mercado", VERMILLION, "white"),
    "Inquilinos a precio reducido o gratis": ("De alquiler reducido o gratis", ORANGE, INK),
}
OWNERS, TENANTS = "Propietarios", "Inquilinos"
ROW_HEIGHT, SIT_16_TOP = 28, 120  # arriba, la leyenda (dos filas como mucho) y el eje x con su título


@st.cache_data(show_spinner=False)
def _tenure_eu() -> tuple[pd.DataFrame, str, pd.DataFrame]:
    """% de la población por régimen de tenencia en el último año con dato de la UE, por país (y la UE), del más
    propietario al menos; el año y las filas de ese año."""
    r07 = loaders.load_r07()
    r07 = r07[(r07["nivel"] == "pais") | (r07["codigo"] == EU)]  # los países y la UE, sin otros agregados
    both = r07[r07["codigo"].isin([EU, "ES"])].groupby("periodo")["codigo"].nunique()
    year = max(both.index[both == 2], key=ind.period_number)  # el último año con la UE y con España
    rows = r07[r07["periodo"] == year]
    wide = rows.pivot_table(index=["codigo", "territorio"], columns="tenencia", values="valor", aggfunc="first")
    wide.columns.name = None
    wide = wide.reset_index().sort_values([OWNERS, "territorio"], ascending=[False, True]).reset_index(drop=True)
    wide["nombre"] = [EU_NAME if code == EU else name for code, name in zip(wide["codigo"], wide["territorio"])]
    return wide, year, rows


def _sit_16_subtitle(table: pd.DataFrame, year: str) -> str:
    spain, eu = table.set_index("codigo").loc["ES"], table.set_index("codigo").loc[EU]
    countries = table[table["codigo"] != EU].reset_index(drop=True)
    place = int(ind.ranks(countries[OWNERS])[countries["codigo"] == "ES"].iloc[0])
    scope = "" if len(countries) == EU_MEMBERS else " con dato"
    return (f"En {year}, el {percent(spain[OWNERS])} de la población de España vive en una vivienda en propiedad, "
            f"frente al {percent(eu[OWNERS])} en la UE; España ocupa el puesto {place} de los {len(countries)} países"
            f"{scope} por el % de población que vive en propiedad. De alquiler a precio de mercado vive el "
            f"{percent(spain[MARKET_TENANTS])} (UE: {percent(eu[MARKET_TENANTS])}).")


def _sit_16_figure(table: pd.DataFrame, year: str) -> go.Figure:
    labels = [f"<b>{name}</b>" if code in ("ES", EU) else name for code, name in zip(table["codigo"], table["nombre"])]
    fig = go.Figure(layout={"template": "none"})
    for tenure, (name, color, text_color) in SIT_16_PARTS.items():
        fig.add_bar(x=table[tenure], y=labels, orientation="h", name=name, marker={"color": color, "line":
                    {"color": "white", "width": 0.5}}, customdata=table["nombre"], texttemplate="%{x:.0f}",
                    textposition="inside", insidetextanchor="middle", textangle=0,
                    textfont={"size": 11, "color": text_color},
                    hovertemplate=f"%{{customdata}}<br>{name}: %{{x:,.1f}} %<extra></extra>")
    fig.update_layout(barmode="stack", height=ROW_HEIGHT * len(table) + SIT_16_TOP + 16, separators=",.",
                      paper_bgcolor="white", plot_bgcolor="white", font={"family": FONT, "size": 13, "color": INK},
                      bargap=0.2, margin={"l": 8, "r": 16, "t": SIT_16_TOP, "b": 8}, hovermode="closest",
                      uniformtext={"minsize": 10, "mode": "hide"},  # sin cifra en los tramos donde no cabe
                      hoverlabel={"bgcolor": "white", "bordercolor": AXIS, "font": {"family": FONT, "color": INK}},
                      legend={"orientation": "h", "x": 0, "xanchor": "left", "y": 0.995, "yanchor": "top",
                              "yref": "container", "traceorder": "normal", "font": {"size": 13, "color": INK}})
    fig.update_yaxes(autorange="reversed", type="category", tickfont={"size": 12, "color": INK}, ticks="",
                     automargin=True, fixedrange=True)
    fig.update_xaxes(range=[0, 100], dtick=25, ticksuffix=" %", tickfont={"color": MUTED}, showgrid=True,
                     gridcolor="#E3E6EA", fixedrange=True, side="top",
                     title={"text": f"% de la población, {year}", "font": {"size": 12, "color": MUTED}})
    return fig


def sit_16() -> Chart:
    """% de la población por régimen de tenencia (propietarios con y sin hipoteca, inquilinos a precio de mercado y
    reducido) en los países de la UE y la UE, en el último año (Eurostat), del país con más propietarios al de menos."""
    table, year, rows = _tenure_eu()
    columns = {OWNERS: "En propiedad (%)", **{tenure: f"{name} (%)" for tenure, (name, _, _) in SIT_16_PARTS.items()},
               TENANTS: "De alquiler (%)"}
    listing = table[["nombre", *columns]].rename(columns={"nombre": "País", **columns})
    flagged = rows[rows["bandera"].isin(EUROSTAT_FLAGS)]
    warnings = ["Mide personas, no hogares: el % de la población que vive en cada régimen (encuesta de condiciones "
                "de vida de la UE). La del INE (SIT-14) da el % de hogares, y por eso sus cifras de España no "
                "coinciden con estas."]
    if not flagged.empty:
        names = table.set_index("codigo")["nombre"]
        marks = [f"{names[code]} ({', '.join(sorted({EUROSTAT_FLAGS[f] for f in group['bandera']}))})"
                 for code, group in flagged.groupby("codigo", sort=False)]
        warnings.append(f"Eurostat marca datos de {year}: {loaders.spanish_list(marks)}.")
    return Chart(
        chart_id="SIT-16",
        subtitle=_sit_16_subtitle(table, year),
        figures=(_sit_16_figure(table, year),),
        table=listing,
        note=loaders.source_note("R07", links=True),
        warnings=tuple(warnings),
        formats={name: formatter(1) for name in columns.values()},
    )
