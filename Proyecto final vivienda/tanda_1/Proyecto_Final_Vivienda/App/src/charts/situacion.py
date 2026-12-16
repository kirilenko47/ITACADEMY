"""Gráficos de la página Situación: precio de compra y compraventas (T06a; `docs/PLAN-APP.md`, 5.1 y 5.2).

Una función por gráfico, con el ID en el nombre (`sit_01()` … `sit_07()`). Cada una devuelve un `Chart`
(`src/charts/estilo.py`): las figuras de Plotly, el subtítulo con la respuesta, la tabla de datos, los avisos y el
pie de fuente. El subtítulo y los avisos llevan cifras que el código calcula con los datos (regla 3). Los cálculos
están en `src/data/indicadores.py`; aquí se eligen las filas, se escriben los textos y se dibuja. Cada gráfico arma
sus piezas: el texto (`_sit_0X_subtitle`), la figura (`_sit_0X_figure`), la tabla, los avisos y el pie. Las piezas que
comparten con otras secciones (periodos, textos de tasas, figura de líneas, ranking de provincias) están en
`src/charts/comun.py`.
"""
from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import partial

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.charts.comun import (LEGEND_BOTTOM, LEGEND_TOP, MAP_HEIGHT, MAP_TABLE, NATIONAL, PERFECT, SPAIN, X_TICKS,
                              above_below, area_height, date_of, decimal_formats, ends_text, fit_x,
                              how_many, level_of, line_figure, more_less, newest_first, period_text, province_map,
                              ranking_figure, rates_text, real_aside, rise, rows_of, spanish_periods, tables_of,
                              versus_peak)
from src.charts.estilo import (AXIS, BLUE, FONT, GREEN, GRID, INK, MONTH, MUTED, ORANGE, PURPLE, REFERENCE, SKY,
                               VERMILLION, Chart, EndLabel, choropleth, display_name, end_labels, euros, formatter,
                               in_place, line, marker, number, of_place, padded_range, percent, reference_line,
                               sentence, style)
from src.data import indicadores as ind
from src.data import loaders
from src.data.ine import fold

TITLES = {
    "SIT-01": "¿Cuánto ha subido el precio de compra?",
    "SIT-03": "¿Dónde es más cara la vivienda?",
    "SIT-04": "Treinta años de valor tasado",
    "SIT-05": "¿Sube más el precio en España que en Europa?",
    "SIT-06": "Valor tasado en los municipios grandes",
    "SIT-07": "¿Cuántas viviendas se venden?",
}


# --- SIT-01: precio de compra, nominal y real ---------------------------------------------------

HOUSING = {"General": "General", "Vivienda nueva": "Nueva", "Vivienda segunda mano": "Segunda mano"}
HOUSING_TEXT = {"General": "la vivienda", "Vivienda nueva": "la vivienda nueva",
                "Vivienda segunda mano": "la vivienda de segunda mano"}
COMPARE = "Nueva frente a segunda mano"  # vista pedida por el usuario (2026-10-13): los dos tipos, cada uno en su panel
SIT_01_VIEWS = [*HOUSING, COMPARE]
PEAK = ("2007T1", "2013T4")  # SIT-01: el máximo del ciclo anterior se busca entre estos trimestres
NOMINAL_NAME, REAL_NAME = "Nominal", "Real (descontada la inflación)"
END_NAMES = {"nominal": "Nominal", "real": "Real"}  # nombre corto en la etiqueta final de cada línea
SIT_01_HEIGHT, SIT_01_RIGHT, COMPARE_GAP = 440, 110, 0.16  # el hueco entre paneles deja sitio a las etiquetas


@st.cache_data(show_spinner=False)
def _real_prices() -> pd.DataFrame:
    return ind.real_price_index(loaders.load_p01(), loaders.load_p09())


def sit_01_places() -> dict[str, str]:
    """Territorios del selector: España y las comunidades, en el orden de su código del INE."""
    places = _real_prices()[["nivel", "codigo", "territorio"]].drop_duplicates()
    regions = places[places["nivel"] == "ccaa"].sort_values("codigo")
    return {NATIONAL: SPAIN} | {row.codigo: display_name(row.territorio) for row in regions.itertuples()}


def sit_01_views(territory: str = NATIONAL) -> list[str]:
    """Vistas del selector con datos en el territorio: de Ceuta y Melilla, el INE solo da el índice general."""
    types = set(rows_of(_real_prices(), nivel=level_of(territory), codigo=territory)["tipo_vivienda"])
    views = [view for view in HOUSING if view in types]
    return [*views, COMPARE] if {"Vivienda nueva", "Vivienda segunda mano"} <= types else views


@dataclass(frozen=True)
class _Prices:
    """IPV nominal y real de un territorio y un tipo de vivienda, con su máximo de 2007–2013 y su último dato."""

    nominal: pd.Series
    real: pd.Series
    cpi: pd.Series
    peaks: dict[str, ind.Point]
    lasts: dict[str, ind.Point]
    first: str

    def gap(self, kind: str) -> float:
        return ind.change(self.lasts[kind].value, self.peaks[kind].value)

    def annual(self, kind: str) -> float:
        """Variación en un año del último dato (vacía si falta el trimestre de un año antes)."""
        values = self.nominal if kind == "nominal" else self.real
        return float(ind.annual_change(values.dropna()).loc[self.lasts[kind].period])

    def annual_text(self) -> str:
        """"sube un 12,2 % (un 8,9 % descontada la inflación)", o nada si falta el dato de un año antes."""
        nominal, real = self.annual("nominal"), self.annual("real")
        if pd.isna(nominal) or pd.isna(real):
            return ""
        return f"{rise(nominal)} ({real_aside(nominal, real)})"


def _prices(territory: str, housing: str) -> _Prices:
    rows = rows_of(_real_prices(), nivel=level_of(territory), codigo=territory, tipo_vivienda=housing)
    if rows.empty:
        raise ValueError(f"SIT-01 sin datos de {territory} ({housing})")
    rows = rows.set_index("periodo").loc[sorted(rows["periodo"], key=ind.period_number)]
    nominal, real = rows["nominal"], rows["real"]
    peaks = {"nominal": ind.extreme(nominal, *PEAK), "real": ind.extreme(real, *PEAK)}
    lasts = {"nominal": ind.last_point(nominal), "real": ind.last_point(real)}
    return _Prices(nominal, real, rows["ipc"], peaks, lasts, rows.index[0])


def _peak_text(prices: _Prices, kind: str) -> str:
    peak = prices.peaks[kind].period
    return f"{period_text(peak)}, primer dato del IPV" if peak == prices.first else period_text(peak)


