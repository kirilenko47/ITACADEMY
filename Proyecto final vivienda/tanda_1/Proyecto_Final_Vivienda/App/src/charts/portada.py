"""Portada (T09; `docs/PLAN-APP.md`, secciones 2.1 y 4): las cuatro cifras, POR-01 a POR-04, y el recorrido rápido.

Cada cifra (`KeyFigure`) lleva su valor, la flecha que pide el plan (cambio frente a un periodo anterior), el texto
que dice qué mide, sus avisos, su pie y el gráfico que la desarrolla, todo calculado con los datos (regla 3), como el
subtítulo de un gráfico. El recorrido toma la pregunta y la respuesta de cada gráfico de su función en `src/charts/`:
dice lo mismo que el gráfico.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from src.charts import acceso, demanda, demanda_oferta, financiacion, hogares_brecha, situacion
from src.charts.comun import period_text, rows_of, tables_of
from src.charts.estilo import number, percent
from src.data import indicadores as ind
from src.data import loaders

QUARTERS = 4  # trimestres en un año


@dataclass(frozen=True)
class KeyFigure:
    """Una cifra de la portada: lo que `st.metric` muestra y el texto, los avisos y el pie que la acompañan."""

    figure_id: str  # "POR-01": el ID, para citarla
    label: str  # lo que mide
    value: str  # la cifra, con su unidad
    delta: str  # el cambio de la flecha, con su signo ("−0,7 puntos"); vacío si el plan no pide flecha
    arrow: str  # "up", "down" u "off": `st.metric` no lee el signo menos tipográfico
    delta_text: str  # el dato con el que se compara ("Un trimestre antes (1T 2026): +12,9 %.")
    text: str  # qué es la cifra, con su periodo y su fuente
    warnings: tuple[str, ...]
    note: str
    chart: str  # el gráfico que la desarrolla: la cifra enlaza con su pestaña


def _year_before(period: str) -> str:
    """El mismo periodo un año antes: "2026T2" → "2025T2", "2026M09" → "2025M09"."""
    return f"{int(period[:4]) - 1}{period[4:]}"


def _back(values: pd.Series, period: str, steps: int) -> str:
    """El periodo `steps` trimestres o meses antes de `period`. Falla si la serie no tiene dato en él."""
    target = ind.period_number(period) - steps
    found = [p for p in values.dropna().index if ind.period_number(p) == target]
    if not found:
        raise ValueError(f"La serie no tiene el periodo {steps} antes de {period}")
    return found[0]


def _delta(change: float, decimals: int, unit: str) -> tuple[str, str]:
    """El cambio con su signo y la dirección de la flecha: ("+0,83 años", "up"), ("−0,7 puntos", "down")."""
    rounded = round(change, decimals)
    arrow = "up" if rounded > 0 else "down" if rounded < 0 else "off"
    return f"{'+' if rounded > 0 else ''}{number(change, decimals)} {unit}", arrow


# --- POR-01: precio de compra -------------------------------------------------------------------

def por_01() -> KeyFigure:
    """Variación interanual del IPV general de España que publica el INE (P01) en el último trimestre; la flecha, el
    cambio frente a la del trimestre anterior. Las tasas van con un decimal, como las publica el INE."""
    rows = rows_of(loaders.load_p01(), nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_ANNUAL)
    rates = ind.series_of(rows)
    last = ind.last_point(rates)
    before = _back(rates, last.period, 1)
    delta, arrow = _delta(last.value - rates[before], 1, "puntos")
    return KeyFigure(
        figure_id="POR-01",
        label="Precio de compra",
        value=percent(last.value, signed=True),
        delta=delta,
        arrow=arrow,
        delta_text=f"Un trimestre antes ({period_text(before)}): {percent(rates[before], signed=True)}.",
        text=(f"Cuánto cambió el precio de la vivienda del {period_text(_year_before(last.period))} al "
              f"{period_text(last.period)}, "
              "según el índice de precios de vivienda (IPV) del INE."),
        warnings=("El IPV del INE mide la evolución del precio de las compraventas de vivienda.",),
        note=loaders.source_note("P01", links=True, tables={"P01": tables_of(rows)}),
        chart="SIT-01",
    )


# --- POR-02: años de renta para comprar una vivienda --------------------------------------------

def por_02() -> KeyFigure:
    """Precio entre renta bruta por hogar del Banco de España (R01) en el último trimestre; la flecha, el cambio en un
    año, con los dos decimales que publica el Banco de España: con uno, la resta de las dos cifras redondeadas no
    daría siempre el cambio redondeado."""
    years = ind.series_of(loaders.load_r01(), medida=acceso.R01_YEARS)
    last = ind.last_point(years)
    before = _back(years, last.period, QUARTERS)
    peak = ind.extreme(years, *acceso.PEAK)
    delta, arrow = _delta(last.value - years[before], 2, "años")
    first, end = acceso.PEAK[0][:4], acceso.PEAK[1][:4]
    return KeyFigure(
        figure_id="POR-02",
        label="Años de renta para comprar una vivienda",
        value=f"{number(last.value, 1)} años",
        delta=delta,
        arrow=arrow,
        delta_text=f"Un año antes ({period_text(before)}): {number(years[before], 1)} años.",
        text=(f"Precio medio de una vivienda entre la renta bruta del hogar mediano en el {period_text(last.period)}, "
              f"según el Banco de España, que lo publica con dos decimales: {number(last.value, 2)} años, frente a "
              f"{number(years[before], 2)} un año antes. El máximo de {first}–{end} fue de {number(peak.value, 1)} "
              f"años, en el {period_text(peak.period)}."),
        warnings=("Para 2005 y 2006, el Banco de España calcula el precio con el índice de Tinsa, una tasadora privada; "
                  "antes, con el valor tasado del Ministerio de Fomento, y desde 2007, con el IPV del INE "
                  f"([nota metodológica]({acceso.R01_NOTE}), p. 7).",),
        note=loaders.source_note("R01", links=True),
        chart="SIT-13",
    )


# --- POR-03: alquiler ---------------------------------------------------------------------------

def por_03() -> KeyFigure:
    """Variación interanual del IPC del alquiler de vivienda (A05, clase 04.1.1) en el último mes. Sin flecha: el plan
    no la pide."""
    rows = rows_of(loaders.load_a05(), nivel="nacional", medida=ind.ANNUAL)
    rent = ind.series_of(rows)
    last = ind.last_point(rent)
    return KeyFigure(
        figure_id="POR-03",
        label="Alquiler",
        value=percent(last.value, signed=True),
        delta="",
        arrow="off",
        delta_text="",
        text=(f"Cuánto cambió el alquiler que pagan los inquilinos de {period_text(_year_before(last.period))} a "
              f"{period_text(last.period)}, según el IPC del INE."),
        warnings=("Mide el alquiler que pagan todos los inquilinos, con contratos nuevos y antiguos: por eso cambia "
                  "despacio.",),
        note=loaders.source_note("A05", links=True, tables={"A05": tables_of(rows)}),
        chart="SIT-09",
    )


# --- POR-04: brecha entre hogares nuevos y viviendas terminadas ---------------------------------

def por_04() -> KeyFigure:
    """Brecha acumulada de CAU-02 hasta el último 1 de enero con el año completo (D01 y O03). Sin flecha: el plan no la
    pide; el texto da la referencia del Banco de España y lo que suma el año en curso. Desde T15a, un aviso dice cuánto
    cambiaría con otro año de partida, como CAU-02 (revisión exhaustiva del 2026-11-05, E2)."""
    gap = ind.housing_gap(loaders.load_d01(), loaders.load_o03(), ind.GAP_FIRST)
    complete = gap[gap["completo"]]
    if complete.empty:
        raise ValueError("POR-04 sin un año completo de hogares y viviendas terminadas")
    last = complete.iloc[-1]
    text = (f"Del {period_text(complete['inicio'].iloc[0])} al {period_text(last['fin'])}, los hogares aumentaron en "
            f"{number(complete['hogares'].sum())} y se terminaron {number(complete['terminadas'].sum())} viviendas.")
    first_year, last_year = demanda_oferta.BDE_GAP_YEARS
    if last_year in complete["periodo"].tolist():
        text += (f" El Banco de España calcula unas {number(demanda_oferta.BDE_GAP)} para {first_year}–{last_year} "
                 "(Informe Anual 2025, p. 157).")
    if not gap["completo"].iloc[-1]:
        text += f" Hasta el {period_text(gap['fin'].iloc[-1])}, la brecha suma {number(gap['acumulada'].iloc[-1])}."
    warnings = ["No es un número de viviendas que faltan. El Banco de España la llama déficit (Informe Anual 2025, "
                "p. 157), y parte de los hogares nuevos ocupa viviendas ya construidas (p. 153).",  # regla 13
                f"El cálculo empieza el {period_text(complete['inicio'].iloc[0])} sin brecha. Como en CAU-02, no "
                "descuenta las viviendas terminadas que van a segundas residencias, a uso turístico o a compradores "
                "no residentes, y un dato nacional no mide la tensión de cada ciudad."]
    totals = demanda_oferta.start_years()  # E2: lo que daría otro año de partida, con los hogares de la EPA antes
    span = demanda_oferta.start_range(totals)
    if span:
        warnings.append(f"La cifra depende del año de partida: con los hogares de la EPA antes de "
                        f"{ind.GAP_FIRST}, la brecha hasta el {period_text(last['fin'])} iría {span} (CAU-02).")
    d01 = rows_of(loaders.load_d01(), nivel="nacional", tamano_hogar=ind.D01_TOTAL)
    o03 = loaders.load_o03()
    o03 = o03[(o03["nivel"] == "nacional") & o03["periodo"].str[:4].isin({*gap["periodo"], *totals.index})]
    return KeyFigure(
        figure_id="POR-04",
        label=f"Brecha entre hogares nuevos y viviendas terminadas, {ind.GAP_FIRST}–{last['periodo']}",
        value=number(last["acumulada"]),
        delta="",
        arrow="off",
        delta_text="",
        text=text,
        warnings=tuple(warnings),
        note=loaders.source_note("D01", "D02", "O03", treated=True, links=True,
                                 tables={"D01": tables_of(d01), "O03": tables_of(o03)}),
        chart="CAU-02",
    )


@st.cache_data(show_spinner=False)
def figures() -> list[KeyFigure]:
    """Las cuatro cifras, en su orden."""
    return [por_01(), por_02(), por_03(), por_04()]


# --- Recorrido rápido (2.1) ---------------------------------------------------------------------

@dataclass(frozen=True)
class Step:
    """Un paso del recorrido: el gráfico, su pregunta y su respuesta."""

    chart_id: str
    title: str
    answer: str


TOUR = (  # `docs/PLAN-APP.md`, 2.1: nueve gráficos, en este orden, con su módulo
    ("SIT-01", situacion), ("SIT-13", acceso), ("SIT-14", acceso), ("CAU-01", demanda_oferta),
    ("CAU-03", demanda_oferta), ("CAU-04", demanda), ("CAU-15", financiacion), ("PRO-02", hogares_brecha),
    ("PRO-03", hogares_brecha),
)


@st.cache_data(show_spinner=False)
def tour() -> list[Step]:
    """Los pasos del recorrido, con la respuesta que da cada gráfico con sus selectores por defecto."""
    return [Step(chart_id, module.TITLES[chart_id], getattr(module, chart_id.lower().replace("-", "_"))().subtitle)
            for chart_id, module in TOUR]


@st.cache_data(show_spinner=False)
def projections_note() -> str:
    """El aviso de los pasos de Proyecciones: la proyección del INE y la brecha con la construcción por defecto de
    PRO-03 no son previsiones."""
    inputs = ind.gap_inputs(loaders.load_d01(), loaders.load_y01(), loaders.load_o03())
    return (f"{hogares_brecha.INE_LABEL} La brecha es un escenario propio, con tantas viviendas terminadas al año como "
            f"en {inputs.recent[0]}–{inputs.recent[1]}: tampoco es una previsión.")


# --- Fecha de los datos (mejora M10 de la lista del 2026-11-02) ----------------------------------

# Cuándo vuelve a consultar las fuentes el flujo `datos.yml` (sus `cron` de `on.schedule`); un test lo compara con él.
CALENDAR = "cada lunes y los días 3 y 18 de cada mes"


def consultation(meta: dict[str, dict] | None = None) -> str:
    """La línea de la fecha de los datos, bajo la cabecera: la última consulta de las fuentes oficiales y cada cuánto
    se repite, para que se vea que la app se pone al día sola. La fecha es la más reciente de `metadatos.json`, la
    misma que dan los pies de los gráficos: la del flujo `datos.yml` que subió los datos que se ven. Si una ejecución
    falla, la app sigue con los datos de antes y la fecha no cambia. Falla si no hay ninguna fecha. No lleva la marca
    de los pies, «Consulta: », con la que los tests de la portada los buscan."""
    found = meta if meta is not None else loaders.load_metadata()
    days = [table["fecha_consulta"] for entry in found.values() for table in entry.get("tablas", [])
            if table.get("fecha_consulta")]
    if not days:
        raise ValueError(f"Ninguna tabla de {loaders.METADATA} tiene fecha de consulta")
    return (f"Última consulta de las fuentes oficiales: {loaders.spanish_date(max(days))}. Un flujo automático las "
            f"vuelve a consultar {CALENDAR}, y los datos nuevos solo entran en la app si pasan todos los tests.")
