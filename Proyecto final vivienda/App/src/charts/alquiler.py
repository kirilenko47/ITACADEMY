"""Gráficos de la sección Alquiler de la página Situación (T06b; `docs/PLAN-APP.md`, 5.3): SIT-08 a SIT-12.

Como en `situacion.py`: una función por gráfico, con el ID en el nombre (`sit_08()` … `sit_12()`), que devuelve un
`Chart` (`src/charts/estilo.py`) con el subtítulo calculado con los datos (regla 3), las figuras, la tabla, los avisos
y el pie. Los cálculos están en `src/data/indicadores.py`; las piezas comunes, en `src/charts/comun.py`.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import partial

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.charts.comun import (MAP_HEIGHT, MAP_TABLE, NATIONAL, PERFECT, SPAIN, area_height, between, date_of,
                              ends_text, fit_x, how_many, line_figure, newest_first, period_text, province_map,
                              ranking_figure, rates_text, rise, rows_of, spanish_periods, tables_of, when_text)
from src.charts.estilo import (BLUE, CONTEXT, GREEN, MONTH, REFERENCE, VERMILLION, Chart, EndLabel, choropleth,
                               display_name, end_labels, euros, formatter, in_place, line, marker, number,
                               padded_range, percent, sentence)
from src.data import indicadores as ind
from src.data import loaders

TITLES = {
    "SIT-08": "¿Sube más el alquiler o el precio de compra?",
    "SIT-09": "¿Cómo cambia el alquiler mes a mes?",
    "SIT-10": "¿Dónde es más caro alquilar y cuánto pesa en la renta?",
    "SIT-11": "¿Cuánto ha subido el alquiler en cada provincia y municipio?",
    "SIT-12": "¿Con qué índice se actualizan los contratos?",
}
YEAR = "%Y"  # el año en la etiqueta del cursor de las series anuales


# --- SIT-08: alquiler frente a precio de compra -------------------------------------------------

BASE = "2015"  # la base del IPVA: el IPV pasa a la misma
# Columna de `rent_versus_purchase`: nombre en la leyenda, color, nombre en la etiqueta final y columna de la tabla.
SIT_08_LINES = {
    "compra": ("Precio de compra (IPV)", BLUE, "Compra", f"Precio de compra (IPV, {BASE} = 100)"),
    "alquiler": ("Alquiler (IPVA)", VERMILLION, "Alquiler", f"Alquiler (IPVA, {BASE} = 100)"),
    "nuevos": ("Alquiler de los contratos nuevos (IPVA)", GREEN, "Contratos nuevos",
               f"Alquiler de los contratos nuevos (IPVA, {BASE} = 100)"),
}
SIT_08_RATES = {"var_nuevos": "Contratos nuevos: variación anual (%)",
                "var_existentes": "Contratos que ya existían: variación anual (%)"}
SIT_08_HEIGHT, SIT_08_RIGHT = 420, 150


@st.cache_data(show_spinner=False)
def _rent_and_purchase() -> pd.DataFrame:
    return ind.rent_versus_purchase(loaders.load_a01(), loaders.load_p02(), BASE)


def sit_08_places() -> dict[str, str]:
    """Territorios del selector: España y las comunidades con IPVA (sin Navarra ni el País Vasco), por su código."""
    places = _rent_and_purchase()[["nivel", "codigo", "territorio"]].drop_duplicates()
    regions = places[places["nivel"] == "ccaa"].sort_values("codigo")
    return {NATIONAL: SPAIN} | {row.codigo: display_name(row.territorio) for row in regions.itertuples()}


def _sit_08_rows(territory: str) -> pd.DataFrame:
    """Las filas de un territorio por año, solo los años con los dos índices (el IPVA empieza en 2011)."""
    rows = _rent_and_purchase()
    rows = rows[rows["codigo"] == territory].dropna(subset=["compra", "alquiler"]).set_index("periodo")
    if rows.empty:
        raise ValueError(f"SIT-08 sin datos de {territory}")
    return rows.loc[sorted(rows.index, key=ind.period_number)]


def _sit_08_subtitle(name: str, rows: pd.DataFrame) -> str:
    last = rows.index[-1]
    since = rates_text([(rows.loc[last, "compra"] - 100, "el precio de compra"),
                        (rows.loc[last, "alquiler"] - 100, "el alquiler")], verbs=PERFECT)
    text = f"De {BASE} a {last}, {in_place(name)}, {since}."
    rates = rows.loc[last, ["var_nuevos", "var_existentes"]]
    if rates.notna().all():
        contracts = rates_text([(rates["var_nuevos"], "en los contratos nuevos"),
                                (rates["var_existentes"], "en los que ya existían")], "en un año")
        text += f" En {last}, el alquiler {contracts}."
    return text


def _sit_08_figure(rows: pd.DataFrame) -> go.Figure:
    values = [v for column in SIT_08_LINES for v in rows[column].dropna()]
    y_range = padded_range(values, include=[100], high=0.12)
    fig = line_figure(SIT_08_HEIGHT, y_title=f"Índice, {BASE} = 100", y_format=",.0f", y_range=y_range,
                      right=SIT_08_RIGHT, hover_period=YEAR)
    fig.add_hline(y=100, line={"color": REFERENCE, "width": 1}, layer="below")
    labels = []
    for column, (name, color, short, _) in SIT_08_LINES.items():
        series = rows[column].dropna()
        if series.empty:
            continue
        line(fig, [date_of(p) for p in series.index], series, name=name, color=color, value_format="%{y:,.1f}")
        point = ind.last_point(series)
        labels.append(EndLabel(date_of(point.period), point.value, f"{short}: {number(point.value, 1)}", color))
    end_labels(fig, labels, y_range=y_range, plot_height=area_height(SIT_08_HEIGHT))
    return fit_x(fig)


def _sit_08_table(rows: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    columns = {column: spec[3] for column, spec in SIT_08_LINES.items()} | SIT_08_RATES
    table = rows[list(columns)].rename(columns=columns).rename_axis("periodo").reset_index()
    formats = {name: formatter(1) for name in (spec[3] for spec in SIT_08_LINES.values())}
    formats |= {name: formatter(1, signed=True) for name in SIT_08_RATES.values()}
    return spanish_periods(newest_first(table)), formats


def _sit_08_warnings(territory: str, rows: pd.DataFrame, purchase_last: str) -> tuple[str, ...]:
    """Avisos de SIT-08. `purchase_last` es el último año del IPV del territorio (P02), que puede ir por delante."""
    warnings = [
        "El IPVA es una estadística experimental del INE que usa los alquileres de vivienda habitual declarados en el "
        "IRPF. El IPV mide el precio de las compraventas: aquí, su media anual, pasada a "
        f"{BASE} = 100.",
    ]
    first_new = rows["nuevos"].first_valid_index()
    if first_new is not None:
        before = int(first_new) - 1
        warnings.append(f"El INE separa los contratos nuevos desde {first_new}, y sus cifras muestran que ese índice "
                        f"parte del general de {before}: la línea verde sigue a los contratos nuevos desde {before}, "
                        f"y su nivel no dice cuánto han subido desde {BASE}.")
    last = rows.index[-1]
    if ind.period_number(purchase_last) > ind.period_number(last):
        warnings.append(f"El IPV ya tiene la media de {purchase_last}: el gráfico acaba en {last}, el último año del "
                        "IPVA.")
    if territory == NATIONAL:
        warnings.append("El IPVA cubre el territorio fiscal común: España sin Navarra ni el País Vasco. El IPV de "
                        "España sí incluye las dos comunidades.")
    return tuple(warnings)


def sit_08(territory: str = NATIONAL) -> Chart:
    """IPVA (base 2015) e IPV (media anual pasada a base 2015) de España o una comunidad, por año, y el IPVA de los
    contratos nuevos desde 2021. El subtítulo da lo que sube cada uno desde 2015 y la variación anual del alquiler
    de los contratos nuevos y de los que ya existían."""
    name = sit_08_places()[territory]
    rows = _sit_08_rows(territory)
    table, formats = _sit_08_table(rows)
    level = "nacional" if territory == NATIONAL else "ccaa"
    a01_rows = loaders.load_a01()
    a01_rows = a01_rows[(a01_rows["nivel"] == level) & (a01_rows["codigo"] == territory)
                        & a01_rows["categoria"].isin([ind.IPVA_TOTAL, ind.IPVA_NEW, ind.IPVA_EXISTING])
                        & a01_rows["desglose"].isin([ind.IPVA_BUILDING, ind.IPVA_CONTRACT])]
    p02_rows = rows_of(loaders.load_p02(), nivel=level, codigo=territory, tipo_vivienda=ind.P01_GENERAL,
                       medida=ind.P02_MEAN)
    purchase_last = max(p02_rows["periodo"], key=ind.period_number)
    return Chart(
        chart_id="SIT-08",
        subtitle=sentence(_sit_08_subtitle(name, rows)),
        figures=(_sit_08_figure(rows),),
        table=table,
        note=loaders.source_note("A01", "P02", treated=True, links=True,
                                 tables={"A01": tables_of(a01_rows), "P02": tables_of(p02_rows)}),
        warnings=_sit_08_warnings(territory, rows, purchase_last),
        formats=formats,
    )


# --- SIT-09 y SIT-12: el IPC del alquiler y el IRAV, con el IPC general de referencia ----------

CPI_NAME = "IPC general"  # la línea gris de referencia de SIT-09 y SIT-12
CPI_TABLE = "76125"  # P09: el IPC nacional de base 2025, con las tasas que publica el INE desde 2002


@st.cache_data(show_spinner=False)
def _cpi_rates() -> pd.Series:
    """Variación anual del IPC general de España que publica el INE (P09, tabla 76125), por mes."""
    return ind.series_of(rows_of(loaders.load_p09(), nivel="nacional", medida=ind.ANNUAL, tabla=CPI_TABLE))


def _context_line(fig: go.Figure, cpi: pd.Series) -> None:
    """El IPC general, fino y en gris: es la referencia, no la serie del gráfico."""
    line(fig, [date_of(p) for p in cpi.index], cpi, name=CPI_NAME, color=CONTEXT, value_format="%{y:+,.1f} %",
         width=1.5)


def _cpi_rows(first: str, last: str) -> pd.DataFrame:
    """Filas de P09 que usa un gráfico (el pie solo cita su tabla)."""
    rows = rows_of(loaders.load_p09(), nivel="nacional", medida=ind.ANNUAL, tabla=CPI_TABLE)
    return rows[rows["periodo"].isin(between(rows.set_index("periodo")["valor"], first, last).index)]


# --- SIT-09: el IPC del alquiler ----------------------------------------------------------------

RENT_CPI_NAME = "Alquiler de vivienda (IPC)"
SIT_09_HEIGHT, SIT_09_RIGHT = 420, 150


def _rent_cpi() -> pd.Series:
    return ind.series_of(rows_of(loaders.load_a05(), nivel="nacional", medida=ind.ANNUAL))


def _sit_09_extremes(rent: pd.Series) -> dict[str, ind.Point]:
    return {"max": ind.extreme(rent), "min": ind.extreme(rent, highest=False)}


def _sit_09_now(rent: pd.Series, cpi: pd.Series) -> str:
    """La primera frase: el último mes del alquiler y, si lo tiene, el del IPC general; si no, el último del IPC."""
    last = ind.last_point(rent)
    if last.period in cpi.index:
        rates = rates_text([(last.value, "el alquiler que pagan los inquilinos"),
                            (float(cpi[last.period]), "el IPC general")])
        return f"En {period_text(last.period)}, en un año, {rates}."
    cpi_last = ind.last_point(cpi)
    return (f"En {period_text(last.period)}, el alquiler que pagan los inquilinos {rise(last.value)} en un año; el IPC "
            f"general {rise(cpi_last.value)} en {period_text(cpi_last.period)}, su último dato.")


def _sit_09_subtitle(rent: pd.Series, cpi: pd.Series) -> str:
    high, low = _sit_09_extremes(rent).values()
    lowest = (f"llegó a bajar un {percent(-low.value)} ({when_text(rent, low.value)})" if round(low.value, 1) < 0 else
              f"su menor subida fue del {percent(low.value)} ({when_text(rent, low.value)})")
    return (f"{_sit_09_now(rent, cpi)} Desde {period_text(rent.index[0])}, el alquiler subió como mucho un "
            f"{percent(high.value)} en un año ({when_text(rent, high.value)}) y {lowest}.")


def _sit_09_figure(rent: pd.Series, cpi: pd.Series) -> go.Figure:
    y_range = padded_range([*rent, *cpi], include=[0], high=0.14, low=0.1)
    fig = line_figure(SIT_09_HEIGHT, y_title="Variación anual (%)", y_format=".0f", y_range=y_range,
                      right=SIT_09_RIGHT, hover_period=MONTH)
    fig.add_hline(y=0, line={"color": REFERENCE, "width": 1}, layer="below")
    _context_line(fig, cpi)
    line(fig, [date_of(p) for p in rent.index], rent, name=RENT_CPI_NAME, color=VERMILLION,
         value_format="%{y:+,.1f} %")
    fig.update_traces(legendrank=1, selector={"name": RENT_CPI_NAME})  # la serie del gráfico, primera en la leyenda
    # El máximo, con el texto a la izquierda: no tapa el IPC de 2008 ni, si llega al final, las etiquetas finales.
    for (kind, point), position in zip(_sit_09_extremes(rent).items(), ("top left", "bottom center")):
        ties = rent[rent == point.value]  # una tasa con un decimal se repite: se marcan todos sus meses
        for n, period in enumerate(ties.index):
            text = f"{'Máximo' if kind == 'max' else 'Mínimo'}: {percent(point.value, signed=True)}" if n == 0 else ""
            marker(fig, date_of(period), point.value, color=VERMILLION, position=position, text=text)
    last, last_cpi = ind.last_point(rent), ind.last_point(cpi)
    end_labels(fig, [EndLabel(date_of(last.period), last.value, f"Alquiler: {percent(last.value)}", VERMILLION),
                     EndLabel(date_of(last_cpi.period), last_cpi.value, f"IPC: {percent(last_cpi.value)}", CONTEXT)],
               y_range=y_range, plot_height=area_height(SIT_09_HEIGHT))
    return fit_x(fig)


def sit_09() -> Chart:
    """Variación anual del IPC del alquiler de la vivienda principal (clase 04.1.1) que publica el INE, cada mes desde
    2002, con la del IPC general de referencia y el máximo y el mínimo del alquiler."""
    rent = _rent_cpi()
    cpi = between(_cpi_rates(), rent.index[0], rent.index[-1])
    table = pd.DataFrame({"periodo": rent.index, "Alquiler de vivienda: variación anual (%)": rent.to_numpy(),
                          "IPC general: variación anual (%)": cpi.reindex(rent.index).to_numpy()})
    a05_rows = rows_of(loaders.load_a05(), nivel="nacional", medida=ind.ANNUAL)
    return Chart(
        chart_id="SIT-09",
        subtitle=_sit_09_subtitle(rent, cpi),
        figures=(_sit_09_figure(rent, cpi),),
        table=spanish_periods(newest_first(table), label="Mes"),
        note=loaders.source_note("A05", "P09", links=True, tables={
            "A05": tables_of(a05_rows), "P09": tables_of(_cpi_rows(rent.index[0], rent.index[-1]))}),
        warnings=(
            "Mide el alquiler que pagan todos los inquilinos, con contratos nuevos y antiguos: por eso cambia "
            "despacio. No hay una serie oficial mensual del alquiler de los contratos nuevos.",
            "En gris, el IPC general: la variación de los precios de consumo en conjunto. Las dos tasas son las que "
            "publica el INE.",
        ),
        formats={column: formatter(1, signed=True) for column in table.columns if column != "periodo"},
    )


# --- SIT-10: alquiler por provincia y esfuerzo --------------------------------------------------

@dataclass(frozen=True)
class _RentView:
    label: str
    column: str
    unit: str
    rank_note: str


SIT_10_VIEWS = {
    "m2": _RentView("Alquiler mediano (€/m² al mes)", "m2", "€/m²", "1 = la más cara"),
    "esfuerzo": _RentView("Esfuerzo: alquiler / renta", "esfuerzo", "%", "1 = donde más pesa"),
}
PROVINCES_MEDIAN = "Mediana de las provincias"  # SERPAVI no da la mediana de España


@st.cache_data(show_spinner=False)
def _rents() -> tuple[pd.DataFrame, dict[str, str]]:
    table, periods = ind.rent_effort(loaders.load_a04(), loaders.load_r04())
    table["nombre"] = table["territorio"].map(display_name)
    return table, periods


def _rent_value(view: _RentView, value: float) -> str:
    return percent(value) if view.unit == "%" else euros(value, "€/m²", 1)


def _sit_10_hover(view_key: str, row: pd.Series, periods: dict[str, str]) -> str:
    year, last = periods["renta"], periods["ultimo"]
    if view_key == "esfuerzo":
        if pd.isna(row["esfuerzo"]):
            return (f"Sin alquiler de {year} en SERPAVI" if pd.isna(row["alquiler"]) else
                    f"Sin renta de {year} en el Atlas del INE")
        return (f"Esfuerzo: {percent(row['esfuerzo'])} ({year})<br>Alquiler mensual mediano: "
                f"{euros(row['alquiler'], '€')}<br>Renta neta media por hogar: {euros(row['renta'], '€')}")
    if pd.isna(row["m2"]):
        return f"Sin dato en {last}"
    rent = ("" if pd.isna(row["alquiler_ultimo"]) else
            f"<br>Alquiler mensual mediano: {euros(row['alquiler_ultimo'], '€')}")
    return f"{euros(row['m2'], '€/m²', 1)} al mes ({last}){rent}"


def _sit_10_subtitle(view_key: str, provinces: pd.DataFrame, periods: dict[str, str]) -> str:
    view = SIT_10_VIEWS[view_key]
    shown = provinces.dropna(subset=[view.column])
    top = shown.loc[shown[view.column].idxmax()]
    bottom = shown.loc[shown[view.column].idxmin()]
    median, count = float(shown[view.column].median()), len(shown)
    if view_key == "m2":
        return (f"En {periods['ultimo']}, el alquiler mediano de un piso va de {_rent_value(view, bottom['m2'])} "
                f"al mes en {bottom['nombre']} a {_rent_value(view, top['m2'])} en {top['nombre']}: "
                f"{number(top['m2'] / bottom['m2'], 1)} veces el de {bottom['nombre']}. La mediana de las {count} "
                f"provincias es de {_rent_value(view, median)}.")
    return (f"En {periods['renta']}, un año de alquiler mediano de un piso equivale al {percent(bottom['esfuerzo'])} "
            f"de la renta neta media por hogar en {bottom['nombre']} y al {percent(top['esfuerzo'])} en "
            f"{top['nombre']}, los dos extremos. La mediana de las {count} provincias con dato es del "
            f"{percent(median)}.")


def _sit_10_table(provinces: pd.DataFrame, periods: dict[str, str]) -> tuple[pd.DataFrame, dict]:
    year, last = periods["renta"], periods["ultimo"]
    columns = {
        "m2": f"Alquiler mediano (€/m² al mes, {last})",
        "alquiler_ultimo": f"Alquiler mensual mediano (€, {last})",
        "alquiler": f"Alquiler mensual mediano (€, {year})",
        "renta": f"Renta neta media por hogar (€, {year})",
        "esfuerzo": f"Esfuerzo (%, {year})",
    }
    if year == last:  # la renta llega al último año de SERPAVI: las dos columnas del alquiler son la misma
        del columns["alquiler_ultimo"]
    listing = provinces.sort_values(["puesto", "nombre"])[["puesto", "nombre", *columns]]
    listing = listing.rename(columns={"puesto": "Puesto", "nombre": "Provincia", **columns}).reset_index(drop=True)
    digits = {"m2": 2, "alquiler_ultimo": 0, "alquiler": 0, "renta": 0, "esfuerzo": 1}
    formats = {name: formatter(digits[key]) for key, name in columns.items()}
    return listing, formats


def _sit_10_warnings(view_key: str, provinces: pd.DataFrame, periods: dict[str, str]) -> tuple[str, ...]:
    year_flats, flats = ind.share_of_flats(loaders.load_a04())
    warnings = [f"Alquiler de los pisos (vivienda colectiva), el {percent(flats)} de las viviendas alquiladas de "
                f"SERPAVI en {year_flats}: alquileres de vivienda habitual declarados en el IRPF, sin los de "
                "parientes.",
                "SERPAVI no da la mediana de España: la referencia del ranking es la mediana de las provincias."]
    if view_key == "esfuerzo":
        year = periods["renta"]
        warnings.append(f"Esfuerzo = alquiler mensual mediano por vivienda × 12 / renta neta media por hogar del "
                        f"Atlas de Distribución de Renta de los Hogares del INE, los dos de {year}. Es orientativo: "
                        "divide una mediana entre una media, y la renta es la de todos los hogares; si la de los "
                        "inquilinos es menor, su esfuerzo es mayor.")
        no_rent = sorted(provinces.loc[provinces["alquiler"].isna(), "nombre"])
        no_income = sorted(provinces.loc[provinces["alquiler"].notna() & provinces["renta"].isna(), "nombre"])
        if no_rent:
            warnings.append(f"Sin esfuerzo en {loaders.spanish_list(no_rent)}: SERPAVI no tiene su alquiler de {year}.")
        if no_income:
            warnings.append(f"Sin esfuerzo en {loaders.spanish_list(no_income)}: el Atlas no tiene su renta de {year}.")
    warnings.append("Canarias aparece desplazada, en su recuadro. Ceuta y Melilla, como puntos.")
    return tuple(warnings)


def _sit_10_note(view_key: str) -> str:
    a04_rows = rows_of(loaders.load_a04(), nivel="provincia", tipologia=ind.A04_FLATS, estadistico=ind.A04_MEDIAN)
    series, tables = ["A04", "G02"], {"A04": tables_of(a04_rows), "G02": {MAP_TABLE}}
    if view_key == "esfuerzo":
        series.insert(1, "R04")
        tables["R04"] = tables_of(rows_of(loaders.load_r04(), indicador=ind.R04_NET_PER_HOUSEHOLD))
    return loaders.source_note(*series, treated=view_key != "m2", links=True, tables=tables)


def sit_10(view_key: str = "m2") -> Chart:
    """Mapa de provincias y ranking: alquiler mediano de los pisos en €/m² al mes (A04, último año) o esfuerzo, el
    alquiler mensual mediano × 12 entre la renta neta media por hogar (R04) del último año de las dos series."""
    view = SIT_10_VIEWS[view_key]
    table, periods = _rents()
    provinces = table.copy()
    provinces["puesto"] = ind.ranks(provinces[view.column])
    ranked = int(provinces[view.column].notna().sum())
    provinces["texto"] = [
        f"<b>{row['nombre']}</b><br>{_sit_10_hover(view_key, row, periods)}"
        + ("" if pd.isna(row["puesto"]) else f"<br>Puesto {row['puesto']} de {ranked} ({view.rank_note})")
        for _, row in provinces.iterrows()]
    when = periods["renta"] if view_key == "esfuerzo" else periods["ultimo"]
    data = provinces[["codigo", view.column, "texto"]].rename(columns={view.column: "valor"})
    map_fig = choropleth(province_map(), "provincia", data, colorbar_title=f"{view.label}, {when}",
                         tick_format=",.0f", tick_suffix=" %" if view.unit == "%" else "", height=MAP_HEIGHT)
    median = float(provinces[view.column].median())
    ranking = ranking_figure(provinces, view.column, partial(_rent_value, view), median, PROVINCES_MEDIAN)
    listing, formats = _sit_10_table(provinces, periods)
    return Chart(
        chart_id="SIT-10",
        subtitle=_sit_10_subtitle(view_key, provinces, periods),
        figures=(map_fig, ranking),
        table=listing,
        note=_sit_10_note(view_key),
        warnings=_sit_10_warnings(view_key, provinces, periods),
        formats=formats,
        columns=(3, 2),
    )


# --- SIT-11: subida del alquiler por provincia y municipio --------------------------------------

SIT_11_VIEWS = {"provincias": "Provincias", "municipios": "Municipios de más de 10.000 habitantes"}


@st.cache_data(show_spinner=False)
def _rent_changes(view_key: str) -> tuple[pd.DataFrame, str, int]:
    """Variación del IPVA de 2015 al último año en España y en cada provincia o municipio, el último año y los
    territorios que no entran (sin dato de 2015)."""
    if view_key == "provincias":
        rows = rows_of(loaders.load_a02(), desglose=ind.IPVA_BUILDING, categoria=ind.IPVA_TOTAL, medida=ind.INDEX)
    else:
        rows = loaders.load_a03()
        rows = rows[rows["nivel"].isin(["nacional", "municipio"])]
    last = max(rows["periodo"], key=ind.period_number)
    table = ind.change_between(rows, BASE, last)
    at_last = set(rows.loc[rows["periodo"] == last, "codigo"])
    left_out = len(at_last - set(table["codigo"]))
    return table, last, left_out


G01_PROVINCES = "6150"  # tabla de G01 con las provincias y las comunidades; los municipios salen de otra


def _g01_provinces() -> pd.DataFrame:
    """Filas de provincia de G01: dan la provincia de cada municipio de SIT-11 (por las dos primeras cifras)."""
    g01 = loaders.load_g01()
    return g01[g01["nivel"] == "provincia"]


def _sit_11_places(view_key: str) -> tuple[pd.DataFrame, pd.Series, str, int]:
    table, last, left_out = _rent_changes(view_key)
    spain = table[table["nivel"] == "nacional"].iloc[0]
    places = table[table["nivel"] != "nacional"].copy()
    places["nombre"] = places["territorio"].map(display_name)
    places["puesto"] = ind.ranks(places["variacion"])
    if view_key == "municipios":
        names = _g01_provinces().set_index("codigo")["territorio"].map(display_name)
        places["provincia"] = places["codigo"].str[:2].map(names)
    return places.sort_values(["puesto", "nombre"]), spain, last, left_out


def _sit_11_subtitle(view_key: str, places: pd.DataFrame, spain: pd.Series, last: str) -> str:
    rates = places["variacion"].round(1)
    up, down, count = int((rates > 0).sum()), int((rates < 0).sum()), len(rates)
    ends = ends_text(places.iloc[0], places.iloc[-1], down=down)
    spain_text = f"({percent(spain['variacion'], signed=True)} en España)"
    if view_key == "provincias":
        return (f"De {BASE} a {last}, el alquiler {how_many(up, down, count, scope=' con dato')} {spain_text}. "
                f"{ends}.")
    change = ("sube en todos" if up == count else "baja en todos" if down == count else
              how_many(up, down, count, "municipio"))
    return (f"De {BASE} a {last}, en los {number(count)} municipios de más de 10.000 habitantes con dato, el alquiler "
            f"{change} {spain_text}. {ends}.")


def _sit_11_table(view_key: str, places: pd.DataFrame, last: str) -> tuple[pd.DataFrame, dict]:
    columns = {"inicio": f"IPVA {BASE}", "fin": f"IPVA {last}", "variacion": f"Variación {BASE}–{last} (%)"}
    names = ["nombre", "provincia"] if view_key == "municipios" else ["nombre"]
    listing = places[["puesto", *names, *columns]].rename(columns={
        "puesto": "Puesto", "nombre": "Provincia" if view_key == "provincias" else "Municipio",
        "provincia": "Provincia", **columns})
    formats = {columns["inicio"]: formatter(1), columns["fin"]: formatter(1),
               columns["variacion"]: formatter(1, signed=True)}
    return listing.reset_index(drop=True), formats


def _sit_11_note(view_key: str) -> str:
    """Pie de SIT-11: A02 (provincias) o A03 (municipios, con la provincia de cada uno de G01)."""
    if view_key == "provincias":
        rows = rows_of(loaders.load_a02(), desglose=ind.IPVA_BUILDING, categoria=ind.IPVA_TOTAL, medida=ind.INDEX)
        return loaders.source_note("A02", treated=True, links=True, tables={"A02": tables_of(rows)})
    rows = loaders.load_a03()
    rows = rows[rows["nivel"].isin(["nacional", "municipio"])]
    return loaders.source_note("A03", "G01", treated=True, links=True,
                               tables={"A03": tables_of(rows), "G01": {G01_PROVINCES}})


def sit_11(view_key: str = "provincias") -> Chart:
    """Ranking de la variación del IPVA de 2015 al último año: provincias (A02) o municipios de más de 10.000
    habitantes (A03), con la de España de referencia."""
    places, spain, last, left_out = _sit_11_places(view_key)
    listing, formats = _sit_11_table(view_key, places, last)
    one, dearer = ("una provincia", "más cara") if view_key == "provincias" else ("un municipio", "más caro")
    warnings = ["El IPVA no cubre Navarra ni el País Vasco (territorio fiscal foral). Compara la evolución del "
                f"alquiler, no su nivel: {one} donde sube más no es por eso {dearer}."]
    if left_out:
        noun = "provincia" if view_key == "provincias" else "municipio"
        one = left_out == 1
        warnings.append(f"{number(left_out)} {noun}{'' if one else 's'} con dato de {last} no "
                        f"{'tiene' if one else 'tienen'} el de {BASE} y no {'entra' if one else 'entran'}.")
    return Chart(
        chart_id="SIT-11",
        subtitle=_sit_11_subtitle(view_key, places, spain, last),
        figures=(ranking_figure(places, "variacion", partial(percent, signed=True), float(spain["variacion"]),
                                SPAIN),),
        table=listing,
        note=_sit_11_note(view_key),
        warnings=tuple(warnings),
        formats=formats,
    )


# --- SIT-12: el índice de actualización de los contratos (IRAV) ---------------------------------

IRAV_NAME = "IRAV"
IRAV_RESOLUTION = "[BOE-A-2024-26685](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2024-26685)"
SIT_12_HEIGHT, SIT_12_RIGHT = 380, 150


def _irav() -> pd.Series:
    return ind.series_of(rows_of(loaders.load_a06(), nivel="nacional"))


def _sit_12_subtitle(irav: pd.Series, cpi: pd.Series) -> str:
    last = ind.last_point(irav)
    high, low = ind.extreme(irav), ind.extreme(irav, highest=False)
    cpi_text = (f", frente al {percent(cpi[last.period])} de la inflación (IPC general)" if last.period in cpi.index
                else "")
    return (f"En {period_text(last.period)}, el índice para actualizar los contratos de alquiler de vivienda (IRAV) es "
            f"del {percent(last.value, 2)}{cpi_text}. Desde {period_text(irav.index[0])}, ha ido del "
            f"{percent(low.value, 2)} ({when_text(irav, low.value)}) al {percent(high.value, 2)} "
            f"({when_text(irav, high.value)}).")


def _sit_12_figure(irav: pd.Series, cpi: pd.Series) -> go.Figure:
    y_range = padded_range([*irav, *cpi], include=[0], low=0, high=0.16)
    fig = line_figure(SIT_12_HEIGHT, y_title="Variación anual (%)", y_format=".1f", y_range=y_range,
                      right=SIT_12_RIGHT, hover_period=MONTH)
    _context_line(fig, cpi)
    line(fig, [date_of(p) for p in irav.index], irav, name=IRAV_NAME, color=BLUE, value_format="%{y:,.2f} %")
    fig.update_traces(legendrank=1, selector={"name": IRAV_NAME})
    last, last_cpi = ind.last_point(irav), ind.last_point(cpi)
    end_labels(fig, [EndLabel(date_of(last.period), last.value, f"IRAV: {percent(last.value, 2)}", BLUE),
                     EndLabel(date_of(last_cpi.period), last_cpi.value, f"IPC: {percent(last_cpi.value)}", CONTEXT)],
               y_range=y_range, plot_height=area_height(SIT_12_HEIGHT))
    return fit_x(fig)


def sit_12() -> Chart:
    """El IRAV (variación anual, dos decimales, como lo publica el INE) desde noviembre de 2024, con la variación
    anual del IPC general de referencia."""
    irav = _irav()
    cpi = between(_cpi_rates(), irav.index[0], irav.index[-1])
    table = pd.DataFrame({"periodo": irav.index, "IRAV (%)": irav.to_numpy(),
                          "IPC general: variación anual (%)": cpi.reindex(irav.index).to_numpy()})
    return Chart(
        chart_id="SIT-12",
        subtitle=_sit_12_subtitle(irav, cpi),
        figures=(_sit_12_figure(irav, cpi),),
        table=spanish_periods(newest_first(table), label="Mes"),
        note=loaders.source_note("A06", "P09", links=True, tables={
            "A06": tables_of(loaders.load_a06()), "P09": tables_of(_cpi_rows(irav.index[0], irav.index[-1]))}),
        warnings=(
            "Es un índice de actualización, no un precio de mercado. Una resolución del INE de 18 de diciembre de 2024 "
            f"({IRAV_RESOLUTION}) lo define como el límite de la actualización anual de los contratos de alquiler de "
            "vivienda (artículo 18 de la Ley de Arrendamientos Urbanos), desde el 1 de enero de 2025.",
            "Cada mes es el menor de tres valores: la variación anual del IPC, la del IPC subyacente y una tasa media "
            "ajustada. Por eso no supera la variación del IPC general, en gris. El INE lo publica con dos decimales.",
        ),
        formats={"IRAV (%)": formatter(2), "IPC general: variación anual (%)": formatter(1, signed=True)},
    )
