"""Gráficos de la sección Demanda de la página Causas (T07a; `docs/PLAN-APP.md`, 6.2): CAU-04 a CAU-06.

Como en `demanda_oferta.py`: una función por gráfico (`cau_04()` … `cau_06()`) que devuelve un `Chart` con el
subtítulo calculado con los datos (regla 3), las figuras, la tabla, los avisos y el pie. La población, la migración y
las compras de extranjeros coinciden en el tiempo con la subida del precio; los textos no dicen que la causen (regla 9).
Los cálculos están en `src/data/indicadores.py`; las piezas comunes, en `src/charts/comun.py`.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.charts.comun import (PANEL_TOP, date_of, fit_x, newest_first, panel_layout, period_text, rows_of,
                              spanish_periods, tables_of, when_text)
from src.charts.estilo import (AXIS, BLUE, GREEN, INK, ORANGE, VERMILLION, Chart, EndLabel, end_labels, formatter, line,
                               number, padded_range, percent, style)
from src.data import indicadores as ind
from src.data import loaders

TITLES = {
    "CAU-04": "¿Cuánto crece la población y cuánto aporta la migración?",
    "CAU-05": "¿Más personas u hogares más pequeños?",
    "CAU-06": "¿Cuánto compran los extranjeros?",
}
YEAR = "%Y"
DAY = "%-d de %B de %Y"  # "1 de julio de 2026" en la etiqueta del cursor
QUARTER = "%qT %Y"
D03_TABLES = ("56934", "59583")  # D03 de España: cifras definitivas y provisionales (la 56945 es de provincias)
D03_PROVISIONAL, D04_PROVISIONAL = "59583", "79273"
D01_SIZE = "Tamaño medio"  # `tamano_hogar` de D01 con el tamaño medio del hogar del INE


def _day_text(day: str) -> str:
    return period_text(day)  # "1 de julio de 2026"


# --- CAU-04: población, saldo migratorio y nacidos en el extranjero -----------------------------

POPULATION_FROM = "2002-01-01"  # D04 empieza ese día: los tres paneles van desde ahí
POPULATION, MIGRATION, BORN_ABROAD = BLUE, VERMILLION, GREEN
CAU_04_PANELS = ("Población residente", "", "Población nacida en el extranjero")  # el panel 2 lleva la leyenda
CAU_04_HEIGHT, CAU_04_GAP, CAU_04_RIGHT, CAU_04_TOP = 760, 0.1, 120, 40
BAR = pd.Timedelta(days=146).total_seconds() * 1000  # ancho de una barra en el eje de fechas (ms): dos por año
# Columnas de la tabla con los flujos de cada año: van en la fila de su 1 de enero.
CAU_04_YEARLY = ("Aumento de la población en el año que empieza", "Saldo migratorio exterior en el año que empieza",
                 "Saldo migratorio de extranjeros en el año que empieza")
MILLION = 1_000_000


@st.cache_data(show_spinner=False)
def _demography() -> dict[str, pd.Series | pd.DataFrame]:
    """Población de España en cada fecha (D03), su aumento de cada año, el saldo migratorio (D05) y el % de nacidos
    en el extranjero (D04), desde 2002."""
    d03 = loaders.load_d03()
    population = ind.dated_series(d03, nivel="nacional", sexo=ind.D03_TOTAL)
    share = ind.foreign_born_share(loaders.load_d04())
    changes = ind.population_changes(d03)
    first_year = POPULATION_FROM[:4]
    return {"poblacion": population[population.index >= POPULATION_FROM],
            "aumento": changes[changes.index >= first_year],
            "migracion": ind.migration_balance(loaders.load_d05()).set_index("periodo"),
            "nacidos": share[share.index >= POPULATION_FROM]}


def _middle_of(year: str) -> pd.Timestamp:
    """1 de julio: un flujo de todo el año va en el centro del año en el eje de fechas."""
    return pd.Timestamp(f"{year}-07-01")


def _migration_years(data: dict) -> list[str]:
    """Años con saldo migratorio y aumento de la población."""
    return [year for year in data["migracion"].index if year in data["aumento"].index]


def _cau_04_subtitle(data: dict) -> str:
    population, changes, migration, share = data["poblacion"], data["aumento"], data["migracion"], data["nacidos"]
    last_day = population.index[-1]
    text = f"El {_day_text(last_day)}, España tenía {number(population.iloc[-1])} habitantes"
    years = _migration_years(data)
    start = f"{years[0]}{ind.JANUARY}" if years else None
    if start in population.index:
        text += f", {number(population.iloc[-1] - population[start])} más que el {_day_text(start)}"
    text += "."
    if years:
        rise, balance = changes[years].sum(), migration.loc[years, "total"].sum()
        foreign = migration.loc[years, "extranjeros"].sum()
        than = (", más que todo el aumento" if balance > rise else f", el {percent(balance / rise * 100)} del aumento"
                if rise > 0 else "")
        text += (f" De {years[0]} a {years[-1]}, la población aumentó en {number(rise)} personas y el saldo "
                 f"migratorio exterior sumó {number(balance)}{than}; el de las personas de nacionalidad extranjera, "
                 f"{number(foreign)}.")
    when = "" if share.index[-1] == last_day else f" el {_day_text(share.index[-1])}"
    before = [f"al {percent(share[day])} del {_day_text(day)}" for day in sorted({share.index[0], start} - {None})
              if day in share.index and day != share.index[-1]]
    text += f" El {percent(share.iloc[-1])} de la población había nacido en el extranjero{when}"
    text += f", frente {loaders.spanish_list(before)}." if before else "."
    return text


def _cau_04_figure(data: dict) -> go.Figure:
    population, changes, migration, share = data["poblacion"], data["aumento"], data["migracion"], data["nacidos"]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=CAU_04_GAP, subplot_titles=CAU_04_PANELS)
    plot_height = panel_layout(fig, CAU_04_HEIGHT) + PANEL_TOP - CAU_04_TOP
    # La leyenda (solo la de las barras) va encima del panel 2, en el sitio de su título.
    fig.update_layout(margin={"t": CAU_04_TOP, "r": CAU_04_RIGHT}, barmode="overlay",
                      legend={"traceorder": "normal", "x": 0, "y": fig.layout.yaxis2.domain[1] + 0.008,
                              "yref": "paper", "yanchor": "bottom"})
    panel_height = plot_height * (1 - 2 * CAU_04_GAP) / 3
    # Panel 1: la población, en millones.
    millions = population / MILLION
    days = [date_of(day) for day in population.index]
    line(fig, days, millions, name="Población residente", color=POPULATION, value_format="", legend=False,
         hover_text=[f"{number(value)} habitantes" for value in population], row=1, col=1)
    top_range = padded_range(millions, high=0.12)
    end_labels(fig, [EndLabel(days[-1], millions.iloc[-1], f"{number(millions.iloc[-1], 1)} millones", POPULATION)],
               y_range=top_range, plot_height=panel_height, row=1, col=1)
    fig.update_yaxes(range=list(top_range), title_text="Millones", tickformat=",.0f", row=1, col=1)
    # Panel 2: aumento de la población y saldo migratorio exterior de cada año, en el centro del año; los años sin
    # saldo migratorio llevan la barra del aumento sola, centrada.
    paired = [year in migration.index for year in changes.index]
    for name, color, years, values, offsets in (
            ("Aumento de la población", POPULATION, changes.index, changes, [-BAR if p else -BAR / 2 for p in paired]),
            ("Saldo migratorio exterior", MIGRATION, migration.index, migration["total"], 0)):
        fig.add_bar(x=[_middle_of(year) for year in years], y=values, name=name, width=BAR, offset=offsets,
                    marker={"color": color, "line": {"width": 0}}, hovertemplate=f"{name}: %{{y:,.0f}}<extra></extra>",
                    row=2, col=1)
    fig.update_yaxes(title_text="Personas al año", tickformat=",.0f", nticks=6, row=2, col=1)
    # Panel 3: % de nacidos en el extranjero.
    share_days = [date_of(day) for day in share.index]
    line(fig, share_days, share, name="Nacida en el extranjero", color=BORN_ABROAD, value_format="%{y:,.1f} %",
         legend=False, row=3, col=1)
    low_range = padded_range(share, include=[0], low=0, high=0.12)
    end_labels(fig, [EndLabel(share_days[-1], share.iloc[-1], percent(share.iloc[-1]), BORN_ABROAD)],
               y_range=low_range, plot_height=panel_height, row=3, col=1)
    fig.update_yaxes(range=list(low_range), title_text="% de la población", tickformat=",.0f", row=3, col=1)
    fig.update_yaxes(automargin=True)
    fig.update_xaxes(automargin=True, hoverformat=DAY)
    fig.update_xaxes(hoverformat=YEAR, row=2, col=1)
    return fit_x(fig)


def _provisional_from(data: pd.DataFrame, table: str) -> str | None:
    """Primera fecha de España con cifras provisionales (la tabla de provisionales), o None."""
    rows = data[(data["nivel"] == "nacional") & (data["tabla"] == table)]
    return min(rows["periodo"]) if len(rows) else None


def _cau_04_warnings(data: dict) -> tuple[str, ...]:
    years = data["migracion"].index
    warnings = [
        "Que la población y la migración crezcan a la vez que el precio de la vivienda no prueba que una cosa cause "
        "la otra: el gráfico muestra cuánto crecen, no por qué sube el precio.",
        "Aumento de la población: del 1 de enero de cada año al 1 de enero siguiente (D03); también recoge el saldo "
        "vegetativo (nacimientos menos defunciones), que el gráfico no muestra. Saldo migratorio exterior: llegadas "
        "desde el extranjero menos salidas al extranjero en el año, de todas las nacionalidades (D05, Estadística de "
        f"Migraciones y Cambios de Residencia, desde {years[0]}).",
        "Población residente: el 1 de enero y el 1 de julio hasta 2020, y el día 1 de cada trimestre desde 2021.",
    ]
    provisional = [day for day in (_provisional_from(loaders.load_d03(), D03_PROVISIONAL),
                                   _provisional_from(loaders.load_d04(), D04_PROVISIONAL)) if day]
    if provisional:
        warnings.append(f"Las cifras de población desde el {_day_text(min(provisional))} son provisionales.")
    return tuple(warnings)


def _cau_04_table(data: dict) -> pd.DataFrame:
    population, share = data["poblacion"], data["nacidos"]
    days = pd.DataFrame({"periodo": population.index, "Población residente": population.to_numpy(),
                         "Nacida en el extranjero (%)": share.reindex(population.index).to_numpy()})
    rise, balance, foreign = CAU_04_YEARLY
    years = pd.DataFrame({"periodo": [f"{year}{ind.JANUARY}" for year in data["aumento"].index],
                          rise: data["aumento"].to_numpy()})
    migration = data["migracion"]
    balances = pd.DataFrame({"periodo": [f"{year}{ind.JANUARY}" for year in migration.index],
                             balance: migration["total"].to_numpy(), foreign: migration["extranjeros"].to_numpy()})
    years = years.merge(balances, on="periodo", how="outer")
    table = days.merge(years, on="periodo", how="outer").sort_values("periodo", ascending=False)
    return spanish_periods(table, label="Fecha").reset_index(drop=True)


def _cau_04_note() -> str:
    d03 = rows_of(loaders.load_d03(), nivel="nacional", sexo=ind.D03_TOTAL)
    d04 = rows_of(loaders.load_d04(), nivel="nacional", sexo=ind.D03_TOTAL, nacionalidad="Total")
    d05 = rows_of(loaders.load_d05(), nivel="nacional")
    return loaders.source_note("D03", "D04", "D05", treated=True, links=True,
                               tables={"D03": tables_of(d03), "D04": tables_of(d04), "D05": tables_of(d05)})


def cau_04() -> Chart:
    """Tres paneles desde 2002: población residente (D03), aumento de la población de cada año y saldo migratorio
    exterior (D05, desde 2021), y % de la población nacida en el extranjero (D04)."""
    data = _demography()
    count = ["Población residente", *CAU_04_YEARLY]
    return Chart(
        chart_id="CAU-04",
        subtitle=_cau_04_subtitle(data),
        figures=(_cau_04_figure(data),),
        table=_cau_04_table(data),
        note=_cau_04_note(),
        warnings=_cau_04_warnings(data),
        formats={**{name: formatter(0) for name in count}, "Nacida en el extranjero (%)": formatter(1)},
    )


# --- CAU-05: efecto población y efecto tamaño del hogar -----------------------------------------

EFFECTS = {"efecto_poblacion": ("Efecto población", BLUE), "efecto_tamano": ("Efecto tamaño del hogar", ORANGE)}
CAU_05_HEIGHT = 420
CAU_05_COLUMNS = {"periodo": "Año", "aumento": "Aumento de hogares", "efecto_poblacion": "Efecto población",
                  "efecto_tamano": "Efecto tamaño del hogar", "poblacion": "Población el 1 de enero",
                  "hogares": "Hogares el 1 de enero", "tamano": "Personas por hogar el 1 de enero"}


@st.cache_data(show_spinner=False)
def _sources() -> pd.DataFrame:
    """La descomposición de cada año y, en una fila más, el 1 de enero en que acaba el último (sin aumento)."""
    sources = ind.household_sources(loaders.load_d01(), loaders.load_d03())
    if sources.empty:
        return sources
    households = ind.january_values(ind.dated_series(loaders.load_d01(), nivel="nacional",
                                                     tamano_hogar=ind.D01_TOTAL))
    people = ind.january_values(ind.dated_series(loaders.load_d03(), nivel="nacional", sexo=ind.D03_TOTAL))
    end = str(int(sources["periodo"].iloc[-1]) + 1)
    last = {"periodo": end, "hogares": households[end], "poblacion": people[end],
            "tamano": people[end] / households[end]}
    return pd.concat([sources, pd.DataFrame([last])], ignore_index=True)


def _years(sources: pd.DataFrame) -> pd.DataFrame:
    """Los años con aumento (sin la fila del último 1 de enero)."""
    return sources.dropna(subset=["aumento"])


def _cau_05_subtitle(sources: pd.DataFrame) -> str:
    years, first, end = _years(sources), sources.iloc[0], sources.iloc[-1]
    rise, people, size = years["aumento"].sum(), years["efecto_poblacion"].sum(), years["efecto_tamano"].sum()
    change = "la bajada" if round(end["tamano"], 2) < round(first["tamano"], 2) else "el cambio"
    text = (f"Del {_day_text(first['periodo'] + ind.JANUARY)} al {_day_text(end['periodo'] + ind.JANUARY)}, los "
            f"hogares aumentaron en {number(rise)}: {number(people)} van con el aumento de la población y "
            f"{number(size)} con {change} del número de personas por hogar (de {number(first['tamano'], 2)} a "
            f"{number(end['tamano'], 2)}).")
    shares = (years["efecto_tamano"] / years["aumento"] * 100).set_axis(years["periodo"])
    if len(shares) > 1 and (years["aumento"] > 0).all():
        top, last = shares.idxmax(), shares.index[-1]
        text += f" El efecto tamaño pesa más en {top} (el {percent(shares[top])} del aumento de ese año)"
        text += f"; en {last}, el {percent(shares[last])}." if last != top else "."
    return text


def _cau_05_figure(sources: pd.DataFrame) -> go.Figure:
    years = _years(sources)
    fig = go.Figure(layout={"template": "none"})
    style(fig, height=CAU_05_HEIGHT, y_title="Hogares", y_format=",.0f")
    x = years["periodo"].tolist()
    for column, (name, color) in EFFECTS.items():
        fig.add_bar(x=x, y=years[column], name=name, marker={"color": color, "line": {"width": 0}},
                    hovertemplate=f"{name}: %{{y:,.0f}}<extra></extra>")
    fig.add_scatter(x=x, y=years["aumento"], mode="markers+text", name="Aumento de hogares",
                    text=[number(value) for value in years["aumento"]], textposition="top center",
                    textfont={"size": 12, "color": INK}, cliponaxis=False,
                    marker={"symbol": "diamond", "size": 10, "color": INK, "line": {"color": "white", "width": 1}},
                    hovertemplate="Aumento de hogares: %{y:,.0f}<extra></extra>")
    fig.update_layout(barmode="relative", bargap=0.35, legend={"traceorder": "normal"})
    high = float(years[["aumento", "efecto_poblacion", "efecto_tamano"]].max().max())
    low = float(years[["efecto_poblacion", "efecto_tamano"]].clip(upper=0).sum(axis=1).min())
    fig.update_yaxes(range=[min(low * 1.2, 0), high * 1.18], automargin=True, zeroline=True, zerolinecolor=AXIS)
    fig.update_xaxes(type="category", showspikes=False, automargin=True)
    return fig


def _cau_05_warnings(sources: pd.DataFrame) -> tuple[str, ...]:
    official = ind.dated_series(loaders.load_d01(), nivel="nacional", tamano_hogar=D01_SIZE)
    end = sources["periodo"].iloc[-1] + ind.JANUARY
    day = end if end in official.index else official.index[-1]  # el mismo día que el último cálculo
    warnings = [
        "Cálculo propio: hogares = población / personas por hogar. El efecto población es el aumento de hogares que "
        "da el aumento de la población con las personas por hogar fijas, y el efecto tamaño, el que da el cambio de "
        "las personas por hogar con la población fija; cada uno es la media de sus dos cálculos posibles "
        "(descomposición de Shapley), y los dos suman el aumento. Es una cuenta: no explica por qué se forman los "
        "hogares.",
        "Personas por hogar: población residente (D03) entre hogares (D01), porque D01 no da la población que vive "
        "en hogares. Sale algo más alta que el tamaño medio del hogar que da el INE "
        f"({number(official[day], 2)} el {_day_text(day)}), que solo tiene dos decimales: no basta para repartir el "
        "aumento de cada año. La diferencia puede venir de la población que no vive en hogares (por ejemplo, en "
        "residencias), pero no está verificado.",
    ]
    since = _provisional_from(loaders.load_d03(), D03_PROVISIONAL)
    days = [day for day in sources["periodo"] + ind.JANUARY if since and day >= since]
    if days:
        when = loaders.spanish_list([f"del {_day_text(day)}" for day in days])
        warnings.append(f"Las cifras de población {when} son provisionales." if len(days) > 1 else
                        f"La población {when} es provisional.")
    return tuple(warnings)


def _cau_05_table(sources: pd.DataFrame) -> pd.DataFrame:
    return sources.iloc[::-1][list(CAU_05_COLUMNS)].rename(columns=CAU_05_COLUMNS).reset_index(drop=True)


def cau_05() -> Chart:
    """Aumento de hogares de cada año desde 2021 descompuesto en efecto población y efecto tamaño del hogar (barras
    apiladas), con hogares = población residente / personas por hogar (D01 y D03)."""
    sources = _sources()
    if sources.empty:
        raise ValueError("CAU-05 sin dos 1 de enero con hogares y población")
    d03 = rows_of(loaders.load_d03(), nivel="nacional", sexo=ind.D03_TOTAL)
    d03 = d03[d03["periodo"].isin(sources["periodo"] + ind.JANUARY)]
    d01 = loaders.load_d01().pipe(lambda d01: d01[(d01["nivel"] == "nacional")  # hogares y tamaño medio del aviso
                                                  & d01["tamano_hogar"].isin([ind.D01_TOTAL, D01_SIZE])])
    decimals = {"tamano": 3}
    return Chart(
        chart_id="CAU-05",
        subtitle=_cau_05_subtitle(sources),
        figures=(_cau_05_figure(sources),),
        table=_cau_05_table(sources),
        note=loaders.source_note("D01", "D03", treated=True, links=True,
                                 tables={"D01": tables_of(d01), "D03": tables_of(d03)}),
        warnings=_cau_05_warnings(sources),
        formats={name: formatter(decimals.get(column, 0)) for column, name in CAU_05_COLUMNS.items()
                 if column != "periodo"},
    )


# --- CAU-06: compras de vivienda por extranjeros ------------------------------------------------

# Columna de `foreign_purchases`: panel, nombre en el cursor y la tabla, nombre corto en la etiqueta final y color. El
# registro va primero: es la fuente elegida (contraste 5); las escrituras, la de contraste, dan la serie larga.
CAU_06_LINES = {
    "registro": (1, "Inscritas en el registro, Registradores", "Registro", BLUE),
    "notario": (1, "Escrituradas ante notario, MIVAU", "Notario", VERMILLION),
    "residentes": (2, "Ante notario, extranjeros residentes en España", "Residentes", GREEN),
    "no_residentes": (2, "Ante notario, extranjeros no residentes", "No residentes", ORANGE),
}
CAU_06_PANELS = ("Compras por extranjeros", "Ante notario, por residencia")  # cortos: caben en el móvil
CAU_06_HEIGHT, CAU_06_GAP, CAU_06_RIGHT = 620, 0.14, 150


@st.cache_data(show_spinner=False)
def _purchases() -> pd.DataFrame:
    return ind.foreign_purchases(loaders.load_f03()).set_index("periodo")


def _both(purchases: pd.DataFrame) -> pd.DataFrame:
    return purchases.dropna(subset=["notario", "registro"])


def _cau_06_subtitle(purchases: pd.DataFrame) -> str:
    registry, notary = purchases["registro"].dropna(), purchases["notario"].dropna()
    last = notary.index[-1]
    row = purchases.loc[last]
    flag = " (dato provisional)" if row["provisional"] else ""
    if len(registry) and ind.period_number(registry.index[-1]) > ind.period_number(last):  # el registro va por delante
        ahead = registry.index[-1]
        text = (f"En el {period_text(ahead)}, los extranjeros hicieron el {percent(registry[ahead])} de las compras de "
                f"vivienda inscritas en el registro. Las escrituras ante notario llegan al {period_text(last)}: el "
                f"{percent(notary[last])} de las compras fueron de extranjeros{flag}, el {percent(row['residentes'])} "
                f"de residentes en España y el {percent(row['no_residentes'])} de no residentes.")
    else:
        if last in registry.index:
            shares = (f"el {percent(registry[last])} de las compras de vivienda inscritas en el registro y el "
                      f"{percent(notary[last])} de las escrituradas ante notario{flag}")
        else:
            shares = f"el {percent(notary[last])} de las compras de vivienda escrituradas ante notario{flag}"
        text = f"En el {period_text(last)}, los extranjeros hicieron {shares}."
        if last not in registry.index and len(registry):
            text += (f" El registro llega al {period_text(registry.index[-1])}: {percent(registry.iloc[-1])} de las "
                     "compras inscritas.")
        text += (f" Ante notario, el {percent(row['residentes'])} de las compras fueron de extranjeros residentes en "
                 f"España y el {percent(row['no_residentes'])}, de no residentes.")
    peak = notary.max()
    if notary.idxmax() != last:
        text += (f" La serie notarial, desde el {period_text(notary.index[0])}, tiene su máximo en el "
                 f"{when_text(notary, peak)}: {percent(peak)}.")
    return text


def _cau_06_figure(purchases: pd.DataFrame) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=CAU_06_GAP, subplot_titles=CAU_06_PANELS)
    plot_height = panel_layout(fig, CAU_06_HEIGHT, legend=False)
    fig.update_layout(margin={"t": 40, "r": CAU_06_RIGHT}, hovermode="x unified")
    panel_height = (plot_height + PANEL_TOP - 40) * (1 - CAU_06_GAP) / 2
    for panel in (1, 2):
        columns = [column for column, spec in CAU_06_LINES.items() if spec[0] == panel]
        y_range = padded_range(purchases[columns].stack(), include=[0], low=0, high=0.15)
        labels = []
        for column in columns:
            _, name, short, color = CAU_06_LINES[column]
            first, final = purchases[column].first_valid_index(), purchases[column].last_valid_index()
            values = purchases.loc[first:final, column]  # sin dato en medio: la línea se corta
            days = [date_of(p) for p in values.index]
            provisional = purchases.loc[values.index, "provisional"] & (column != "registro")
            line(fig, days, values, name=name, color=color, value_format="%{y:,.1f} %", legend=False,
                 hover_text=[" (provisional)" if flag else "" for flag in provisional], row=panel, col=1)
            labels.append(EndLabel(days[-1], values.iloc[-1], f"{short}: {percent(values.iloc[-1])}", color))
        end_labels(fig, labels, y_range=y_range, plot_height=panel_height, row=panel, col=1)
        fig.update_yaxes(range=list(y_range), title_text="% de las compras", tickformat=",.0f", row=panel, col=1)
    fig.update_yaxes(automargin=True)
    fig.update_xaxes(automargin=True, hoverformat=QUARTER)
    return fit_x(fig)


def _missing_quarters(values: pd.Series) -> list[str]:
    """Trimestres sin dato entre el primero y el último de una serie trimestral indexada por periodo."""
    clean = values.dropna()
    numbers = {ind.period_number(p) for p in clean.index}
    low, high = min(numbers), max(numbers)
    return [f"{n // 4}T{n % 4 + 1}" for n in range(low, high + 1) if n not in numbers]


def _contrast_text(purchases: pd.DataFrame) -> str:
    """Escrituras frente a registro en los trimestres con las dos fuentes: cuál da más y por cuántos puntos."""
    both = _both(purchases)
    if both.empty:
        return ""
    gaps = (both["notario"] - both["registro"]).round(1)  # en puntos, como se leen
    count = len(both)
    text = " En el trimestre con las dos, " if count == 1 else f" En los {number(count)} trimestres con las dos, "
    if (gaps == 0).all():
        text += "dan lo mismo"
    elif (gaps > 0).all() or (gaps < 0).all():
        who = "las escrituras dan más que el registro" if (gaps > 0).all() else "el registro da más que las escrituras"
        size = gaps.abs()
        span = (f"{number(size.min(), 1)} puntos" if size.min() == size.max() else
                f"de {number(size.min(), 1)} a {number(size.max(), 1)} puntos")
        text += f"{who}{'' if count == 1 else ' en todos'}, {span}"
    else:
        text += f"las escrituras dan más que el registro en {number(int((gaps > 0).sum()))} de ellos"
    return text + "; la causa de la diferencia no está verificada."


def _cau_06_warnings(purchases: pd.DataFrame) -> tuple[str, ...]:
    warnings = [
        "Dos momentos de la compra: la escritura ante notario (MIVAU, Estadística de Transacciones Inmobiliarias) "
        "y la inscripción en el registro (Colegio de Registradores, Estadística Registral Inmobiliaria). Dan niveles "
        "distintos (contraste 5)." + _contrast_text(purchases),
        "Extranjero: quien no tiene la nacionalidad española, resida o no en España. Las compras de españoles que no "
        "residen en España no cuentan.",
    ]
    flagged = [p for p in purchases.index if purchases.loc[p, "provisional"]]
    if flagged:
        many = len(flagged) > 1
        quarters = loaders.spanish_list([f"el {period_text(p)}" for p in flagged])
        warnings.append(f"El MIVAU da como provisional{'es' if many else ''} {quarters} de las escrituras: "
                        f"{'pueden' if many else 'puede'} cambiar.")
    registry_gaps = _missing_quarters(purchases["registro"])
    text = ("Registradores solo publica estas cifras en los informes trimestrales de la Estadística Registral "
            "Inmobiliaria (en PDF): están transcritas con su informe y su página.")
    if registry_gaps:
        text += f" Falta {loaders.spanish_list([f'el {period_text(p)}' for p in registry_gaps])}, que ningún " \
                "informe leído da: la línea se corta."
    warnings.append(text)
    return tuple(warnings)


def _cau_06_table(purchases: pd.DataFrame) -> pd.DataFrame:
    columns = {column: f"{spec[1]} (%)" for column, spec in CAU_06_LINES.items()}
    table = purchases[list(columns)].rename(columns=columns)
    table["Dato del MIVAU"] = ["provisional" if flag else "" for flag in purchases["provisional"]]
    table = table.rename_axis("periodo").reset_index()
    return spanish_periods(newest_first(table), label="Trimestre")


def cau_06() -> Chart:
    """% de las compras de vivienda que hacen extranjeros, por trimestre: ante notario desde 2007 (MIVAU, F03 b) y en
    el registro desde 2020 (Registradores, F03 a), y las escrituras por residencia del comprador extranjero."""
    purchases = _purchases()
    columns = [f"{spec[1]} (%)" for spec in CAU_06_LINES.values()]  # los nombres de `_cau_06_table`
    return Chart(
        chart_id="CAU-06",
        subtitle=_cau_06_subtitle(purchases),
        figures=(_cau_06_figure(purchases),),
        table=_cau_06_table(purchases),
        note=loaders.source_note("F03", treated=True, links=True),
        warnings=_cau_06_warnings(purchases),
        formats={column: formatter(1) for column in columns},
    )