def _sit_01_single(name: str, housing: str, prices: _Prices) -> str:
    last_n, last_r = prices.lasts["nominal"], prices.lasts["real"]
    when_real = "" if last_r.period == last_n.period else f" (último dato: {period_text(last_r.period)})"
    annual = prices.annual_text()
    return (
        f"{sentence(in_place(name))}, el precio de {HOUSING_TEXT[housing]} en el {period_text(last_n.period)} "
        f"{versus_peak(prices.gap('nominal'))} de 2007–2013 ({_peak_text(prices, 'nominal')}). "
        f"Descontada la inflación{when_real}, {versus_peak(prices.gap('real'))} real "
        f"({_peak_text(prices, 'real')})." + (f" En el último año, {annual}." if annual else "")
    )


def _sit_01_compare(name: str, new: _Prices, used: _Prices) -> str:
    last = new.lasts["nominal"].period
    annual = (f"en el último año (hasta el {period_text(last)}), la vivienda nueva {new.annual_text()} y la de segunda "
              f"mano {used.annual_text()}. " if new.annual_text() and used.annual_text() else
              f"en el {period_text(last)}, ")
    return (
        f"{sentence(in_place(name))}, {annual}"
        f"{sentence('frente') if annual.endswith('. ') else 'frente'} a su máximo de 2007–2013, la nueva está "
        f"{above_below(new.gap('nominal'))} en nominal y {above_below(new.gap('real'))} en real; la de segunda "
        f"mano, {above_below(used.gap('nominal'))} y {above_below(used.gap('real'))}."
    )


def _draw_prices(fig: go.Figure, prices: _Prices, *, y_range: tuple[float, float], plot_height: float,
                 legend: bool = True, row: int | None = None, col: int | None = None, short: bool = False) -> None:
    """Las dos líneas, el máximo de cada una con su referencia y las etiquetas finales con nombre y valor."""
    x = [date_of(p) for p in prices.nominal.index]
    line(fig, x, prices.nominal, name=NOMINAL_NAME, color=BLUE, value_format="%{y:,.1f}", legend=legend, row=row,
         col=col)
    line(fig, x, prices.real, name=REAL_NAME, color=VERMILLION, value_format="%{y:,.1f}", legend=legend, row=row,
         col=col)
    labels = []
    for kind, color in (("nominal", BLUE), ("real", VERMILLION)):
        peak, last = prices.peaks[kind], prices.lasts[kind]
        reference_line(fig, peak.value, date_of(peak.period), date_of(last.period), row=row, col=col)
        marker(fig, date_of(peak.period), peak.value, color=color,
               text=f"{'Máx.' if short else 'Máximo,'} {period_text(peak.period)}", row=row, col=col)
        labels.append(EndLabel(date_of(last.period), last.value, f"{END_NAMES[kind]}: {number(last.value, 1)}", color))
    end_labels(fig, labels, y_range=y_range, plot_height=plot_height, row=row, col=col)


def _single_figure(prices: _Prices) -> go.Figure:
    y_range = padded_range([*prices.nominal, *prices.real], high=0.14)
    fig = line_figure(SIT_01_HEIGHT, y_title="Índice, 2025 = 100", y_format=",.0f", y_range=y_range,
                       right=SIT_01_RIGHT)
    _draw_prices(fig, prices, y_range=y_range, plot_height=area_height(SIT_01_HEIGHT))
    return fit_x(fig)


def _compare_figure(new: _Prices, used: _Prices) -> go.Figure:
    """Dos paneles con la misma escala, la vivienda nueva y la de segunda mano, y una sola leyenda encima."""
    y_range = padded_range([*new.nominal, *new.real, *used.nominal, *used.real], high=0.14)
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=COMPARE_GAP,
                        subplot_titles=["Vivienda nueva", "Vivienda de segunda mano"])
    fig.update_layout(template="none")
    style(fig, height=SIT_01_HEIGHT, y_title="Índice, 2025 = 100", right=SIT_01_RIGHT)
    top = LEGEND_TOP + 30  # la leyenda va encima de los títulos de los paneles
    fig.update_layout(margin={"t": top}, legend={"y": 0.99, "yanchor": "top", "yref": "container"})
    fig.update_yaxes(range=list(y_range), automargin=True)
    fig.update_yaxes(title_text="", col=2)
    fig.update_xaxes(automargin=True)
    fig.update_annotations(font={"size": 14, "color": INK}, yshift=4)  # los títulos de los paneles
    plot_height = SIT_01_HEIGHT - top - LEGEND_BOTTOM - X_TICKS
    for col, prices in ((1, new), (2, used)):
        _draw_prices(fig, prices, y_range=y_range, plot_height=plot_height, legend=col == 1, row=1, col=col,
                     short=True)
    return fit_x(fig)


def _prices_table(prices: _Prices, prefix: str = "", cpi: bool = False) -> pd.DataFrame:
    columns = {"periodo": prices.nominal.index, f"{prefix}IPV nominal": prices.nominal.to_numpy()}
    if cpi:
        columns["IPC, media del trimestre"] = prices.cpi.to_numpy()
    columns[f"{prefix}IPV real"] = prices.real.to_numpy()
    return pd.DataFrame(columns)


def _sit_01_note(territory: str, housing_types: Sequence[str]) -> str:
    p01 = loaders.load_p01()
    p01_rows = p01[(p01["nivel"] == level_of(territory)) & (p01["codigo"] == territory)
                   & p01["tipo_vivienda"].isin(housing_types) & (p01["medida"] == ind.P01_INDEX)]
    p09_rows = rows_of(loaders.load_p09(), nivel=level_of(territory), codigo=territory, medida=ind.P09_INDEX)
    return loaders.source_note("P01", "P09", treated=True, links=True,
                               tables={"P01": tables_of(p01_rows), "P09": tables_of(p09_rows)})


def _sit_01_warnings(territory: str, name: str) -> tuple[str, ...]:
    warnings = ["El IPV del INE mide la evolución del precio de las compraventas de vivienda.",
                f"El índice real divide el IPV entre el IPC {of_place(name)}, con la media de los tres meses de cada "
                "trimestre. Las variaciones están calculadas con los índices."]
    if sit_01_views(territory) == ["General"]:
        warnings.append(f"{sentence(in_place(name))}, el INE solo publica el IPV general: no lo separa en vivienda "
                        "nueva y de segunda mano.")
    return tuple(warnings)


