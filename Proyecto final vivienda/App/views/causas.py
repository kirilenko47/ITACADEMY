"""Página 2, Causas (`docs/PLAN-APP.md`, sección 6): demanda frente a oferta y demanda (T07a); oferta (T07b);
financiación y precio frente a renta (T07c).

Una pestaña por sección; solo corre la abierta, y la pestaña va en la URL (`?seccion=Demanda`). Hay dos selectores: el
de CAU-10 (qué viviendas pinta el mapa) y el de CAU-16 (qué medida del crédito se ve). Cada uno va en un fragmento, y
cambiarlo solo redibuja su gráfico. Cada gráfico va en su recuadro (`ui.chart_box()`): si falla, el recuadro lo dice y
los demás de la pestaña se siguen dibujando (revisión del 2026-11-05, E6). La página solo llama a `src/charts/` y a
`src/ui.py`.
"""
from types import ModuleType

import streamlit as st

from src.charts import demanda, demanda_oferta, financiacion, oferta, precio_renta
from src.ui import chart_box, page_header, show_chart

SECTIONS = ["Demanda frente a oferta", "Demanda", "Oferta", "Financiación", "Precio frente a renta"]


def chart_block(charts: ModuleType, chart_id: str) -> None:
    """Un gráfico en su recuadro: ID, pregunta, respuesta, figura, tabla, avisos y pie."""
    with chart_box(chart_id, charts.TITLES[chart_id]) as answer:
        show_chart(getattr(charts, chart_id.lower().replace("-", "_"))(), answer)


@st.fragment
def cau_10() -> None:
    with chart_box("CAU-10", oferta.TITLES["CAU-10"]) as answer:
        view = st.segmented_control("Qué viviendas", list(oferta.CAU_10_VIEWS), default="vacias", required=True,
                                    format_func=lambda key: oferta.CAU_10_VIEWS[key].label, key="cau10_vista")
        show_chart(oferta.cau_10(view), answer)


@st.fragment
def cau_16() -> None:
    with chart_box("CAU-16", financiacion.TITLES["CAU-16"]) as answer:
        view = st.segmented_control("Qué medida", list(financiacion.CAU_16_VIEWS), default="saldo", required=True,
                                    format_func=lambda key: financiacion.CAU_16_VIEWS[key].label, key="cau16_vista")
        show_chart(financiacion.cau_16(view), answer)


page_header("Causas", "¿Qué factores acompañan a la subida del precio?")
gap, demand, supply, credit, income = st.tabs(SECTIONS, key="seccion", bind="query-params")
if gap.open:
    with gap:
        for chart_id in ("CAU-01", "CAU-02", "CAU-03"):
            chart_block(demanda_oferta, chart_id)
if demand.open:
    with demand:
        for chart_id in ("CAU-04", "CAU-05", "CAU-06"):
            chart_block(demanda, chart_id)
if supply.open:
    with supply:
        for chart_id in ("CAU-07", "CAU-08", "CAU-09"):
            chart_block(oferta, chart_id)
        cau_10()
        for chart_id in ("CAU-11", "CAU-12", "CAU-13"):
            chart_block(oferta, chart_id)
if credit.open:
    with credit:
        for chart_id in ("CAU-14", "CAU-15"):
            chart_block(financiacion, chart_id)
        cau_16()
if income.open:
    with income:
        for chart_id in ("CAU-17", "CAU-18"):
            chart_block(precio_renta, chart_id)
