"""Gráficos de la sección Precio frente a renta de la página Causas (T07c; `docs/PLAN-APP.md`, 6.5): CAU-17 y CAU-18.

Como en `oferta.py`: una función por gráfico que devuelve un `Chart` con el subtítulo calculado con los datos (regla 3),
las figuras, la tabla, los avisos y el pie. CAU-17 compara cuánto suben el precio de la vivienda y tres medidas de la
renta desde 2015; CAU-18 sitúa a España entre los países de la OCDE, cada uno frente a su propia media de largo plazo.
Los cálculos están en `src/data/indicadores.py`; las piezas comunes, en `src/charts/comun.py`.
"""
from __future__ import annotations

import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.charts.comun import (EPA_PRESS, PAST, above_below, area_height, bar_figure, date_of, epa_break, fit_x,
                              line_figure, newest_first, period_text, rates_text, rows_of, spanish_periods, tables_of)
from src.charts.estilo import (BLUE, GREEN, ORANGE, REFERENCE, VERMILLION, Chart, EndLabel, end_labels, formatter,
                               line, number, padded_range, percent)
from src.data import indicadores as ind
from src.data import loaders

TITLES = {
    "CAU-17": "¿Suben los precios más que las rentas?",
    "CAU-18": "¿Está cara la vivienda frente a otros países de la OCDE?",
}
YEAR = "%Y"  # el año en la etiqueta del cursor de las series anuales

# --- CAU-17: precio de la vivienda y renta, 2015 = 100 ------------------------------------------

BASE = "2015"
CAU_17_LINES = {  # columna de `price_and_incomes`: nombre, nombre corto de la etiqueta final y color
    "ipv_100": ("Precio de la vivienda (IPV, media anual)", "Precio", VERMILLION),
    "rdb_hogar_100": ("Renta disponible bruta por hogar", "Renta disponible", BLUE),
    "renta_ecv_100": ("Renta neta media por hogar (ECV)", "Renta neta", GREEN),  # en el año de la renta
    "ganancia_100": ("Ganancia media anual por trabajador", "Ganancia", ORANGE),
}
CAU_17_HEIGHT, CAU_17_RIGHT = 480, 150
CAU_17_COLUMNS = {
    "ipv": "IPV, media anual (2025 = 100)",
    "ipv_100": f"IPV ({BASE} = 100)",
    "rdb": "Renta disponible bruta de hogares e ISFLSH (millones de €)",
    "hogares": "Hogares, media anual de la EPA",
    "rdb_hogar": "Renta disponible bruta por hogar (€)",
    "rdb_hogar_100": f"Renta disponible bruta por hogar ({BASE} = 100)",
    "renta_ecv": "Renta neta media por hogar, ECV (€)",
    "renta_ecv_100": f"Renta neta media por hogar, ECV ({BASE} = 100)",
    "ganancia": "Ganancia media anual por trabajador (€)",
    "ganancia_100": f"Ganancia media anual por trabajador ({BASE} = 100)",
}
CAU_17_DECIMALS = {"ipv": 3, "ipv_100": 1, "rdb": 0, "hogares": 0, "rdb_hogar": 0, "rdb_hogar_100": 1, "renta_ecv": 0,
                   "renta_ecv_100": 1, "ganancia": 2, "ganancia_100": 1}  # los datos publicados, con sus decimales


@st.cache_data(show_spinner=False)
def _incomes() -> pd.DataFrame:
    """Precio (P02) y rentas (R02 entre los hogares de D02, R03 y R05) por año, con cada uno en 2015 = 100."""
    return ind.price_and_incomes(loaders.load_p02(), loaders.load_r02(), loaders.load_d02(), loaders.load_r03(),
                                 loaders.load_r05(), base=BASE)


def _last_with(table: pd.DataFrame, columns: list[str]) -> str | None:
    """Último año con todas las columnas."""
    rows = table.dropna(subset=columns)
    return rows.index[-1] if len(rows) else None


def _since(table: pd.DataFrame, first: str, last: str, parts: list[tuple[str, str]]) -> str:
    """"subió un 79,9 % el precio de la vivienda (IPV) y un 42,3 % la renta…" de `first` a `last`."""
    return rates_text([(ind.change(table.loc[last, column], table.loc[first, column]), name)
                       for column, name in parts], verbs=PAST)