def sit_01(territory: str = NATIONAL, view: str = "General") -> Chart:
    """IPV nominal y real desde 2007T1, de España o una comunidad, con el máximo de 2007–2013 (regla 5).

    `view` es un tipo de vivienda de P01 (General, Vivienda nueva, Vivienda segunda mano) o `COMPARE`: la vivienda
    nueva y la de segunda mano, cada una en su panel.
    """
    name = sit_01_places()[territory]
    if view == COMPARE:
        new, used = _prices(territory, "Vivienda nueva"), _prices(territory, "Vivienda segunda mano")
        subtitle, figure = _sit_01_compare(name, new, used), _compare_figure(new, used)
        table = _prices_table(new, "Nueva: ").merge(_prices_table(used, "Segunda mano: "), on="periodo", how="outer")
        housing_types = ["Vivienda nueva", "Vivienda segunda mano"]
    else:
        prices = _prices(territory, view)
        subtitle, figure = _sit_01_single(name, view, prices), _single_figure(prices)
        table, housing_types = _prices_table(prices, cpi=True), [view]
    return Chart(
        chart_id="SIT-01",
        subtitle=subtitle,
        figures=(figure,),
        table=spanish_periods(newest_first(table)),
        note=_sit_01_note(territory, housing_types),
        warnings=_sit_01_warnings(territory, name),
        formats=decimal_formats(table),
    )


# --- SIT-03: mapa de provincias y ranking -------------------------------------------------------

@dataclass(frozen=True)
class _MapView:
    label: str
    column: str
    unit: str
    decimals: int
    ascending: bool  # orden del ranking: el puesto 1 es el más bajo si es True
    rank_note: str


SIT_03_VIEWS = {
    "valor": _MapView("Valor tasado (€/m²)", "valor", "€/m²", 0, False, "1 = la más cara"),
    "variacion": _MapView("Variación en un año", "variacion", "%", 1, False, "1 = la que más sube"),
    "m2_renta": _MapView("m² con un año de renta", "m2_renta", "m²", 1, True,
                         "1 = donde un año de renta paga menos m²"),
}


@st.cache_data(show_spinner=False)
def _provinces() -> tuple[pd.DataFrame, dict[str, str]]:
    return ind.provincial_appraisal(loaders.load_p03(), loaders.load_r04())


def _map_value(view: _MapView, value: float) -> str:
    if view.unit == "%":
        return percent(value, view.decimals, signed=True)
    return f"{number(value, view.decimals)} {view.unit}"


def _map_hover(view_key: str, row: pd.Series, periods: dict[str, str]) -> str:
    """Lo que dice el cursor sobre una provincia (HTML), sin cifras vacías."""
    if view_key == "m2_renta":
        if pd.isna(row["m2_renta"]):
            return f"Sin dato de m² con un año de renta ({periods['renta']})"
        return (f"{number(row['m2_renta'], 1)} m² con un año de renta ({periods['renta']})<br>"
                f"Renta neta media por hogar: {number(row['renta'])} €<br>"
                f"Valor tasado medio de {periods['renta']}: {euros(row['valor_anual'])}")
    if pd.isna(row["valor"]):
        return f"Sin valor tasado en el {period_text(periods['ultimo'])}"
    change = "" if pd.isna(row["variacion"]) else f"<br>{percent(row['variacion'], signed=True)} en un año"
    return f"{euros(row['valor'])} en el {period_text(periods['ultimo'])}{change}"


def _ranking(provinces: pd.DataFrame, view: _MapView, spain: float) -> go.Figure:
    """Barras de las 10 primeras y las 10 últimas provincias, con la línea de España. Sin dato, no salen."""
    return ranking_figure(provinces, view.column, partial(_map_value, view), spain, SPAIN)


def _sit_03_subtitle(view_key: str, provinces: pd.DataFrame, spain: pd.Series, periods: dict[str, str]) -> str:
    column = SIT_03_VIEWS[view_key].column
    top = provinces.loc[provinces[column].idxmax()]
    bottom = provinces.loc[provinces[column].idxmin()]
    if view_key == "valor":
        ratio = top["valor"] / bottom["valor"]
        return (f"En el {period_text(periods['ultimo'])}, la vivienda libre se tasa de media a {euros(spain['valor'])} "
                f"en España. La provincia más cara es {top['nombre']}, con {euros(top['valor'])}: "
                f"{number(ratio, 1)} veces lo que vale en {bottom['nombre']}, la más barata "
                f"({euros(bottom['valor'])}).")
    if view_key == "variacion":
        rates = provinces["variacion"].dropna().round(1)
        count = how_many(int((rates > 0).sum()), int((rates < 0).sum()), len(rates))
        return (f"Del {period_text(periods['anterior'])} al {period_text(periods['ultimo'])}, el valor tasado {count} "
                f"({percent(spain['variacion'], signed=True)} en España). {ends_text(top, bottom)}.")
    year = periods["renta"]
    return (f"En {year}, con la renta neta media de un año, un hogar podía pagar {number(spain['m2_renta'], 1)} m² de "
            f"vivienda en España, al valor tasado medio de ese año: de {number(bottom['m2_renta'], 1)} m² en "
            f"{bottom['nombre']} a {number(top['m2_renta'], 1)} m² en {top['nombre']}.")


def _sit_03_table(provinces: pd.DataFrame, spain: pd.Series,
                  periods: dict[str, str]) -> tuple[pd.DataFrame, dict]:
    """Tabla de España y las 52 provincias por puesto, con las cinco medidas, y su formato."""
    columns = {
        "valor": f"Valor tasado (€/m², {period_text(periods['ultimo'])})",
        "variacion": f"Variación en un año (%, {period_text(periods['anterior'])} a {period_text(periods['ultimo'])})",
        "renta": f"Renta neta media por hogar (€, {periods['renta']})",
        "valor_anual": f"Valor tasado medio de {periods['renta']} (€/m²)",
        "m2_renta": f"m² con un año de renta ({periods['renta']})",
    }
    spain_row = pd.DataFrame([{"puesto": pd.NA, "nombre": SPAIN, **{c: spain[c] for c in columns}}])
    listing = pd.concat([spain_row, provinces.sort_values(["puesto", "nombre"])[["puesto", "nombre", *columns]]],
                        ignore_index=True)
    listing = listing.rename(columns={"puesto": "Puesto", "nombre": "Provincia", **columns})
    formats = {columns["valor"]: formatter(0), columns["variacion"]: formatter(1, signed=True),
               columns["renta"]: formatter(0), columns["valor_anual"]: formatter(0), columns["m2_renta"]: formatter(1)}
    return listing, formats


def _sit_03_note(view_key: str) -> str:
    p03_rows = rows_of(loaders.load_p03(), regimen=ind.P03_FREE, antiguedad=ind.P03_ALL_AGES)
    p03_rows = p03_rows[p03_rows["nivel"].isin(["nacional", "provincia"])]
    series, tables = ["P03", "G02"], {"P03": tables_of(p03_rows), "G02": {MAP_TABLE}}
    if view_key == "m2_renta":
        series.insert(1, "R04")
        tables["R04"] = tables_of(rows_of(loaders.load_r04(), indicador=ind.R04_NET_PER_HOUSEHOLD))
    return loaders.source_note(*series, treated=view_key != "valor", links=True, tables=tables)


