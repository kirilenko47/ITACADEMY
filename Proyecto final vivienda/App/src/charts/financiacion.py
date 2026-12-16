"""Gráficos de la sección Financiación de la página Causas (T07c; `docs/PLAN-APP.md`, 6.4): CAU-14 a CAU-16.

Como en `oferta.py`: una función por gráfico (`cau_14()` … `cau_16()`) que devuelve un `Chart` con el subtítulo
calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. Muestran cuánto cuesta una hipoteca, si
el crédito vive un auge como el de 2007 y cuánto deben los hogares por su vivienda. Coinciden en el tiempo con la
subida del precio; los textos no dicen que la causen (regla 9). Los tipos de interés van con dos decimales, como los
publica el INE (excepción a la regla 10); los demás porcentajes, con uno. Los cálculos están en
`src/data/indicadores.py`; las piezas comunes, en `src/charts/comun.py`.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.charts.comun import (PANEL_TOP, PAST, above_below, area_height, date_of, date_range, line_figure, more_less,
                              newest_first, panel_layout, period_text, rates_text, rows_of, spanish_periods, tables_of,
                              when_text)
from src.charts.estilo import (BLUE, GREEN, MONTH, ORANGE, QUARTER, VERMILLION, Chart, EndLabel, end_labels, euros,
                               formatter, line, marker, number, padded_range, percent, reference_line)
from src.data import indicadores as ind
from src.data import loaders

TITLES = {
    "CAU-14": "¿Cuánto cuesta financiar una vivienda?",
    "CAU-15": "¿Es un auge del crédito como el de 2007?",
    "CAU-16": "¿Cuánto crédito tienen los hogares?",
}
RATE_DECIMALS = 2  # tipos de interés: dos decimales, como los da el INE (excepción a la regla 10)
MORTGAGE_METHOD = "https://www.ine.es/metodologia/t30/t3030149.pdf"  # metodología de la Estadística de Hipotecas
MORTGAGE_NOTE = (  # qué cuenta el INE: va en el aviso de CAU-14 y de CAU-15
    "Estadística de Hipotecas del INE: hipotecas constituidas sobre viviendas e inscritas en los registros de la "
    "propiedad. Cada una cuenta en el mes en que se inscribe, que no tiene por qué coincidir con el de la escritura "
    f"([metodología de marzo de 2014]({MORTGAGE_METHOD}), pp. 6 y 8).")
BDE_REPORT = "Informe Anual 2025 del Banco de España, p. 132"
BDE_NOTE = "https://www.bde.es/webbe/es/estadisticas/compartido/docs/s15-nm.pdf"  # nota metodológica de su tabla 1.5
# (el texto la cita por el nombre de cada entrada: al leerla, la numeración de sus páginas no fue fiable)


def rate(value: float) -> str:
    """Un tipo de interés: "3,01 %"."""
    return percent(value, RATE_DECIMALS)


def _points(gap: float, decimals: int = RATE_DECIMALS) -> str:
    """Diferencia entre dos tipos: "1,25 puntos más" / "0,40 puntos menos" / "lo mismo"."""
    if round(gap, decimals) > 0:
        return f"{number(gap, decimals)} puntos más"
    if round(gap, decimals) < 0:
        return f"{number(-gap, decimals)} puntos menos"
    return "lo mismo"


def _first_full_year(values: pd.Series) -> tuple[str, float] | None:
    """El primer año completo de una serie mensual y su media, o None si no tiene ninguno."""
    means = ind.annual_mean(values.dropna())
    return (means.index[0], float(means.iloc[0])) if len(means) else None


# --- CAU-14: Euríbor, tipo de las hipotecas y tipo fijo -----------------------------------------

EURIBOR_NAME, EURIBOR_SHORT, EURIBOR_COLOR = "Euribor® a 12 meses", "Euríbor", BLUE
RATE_NAME, RATE_SHORT, RATE_COLOR = "Tipo medio al inicio de las hipotecas sobre viviendas", "Hipotecas", VERMILLION
FIXED_NAME, FIXED_COLOR = "Hipotecas sobre viviendas a tipo fijo", GREEN
CAU_14_PANELS = ("Tipos de interés (%)", "Hipotecas a tipo fijo (%)")  # cortos: caben en el móvil
CAU_14_HEIGHT, CAU_14_GAP, CAU_14_RIGHT = 640, 0.16, 130
CAU_14_COLUMNS = {"euribor": "Euríbor a 12 meses (%)",
                  "tipo": "Tipo medio al inicio, hipotecas sobre viviendas (%)",
                  "fijo_pct": "Hipotecas sobre viviendas a tipo fijo (%)"}
EURIBOR_BOE = ("BOE-A-2026-20519", "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-20519", "2026M09", 3.247)
EURIBOR_DECIMALS = 3  # la tabla da el Euríbor con tres decimales, como el BOE
BDE_RATES = {"2024": (3.3, 1), "2025": (2.75, 2)}  # TEDR de las nuevas operaciones hipotecarias y sus decimales,
# como los escribe el Informe Anual 2025 (p. 132), que cita la Memoria de la Central de Información de Riesgos 2025
BDE_FIXED, BDE_FIXED_YEAR = 80, "2025"  # % de las nuevas operaciones hipotecarias a tipo fijo (IA 2025, p. 132)


@st.cache_data(show_spinner=False)
def _costs() -> pd.DataFrame:
    """Euríbor (F06) y tipo medio al inicio y % a tipo fijo de las hipotecas sobre viviendas (F05), por mes."""
    return ind.mortgage_costs(loaders.load_f05(), loaders.load_f06())


def _drawn(costs: pd.DataFrame) -> pd.DataFrame:
    """Los meses que dibuja el gráfico: desde el primero con el tipo de las hipotecas (F05 empieza en 2009)."""
    first = costs["tipo"].first_valid_index()
    return costs.loc[first:] if first is not None else costs


def _cau_14_subtitle(costs: pd.DataFrame) -> str:
    table = costs.set_index("periodo")
    mortgages, fixed, euribor = (table[column].dropna() for column in ("tipo", "fijo_pct", "euribor"))
    last = ind.last_point(mortgages)
    text = (f"Las hipotecas sobre viviendas inscritas en el registro en {period_text(last.period)} tenían un tipo de "
            f"interés medio al inicio del {rate(last.value)}")
    low = ind.extreme(mortgages, highest=False)
    if low.period != last.period and round(low.value, RATE_DECIMALS) != round(last.value, RATE_DECIMALS):
        text += (f", {_points(last.value - low.value)} que su mínimo ({rate(low.value)}, en "
                 f"{when_text(mortgages, low.value)})")
    text += "."
    if not euribor.empty:
        newest = ind.last_point(euribor)
        if last.period in euribor.index:
            text += f" El Euríbor a 12 meses estaba ese mes en el {rate(euribor[last.period])}"
            text += (f", y en {period_text(newest.period)}, en el {rate(newest.value)}."
                     if newest.period != last.period else ".")
        else:
            text += f" El Euríbor a 12 meses estaba en el {rate(newest.value)} en {period_text(newest.period)}."
    if last.period in fixed.index:
        text += f" El {percent(fixed[last.period])} de esas hipotecas era a tipo fijo"
        first = _first_full_year(fixed)
        text += f", frente al {percent(first[1])} de media en {first[0]}." if first and first[0] != last.period[:4] \
            else "."
    return text


def _cau_14_figure(costs: pd.DataFrame) -> go.Figure:
    drawn = _drawn(costs)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=CAU_14_GAP, subplot_titles=CAU_14_PANELS)
    plot_height = panel_layout(fig, CAU_14_HEIGHT, legend=False)
    fig.update_layout(margin={"t": 40, "r": CAU_14_RIGHT})
    panel_height = (plot_height + PANEL_TOP - 40) * (1 - CAU_14_GAP) / 2
    # Panel 1: el Euríbor y el tipo medio al inicio de las hipotecas sobre viviendas, con el cero de referencia.
    labels, shown = [], []
    for column, name, short, color in (("euribor", EURIBOR_NAME, EURIBOR_SHORT, EURIBOR_COLOR),
                                       ("tipo", RATE_NAME, RATE_SHORT, RATE_COLOR)):
        values = drawn.set_index("periodo")[column].dropna()
        if values.empty:
            continue
        days = [date_of(p) for p in values.index]
        line(fig, days, values, name=name, color=color, value_format="%{y:,.2f} %", legend=False, row=1, col=1)
        labels.append(EndLabel(days[-1], values.iloc[-1], f"{short}: {rate(values.iloc[-1])}", color))
        shown.extend(values)
    top_range = padded_range(shown, include=[0], low=0.08, high=0.1)
    end_labels(fig, labels, y_range=top_range, plot_height=panel_height, row=1, col=1)
    first_day, last_day = date_of(drawn["periodo"].iloc[0]), date_of(drawn["periodo"].iloc[-1])
    if top_range[0] < 0:
        reference_line(fig, 0, first_day, last_day, row=1, col=1)
    fig.update_yaxes(range=list(top_range), title_text="%", tickformat=",.0f", row=1, col=1)
    # Panel 2: % de las hipotecas sobre viviendas a tipo fijo.
    fixed = drawn.set_index("periodo")["fijo_pct"].dropna()
    days = [date_of(p) for p in fixed.index]
    line(fig, days, fixed, name=FIXED_NAME, color=FIXED_COLOR, value_format="%{y:,.1f} %", legend=False, row=2, col=1)
    bottom_range = padded_range(fixed, include=[0], low=0, high=0.12)
    end_labels(fig, [EndLabel(days[-1], fixed.iloc[-1], percent(fixed.iloc[-1]), FIXED_COLOR)],
               y_range=bottom_range, plot_height=panel_height, row=2, col=1)
    fig.update_yaxes(range=list(bottom_range), title_text="% de las hipotecas", tickformat=",.0f", row=2, col=1)
    fig.update_xaxes(range=date_range(first_day, last_day), hoverformat=MONTH, automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _bank_rates_text(costs: pd.DataFrame) -> str:
    """El tipo y el % a tipo fijo del Banco de España (IA 2025, p. 132) frente a las medias del INE de esos años."""
    table = costs.set_index("periodo")
    means = {column: ind.annual_mean(table[column].dropna()) for column in ("tipo", "fijo_pct")}
    bank = [f"del {percent(value, decimals)} en {year}" for year, (value, decimals) in BDE_RATES.items()]
    text = (f"El Banco de España da un tipo medio efectivo (TEDR) de las nuevas operaciones hipotecarias "
            f"{loaders.spanish_list(bank)}, según la Memoria de la Central de Información de Riesgos 2025, y un "
            f"{percent(BDE_FIXED, 0)} de nuevas operaciones a tipo fijo en {BDE_FIXED_YEAR}, sin decir si sobre su número o su "
            f"importe ({BDE_REPORT}).")
    ours = [f"del {rate(means['tipo'][year])} en {year}" for year in BDE_RATES if year in means["tipo"].index]
    if ours:
        text += f" Con el INE, la media de los 12 meses del tipo es {loaders.spanish_list(ours)}"
        if BDE_FIXED_YEAR in means["fijo_pct"].index:
            text += f", y la del % a tipo fijo, del {percent(means['fijo_pct'][BDE_FIXED_YEAR])} en {BDE_FIXED_YEAR}"
        text += "."
    return (text + " Miden cosas distintas: el Banco de España, los préstamos nuevos que conceden las entidades; el "
            "INE, las hipotecas que se inscriben en el registro, con su tipo al inicio.")


def _cau_14_warnings(costs: pd.DataFrame) -> tuple[str, ...]:
    euribor = costs.set_index("periodo")["euribor"].dropna()
    code, url, month, value = EURIBOR_BOE
    drawn = _drawn(costs)
    return (
        MORTGAGE_NOTE + " El tipo medio al inicio es la media ponderada por el capital concedido (p. 12); si el "
        "porcentaje a tipo fijo se calcula sobre el número de hipotecas o sobre su importe, sin verificar.",
        "Euríbor a 12 meses: el dato mensual que difunde Eurostat (que sea la media de los días del mes, sin "
        "verificar). Lo calcula el European Money Markets Institute (EMMI), entidad privada; Euribor® es marca "
        "registrada de EMMI y sus datos solo se pueden usar con fines no comerciales. El Banco de España lo publica "
        "cada mes en el BOE como tipo oficial de "
        f"referencia del mercado hipotecario (el de {period_text(month)}, {percent(value, EURIBOR_DECIMALS)}, en el "
        f"[{code}]({url})).",
        _bank_rates_text(costs),
        f"Las líneas empiezan en {period_text(drawn['periodo'].iloc[0])}, el primer mes del tipo de las hipotecas; la "
        f"tabla da el Euríbor desde {period_text(euribor.index[0])}.",
    )


def _cau_14_table(costs: pd.DataFrame) -> pd.DataFrame:
    table = costs[["periodo", *CAU_14_COLUMNS]].rename(columns=CAU_14_COLUMNS)
    return spanish_periods(newest_first(table), label="Mes")


def _cau_14_note() -> str:
    f05 = rows_of(loaders.load_f05(), nivel="nacional", naturaleza=ind.F_HOMES)
    f05 = f05[f05["medida"].isin([ind.F05_RATE, ind.F05_SHARE])]
    return loaders.source_note("F05", "F06", links=True, tables={"F05": tables_of(f05)})


def cau_14() -> Chart:
    """Dos paneles por mes: Euríbor a 12 meses (F06) y tipo medio al inicio de las hipotecas sobre viviendas (F05),
    y % de esas hipotecas a tipo fijo (F05)."""
    costs = _costs()
    if costs["tipo"].dropna().empty:
        raise ValueError("CAU-14 sin el tipo de las hipotecas")
    return Chart(
        chart_id="CAU-14",
        subtitle=_cau_14_subtitle(costs),
        figures=(_cau_14_figure(costs),),
        table=_cau_14_table(costs),
        note=_cau_14_note(),
        warnings=_cau_14_warnings(costs),
        formats={CAU_14_COLUMNS["euribor"]: formatter(EURIBOR_DECIMALS), CAU_14_COLUMNS["tipo"]: formatter(2),
                 CAU_14_COLUMNS["fijo_pct"]: formatter(1)},
    )


# --- CAU-15: hipotecas, importe medio e hipotecas por compraventa -------------------------------

COUNT_NAME, COUNT_COLOR = "Hipotecas sobre viviendas", GREEN
NOMINAL_NAME, NOMINAL_COLOR = "En euros corrientes", BLUE
REAL_COLOR = VERMILLION  # el real, como en SIT-01
RATIO_NAME, RATIO_COLOR = "Hipotecas por cada 100 compraventas", ORANGE
CAU_15_PANELS = ("Hipotecas sobre viviendas en 12 meses", "Importe medio, nominal y real (€)",
                 "Hipotecas por cada 100 compraventas")  # cortos: caben en el móvil
END_NAMES = {"importe_medio": "Nominal", "importe_real": "Real"}  # etiquetas finales del panel 2, como en SIT-01
CAU_15_HEIGHT, CAU_15_GAP, CAU_15_RIGHT = 820, 0.1, 130
BDE_MORTGAGED = {"2007": 70, "2013": 45, "2025": 52}  # % de compras de vivienda con financiación hipotecaria (IA
# 2025, p. 132: "en torno al 52 %" en 2025, "del 70 %" en 2007 y "alrededor del 45 %" en 2013)
BDE_GROWTH, BDE_GROWTH_YEAR = {"hipotecas": 14, "importe": 27.5}, "2025"  # IA 2025, p. 132: el número de hipotecas
# "aumentó un 14 %" y el flujo de nuevo crédito hipotecario a los hogares para comprar vivienda "creció un 27,5 %"


@st.cache_data(show_spinner=False)
def _boom() -> tuple[pd.DataFrame, str]:
    """Hipotecas sobre viviendas (F04) y compraventas registradas (F01) por mes, con el mes de los euros reales."""
    return ind.mortgage_boom(loaders.load_f04(), loaders.load_f01(), loaders.load_p09())


def _real_name(base: str) -> str:
    return f"En euros de {period_text(base)} (descontada la inflación)"


def _count_text(sums: pd.Series) -> str:
    last = ind.last_point(sums)
    text = (f"En los 12 meses hasta {period_text(last.period)} se inscribieron {number(last.value)} hipotecas sobre "
            "viviendas")
    parts = []
    year_ago = ind.annual_change(sums).get(last.period)
    if year_ago is not None and not pd.isna(year_ago):
        parts.append(f"{more_less(year_ago)} un año antes")
    peak = ind.extreme(sums)
    if peak.period != last.period:  # el máximo, al final: su inciso no separa las dos comparaciones
        parts.append(f"{more_less(ind.change(last.value, peak.value))} en los 12 meses hasta "
                     f"{period_text(peak.period)}, el máximo ({number(peak.value)})")
    return text + (", " + " y ".join(parts) if parts else "") + "."


def _amount_text(boom: pd.DataFrame, base: str) -> str:
    """El importe medio del último mes, si es récord en euros corrientes, y frente al máximo descontada la inflación."""
    table = boom.set_index("periodo")
    nominal, real = table["importe_medio"].dropna(), table["importe_real"].dropna()
    last = ind.last_point(nominal)
    record = ind.record_since(nominal) is None
    text = f" Su importe medio fue de {euros(last.value, '€')}"
    if last.period not in real.index:
        return text + (", el más alto de la serie en euros corrientes." if record else ".")
    peak = ind.extreme(real)
    if peak.period == last.period:
        return text + (", el más alto de la serie en euros corrientes y descontada la inflación." if record
                       else ", el más alto de la serie descontada la inflación.")
    text += ", el más alto de la serie en euros corrientes, pero" if record else ";"
    gap = ind.change(real[last.period], peak.value)
    when = f"los 12 meses hasta {period_text(peak.period)} ({euros(peak.value, '€')})"
    compared = f"iguala el de {when}" if round(gap, 1) == 0 else f"queda {above_below(gap)} del de {when}"
    return text + f" en euros de {period_text(base)} {compared}, su máximo descontada la inflación."


def _ratio_text(ratio: pd.Series) -> str:
    last = ind.last_point(ratio)
    text = (f" Por cada 100 compraventas de viviendas registradas hubo {number(last.value, 1)} hipotecas sobre "
            "viviendas")
    peak = ind.extreme(ratio)
    if peak.period != last.period:
        text += f", frente a {number(peak.value, 1)} en los 12 meses hasta {period_text(peak.period)}, el máximo"
    return text + "."


def _cau_15_subtitle(boom: pd.DataFrame, base: str) -> str:
    table = boom.set_index("periodo")
    text = _count_text(table["hipotecas"].dropna()) + _amount_text(boom, base)
    ratio = table["por_100"].dropna()
    return text + (_ratio_text(ratio) if not ratio.empty else "")


def _cau_15_figure(boom: pd.DataFrame, base: str) -> go.Figure:
    table = boom.set_index("periodo")
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=CAU_15_GAP, subplot_titles=CAU_15_PANELS)
    plot_height = panel_layout(fig, CAU_15_HEIGHT, legend=False)
    fig.update_layout(margin={"t": 40, "r": CAU_15_RIGHT})
    panel_height = (plot_height + PANEL_TOP - 40) * (1 - 2 * CAU_15_GAP) / 3
    # Panel 1: hipotecas sobre viviendas en 12 meses, con su máximo.
    sums = table["hipotecas"].dropna()
    days = [date_of(p) for p in sums.index]
    line(fig, days, sums, name=COUNT_NAME, color=COUNT_COLOR, value_format="%{y:,.0f}", legend=False, row=1, col=1)
    peak = ind.extreme(sums)
    count_range = padded_range(sums, include=[0], low=0, high=0.25)  # aire para la etiqueta del máximo
    if peak.period != sums.index[-1]:  # la etiqueta, encima y a la derecha: no tapa la línea, que baja después
        marker(fig, date_of(peak.period), peak.value, color=COUNT_COLOR, text=f"Máximo: {number(peak.value)}",
               position="top right", row=1, col=1)
    end_labels(fig, [EndLabel(days[-1], sums.iloc[-1], number(sums.iloc[-1]), COUNT_COLOR)], y_range=count_range,
               plot_height=panel_height, row=1, col=1)
    fig.update_yaxes(range=list(count_range), title_text="Hipotecas", tickformat=",.0f", row=1, col=1)
    # Panel 2: importe medio, en euros corrientes y en euros del último mes con IPC.
    labels, amounts = [], []
    for column, name, color in (("importe_medio", NOMINAL_NAME, NOMINAL_COLOR),
                                ("importe_real", _real_name(base), REAL_COLOR)):
        values = table[column].dropna()
        if values.empty:
            continue
        days = [date_of(p) for p in values.index]
        line(fig, days, values, name=name, color=color, value_format="%{y:,.0f} €", legend=False, row=2, col=1)
        labels.append(EndLabel(days[-1], values.iloc[-1], f"{END_NAMES[column]}: {euros(values.iloc[-1], '€')}",
                               color))
        amounts.extend(values)
    amount_range = padded_range(amounts, include=[0], low=0, high=0.1)
    end_labels(fig, labels, y_range=amount_range, plot_height=panel_height, row=2, col=1)
    fig.update_yaxes(range=list(amount_range), title_text="Euros", tickformat=",.0f", row=2, col=1)
    # Panel 3: hipotecas por cada 100 compraventas registradas, con la línea de 100 (el aviso dice qué marca: su
    # texto no cabe en el móvil).
    ratio = table["por_100"].dropna()
    if not ratio.empty:
        days = [date_of(p) for p in ratio.index]
        line(fig, days, ratio, name=RATIO_NAME, color=RATIO_COLOR, value_format="%{y:,.1f}", legend=False, row=3,
             col=1)
        ratio_range = padded_range(ratio, include=[0, 100], low=0, high=0.1)
        reference_line(fig, 100, days[0], days[-1], row=3, col=1)
        end_labels(fig, [EndLabel(days[-1], ratio.iloc[-1], number(ratio.iloc[-1], 1), RATIO_COLOR)],
                   y_range=ratio_range, plot_height=panel_height, row=3, col=1)
        fig.update_yaxes(range=list(ratio_range), title_text="Por cada 100", tickformat=",.0f", row=3, col=1)
    first, last = date_of(sums.index[0]), date_of(table.index[-1])
    fig.update_xaxes(range=date_range(first, last), hoverformat=MONTH, automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _over_100(ratio: pd.Series) -> str:
    """Los años con más hipotecas que compraventas (sumas de diciembre por encima de 100): "2007–2011"."""
    years = [period[:4] for period, value in ratio.items() if period.endswith("M12") and value > 100]
    if not years:
        return ""
    spans = []
    for year in sorted({int(y) for y in years}):
        if spans and year == spans[-1][1] + 1:
            spans[-1][1] = year
        else:
            spans.append([year, year])
    return ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in spans)


def _bank_growth_text(table: pd.DataFrame) -> str:
    """El aumento de las hipotecas en el año del Banco de España (IA p. 132) frente al del INE, de diciembre a
    diciembre de las sumas de 12 meses. Vacío si falta uno de los dos diciembres."""
    year = BDE_GROWTH_YEAR
    now, before = f"{year}M12", f"{int(year) - 1}M12"
    columns = ["hipotecas", "importe"]
    if now not in table.index or before not in table.index or table.loc[[now, before], columns].isna().any().any():
        return ""
    count = ind.change(table.loc[now, "hipotecas"], table.loc[before, "hipotecas"])
    amount = ind.change(table.loc[now, "importe"], table.loc[before, "importe"])
    ine = rates_text([(count, "el número de hipotecas sobre viviendas inscritas"), (amount, "su importe")], verbs=PAST)
    return (f" El Banco de España da también, para {year}, un {percent(BDE_GROWTH['hipotecas'], 0)} más de hipotecas "
            f"y un {percent(BDE_GROWTH['importe'])} más de nuevo crédito hipotecario a los hogares para comprar "
            f"vivienda; con el INE, en {year} {ine}. Miden cosas distintas: el Banco de España, el crédito nuevo que "
            "conceden las entidades; el INE, las hipotecas sobre viviendas que se inscriben en el registro, sea cual "
            "sea su fin, en el mes de la inscripción.")


def _cau_15_warnings(boom: pd.DataFrame, base: str) -> tuple[str, ...]:
    table = boom.set_index("periodo")
    ratio = table["por_100"].dropna()
    over = _over_100(ratio)
    december = {year: ratio.get(f"{year}M12") for year in BDE_MORTGAGED}
    ours = [f"{number(value, 1)} en {year}" for year, value in december.items() if value is not None]
    bank = (f"El Banco de España estima que en torno al {percent(BDE_MORTGAGED['2025'], 0)} de las compras de vivienda "
            f"se financiaron con hipoteca en 2025, frente al {percent(BDE_MORTGAGED['2007'], 0)} de 2007 y alrededor "
            f"del {percent(BDE_MORTGAGED['2013'], 0)} de 2013 ({BDE_REPORT}; el informe no dice de qué estadística "
            "sale la cifra)")
    bank += (f"; el cociente del gráfico da {loaders.spanish_list(ours)}." if ours else ".") + _bank_growth_text(table)
    ratio_text = ("Hipotecas por cada 100 compraventas: cálculo propio, hipotecas sobre viviendas (F04) entre "
                  "compraventas de viviendas registradas (F01), las dos inscritas en el registro y en sumas de 12 "
                  "meses. No es el % de compras con hipoteca: el INE no publica para qué se pide cada hipoteca, y una "
                  "hipoteca y su compra no tienen por qué inscribirse el mismo mes")
    if not ratio.empty:
        ratio_text += ". La línea gris marca 100: tantas hipotecas como compraventas"
    ratio_text += (f"; en {over} hubo más hipotecas que compraventas." if over else ".")
    first_sum = table["hipotecas"].first_valid_index()
    spans = f"Cada punto suma los 12 meses que acaban en él: las hipotecas, desde {period_text(first_sum)}"
    spans += (f", y el cociente, desde {period_text(ratio.index[0])}, el primer mes con 12 meses de compraventas "
              "registradas." if not ratio.empty else ".")
    return (
        MORTGAGE_NOTE,
        ratio_text,
        bank,
        f"Importe medio: importe de las hipotecas sobre viviendas entre su número, en sumas de 12 meses. Nominal: en "
        f"euros corrientes. Real: en euros de {period_text(base)}, con los precios medios de los 12 meses hasta "
        f"{period_text(base)}; cada importe se multiplica por el IPC medio de esos 12 meses y se divide entre el de "
        "los suyos (P09).",
        spans,
    )


CAU_15_COLUMNS = {"hipotecas_mes": "Hipotecas sobre viviendas en el mes",
                  "importe_medio_mes": "Importe medio en el mes (€)",
                  "hipotecas": "Hipotecas sobre viviendas en 12 meses",
                  "importe_medio": "Importe medio en 12 meses (€)",
                  "importe_real": "Importe medio en 12 meses, en euros de {base} (€)",
                  "compraventas": "Compraventas registradas en 12 meses",
                  "por_100": "Hipotecas por cada 100 compraventas"}


def _cau_15_columns(base: str) -> dict[str, str]:
    return {column: name.format(base=period_text(base)) for column, name in CAU_15_COLUMNS.items()}


def _cau_15_table(boom: pd.DataFrame, base: str) -> pd.DataFrame:
    columns = _cau_15_columns(base)
    table = boom[["periodo", *columns]].rename(columns=columns)
    return spanish_periods(newest_first(table), label="Mes")


def _cau_15_note(boom: pd.DataFrame) -> str:
    months = boom["periodo"].tolist()
    f04 = rows_of(loaders.load_f04(), nivel="nacional", naturaleza=ind.F_HOMES)
    f01 = rows_of(loaders.load_f01(), nivel="nacional", regimen_estado=ind.F01_ALL)
    p09 = rows_of(loaders.load_p09(), nivel="nacional", medida=ind.P09_INDEX)
    return loaders.source_note("F04", "F01", "P09", treated=True, links=True,
                               tables={"F04": tables_of(f04), "F01": tables_of(f01[f01["frecuencia"] == "M"]),
                                       "P09": tables_of(p09[p09["periodo"].isin(months)])})


def cau_15() -> Chart:
    """Tres paneles por mes desde 2003, en sumas de 12 meses: hipotecas sobre viviendas (F04), su importe medio en
    euros corrientes y descontada la inflación (P09), e hipotecas por cada 100 compraventas registradas (F01)."""
    boom, base = _boom()
    if boom["hipotecas"].dropna().empty:
        raise ValueError("CAU-15 sin sumas de 12 meses de hipotecas")
    columns = _cau_15_columns(base)
    decimals = {"importe_medio_mes": 0, "importe_medio": 0, "importe_real": 0, "por_100": 1}
    return Chart(
        chart_id="CAU-15",
        subtitle=_cau_15_subtitle(boom, base),
        figures=(_cau_15_figure(boom, base),),
        table=_cau_15_table(boom, base),
        note=_cau_15_note(boom),
        warnings=_cau_15_warnings(boom, base),
        formats={name: formatter(decimals.get(column, 0)) for column, name in columns.items()},
    )


# --- CAU-16: crédito de los hogares para vivienda ------------------------------------------------

@dataclass(frozen=True)
class _CreditLine:
    """Una línea de CAU-16: de qué serie sale (F07, o F08 y su `medida`), su frecuencia, cómo se nombra y su formato."""

    series: str  # "F07" o "F08"
    measure: str  # `medida` de F08 (vacía en F07)
    kind: str  # frecuencia: "M" o "T"
    name: str  # leyenda, título del panel y columna de la tabla: corto, cabe en el móvil
    unit: str  # título del eje y y unidad de la columna
    decimals: int
    color: str


CREDIT_LINES = {
    "saldo": _CreditLine("F08", "Crédito para vivienda, % del PIB", "T",
                         "Saldo del crédito a los hogares para vivienda", "% del PIB", 1, BLUE),
    "tasa": _CreditLine("F08", "Crédito para vivienda, tasa interanual", "M",
                        "Variación en un año del crédito para vivienda", "%", 1, BLUE),
    "tipo": _CreditLine("F07", "", "M", "Tipo de los préstamos libres para vivienda", "%", RATE_DECIMALS,
                        VERMILLION),
    "dudosidad": _CreditLine("F08", "Ratio de dudosidad", "T", "Créditos dudosos a los hogares para vivienda",
                             "% del crédito", 1, ORANGE),
    "ltv": _CreditLine("F08", "Relación préstamo-valor", "T", "Relación préstamo-valor media",
                       "% del valor de tasación", 1, GREEN),
    "ltv80": _CreditLine("F08", "Préstamos con relación préstamo-valor > 80 %", "T",
                         "Préstamos de más del 80 % del valor", "% de los préstamos", 1, BLUE),
}


@dataclass(frozen=True)
class _CreditView:
    """Una vista de CAU-16: lo que dice el selector y las líneas que dibuja, cada una en su panel."""

    label: str
    lines: tuple[str, ...]


CAU_16_VIEWS = {
    "saldo": _CreditView("Saldo", ("saldo",)),
    "tasa": _CreditView("Crecimiento", ("tasa",)),
    "tipo": _CreditView("Tipo de interés", ("tipo",)),
    "dudosidad": _CreditView("Dudosidad", ("dudosidad",)),
    "ltv": _CreditView("Préstamo-valor", ("ltv", "ltv80")),
}
CAU_16_HEIGHT, CAU_16_PANEL, CAU_16_GAP, CAU_16_RIGHT = 440, 330, 0.14, 110
BDE_FLOW, BDE_STOCK = 27.5, 30  # nuevo crédito hipotecario a los hogares para vivienda en 2025 (+27,5 %) y saldo (30 %
# del PIB), en el Informe Anual 2025 (p. 132)
BDE_LTV, BDE_LTV_YEAR = 66.4, "2025"  # relación préstamo-valor de 2025 en el Informe Anual 2025 (p. 132)


@st.cache_data(show_spinner=False)
def _credit() -> dict[str, pd.Series]:
    """Las series de CAU-16, de España e indexadas por periodo."""
    sources = {"F07": loaders.load_f07(), "F08": loaders.load_f08()}
    series = {}
    for key, spec in CREDIT_LINES.items():
        filters = {"medida": spec.measure} if spec.measure else {}
        series[key] = ind.national_series(sources[spec.series], spec.kind, **filters).astype(float).dropna()
    return series


def _when(period: str, newest: str) -> str:
    """" (1T 2026)" si el periodo no es el de la frase; vacío si lo es."""
    return "" if period == newest else f" ({period_text(period)})"


def _cau_16_subtitle() -> str:
    credit = _credit()
    text, newest = "", None
    if not credit["saldo"].empty:
        stock = ind.last_point(credit["saldo"])
        newest = stock.period
        text = (f"En el {period_text(stock.period)}, el saldo del crédito a los hogares para comprar vivienda equivale "
                f"al {percent(stock.value)} del PIB")
        peak = ind.extreme(credit["saldo"])
        text += f", frente al {percent(peak.value)} del {period_text(peak.period)}, el máximo." \
            if peak.period != stock.period else ", el máximo de la serie."
    if not credit["tasa"].empty:
        growth = ind.last_point(credit["tasa"])
        size = round(growth.value, 1)
        verb = f"crece un {percent(growth.value)}" if size > 0 else f"baja un {percent(-growth.value)}" if size < 0 \
            else "no cambia"
        text += (f" En {period_text(growth.period)}, el crédito a los hogares para comprar vivienda {verb} en un "
                 "año.")
    if not credit["tipo"].empty:
        price = ind.last_point(credit["tipo"])
        text += (f" El tipo de los préstamos libres a hogares para comprar vivienda es del {rate(price.value)} en "
                 f"{period_text(price.period)}.")
    if not credit["dudosidad"].empty:
        bad = ind.last_point(credit["dudosidad"])
        text += (f" El {percent(bad.value)} del crédito en balance para comprar o rehabilitar vivienda es dudoso"
                 f"{_when(bad.period, newest)}")
        high = ind.extreme(credit["dudosidad"])
        text += f", frente al {percent(high.value)} del {period_text(high.period)}." if high.period != bad.period \
            else "."
    if not credit["ltv"].empty:
        ltv = ind.last_point(credit["ltv"])
        text += (f" Los préstamos nuevos son de media el {percent(ltv.value)} del valor de tasación"
                 f"{_when(ltv.period, newest)}")
        if ltv.period in credit["ltv80"].index:
            text += f", y el {percent(credit['ltv80'][ltv.period])} de los préstamos supera el 80 %"
        text += "."
    return text.strip()


def _credit_range(values: pd.Series) -> tuple[float, float]:
    """Rango del eje y de una línea de CAU-16: desde el 0, o con aire bajo su mínimo si baja de 0."""
    return padded_range(values, include=[0], low=0.08 if values.min() < 0 else 0, high=0.12)


def _credit_line(fig: go.Figure, key: str, plot_height: float, row: int | None = None) -> list[pd.Timestamp]:
    """Dibuja una línea de CAU-16 (en su panel, si `row`) con su etiqueta final y el 0 si lo cruza. Da sus fechas."""
    spec, values = CREDIT_LINES[key], _credit()[key]
    if values.empty:
        return []
    cell = {} if row is None else {"row": row, "col": 1}
    days = [date_of(p) for p in values.index]
    line(fig, days, values, name=spec.name, color=spec.color, value_format=f"%{{y:,.{spec.decimals}f}} %",
         legend=row is None, **cell)
    y_range = _credit_range(values)
    if y_range[0] < 0:
        reference_line(fig, 0, days[0], days[-1], **cell)
    end_labels(fig, [EndLabel(days[-1], values.iloc[-1], percent(values.iloc[-1], spec.decimals), spec.color)],
               y_range=y_range, plot_height=plot_height, **cell)
    fig.update_yaxes(range=list(y_range), title_text=spec.unit, tickformat=",.0f", **cell)
    return days


def _cau_16_figure(view_key: str) -> go.Figure:
    """Una vista de CAU-16: una línea con su leyenda, o una por panel (con su título) si son varias."""
    view = CAU_16_VIEWS[view_key]
    hover = MONTH if {CREDIT_LINES[key].kind for key in view.lines} == {"M"} else QUARTER
    if len(view.lines) == 1:
        key = view.lines[0]
        fig = line_figure(CAU_16_HEIGHT, y_title=CREDIT_LINES[key].unit, y_format=",.0f",
                          y_range=_credit_range(_credit()[key]), right=CAU_16_RIGHT, hover_period=hover)
        days = _credit_line(fig, key, area_height(CAU_16_HEIGHT))
    else:
        rows = len(view.lines)
        fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=CAU_16_GAP,
                            subplot_titles=[CREDIT_LINES[key].name for key in view.lines])
        plot_height = panel_layout(fig, CAU_16_PANEL * rows, legend=False)
        fig.update_layout(margin={"t": 40, "r": CAU_16_RIGHT})
        each = (plot_height + PANEL_TOP - 40) * (1 - CAU_16_GAP * (rows - 1)) / rows
        days = [day for row, key in enumerate(view.lines, start=1) for day in _credit_line(fig, key, each, row)]
    fig.update_xaxes(range=date_range(min(days), max(days)), hoverformat=hover, automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _cau_16_warnings() -> tuple[str, ...]:
    credit = _credit()
    entry = f"[nota metodológica]({BDE_NOTE}), entrada"
    ltv = (f"Relación préstamo-valor: el principal de cada préstamo nuevo entre el valor de tasación para subasta "
           f"registrado con la hipoteca ({entry} «Relación préstamo/Valor»); la elabora el Banco de España con datos "
           "del Colegio de Registradores. La entrada «Porcentaje de préstamos nuevos con RPV > 80%» repite esa "
           "definición.")
    means = ind.annual_mean(credit["ltv"]) if not credit["ltv"].empty else pd.Series(dtype=float)
    if BDE_LTV_YEAR in means.index:
        ltv += (f" El Banco de España dice que la ratio préstamo-valor «alcanzó el {percent(BDE_LTV)}» al hablar de "
                f"2024 y {BDE_LTV_YEAR}, sin dar el año de la cifra ni de qué estadística sale ({BDE_REPORT}); la media de los cuatro trimestres de {BDE_LTV_YEAR} de esta serie es del "
                f"{percent(means[BDE_LTV_YEAR])}.")
    return (
        "Saldo: lo que deben los hogares por sus créditos para comprar vivienda, no lo que se presta cada año. En "
        f"2025, el nuevo crédito hipotecario a los hogares para comprar vivienda creció un {percent(BDE_FLOW)} y el "
        f"saldo bajó al {percent(BDE_STOCK, 0)} del PIB; el Banco de España lo explica con «el mayor ritmo de "
        f"amortizaciones en 2025» ({BDE_REPORT}). Incluye el crédito para adquisición y rehabilitación de viviendas, "
        f"en balance y titulizado ({entry} «Crédito a los hogares para la adquisición de viviendas»).",
        "Tipo de interés: el Banco de España llama a la serie «tipo de los préstamos libres para adquisición de "
        f"vivienda de hogares». En su [nota metodológica]({BDE_NOTE}), la entrada «Tipo de interés de los nuevos "
        "préstamos vivienda» es la TAE de los nuevos préstamos a hogares para adquisición de vivienda (hasta diciembre "
        "de 2002, los tipos que declaraban las entidades; desde enero de 2003, los de la Circular 4/2002 del Banco "
        "de España), pero no da el código de la serie: que sea esta, sin verificar.",
        "Créditos dudosos: en % de los préstamos y créditos a los hogares para adquisición y rehabilitación de "
        f"vivienda; solo los que están en balance ({entry} «Créditos dudosos a los hogares para la adquisición y "
        "rehabilitación de viviendas»).",
        ltv,
    )


def _cau_16_table(view_key: str) -> tuple[pd.DataFrame, dict]:
    view, credit = CAU_16_VIEWS[view_key], _credit()
    columns = {key: f"{CREDIT_LINES[key].name} ({CREDIT_LINES[key].unit})" for key in view.lines}
    table = pd.DataFrame({columns[key]: credit[key] for key in view.lines}).rename_axis("periodo").reset_index()
    monthly = all(CREDIT_LINES[key].kind == "M" for key in view.lines)
    table = spanish_periods(newest_first(table), label="Mes" if monthly else "Trimestre")
    return table, {columns[key]: formatter(CREDIT_LINES[key].decimals) for key in view.lines}


def cau_16(view_key: str = "saldo") -> Chart:
    """Crédito de los hogares para vivienda (F08) y tipo de los préstamos para vivienda (F07): la vista elegida en el
    gráfico y la tabla, y las cifras de todas en el subtítulo (como CAU-10)."""
    if view_key not in CAU_16_VIEWS:
        raise ValueError(f"CAU-16 no tiene la vista {view_key!r}")
    if all(_credit()[key].empty for key in CAU_16_VIEWS[view_key].lines):
        raise ValueError(f"CAU-16 sin datos de la vista {view_key!r}")
    table, formats = _cau_16_table(view_key)
    return Chart(
        chart_id="CAU-16",
        subtitle=_cau_16_subtitle(),
        figures=(_cau_16_figure(view_key),),
        table=table,
        note=loaders.source_note("F08", "F07", links=True),  # el subtítulo cita las dos en todas las vistas
        warnings=_cau_16_warnings(),
        formats=formats,
    )
