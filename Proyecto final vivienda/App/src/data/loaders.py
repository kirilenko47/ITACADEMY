"""Carga las tablas de `data/processed/` para la app, con `st.cache_data` (T05b a T05e).

Una función por serie (`load_p01()`, `load_d01()`...), como pide `docs/PLAN-APP.md` (sección 11). Cada tabla trae
las columnas de `data/processed/INDEX.md` y dos más, calculadas al cargar: `fecha` (primer día del periodo, o la
fecha misma si el INE da una fecha puntual) y `frecuencia` (M, T, S, A o F). `codigo` es texto: "01", no 1, y solo
es único dentro de `nivel` (la CCAA 01 es Andalucía; la provincia 01, Araba/Álava). Eurostat y la OCDE usan los
niveles `pais` y `agregado`, con el código de país de Eurostat (España: `ES`).
`source_note()` escribe el pie de un gráfico con los metadatos (`PLAN-APP.md`, reglas 1 y 2). `load_map()` da los
límites de G02 (GeoJSON) para los mapas de provincias y comunidades.
"""
from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from email.utils import parsedate_to_datetime
from functools import lru_cache
from pathlib import Path

import pandas as pd
import streamlit as st

from src.data.ine import frequency, period_start, spanish_period

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
METADATA = "metadatos.json"
MAPS = {"provincia": "g02_provincias.geojson", "ccaa": "g02_ccaa.geojson"}  # límites de G02 por nivel
INE = "INE"
# El MIVAU revisa el último dato de estas series sin marcarlo como provisional: el pie lo dice (PLAN-APP.md, 10.2).
LAST_PERIOD_MAY_CHANGE = {"P03", "P04", "O02", "O03"}
# Organismos cuya licencia pide la fecha de la última actualización (`DATASETS.md`, sección 6): INE y ministerios.
UPDATE_DATE_SOURCES = {INE, "Ministerio de Vivienda y Agenda Urbana",
                       "Ministerio de Transportes y Movilidad Sostenible",
                       "Ministerio de Vivienda y Agenda Urbana y Colegio de Registradores"}


def read_series(series_id: str, folder: Path = PROCESSED) -> pd.DataFrame:
    """Lee `<folder>/<id>.csv`. Las columnas de texto quedan como texto y `valor` como número."""
    data = pd.read_csv(folder / f"{series_id.lower()}.csv", dtype=str, keep_default_na=False)
    if "valor" in data.columns:
        data["valor"] = pd.to_numeric(data["valor"])
    if "periodo" in data.columns:
        periods = data["periodo"].unique()
        data["fecha"] = pd.to_datetime(data["periodo"].map({p: period_start(p) for p in periods}))
        data["frecuencia"] = data["periodo"].map({p: frequency(p) for p in periods})
    return data


def read_metadata(folder: Path = PROCESSED) -> dict[str, dict]:
    path = folder / METADATA
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


@st.cache_data(show_spinner=False)
def load_series(series_id: str) -> pd.DataFrame:
    return read_series(series_id)


@st.cache_data(show_spinner=False)
def load_metadata() -> dict[str, dict]:
    return read_metadata()


def metadata(series_id: str) -> dict:
    """Metadatos de una serie: fuente, tablas, fechas de consulta, periodos, unidades, notas y controles."""
    return load_metadata().get(series_id.upper(), {})


def unit(series_id: str, value: str = "", meta: dict | None = None) -> str:
    """Unidad de la serie, o la de un valor de su columna de unidades (por ejemplo, la `medida` "Índice")."""
    found = (meta if meta is not None else metadata(series_id)).get("unidad", "")
    if isinstance(found, str):
        return found
    values = found.get("valores", {})
    return values.get(value, values.get("*", ""))


@lru_cache(maxsize=None)
def spanish_date(iso: str) -> str:
    return spanish_period(iso) if iso else ""