def _sit_03_warnings(view_key: str, periods: dict[str, str]) -> tuple[str, ...]:
    warnings = ["El valor tasado no es el precio de compraventa: es la media de las tasaciones de la vivienda libre."]
    if view_key == "m2_renta":
        warnings.append(f"Las dos series son de {periods['renta']}: el Atlas de Distribución de Renta de los Hogares "
                        f"del INE llega hasta ese año. m² = renta neta media por hogar / valor tasado medio del año.")
    warnings.append("Canarias aparece desplazada, en su recuadro. Ceuta y Melilla, como puntos.")
    return tuple(warnings)


def sit_03(view_key: str = "valor") -> Chart:
    """Mapa de provincias y ranking: valor tasado (€/m²) del último trimestre, su variación en un año o los m² que
    paga un año de renta neta media por hogar (R04 / media de los cuatro trimestres de P03 del mismo año)."""
    view = SIT_03_VIEWS[view_key]
    table, periods = _provinces()
    spain = table[table["nivel"] == "nacional"].iloc[0]
    provinces = table[table["nivel"] == "provincia"].copy()
    provinces["nombre"] = provinces["territorio"].map(display_name)
    provinces["puesto"] = ind.ranks(provinces[view.column], descending=not view.ascending)
    ranked = int(provinces[view.column].notna().sum())
    provinces["texto"] = [
        f"<b>{row['nombre']}</b><br>{_map_hover(view_key, row, periods)}"
        + ("" if pd.isna(row["puesto"]) else f"<br>Puesto {row['puesto']} de {ranked} ({view.rank_note})")
        for _, row in provinces.iterrows()]
    when = periods["renta"] if view_key == "m2_renta" else period_text(periods["ultimo"])
    data = provinces[["codigo", view.column, "texto"]].rename(columns={view.column: "valor"})
    map_fig = choropleth(province_map(), "provincia", data, colorbar_title=f"{view.label}, {when}",
                         tick_format=",.0f", tick_suffix=" %" if view.unit == "%" else "", height=MAP_HEIGHT)
    listing, formats = _sit_03_table(provinces, spain, periods)
    return Chart(
        chart_id="SIT-03",
        subtitle=_sit_03_subtitle(view_key, provinces, spain, periods),
        figures=(map_fig, _ranking(provinces, view, float(spain[view.column]))),
        table=listing,
        note=_sit_03_note(view_key),
        warnings=_sit_03_warnings(view_key, periods),
        formats=formats,
        columns=(3, 2),
    )


# --- SIT-04: treinta años de valor tasado, nominal y real ---------------------------------------

SIT_04_HEIGHT = 420


@st.cache_data(show_spinner=False)
def _appraisal_history() -> tuple[pd.DataFrame, str]:
    """Valor tasado de España, nominal y en euros del último trimestre con IPC (la base), con el IPC enlazado."""
    nominal = ind.series_of(loaders.load_p03(), nivel="nacional", regimen=ind.P03_FREE, antiguedad=ind.P03_ALL_AGES)
    p09 = loaders.load_p09()
    cpi = ind.quarterly_cpi(p09[p09["nivel"] == "nacional"], ind.P09_CHAINED).set_index("periodo")["ipc"]
    base = ind.real_base(nominal, cpi)
    history = pd.DataFrame({"nominal": nominal, "ipc": cpi.reindex(nominal.index),
                            "real": ind.real_values(nominal, cpi, base)})
    return history, base


def _chained_check() -> str:
    """La frase del flujo sobre el índice enlazado ("se aparta como mucho un 0,27 %"), desde los metadatos de P09."""
    for check in loaders.metadata("P09").get("comprobaciones", []):
        found = re.search(r"índice oficial de (\d{4})M\d{2}–(\d{4})M\d{2} sale con un error máximo del ([\d.]+) %",
                          check)
        if found:
            first, last, error = found.groups()
            return (f" Rehecho con el mismo método, el índice oficial de {first}–{last} se aparta como mucho un "
                    f"{percent(float(error), 2)}.")
    return ""


def _sit_04_peaks(history: pd.DataFrame) -> dict[str, ind.Point]:
    """Máximo nominal y real hasta 2013 (el ciclo anterior)."""
    return {kind: ind.extreme(history[kind], None, PEAK[1]) for kind in ("nominal", "real")}


def _sit_04_subtitle(history: pd.DataFrame, base: str) -> str:
    nominal, real = history["nominal"], history["real"]
    last, peaks = ind.last_point(nominal), _sit_04_peaks(history)
    now = "real" if base == last.period else f"del {period_text(base)}"  # con el IPC atrasado, el último con IPC
    return (
        f"En el {period_text(last.period)}, el valor tasado medio de la vivienda libre en España es de "
        f"{euros(last.value)}, {more_less(ind.change(last.value, peaks['nominal'].value))} su máximo de "
        f"{nominal.index[0][:4]}–{PEAK[1][:4]} ({period_text(peaks['nominal'].period)}: "
        f"{euros(peaks['nominal'].value)}). "
        f"En euros del {period_text(base)}, el máximo fue de {euros(peaks['real'].value)} "
        f"({period_text(peaks['real'].period)}): el valor {now} queda "
        f"{above_below(ind.change(real[base], peaks['real'].value))}."
    )


def _sit_04_figure(history: pd.DataFrame, base: str) -> go.Figure:
    nominal, real = history["nominal"], history["real"]
    last, peaks = ind.last_point(nominal), _sit_04_peaks(history)
    y_range = padded_range([*nominal, *real.dropna()], include=[0], low=0, high=0.12)
    fig = line_figure(SIT_04_HEIGHT, y_title="€/m²", y_format=",.0f", y_range=y_range, right=96)
    x = [date_of(p) for p in nominal.index]
    line(fig, x, nominal, name="Nominal", color=BLUE, value_format="%{y:,.0f} €/m²")
    line(fig, x, real, name=f"En euros del {period_text(base)}", color=VERMILLION, value_format="%{y:,.0f} €/m²")
    for kind, color in (("nominal", BLUE), ("real", VERMILLION)):
        peak = peaks[kind]
        marker(fig, date_of(peak.period), peak.value, color=color, text=f"Máximo, {period_text(peak.period)}")
    if base == last.period:  # las dos líneas acaban en el mismo punto: una etiqueta en tinta
        labels = [EndLabel(date_of(last.period), last.value, euros(last.value), INK)]
    else:  # con el IPC atrasado, la real acaba antes: cada línea, su etiqueta
        labels = [EndLabel(date_of(last.period), last.value, euros(last.value), BLUE),
                  EndLabel(date_of(base), float(real[base]), euros(real[base]), VERMILLION)]
    end_labels(fig, labels, y_range=y_range, plot_height=area_height(SIT_04_HEIGHT))
    return fit_x(fig)