def _cau_17_subtitle(table: pd.DataFrame) -> str:
    table = table.set_index("periodo")
    price, income = ("ipv", "el precio"), ("rdb_hogar", "la renta disponible bruta por hogar")
    survey = ("renta_ecv", "la renta neta media por hogar (ECV)")
    wages = ("ganancia", "la ganancia media por trabajador")
    text = ""
    last = _last_with(table, ["ipv_100", "rdb_hogar_100"])  # las columnas `_100` exigen también el año base
    if last is not None and int(last) > int(BASE):
        text = f"Entre {BASE} y {last} {_since(table, BASE, last, [('ipv', 'el precio de la vivienda (IPV)'), income])}."
    common = _last_with(table, ["ipv_100", "rdb_hogar_100", "renta_ecv_100", "ganancia_100"])
    if common is not None and common != last and int(common) > int(BASE):
        text += (f" Entre {BASE} y {common}, el último año con las cuatro series, "
                 f"{_since(table, BASE, common, [price, income, survey, wages])}.")
    first, end = table["ipv"].first_valid_index(), _last_with(table, ["ipv", "rdb_hogar"])
    if first not in (None, BASE) and end is not None and int(end) > int(first) \
            and not pd.isna(table.loc[first, "rdb_hogar"]):
        last = end
        text += f" Entre {first}, el primer año del IPV, y {last} {_since(table, first, last, [price, income])}"
        low = ind.extreme(table["ipv"].dropna(), highest=False)
        fall = ind.change(low.value, table.loc[first, "ipv"])
        if low.period not in (first, last) and round(fall, 1) < 0:
            text += f"; de {first} a {low.period}, el precio bajó un {percent(-fall)}"
        text += "."
    if not text:
        raise ValueError("CAU-17 sin años que comparar")
    return text.strip()


def _cau_17_figure(table: pd.DataFrame) -> go.Figure:
    drawn = table.set_index("periodo")
    first = drawn["ipv"].first_valid_index()
    drawn = drawn.loc[first:]
    values = [v for column in CAU_17_LINES for v in drawn[column].dropna()]
    y_range = padded_range(values, include=[100], high=0.1)
    fig = line_figure(CAU_17_HEIGHT, y_title=f"Índice, {BASE} = 100", y_format=",.0f", y_range=y_range,
                      right=CAU_17_RIGHT, hover_period=YEAR)
    fig.add_hline(y=100, line={"color": REFERENCE, "width": 1}, layer="below")
    labels, newest = [], drawn["ipv_100"].last_valid_index()
    for column, (name, short, color) in CAU_17_LINES.items():
        series = drawn[column].dropna()
        if series.empty:
            continue
        line(fig, [date_of(p) for p in series.index], series, name=name, color=color, value_format="%{y:,.1f}")
        point = ind.last_point(series)
        when = f" ({point.period})" if point.period != newest else ""
        labels.append(EndLabel(date_of(point.period), point.value, f"{short}{when}: {number(point.value, 1)}", color))
    end_labels(fig, labels, y_range=y_range, plot_height=area_height(CAU_17_HEIGHT))
    fig.update_layout(legend={"traceorder": "normal"})
    return fit_x(fig)


def _cau_17_warnings(table: pd.DataFrame) -> tuple[str, ...]:
    rows = table.set_index("periodo")
    survey_last = rows["renta_ecv"].last_valid_index()
    wages_last = rows["ganancia"].last_valid_index()
    warnings = [
        "Renta disponible bruta por hogar: cálculo propio, la renta disponible bruta de los hogares y las ISFLSH "
        "(instituciones sin fines de lucro al servicio de los hogares) de las cuentas trimestrales no financieras de "
        "los sectores institucionales del INE (R02, sin ajustar; la del año es la suma de sus cuatro trimestres) entre "
        "la media de los cuatro trimestres de hogares de la EPA (D02).",
    ]
    drop = epa_break()
    if drop is not None:
        households, share = drop
        new = ind.EPA_NEW_BASE
        warnings.append(
            "Los hogares de la EPA no son una serie continua: la EPA usa la población del Censo 2021 desde el 1T "
            f"{new} sin rehacer los trimestres anteriores ([nota de prensa del INE de 19/04/2024]({EPA_PRESS})), y "
            f"del 4T {new - 1} al 1T {new} sus hogares bajan en {number(households)} (un {percent(share)}). Con menos "
            f"hogares, la renta por hogar desde {new} sale más alta, en torno a esa proporción, que con la base anterior.")
    if survey_last is not None:
        warnings.append(
            "Renta neta media por hogar (R03, Encuesta de Condiciones de Vida, sin alquiler imputado): cada encuesta "
            f"pregunta por la renta del año anterior, y el gráfico la pone en ese año (la ECV {int(survey_last) + 1} "
            f"da la renta de {survey_last}).")
    if wages_last is not None:
        warnings.append(f"Ganancia media anual por trabajador (R05, Encuesta Anual de Estructura Salarial): por "
                        f"trabajador, no por hogar; su último año es {wages_last}.")
    warnings.append(
        f"Todas son nominales: descontar la inflación las bajaría a todas en la misma proporción y no cambiaría la "
        f"comparación. El año de partida sí la cambia: con {BASE} = 100, el subtítulo da también la variación desde "
        f"el primer año del IPV.")
    return tuple(warnings)