def spanish_list(items: Sequence[str]) -> str:
    """Enumeración en español: "a", "a y b", "a, b y c"."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} y {items[-1]}" if items else ""


def _http_day(value: str) -> str:
    """Día (ISO) de una cabecera HTTP `Last-Modified` ("Tue, 29 Sep 2026 07:00:37 GMT"); vacío si no se entiende."""
    try:
        return parsedate_to_datetime(value).date().isoformat()
    except (TypeError, ValueError, IndexError):
        return ""


def table_day(series_id: str, table: str) -> str:
    """Día (ISO) en que el organismo cambió por última vez el fichero de una tabla de la serie (cabecera
    `Last-Modified` de la descarga); vacío si no consta."""
    for found in metadata(series_id).get("tablas", []):
        if str(found.get("tabla")) == str(table):
            return _http_day(found.get("last_modified", ""))
    return ""


def _updated(tables: list[dict]) -> str:
    """", última actualización: 29 de septiembre de 2026": el día en que el organismo cambió por última vez cada
    fichero (cabecera `Last-Modified` de la descarga). Las licencias del INE y de los ministerios piden esa fecha
    (`DATASETS.md`, sección 6)."""
    dated = [t for t in tables if _http_day(t.get("last_modified") or "")]
    days = sorted({_http_day(t["last_modified"]) for t in dated})
    if not days:
        return ""
    if len(dated) < len(tables):  # F03: la fecha es solo la del fichero del ministerio, no la de Registradores
        return "".join(f", última actualización de la tabla {t['tabla']}: {spanish_date(_http_day(t['last_modified']))}"
                       for t in dated)
    label = "última actualización" if len(days) == 1 else "últimas actualizaciones"
    return f", {label}: {spanish_list([spanish_date(day) for day in days])}"


def _link(text: str, table: dict, links: bool) -> str:
    """El texto con el enlace al fichero de la tabla (Markdown), si se piden enlaces y la tabla tiene URL."""
    return f"[{text}]({table['url']})" if links and table.get("url") else text


def tables_text(tables: list[dict], links: bool = False) -> str:
    """"tablas 9994, 9997" (INE) o el nombre de cada fichero: "dataset prc_hpi_q" (Eurostat). Las tablas sin nombre van
    juntas delante: "tablas 54070, 54265, nota de prensa..." (R12)."""
    numbered = [table for table in tables if "nombre" not in table]
    numbers = ", ".join(_link(t["tabla"], t, links) for t in numbered)
    parts = [f"tabla{'s' if len(numbered) > 1 else ''} {numbers}"] if numbered else []
    names: dict[str, str] = {}  # un nombre repetido sale una vez
    for table in tables:
        if "nombre" in table:
            names.setdefault(table["nombre"], _link(table["nombre"], table, links))
    return ", ".join([*parts, *names.values()])


def _used_tables(series_id: str, entry: dict, tables: Mapping[str, Collection[str]] | None) -> list[dict]:
    """Tablas de la serie que el gráfico usa: todas, o solo las de `tables[series_id]` (valores de `tabla`)."""
    wanted = {str(t) for key, values in (tables or {}).items() if key.upper() == series_id for t in values}
    if not wanted:
        return entry["tablas"]
    used = [table for table in entry["tablas"] if table["tabla"] in wanted]
    unknown = sorted(wanted - {table["tabla"] for table in used})
    if unknown:
        raise KeyError(f"{series_id}: tablas sin metadatos en {METADATA}: {unknown}")
    return used


def _first_words(sources: set[str], treated: bool) -> str:
    """Arranque del pie. Con datos del INE, su fórmula de cita (`DATASETS.md`, sección 6; regla 2 del plan)."""
    if INE not in sources:
        return "Elaboración propia a partir de:" if treated else "Fuente:"
    if sources == {INE}:
        return ("Elaboración propia con datos extraídos del sitio web del INE: www.ine.es." if treated
                else "Fuente: Sitio web del INE: www.ine.es.")
    return ("Elaboración propia con datos extraídos del sitio web del INE: www.ine.es, y de otras fuentes:" if treated
            else "Fuente: Sitio web del INE: www.ine.es, y otras fuentes:")


def source_note(*series_ids: str, treated: bool = False, meta: dict[str, dict] | None = None,
                tables: Mapping[str, Collection[str]] | None = None, links: bool = False) -> str:
    """Pie de gráfico: organismo, tablas, ID del catálogo, último periodo, atribución (G02) y fecha de consulta.

    `treated=True` usa la fórmula de los datos tratados ("Elaboración propia..."); con datos del INE, la suya. Las
    tablas del INE y de los ministerios llevan su última actualización, y las series que el MIVAU revisa sin marcarlo
    dicen que el último periodo puede cambiar. Añade "Estadística experimental" y "Proyección" si alguna serie lo es
    (reglas 4 y 8 del plan). `tables` deja solo las tablas que el gráfico usa de una serie (`{"P09": {"76136"}}`, con los valores de su
    columna `tabla`), y sus fechas. `links=True` enlaza cada tabla con el fichero que bajó el flujo (Markdown). Falla
    si una serie o una tabla no tiene metadatos.
    """
    found = meta if meta is not None else load_metadata()
    missing = [s for s in series_ids if s.upper() not in found or "tablas" not in found[s.upper()]]
    if not series_ids or missing:
        raise KeyError(f"Series sin metadatos en {METADATA}: {missing or 'ninguna serie'}")
    entries = [(s.upper(), found[s.upper()]) for s in series_ids]
    parts, dates = [], set()
    for series_id, entry in entries:
        used = _used_tables(series_id, entry, tables)
        text = f"{entry['fuente']}, {tables_text(used, links)} ({series_id})"
        if entry.get("ultimo_periodo"):
            text += f", último periodo: {spanish_period(entry['ultimo_periodo'])}"
            if series_id in LAST_PERIOD_MAY_CHANGE:
                text += " (puede cambiar)"
        if entry["fuente"] in UPDATE_DATE_SOURCES:
            text += _updated(used)
        parts.append(text)
        dates.update(t["fecha_consulta"] for t in used if t.get("fecha_consulta"))
    note = f"{_first_words({entry['fuente'] for _, entry in entries}, treated)} {'; '.join(parts)}."
    if any(entry.get("experimental") for _, entry in entries):
        note += " Estadística experimental."
    if any(entry.get("proyeccion") for _, entry in entries):
        note += " Proyección, no dato observado."
    for _, entry in entries:  # G02: la licencia del IGN pide la atribución junto al mapa
        if entry.get("atribucion"):
            note += f" {entry['atribucion']}."
    if dates:
        note += f" Consulta: {', '.join(spanish_date(d) for d in sorted(dates))}."
    return note


# Una función por serie (`PLAN-APP.md`, sección 11).
def load_g01() -> pd.DataFrame:
    return load_series("G01")


def load_p01() -> pd.DataFrame:
    return load_series("P01")


def load_p02() -> pd.DataFrame:
    return load_series("P02")


def load_p09() -> pd.DataFrame:
    return load_series("P09")


def load_a01() -> pd.DataFrame:
    return load_series("A01")


def load_a02() -> pd.DataFrame:
    return load_series("A02")


def load_a03() -> pd.DataFrame:
    return load_series("A03")


def load_a05() -> pd.DataFrame:
    return load_series("A05")


def load_a06() -> pd.DataFrame:
    return load_series("A06")


def load_f01() -> pd.DataFrame:
    return load_series("F01")


def load_f04() -> pd.DataFrame:
    return load_series("F04")


def load_f05() -> pd.DataFrame:
    return load_series("F05")


def load_o07() -> pd.DataFrame:
    return load_series("O07")


def load_o08() -> pd.DataFrame:
    return load_series("O08")


def load_d01() -> pd.DataFrame:
    return load_series("D01")


def load_d02() -> pd.DataFrame:
    return load_series("D02")


def load_d03() -> pd.DataFrame:
    return load_series("D03")


def load_d04() -> pd.DataFrame:
    return load_series("D04")


def load_d05() -> pd.DataFrame:
    return load_series("D05")


def load_r02() -> pd.DataFrame:
    return load_series("R02")


def load_r03() -> pd.DataFrame:
    return load_series("R03")


def load_r04() -> pd.DataFrame:
    return load_series("R04")


def load_r05() -> pd.DataFrame:
    return load_series("R05")


def load_r06() -> pd.DataFrame:
    return load_series("R06")


def load_y01() -> pd.DataFrame:
    return load_series("Y01")


def load_y02() -> pd.DataFrame:
    return load_series("Y02")


def load_y03() -> pd.DataFrame:
    return load_series("Y03")


def load_r01() -> pd.DataFrame:
    return load_series("R01")


def load_a08() -> pd.DataFrame:
    return load_series("A08")


def load_f07() -> pd.DataFrame:
    return load_series("F07")


def load_f08() -> pd.DataFrame:
    return load_series("F08")


def load_o10() -> pd.DataFrame:
    return load_series("O10")


def load_f06() -> pd.DataFrame:
    return load_series("F06")


def load_p06() -> pd.DataFrame:
    return load_series("P06")


def load_p07() -> pd.DataFrame:
    return load_series("P07")


def load_d06() -> pd.DataFrame:
    return load_series("D06")


def load_r07() -> pd.DataFrame:
    return load_series("R07")


def load_r08() -> pd.DataFrame:
    return load_series("R08")


def load_p03() -> pd.DataFrame:
    return load_series("P03")


def load_f02() -> pd.DataFrame:
    return load_series("F02")


def load_f03() -> pd.DataFrame:
    return load_series("F03")


def load_o01() -> pd.DataFrame:
    return load_series("O01")


def load_o02() -> pd.DataFrame:
    return load_series("O02")


def load_o03() -> pd.DataFrame:
    return load_series("O03")


def load_o04() -> pd.DataFrame:
    return load_series("O04")


def load_o05() -> pd.DataFrame:
    return load_series("O05")


def load_o06() -> pd.DataFrame:
    return load_series("O06")


def load_o09() -> pd.DataFrame:
    return load_series("O09")


def load_p04() -> pd.DataFrame:
    return load_series("P04")


def load_g02() -> pd.DataFrame:
    return load_series("G02")


def read_map(level: str, folder: Path = PROCESSED) -> dict:
    """GeoJSON de G02 de un nivel ("provincia" o "ccaa"): un elemento por territorio, con `id` = código de G01."""
    name = MAPS[level]
    return json.loads((folder / name).read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_map(level: str) -> dict:
    return read_map(level)


def load_a04() -> pd.DataFrame:
    return load_series("A04")


def load_p05() -> pd.DataFrame:
    return load_series("P05")


def load_f09() -> pd.DataFrame:
    return load_series("F09")


def load_o11() -> pd.DataFrame:
    return load_series("O11")


def load_d07() -> pd.DataFrame:
    return load_series("D07")


def load_r09() -> pd.DataFrame:
    return load_series("R09")


def load_r10() -> pd.DataFrame:
    return load_series("R10")


def load_r11() -> pd.DataFrame:
    return load_series("R11")


def load_r12() -> pd.DataFrame:
    return load_series("R12")


def load_r13() -> pd.DataFrame:
    return load_series("R13")


def load_f10() -> pd.DataFrame:
    return load_series("F10")


def load_d09() -> pd.DataFrame:
    return load_series("D09")


def load_y06() -> pd.DataFrame:
    return load_series("Y06")


def load_d08() -> pd.DataFrame:
    return load_series("D08")


def load_r14() -> pd.DataFrame:
    return load_series("R14")