def sit_04() -> Chart:
    """Valor tasado medio de la vivienda libre en España desde 1995T1, nominal y en euros del último trimestre
    con IPC (con el "Índice enlazado" de P09: antes de 2002, IPC encadenado con las tasas anuales de la tabla 76134)."""
    history, base = _appraisal_history()
    table = pd.DataFrame({"periodo": history.index, "Valor tasado (€/m²)": history["nominal"].to_numpy(),
                          "IPC enlazado, media del trimestre": history["ipc"].to_numpy(),
                          f"Valor tasado en euros del {period_text(base)} (€/m²)": history["real"].to_numpy()})
    p03_rows = rows_of(loaders.load_p03(), nivel="nacional", regimen=ind.P03_FREE, antiguedad=ind.P03_ALL_AGES)
    p09_rows = rows_of(loaders.load_p09(), nivel="nacional", medida=ind.P09_CHAINED)
    warnings = [
        "El valor real usa el IPC enlazado: antes de 2002, el IPC es elaboración propia, encadenado con las tasas "
        "anuales de la tabla 76134 del INE." + _chained_check(),
        "El valor tasado no es el precio de compraventa: es la media de las tasaciones de la vivienda libre.",
    ]
    if base != ind.last_point(history["nominal"]).period:
        warnings.append(f"El valor real llega hasta el {period_text(base)}: es el último trimestre con los tres meses "
                        "del IPC.")
    return Chart(
        chart_id="SIT-04",
        subtitle=_sit_04_subtitle(history, base),
        figures=(_sit_04_figure(history, base),),
        table=spanish_periods(newest_first(table)),
        note=loaders.source_note("P03", "P09", treated=True, links=True,
                                 tables={"P03": tables_of(p03_rows), "P09": tables_of(p09_rows)}),
        warnings=tuple(warnings),
        formats={column: formatter(0) if "€" in column else formatter(1) for column in table.columns
                 if column != "periodo"},
    )


# --- SIT-05: España frente a Europa -------------------------------------------------------------

EUROPE = {"ES": (SPAIN, BLUE), "EU27_2020": ("UE", VERMILLION), "EA21": ("Zona del euro", GREEN)}
IN_PLACE = {"ES": "en España", "EU27_2020": "en la UE", "EA21": "en la zona del euro"}
EXTRA_COLORS = (ORANGE, PURPLE, SKY)  # los países añadidos: tres como mucho
EUROSTAT_FLAGS = {"p": "provisional", "e": "estimado", "b": "ruptura de la serie", "d": "definición distinta"}
SIT_05_HEIGHT = 440


def sit_05_countries() -> dict[str, str]:
    """Países que se pueden añadir (código de Eurostat → nombre), en orden alfabético (sin mirar las tildes)."""
    p06 = loaders.load_p06()
    places = p06[(p06["nivel"] == "pais") & ~p06["codigo"].isin(EUROPE)][["codigo", "territorio"]].drop_duplicates()
    return dict(sorted(zip(places["codigo"], places["territorio"]), key=lambda item: fold(item[1])))


def country_colors(selected: Sequence[str], previous: Mapping[str, str]) -> dict[str, str]:
    """Color de cada país añadido: conserva el que ya tenía y da a los nuevos el primer color libre.

    Así el color sigue al país, no a su puesto en la lista: quitar uno no cambia el color de los demás.
    """
    kept = {code: color for code, color in previous.items() if code in selected and color in EXTRA_COLORS}
    free = [color for color in EXTRA_COLORS if color not in kept.values()]
    colors = {}
    for code in selected:
        colors[code] = kept.get(code) or free.pop(0)
    return colors


@dataclass(frozen=True)
class _Europe:
    """Las series de SIT-05: nombre y color de cada lugar, su índice y su variación en un año."""

    places: dict[str, tuple[str, str]]
    series: dict[str, pd.Series]
    rates: dict[str, pd.Series]

    def last(self, code: str) -> ind.Point:
        return ind.last_point(self.series[code])

    def rate(self, code: str) -> float:
        return float(self.rates[code].loc[self.last(code).period])


def _europe(extra: Sequence[str], colors: Mapping[str, str]) -> _Europe:
    p06, names = loaders.load_p06(), sit_05_countries()
    places = dict(EUROPE) | {code: (names.get(code, code), colors[code]) for code in extra}
    series = {code: ind.series_of(p06, codigo=code) for code in places}
    return _Europe(places, series, {code: ind.annual_change(values) for code, values in series.items()})


def _sit_05_subtitle(europe: _Europe) -> str:
    same = len({europe.last(code).period for code in EUROPE}) == 1
    when = f"hasta el {period_text(europe.last('ES').period)}" if same else "hasta su último trimestre"
    year = rates_text([(europe.rate(code), IN_PLACE[code]) for code in EUROPE])
    since = rates_text([(europe.last(code).value - 100, IN_PLACE[code]) for code in ("ES", "EU27_2020")], verbs=PERFECT)
    return f"En el último año ({when}), el precio de la vivienda {year}. Desde la media de 2015, el precio {since}."


def _sit_05_figure(europe: _Europe) -> go.Figure:
    values = [v for s in europe.series.values() for v in s]
    y_range = padded_range(values, include=[100], high=0.1)
    fig = line_figure(SIT_05_HEIGHT, y_title="Índice, 2015 = 100", y_format=",.0f", y_range=y_range, right=150)
    fig.add_hline(y=100, line={"color": REFERENCE, "width": 1}, layer="below")
    labels = []
    for code, (name, color) in europe.places.items():
        values_of = europe.series[code]
        line(fig, [date_of(p) for p in values_of.index], values_of, name=name, color=color,
             value_format="%{y:,.1f}", width=2.5 if code == "ES" else 2)
        point = europe.last(code)
        labels.append(EndLabel(date_of(point.period), point.value, f"{name}: {number(point.value, 1)}", color))
    end_labels(fig, labels, y_range=y_range, plot_height=area_height(SIT_05_HEIGHT))
    return fit_x(fig)


def _ine_rate(period: str) -> float | None:
    """Variación anual del IPV general de España que publica el INE (P01) en `period`, si la hay."""
    rates = ind.series_of(loaders.load_p01(), nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_ANNUAL)
    value = rates.get(period)
    return None if value is None or pd.isna(value) else float(value)