def _cau_17_table(table: pd.DataFrame) -> pd.DataFrame:
    shown = table.assign(rdb=table["rdb"] / 1_000_000)[["periodo", *CAU_17_COLUMNS]]
    shown = shown.dropna(subset=list(CAU_17_COLUMNS), how="all")
    return spanish_periods(newest_first(shown.rename(columns=CAU_17_COLUMNS)), label="Año")


def _cau_17_note(table: pd.DataFrame) -> str:
    years = set(table.dropna(subset=["hogares"])["periodo"])
    d02 = rows_of(loaders.load_d02(), nivel="nacional", personas_hogar=ind.D02_TOTAL)
    r02 = rows_of(loaders.load_r02(), nivel="nacional", ajuste=ind.R02_RAW, medida=ind.R02_LEVEL)
    p02 = rows_of(loaders.load_p02(), nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P02_MEAN)
    r03 = rows_of(loaders.load_r03(), nivel="nacional", indicador=ind.R03_NET)
    r05 = rows_of(loaders.load_r05(), nivel="nacional", sector=ind.R05_ALL, sexo=ind.R05_BOTH)
    return loaders.source_note("P02", "R02", "D02", "R03", "R05", treated=True, links=True,
                               tables={"P02": tables_of(p02), "R02": tables_of(r02),
                                       "D02": tables_of(d02[d02["periodo"].str[:4].isin(years)]),
                                       "R03": tables_of(r03), "R05": tables_of(r05)})


def cau_17() -> Chart:
    """Líneas anuales desde 2007, 2015 = 100: IPV (P02), renta disponible bruta por hogar (R02 entre D02), renta neta
    media por hogar (R03, en el año de la renta) y ganancia media por trabajador (R05)."""
    table = _incomes()
    if table["ipv_100"].dropna().empty or table["rdb_hogar_100"].dropna().empty:
        raise ValueError(f"CAU-17 sin el precio o la renta por hogar de {BASE}")
    return Chart(
        chart_id="CAU-17",
        subtitle=_cau_17_subtitle(table),
        figures=(_cau_17_figure(table),),
        table=_cau_17_table(table),
        note=_cau_17_note(table),
        warnings=_cau_17_warnings(table),
        formats={name: formatter(CAU_17_DECIMALS[column]) for column, name in CAU_17_COLUMNS.items()},
    )


# --- CAU-18: precio frente a renta y frente a alquiler en la OCDE -------------------------------

RATIOS = {  # `medida` de P07, nombre del cociente (avisos y columna de la tabla) y título corto del ranking, que
    # cabe en el móvil
    "renta": (ind.P07_INCOME, "Precio frente a renta disponible por habitante", "Precio frente a renta"),
    "alquiler": (ind.P07_RENT, "Precio frente a alquiler", "Precio frente a alquiler"),
}
AGGREGATES = {"EA": ("Zona del euro", "la zona del euro"), "OECD": ("OCDE", "el conjunto de la OCDE")}  # `codigo`
# de los agregados de la OCDE en P07: nombre en las barras y la tabla, y en los textos
HM12 = "https://webfs.oecd.org/els-com/Affordable_Housing_Database/HM1-2-Housing-prices.pdf"  # ficha HM1.2
CAU_18_ROW, CAU_18_PAD = 21, 72  # píxeles por barra y de margen (título y referencia)


