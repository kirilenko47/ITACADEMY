"""Página 1, Situación (`docs/PLAN-APP.md`, sección 5): precio de compra y compraventas (T06a), alquiler y acceso a la
vivienda (T06b), consecuencias (T06c) y propiedad (T06d; desde T17a, con SIT-26 y SIT-27).

Una pestaña por sección; solo corre la abierta, y la pestaña va en la URL (`?seccion=Compraventas`). Cada gráfico es
un fragmento: cambiar un selector solo rehace su gráfico. La página solo llama a `src/charts/` y a `src/ui.py`.

Cada pestaña importa su módulo de gráficos al abrirse, no la página al cargarse: si un módulo falla al importarse,
como `propiedad.py` en la app desplegada tras el PR #9, solo cae su pestaña (mejora de la auditoría del 2026-10-28).
Los fragmentos usan el nombre del módulo que importó su pestaña. Y cada gráfico va en su recuadro (`ui.chart_box()`):
si falla, el recuadro lo dice y los demás de la pestaña se siguen dibujando (revisión del 2026-11-05, E6).
"""
import streamlit as st

from src.ui import chart_box, page_header, show_chart

SECTIONS = ["Precio de compra", "Compraventas", "Alquiler", "Acceso a la vivienda", "Consecuencias", "Propiedad"]


@st.fragment
def sit_01() -> None:
    with chart_box("SIT-01", charts.TITLES["SIT-01"]) as answer:
        places = charts.sit_01_places()
        views = charts.sit_01_views(st.session_state.get("sit01_territorio", charts.NATIONAL))
        if st.session_state.get("sit01_tipo") not in views:  # Ceuta y Melilla solo tienen el índice general
            st.session_state["sit01_tipo"] = "General"
        with st.container(horizontal=True, vertical_alignment="bottom"):
            view = st.segmented_control("Tipo de vivienda", views, required=True,
                                        format_func=lambda v: charts.HOUSING.get(v, v), key="sit01_tipo")
            territory = st.selectbox("Territorio", list(places), format_func=places.get, key="sit01_territorio",
                                     width=260)
        show_chart(charts.sit_01(territory, view), answer)


@st.fragment
def sit_03() -> None:
    with chart_box("SIT-03", charts.TITLES["SIT-03"]) as answer:
        view = st.segmented_control("Qué muestra el mapa", list(charts.SIT_03_VIEWS), default="valor", required=True,
                                    format_func=lambda v: charts.SIT_03_VIEWS[v].label, key="sit03_vista")
        show_chart(charts.sit_03(view), answer)


@st.fragment
def sit_04() -> None:
    with chart_box("SIT-04", charts.TITLES["SIT-04"]) as answer:
        show_chart(charts.sit_04(), answer)


@st.fragment
def sit_05() -> None:
    with chart_box("SIT-05", charts.TITLES["SIT-05"]) as answer:
        countries = charts.sit_05_countries()
        extra = st.multiselect("Añadir países (hasta tres)", list(countries), format_func=countries.get,
                               max_selections=len(charts.EXTRA_COLORS), key="sit05_paises",
                               placeholder="Elige países")
        colors = charts.country_colors(extra, st.session_state.get("sit05_colores", {}))
        st.session_state["sit05_colores"] = colors  # el color sigue al país mientras siga elegido
        show_chart(charts.sit_05(extra, colors), answer)


@st.fragment
def sit_06() -> None:
    with chart_box("SIT-06", charts.TITLES["SIT-06"]) as answer:
        regions = charts.sit_06_regions()
        with st.container(horizontal=True, vertical_alignment="bottom"):
            region = st.selectbox("Comunidad", list(regions), format_func=regions.get, key="sit06_comunidad",
                                  width=260)
            order = "caros"
            if charts.sit_06_needs_order(region):
                order = st.segmented_control("Orden", list(charts.SIT_06_ORDER), default="caros", required=True,
                                             format_func=charts.SIT_06_ORDER.get, key="sit06_orden")
        show_chart(charts.sit_06(region, order), answer)


@st.fragment
def sit_07() -> None:
    with chart_box("SIT-07", charts.TITLES["SIT-07"]) as answer:
        kind = st.segmented_control("Tipo de vivienda", list(charts.SIT_07_TYPES), default="Total", required=True,
                                    key="sit07_tipo")
        show_chart(charts.sit_07(kind), answer)


@st.fragment
def sit_08() -> None:
    with chart_box("SIT-08", alquiler.TITLES["SIT-08"]) as answer:
        places = alquiler.sit_08_places()
        territory = st.selectbox("Territorio", list(places), format_func=places.get, key="sit08_territorio", width=260)
        show_chart(alquiler.sit_08(territory), answer)


@st.fragment
def sit_09() -> None:
    with chart_box("SIT-09", alquiler.TITLES["SIT-09"]) as answer:
        show_chart(alquiler.sit_09(), answer)


@st.fragment
def sit_10() -> None:
    with chart_box("SIT-10", alquiler.TITLES["SIT-10"]) as answer:
        view = st.segmented_control("Qué muestra el mapa", list(alquiler.SIT_10_VIEWS), default="m2", required=True,
                                    format_func=lambda v: alquiler.SIT_10_VIEWS[v].label, key="sit10_vista")
        show_chart(alquiler.sit_10(view), answer)