def _sit_05_warnings(europe: _Europe) -> tuple[list[str], bool]:
    """Avisos de SIT-05 y si citan el IPV del INE (entonces el pie cita P01)."""
    warnings = ["Índice de Eurostat, base 2015 = 100: compara la evolución del precio, no su nivel."]
    shown = loaders.load_p06()
    shown = shown[shown["codigo"].isin(europe.places)]
    flagged = shown[shown["bandera"].isin(EUROSTAT_FLAGS)]
    recent = flagged[flagged["periodo"].map(ind.period_number) >= max(map(ind.period_number, shown["periodo"])) - 3]
    if not recent.empty:
        listed = "; ".join(
            f"{europe.places[code][0]} ({', '.join(sorted({EUROSTAT_FLAGS[f] for f in group['bandera']}))})"
            for code, group in recent.groupby("codigo", sort=False))
        warnings.append(f"Eurostat marca datos del último año: {listed}.")
    spain = europe.last("ES").period
    late = [f"{europe.places[code][0]} (hasta el {period_text(europe.last(code).period)})" for code in europe.places
            if europe.last(code).period != spain]
    if late:
        warnings.append(f"Sin el último trimestre de España ({period_text(spain)}): {loaders.spanish_list(late)}.")
    ine = _ine_rate(spain)
    differs = ine is not None and round(ine, 1) != round(europe.rate("ES"), 1)
    if differs:
        warnings.append(f"Para España, la variación en un año con el índice de Eurostat "
                        f"({percent(europe.rate('ES'), signed=True)}) no coincide con la que publica el INE "
                        f"({percent(ine, signed=True)}, SIT-01): el índice de Eurostat (base 2015) no es del todo "
                        "proporcional al del INE (base 2025).")
    return warnings, differs


def sit_05(extra: Sequence[str] = (), colors: Mapping[str, str] | None = None) -> Chart:
    """Índice de precios de la vivienda de Eurostat (2015 = 100): España, la UE y la zona del euro, y hasta tres
    países más. El subtítulo da la variación en un año (cálculo propio) y lo acumulado desde 2015."""
    europe = _europe(extra, dict(colors or country_colors(extra, {})))
    table = pd.DataFrame({europe.places[code][0]: values for code, values in europe.series.items()})
    table = table.rename_axis("periodo").reset_index()
    warnings, cites_ine = _sit_05_warnings(europe)
    series, tables = ["P06"], {}
    if cites_ine:
        p01 = loaders.load_p01()
        series.append("P01")
        tables["P01"] = tables_of(rows_of(p01, nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_ANNUAL))
    return Chart(
        chart_id="SIT-05",
        subtitle=_sit_05_subtitle(europe),
        figures=(_sit_05_figure(europe),),
        table=spanish_periods(newest_first(table)),
        note=loaders.source_note(*series, treated=True, links=True, tables=tables),
        warnings=tuple(warnings),
        formats=decimal_formats(table),
    )


# --- SIT-06: municipios grandes -----------------------------------------------------------------

ALL_SPAIN = ""
SIT_06_ORDER = {"caros": "Más caros", "baratos": "Más baratos"}
SHOWN = 20  # barras del ranking; la tabla tiene todos los municipios de la selección


@st.cache_data(show_spinner=False)
def _municipalities() -> tuple[pd.DataFrame, str]:
    table, last = ind.large_municipalities(loaders.load_p04(), loaders.load_g01())
    g01 = loaders.load_g01()
    provinces = g01[g01["nivel"] == "provincia"].set_index("codigo")["territorio"]
    table["nombre"] = table["territorio"].map(display_name)
    table["provincia"] = table["codigo"].str[:2].map(provinces).map(display_name)
    table["comunidad"] = table["ccaa"].map(display_name)
    return table, last


def sit_06_regions() -> dict[str, str]:
    """Selector de SIT-06: toda España y cada comunidad con municipios en la tabla, en el orden de su código."""
    table, _ = _municipalities()
    regions = table[["codigo_ccaa", "comunidad"]].drop_duplicates().sort_values("codigo_ccaa")
    return {ALL_SPAIN: "Toda España"} | dict(zip(regions["codigo_ccaa"], regions["comunidad"]))


def sit_06_needs_order(region: str = ALL_SPAIN) -> bool:
    """El selector de más caros o más baratos solo hace falta si la selección no cabe en el ranking."""
    table, _ = _municipalities()
    return len(table if region == ALL_SPAIN else table[table["codigo_ccaa"] == region]) > SHOWN


def _sit_06_subtitle(chosen: pd.DataFrame, place: str, last: str) -> str:
    top, bottom, count = chosen.iloc[0], chosen.iloc[-1], len(chosen)
    where = sentence(in_place(place))
    if count == 1:
        return (f"{where}, la tabla del MIVAU tiene un municipio de más de 25.000 habitantes: {top['nombre']}, con un "
                f"valor tasado de {euros(top['valor'])} en el {period_text(last)}.")
    return (f"{where}, en el {period_text(last)}, el municipio de más de 25.000 habitantes con el valor tasado más "
            f"alto es {top['nombre']} ({euros(top['valor'])}) y el más bajo, {bottom['nombre']} "
            f"({euros(bottom['valor'])}). "
            f"El valor tasado mediano de los {number(count)} municipios es de {euros(chosen['valor'].median())}.")


def _sit_06_figure(shown: pd.DataFrame, count: int, median: float, last: str) -> go.Figure:
    """Barras horizontales de los municipios elegidos, con la mediana de la selección."""
    fig = go.Figure(layout={"template": "none"})
    labels = [f"{row.puesto}. {row.nombre}" for row in shown.itertuples()]
    fig.add_bar(x=shown["valor"], y=labels, orientation="h", marker={"color": BLUE},
                text=[euros(v) for v in shown["valor"]], textposition="outside", cliponaxis=False,
                textfont={"size": 12, "color": INK}, width=0.72,
                customdata=shown[["nombre", "provincia", "tasaciones", "puesto"]].to_numpy(),
                hovertemplate=("<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{x:,.0f} €/m² · "
                               "%{customdata[2]:,.0f} tasaciones<br>" + f"Puesto %{{customdata[3]}} de {count}"
                               "<extra></extra>"))
    if count > 1:
        fig.add_vline(x=median, line={"color": REFERENCE, "width": 1}, layer="below")
        fig.add_annotation(x=median, y=1, yref="paper", yanchor="bottom", showarrow=False,
                           text=f"Mediana de los {number(count)}: {euros(median)}", font={"size": 12, "color": MUTED})
    fig.update_layout(height=26 * len(shown) + 90, separators=",.", paper_bgcolor="white", plot_bgcolor="white",
                      showlegend=False, margin={"l": 8, "r": 70, "t": 30, "b": 8}, hovermode="closest",
                      font={"family": FONT, "size": 13, "color": INK},
                      hoverlabel={"bgcolor": "white", "bordercolor": AXIS, "font": {"family": FONT, "color": INK}})
    fig.update_yaxes(autorange="reversed", type="category", categoryorder="array", categoryarray=labels,
                     tickfont={"size": 12, "color": INK}, ticks="", automargin=True)
    fig.update_xaxes(range=[0, max(float(shown["valor"].max()), median) * 1.2], showgrid=True, gridcolor=GRID,
                     tickformat=",.0f", tickfont={"color": MUTED}, automargin=True,
                     title={"text": f"Valor tasado, €/m² ({period_text(last)})", "font": {"size": 12, "color": MUTED}})
    return fig