@st.cache_data(show_spinner=False)
def _ratios() -> dict[str, tuple[pd.DataFrame, str, pd.DataFrame]]:
    """Por cociente: los países y agregados del último trimestre de España (con su puesto entre los países), ese
    trimestre y los que no tienen dato de él, con su último trimestre."""
    p07 = loaders.load_p07()
    return {key: ind.oecd_ratio(p07, measure) for key, (measure, *_) in RATIOS.items()}


def _name(row: pd.Series, *, in_text: bool = False) -> str:
    """Nombre de un país, o de un agregado de la OCDE ("Zona del euro"; en una frase, "la zona del euro")."""
    if row["nivel"] == "pais" or row["codigo"] not in AGGREGATES:
        return row["territorio"]
    return AGGREGATES[row["codigo"]][1 if in_text else 0]


def _listed(items: list[str]) -> str:
    """Como `loaders.spanish_list`, con "e" delante de un nombre que empieza por el sonido "i" ("Colombia e
    Israel")."""
    if len(items) < 2:
        return loaders.spanish_list(items)
    joint = "e" if re.match(r"(?i)h?[ií](?![aeoáéó])", items[-1]) else "y"
    return f"{', '.join(items[:-1])} {joint} {items[-1]}"


def _spain(shown: pd.DataFrame) -> pd.Series | None:
    rows = shown[shown["codigo"] == ind.SPAIN_CODE]
    return rows.iloc[0] if len(rows) else None


def _versus(value: float) -> str:
    """"un 28,8 % por encima de su media de largo plazo" (el índice es el % de esa media)."""
    return f"{above_below(value - 100)} de su media de largo plazo"


def _cau_18_subtitle() -> str:
    ratios = _ratios()
    income, quarter, _ = ratios["renta"]
    spain = _spain(income)
    countries = int((income["nivel"] == "pais").sum())
    text = (f"En el {period_text(quarter)}, el precio de la vivienda en España frente a la renta disponible por "
            f"habitante está {_versus(spain['valor'])}: el puesto {spain['puesto']} de {countries} países de la "
            "OCDE con dato")
    averages = [f"{above_below(row['valor'] - 100)} en {_name(row, in_text=True)}" for _, row in income.iterrows()
                if row["nivel"] != "pais"]
    text += f", frente a {loaders.spanish_list(averages)}." if averages else "."
    rent, rent_quarter, _ = ratios["alquiler"]
    rent_spain = _spain(rent)
    if rent_spain is not None:
        rent_countries = int((rent["nivel"] == "pais").sum())
        place = "el más alto" if rent_spain["puesto"] == 1 else f"el puesto {rent_spain['puesto']}"
        text += (f" Frente al alquiler está {_versus(rent_spain['valor'])}"
                 f"{'' if rent_quarter == quarter else f' ({period_text(rent_quarter)})'}: {place} de "
                 f"{rent_countries} países")
        history = _spain_history(ind.P07_RENT)
        text += f" y el más alto de su serie, que empieza en el {period_text(history.index[0])}." \
            if ind.record_since(history) is None else "."
    history = _spain_history(ind.P07_INCOME)
    peak, last = ind.extreme(history), ind.last_point(history)
    if peak.period != last.period:
        since = ind.record_since(history)
        text += (f" Frente a la renta, su máximo fue el del {period_text(peak.period)} ({_versus(peak.value)})"
                 + (f"; el último dato es el más alto desde el {period_text(since)}." if since and since != peak.period
                    else "."))
    return text


def _spain_history(measure: str) -> pd.Series:
    p07 = loaders.load_p07()
    rows = p07[(p07["codigo"] == ind.SPAIN_CODE) & (p07["medida"] == measure)].dropna(subset=["valor"])
    return ind.series_of(rows)


def _bar_label(row: pd.Series) -> str:
    if row["nivel"] != "pais":
        return f"<b>{_name(row)}</b>"
    return f"<b>{row['territorio']}</b>" if row["codigo"] == ind.SPAIN_CODE else row["territorio"]


def _cau_18_figures() -> tuple[go.Figure, ...]:
    figures = []
    for key, (_, _, title) in RATIOS.items():
        shown, quarter, _ = _ratios()[key]
        colors = [VERMILLION if code == ind.SPAIN_CODE else REFERENCE if level != "pais" else BLUE
                  for code, level in zip(shown["codigo"], shown["nivel"])]
        figures.append(bar_figure([_bar_label(row) for _, row in shown.iterrows()], shown["valor"].tolist(),
                                  [number(v, 1) for v in shown["valor"]], height=len(shown) * CAU_18_ROW + CAU_18_PAD,
                                  reference=100, reference_text="100: su media de largo plazo", color=colors,
                                  title=f"{title}, {period_text(quarter)}"))
    return tuple(figures)