@st.fragment
def sit_11() -> None:
    with chart_box("SIT-11", alquiler.TITLES["SIT-11"]) as answer:
        view = st.segmented_control("Territorio", list(alquiler.SIT_11_VIEWS), default="provincias", required=True,
                                    format_func=alquiler.SIT_11_VIEWS.get, key="sit11_vista")
        show_chart(alquiler.sit_11(view), answer)


@st.fragment
def sit_12() -> None:
    with chart_box("SIT-12", alquiler.TITLES["SIT-12"]) as answer:
        show_chart(alquiler.sit_12(), answer)


@st.fragment
def sit_13() -> None:
    with chart_box("SIT-13", acceso.TITLES["SIT-13"]) as answer:
        show_chart(acceso.sit_13(), answer)


@st.fragment
def sit_14() -> None:
    with chart_box("SIT-14", acceso.TITLES["SIT-14"]) as answer:
        age = st.segmented_control("Edad de la persona de referencia", list(acceso.AGES), default="Total",
                                   required=True, format_func=acceso.AGES.get, key="sit14_edad")
        show_chart(acceso.sit_14(age), answer)


@st.fragment
def sit_15() -> None:
    with chart_box("SIT-15", acceso.TITLES["SIT-15"]) as answer:
        show_chart(acceso.sit_15(), answer)


@st.fragment
def sit_16() -> None:
    with chart_box("SIT-16", acceso.TITLES["SIT-16"]) as answer:
        show_chart(acceso.sit_16(), answer)


@st.fragment
def sit_17() -> None:
    with chart_box("SIT-17", consecuencias.TITLES["SIT-17"]) as answer:
        show_chart(consecuencias.sit_17(), answer)


@st.fragment
def sit_19() -> None:
    with chart_box("SIT-19", consecuencias.TITLES["SIT-19"]) as answer:
        age = st.segmented_control("Edad", list(consecuencias.D07_AGES), default=consecuencias.SIT_19_DEFAULT,
                                   required=True, key="sit19_edad")
        show_chart(consecuencias.sit_19(age), answer)


@st.fragment
def sit_20() -> None:
    with chart_box("SIT-20", consecuencias.TITLES["SIT-20"]) as answer:
        view = st.segmented_control("Quién", list(consecuencias.SIT_20_VIEWS), default="total", required=True,
                                    format_func=lambda v: consecuencias.SIT_20_VIEWS[v].label, key="sit20_vista")
        show_chart(consecuencias.sit_20(view), answer)


@st.fragment
def sit_21() -> None:
    with chart_box("SIT-21", consecuencias.TITLES["SIT-21"]) as answer:
        view = st.segmented_control("Por", list(consecuencias.SIT_21_VIEWS), default="provincias", required=True,
                                    format_func=consecuencias.SIT_21_VIEWS.get, key="sit21_vista")
        show_chart(consecuencias.sit_21(view), answer)


@st.fragment
def sit_23() -> None:
    with chart_box("SIT-23", consecuencias.TITLES["SIT-23"]) as answer:
        views = consecuencias.sit_23_views()
        view = st.segmented_control("Vista", list(views), default="evolucion", required=True, format_func=views.get,
                                    key="sit23_vista")
        show_chart(consecuencias.sit_23(view), answer)


@st.fragment
def sit_18() -> None:
    with chart_box("SIT-18", consecuencias.TITLES["SIT-18"]) as answer:
        places = consecuencias.sit_18_places()
        territory = st.selectbox("Territorio", list(places), format_func=places.get, key="sit18_territorio",
                                 width=260)
        show_chart(consecuencias.sit_18(territory), answer)


@st.fragment
def sit_24() -> None:
    with chart_box("SIT-24", propiedad.TITLES["SIT-24"]) as answer:
        years = propiedad.sit_24_years()
        year = years[-1]
        if len(years) > 1:  # con un solo año del Catastro no hay selector
            year = st.segmented_control("Año", years, default=year, required=True, key="sit24_ano")
        show_chart(propiedad.sit_24(year), answer)


@st.fragment
def sit_26() -> None:
    with chart_box("SIT-26", propiedad.TITLES["SIT-26"]) as answer:
        show_chart(propiedad.sit_26(), answer)


@st.fragment
def sit_27() -> None:
    with chart_box("SIT-27", propiedad.TITLES["SIT-27"]) as answer:
        show_chart(propiedad.sit_27(), answer)


page_header("Situación", "¿Cómo está hoy el mercado?")
price, sales, rent, access, consequences, ownership = st.tabs(SECTIONS, key="seccion", bind="query-params")
if price.open:
    with price:
        from src.charts import situacion as charts

        for block in (sit_01, sit_03, sit_04, sit_05, sit_06):
            block()
if sales.open:
    with sales:
        from src.charts import situacion as charts

        sit_07()
if rent.open:
    with rent:
        from src.charts import alquiler

        for block in (sit_08, sit_09, sit_10, sit_11, sit_12):
            block()
if access.open:
    with access:
        from src.charts import acceso

        for block in (sit_13, sit_14, sit_15, sit_16):
            block()
if consequences.open:
    with consequences:
        from src.charts import consecuencias

        for block in (sit_17, sit_19, sit_20, sit_21, sit_23, sit_18):
            block()
if ownership.open:
    with ownership:
        from src.charts import propiedad

        for block in (sit_24, sit_26, sit_27):
            block()