def sit_06(region: str = ALL_SPAIN, order: str = "caros") -> Chart:
    """Ranking del valor tasado de la vivienda libre en los municipios de más de 25.000 habitantes, último
    trimestre: los más caros o los más baratos de España o de una comunidad, con la mediana de la selección."""
    table, last = _municipalities()
    chosen = table if region == ALL_SPAIN else table[table["codigo_ccaa"] == region]
    if chosen.empty:
        raise ValueError(f"SIT-06 sin municipios en {region!r}")
    chosen = chosen.assign(puesto=ind.ranks(chosen["valor"])).sort_values(["puesto", "nombre"])
    place = SPAIN if region == ALL_SPAIN else sit_06_regions()[region]
    shown = chosen.head(SHOWN) if order == "caros" else chosen.tail(SHOWN).sort_values("puesto", ascending=False)
    value = f"Valor tasado (€/m², {period_text(last)})"
    listing = chosen[["puesto", "nombre", "provincia", "comunidad", "valor", "tasaciones"]].rename(columns={
        "puesto": "Puesto", "nombre": "Municipio", "provincia": "Provincia", "comunidad": "Comunidad",
        "valor": value, "tasaciones": "Tasaciones"})
    fewest = int(chosen["tasaciones"].min())
    return Chart(
        chart_id="SIT-06",
        subtitle=_sit_06_subtitle(chosen, place, last),
        figures=(_sit_06_figure(shown, len(chosen), float(chosen["valor"].median()), last),),
        table=listing.reset_index(drop=True),
        note=loaders.source_note("P04", "G01", links=True),
        warnings=(
            "Cada valor es la media de las tasaciones de vivienda libre del trimestre en el municipio. Con pocas "
            f"tasaciones, la media es menos estable: en esta selección, el municipio con menos tiene {number(fewest)} "
            "tasaciones.",
            "El valor tasado no es el precio de compraventa.",
        ),
        formats={value: formatter(0), "Tasaciones": formatter(0)},
    )


# --- SIT-07: compraventas registradas y escrituradas (contraste 7) -----------------------------

SIT_07_TYPES = {"Total": "vivienda", "Nueva": "vivienda nueva", "Segunda mano": "vivienda de segunda mano"}
REGISTRY_NAME = "Inscritas en el registro (INE), suma de 12 meses"
NOTARY_NAME = "Escrituradas ante notario (MIVAU), suma de 4 trimestres"
SIT_07_HEIGHT = 420
# Las definiciones de cada fuente (auditoría del 2026-10-28, A1): INE, informe metodológico estandarizado de la ETDP
# (18/02/2025), 3.4; MIVAU, metodología de la Estadística de Transacciones Inmobiliarias (diciembre de 2010), 4.4.A.
SIT_07_DEFINITIONS = (
    "Las dos fuentes no definen igual la vivienda nueva: el INE llama nueva a la que se vende por primera vez, "
    "normalmente del promotor al primer comprador, y usada a la que tiene más de un año desde el final de la obra; el "
    "MIVAU llama nueva a la de nueva construcción o en construcción, y de segunda mano a la que no es nueva. Ninguna "
    "de las dos explica la diferencia, así que su causa está sin verificar.")


@st.cache_data(show_spinner=False)
def _sales() -> tuple[pd.DataFrame, pd.DataFrame]:
    return ind.registered_sales(loaders.load_f01()), ind.notarial_sales(loaders.load_f02())


@dataclass(frozen=True)
class _Sales:
    """Las compraventas de un tipo: inscritas (mensual y suma de 12 meses) y escrituradas (trimestral, suma de 4
    trimestres y si la suma tiene un trimestre provisional), indexadas por periodo."""

    registry: pd.DataFrame
    notary: pd.DataFrame

    @property
    def registry_sum(self) -> pd.Series:
        return self.registry["suma_12m"].dropna()

    @property
    def notary_sum(self) -> pd.Series:
        return self.notary["suma_4t"].dropna()


def _sales_of(kind: str) -> _Sales:
    registered, notarial = _sales()
    return _Sales(registered[registered["tipo"] == kind].set_index("periodo"),
                  notarial[notarial["tipo"] == kind].set_index("periodo"))


def _year_text(sales: _Sales) -> str:
    """El último año natural completo de las dos fuentes, con su variación si está el año anterior."""
    reg_years, nota_years = ind.calendar_years(sales.registry["mensual"]), ind.calendar_years(sales.notary["trimestral"])
    year = max(set(reg_years.index) & set(nota_years.index))
    previous = str(int(year) - 1)

    def total(years: pd.Series) -> str:
        rate = f" ({percent(ind.change(years[year], years[previous]), signed=True)})" if previous in years else ""
        return f"{number(years[year])}{rate}"

    return f"En {year}, el último año completo, el registro suma {total(reg_years)} y los notarios, {total(nota_years)}."


def _sit_07_subtitle(sales: _Sales, kind: str) -> str:
    reg, nota = sales.registry_sum, sales.notary_sum
    reg_last, nota_last = ind.last_point(reg), ind.last_point(nota)
    reg_rate = float(ind.annual_change(reg).loc[reg_last.period])
    nota_rate = float(ind.annual_change(nota).loc[nota_last.period])
    return (
        f"En los 12 meses hasta {period_text(reg_last.period)} se inscribieron en el registro {number(reg_last.value)} "
        f"compraventas de {SIT_07_TYPES[kind]} ({percent(reg_rate, signed=True)} en un año). Ante notario se "
        f"escrituraron {number(nota_last.value)} en los cuatro trimestres hasta el {period_text(nota_last.period)} "
        f"({percent(nota_rate, signed=True)}). {_year_text(sales)}"
    )