def _missing_text(missing: pd.DataFrame) -> str:
    """Los que no tienen dato del trimestre, agrupados por su último trimestre: "Australia y Nueva Zelanda (1T 2026);
    Japón (4T 2025)"."""
    groups = []
    for period, rows in missing.groupby("periodo", sort=False):
        names = [_name(row, in_text=True) for _, row in rows.iterrows()]
        groups.append(f"{_listed(names)} ({period_text(period)})")
    return "; ".join(groups)


def _published() -> str:
    """Para cuántos países publica la OCDE cada cociente (con algún dato): "24 países" o "24 y 23 países"."""
    p07 = loaders.load_p07()
    countries = p07[(p07["nivel"] == "pais") & p07["valor"].notna()]
    counts = [countries.loc[countries["medida"] == measure, "codigo"].nunique() for measure, *_ in RATIOS.values()]
    return f"{counts[0]} países" if len(set(counts)) == 1 else f"{counts[0]} y {counts[1]} países"


def _cau_18_warnings() -> tuple[str, ...]:
    ratios = _ratios()
    warnings = [
        "Precio frente a renta: el índice de precios nominal de la vivienda entre la renta disponible nominal por "
        f"habitante ([ficha de la OCDE sobre precios de la vivienda]({HM12}), p. 2). Precio frente a alquiler: el "
        "índice de precios entre el "
        "de alquileres («Price to rent ratio» en el fichero de la OCDE; la ficha no lo define). Los dos van en % de "
        f"su media de largo plazo en cada país, como los publica la OCDE, que los da para {_published()}.",
        "Cada país se compara con su propia media: 100 es su nivel habitual. Las barras no dicen en qué país es más "
        "cara la vivienda, sino cuánto se aleja cada uno de lo normal en él. La OCDE no dice en estos datos de qué "
        "años es esa media: sin verificar.",
    ]
    for key, (_, title, _) in RATIOS.items():
        _, quarter, missing = ratios[key]
        if len(missing):
            warnings.append(f"Fuera de las barras de {title[0].lower() + title[1:]}, porque no tienen dato del "
                            f"{period_text(quarter)} (entre paréntesis, su último trimestre): "
                            f"{_missing_text(missing)}.")
    return tuple(warnings)


def _cau_18_table() -> tuple[pd.DataFrame, dict]:
    ratios = _ratios()
    merged = None
    columns = {}
    for key, (_, title, _) in RATIOS.items():
        shown, quarter, _ = ratios[key]
        value, rank = f"{title}, {period_text(quarter)} (% de la media de largo plazo)", f"Puesto ({key})"
        columns[key] = value
        part = shown.assign(nombre=[_name(row) for _, row in shown.iterrows()])
        part = part[["nivel", "codigo", "nombre", "puesto", "valor"]].rename(columns={"puesto": rank, "valor": value})
        merged = part if merged is None else merged.merge(part, on=["nivel", "codigo", "nombre"], how="outer")
    merged = merged.sort_values([columns["renta"], columns["alquiler"]], ascending=False, na_position="last")
    table = merged.drop(columns=["nivel", "codigo"]).rename(columns={"nombre": "País o zona"}).reset_index(drop=True)
    return table, {name: formatter(1) for name in columns.values()}


def _cau_18_note() -> str:
    quarter = _ratios()["renta"][1]
    meta = loaders.load_metadata()
    note = loaders.source_note("P07", links=True, meta={**meta, "P07": {**meta["P07"], "ultimo_periodo": quarter}})
    return note.replace("último periodo:", "último periodo de España:", 1)


def cau_18() -> Chart:
    """Dos rankings de barras del último trimestre de España: precio frente a renta y precio frente a alquiler (P07, %
    de la media de largo plazo de cada país), con los agregados de la OCDE y España destacada."""
    ratios = _ratios()
    if _spain(ratios["renta"][0]) is None:
        raise ValueError("CAU-18 sin el dato de España")
    table, formats = _cau_18_table()
    return Chart(
        chart_id="CAU-18",
        subtitle=_cau_18_subtitle(),
        figures=_cau_18_figures(),
        table=table,
        note=_cau_18_note(),
        warnings=_cau_18_warnings(),
        formats=formats,
        columns=(1, 1),
    )