def _sit_07_figure(sales: _Sales) -> go.Figure:
    """Las dos sumas en un eje: la de los notarios, en el último mes de cada trimestre."""
    reg, nota = sales.registry_sum, sales.notary_sum
    reg_last, nota_last = ind.last_point(reg), ind.last_point(nota)
    y_range = padded_range([*reg, *nota], include=[0], low=0, high=0.12)
    fig = line_figure(SIT_07_HEIGHT, y_title="Viviendas en 12 meses", y_format=",.0f", y_range=y_range, right=140,
                       hover_period=MONTH)
    line(fig, [date_of(p) for p in reg.index], reg, name=REGISTRY_NAME, color=BLUE, value_format="%{y:,.0f}",
         hover_text=[f" (12 meses hasta {period_text(p)})" for p in reg.index])
    provisional = sales.notary["provisional"]
    line(fig, [date_of(ind.last_month_of(p)) for p in nota.index], nota, name=NOTARY_NAME, color=VERMILLION,
         value_format="%{y:,.0f}",
         hover_text=[f" (4 trimestres hasta el {period_text(p)}{', provisional' if provisional[p] else ''})"
                     for p in nota.index])
    end_labels(fig, [EndLabel(date_of(reg_last.period), reg_last.value, f"Registro: {number(reg_last.value)}", BLUE),
                     EndLabel(date_of(ind.last_month_of(nota_last.period)), nota_last.value,
                              f"Notarios: {number(nota_last.value)}", VERMILLION)],
               y_range=y_range, plot_height=area_height(SIT_07_HEIGHT))
    return fit_x(fig)


def _sit_07_table(sales: _Sales) -> pd.DataFrame:
    reg, nota = sales.registry_sum, sales.notary_sum
    months = pd.DataFrame({"periodo": reg.index, "Inscritas en el registro, 12 meses": reg.to_numpy()})
    quarters = pd.DataFrame({
        "periodo": [ind.last_month_of(p) for p in nota.index],
        "Escrituradas ante notario, 4 trimestres": nota.to_numpy(),
        "Escrituras con un trimestre provisional": ["Sí" if sales.notary.loc[p, "provisional"] else ""
                                                    for p in nota.index]})
    return months.merge(quarters, on="periodo", how="outer")


def _larger(registry: float, notary: float) -> int:
    """Cuál de las dos fuentes da más compraventas en un año: 1, el registro; -1, los notarios; 0, si dan lo mismo.
    Los totales son sumas en coma flotante: doce meses y cuatro trimestres del mismo total pueden quedar a una
    milbillonésima, y eso es un empate (pandas 3.1 ya no compensa el error al sumar por grupos)."""
    if math.isclose(registry, notary, rel_tol=1e-9):
        return 0
    return 1 if registry > notary else -1


def _gap_years(sales: _Sales) -> tuple[str, str, int] | None:
    """Los años completos seguidos, hasta el último con las dos fuentes, en que la misma da más compraventas: el
    primero, el último y cuál da más (1, el registro; -1, los notarios; 0, si en el último año dan lo mismo). None si
    no hay ningún año completo con las dos."""
    reg, nota = ind.calendar_years(sales.registry["mensual"]), ind.calendar_years(sales.notary["trimestral"])
    years = sorted(set(reg.index) & set(nota.index), key=int)
    if not years:
        return None
    sign = [_larger(reg[year], nota[year]) for year in years]
    start = len(years) - 1
    while start > 0 and sign[start - 1] == sign[-1]:
        start -= 1
    return years[start], years[-1], sign[-1]


def _sit_07_gap(sales: _Sales, kind: str) -> str | None:
    """Vistas Nueva y Segunda mano: los años seguidos en que una fuente da más que la otra, y las definiciones."""
    if (years := _gap_years(sales)) is None or years[2] == 0:
        return None
    first, last, larger = years
    more, verb, fewer = ("el registro", "da", "los notarios") if larger > 0 else ("los notarios", "dan", "el registro")
    sales_text = f"más compraventas de {SIT_07_TYPES[kind]} que {fewer}"
    if first == last:
        return f"En {last}, {more} {verb} {sales_text}. {SIT_07_DEFINITIONS}"
    return (f"De {first} a {last}, {more} {verb} cada año {sales_text}: una diferencia que dura años enteros no se "
            f"explica solo por el tiempo que pasa entre la escritura y la inscripción. {SIT_07_DEFINITIONS}")


def _sit_07_warnings(sales: _Sales, f02_rows: pd.DataFrame, kind: str = "Total") -> tuple[str, ...]:
    warnings = ["El registro y la escritura miden momentos distintos de la compraventa: primero se firma la "
                "escritura ante notario y después se inscribe en el registro. Las dos sumas acaban en meses distintos."]
    if kind != "Total" and (gap := _sit_07_gap(sales, kind)):
        warnings.append(gap)
    shown = any(sales.notary.loc[p, "provisional"] for p in sales.notary_sum.index)
    flagged = sorted(set(f02_rows.loc[f02_rows["bandera"] == ind.PROVISIONAL, "periodo"]), key=ind.period_number)
    if flagged and shown:
        many = len(flagged) > 1
        quarters = loaders.spanish_list([f"el {period_text(p)}" for p in flagged])
        warnings.append(f"El MIVAU da como provisional{'es' if many else ''} {quarters} de las escrituras: "
                        f"{'pueden' if many else 'puede'} cambiar.")
    return tuple(warnings)


def sit_07(kind: str = "Total") -> Chart:
    """Compraventas de vivienda inscritas en el registro (F01, suma de 12 meses) y escrituradas ante notario (F02,
    suma de 4 trimestres), del total, la vivienda nueva o la de segunda mano. El subtítulo da la variación en un año
    de las dos y el último año natural completo (contraste 7); en la nueva y en la de segunda mano, un aviso da los años
    seguidos en que una fuente da más que la otra y las dos definiciones."""
    sales = _sales_of(kind)
    f01_rows = loaders.load_f01()
    f01_rows = f01_rows[(f01_rows["nivel"] == "nacional") & (f01_rows["frecuencia"] == "M")]
    f02_rows = rows_of(loaders.load_f02(), nivel="nacional", medida=ind.F02_COUNT, tipo_vivienda=kind)
    return Chart(
        chart_id="SIT-07",
        subtitle=_sit_07_subtitle(sales, kind),
        figures=(_sit_07_figure(sales),),
        table=spanish_periods(newest_first(_sit_07_table(sales)), label="Mes final"),
        note=loaders.source_note("F01", "F02", treated=True, links=True,
                                 tables={"F01": tables_of(f01_rows), "F02": tables_of(f02_rows)}),
        warnings=_sit_07_warnings(sales, f02_rows, kind),
        formats={"Inscritas en el registro, 12 meses": formatter(0),
                 "Escrituradas ante notario, 4 trimestres": formatter(0)},
    )
