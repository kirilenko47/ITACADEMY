"""Lectores de Eurostat (JSON-stat 2.0) y de la OCDE (SDMX-JSON), y nombres de países en español (T05c). T05e
añade `read_ahd`, para el libro del indicador PH4.2 de la Affordable Housing Database de la OCDE (O11).

Los dos lectores devuelven una tabla larga como la del INE (`src/data/ine.py`): una columna por dimensión, con el
código de la fuente (`tenure`, `MEASURE`...), `periodo` normalizado (`2026T2`, `2026M09`, `2025`), `nivel`,
`codigo`, `territorio`, `bandera` y `valor`. `bandera` es el estado del dato: la de Eurostat (`p` provisional, `b`
ruptura de serie...) o el atributo OBS_STATUS de la OCDE en minúscula (`e` estimado); vacía si el dato es normal.
Las celdas sin dato (o que no son un número finito) se quitan.

Territorio: `nivel` es `pais` o `agregado` (Unión Europea, zona del euro, OCDE). `codigo` es el código de país de
Eurostat (España `ES`, Grecia `EL`, Reino Unido `UK`): la OCDE usa códigos ISO de tres letras (`ESP`) y se pasan
a los de Eurostat, para que un país tenga el mismo código en todas las series. `territorio` es el nombre en
español. Un código sin nombre en español hace fallar la lectura: así se ve un país nuevo.

`keep` filtra las categorías de una dimensión, con los códigos de la fuente, y falla si un código no está en el
fichero (así se ve si la fuente cambia un código). `places` filtra los territorios sin fallar: los que no tienen
ningún dato tras filtrar quedan en `attrs["sin_dato"]` (Grecia no publica en `prc_hpi_q`). `attrs["detalle"]`
guarda el título y la fecha de actualización de la fuente.
"""
from __future__ import annotations

import json
import math
import re
from collections.abc import Iterable, Mapping
from pathlib import Path

import numpy as np
import pandas as pd

LEVELS = ("agregado", "pais")

# Países: código de Eurostat -> nombre en español.
COUNTRIES = {
    # Unión Europea (27)
    "AT": "Austria", "BE": "Bélgica", "BG": "Bulgaria", "CY": "Chipre", "CZ": "Chequia", "DE": "Alemania",
    "DK": "Dinamarca", "EE": "Estonia", "EL": "Grecia", "ES": "España", "FI": "Finlandia", "FR": "Francia",
    "HR": "Croacia", "HU": "Hungría", "IE": "Irlanda", "IT": "Italia", "LT": "Lituania", "LU": "Luxemburgo",
    "LV": "Letonia", "MT": "Malta", "NL": "Países Bajos", "PL": "Polonia", "PT": "Portugal", "RO": "Rumanía",
    "SE": "Suecia", "SI": "Eslovenia", "SK": "Eslovaquia",
    # Resto de Europa
    "IS": "Islandia", "NO": "Noruega", "CH": "Suiza", "LI": "Liechtenstein", "UK": "Reino Unido", "TR": "Turquía",
    "ME": "Montenegro", "MK": "Macedonia del Norte", "AL": "Albania", "RS": "Serbia", "XK": "Kosovo",
    "BA": "Bosnia y Herzegovina", "UA": "Ucrania", "MD": "Moldavia", "GE": "Georgia", "AM": "Armenia",
    # Resto de la OCDE y otros países de la base de la OCDE
    "US": "Estados Unidos", "CA": "Canadá", "MX": "México", "CL": "Chile", "CO": "Colombia", "CR": "Costa Rica",
    "JP": "Japón", "KR": "Corea del Sur", "AU": "Australia", "NZ": "Nueva Zelanda", "IL": "Israel",
    "RU": "Rusia", "BR": "Brasil", "CN": "China", "IN": "India", "ID": "Indonesia", "ZA": "Sudáfrica",
    "SA": "Arabia Saudí", "AR": "Argentina", "PE": "Perú", "HK": "Hong Kong (China)", "SG": "Singapur",
    "MY": "Malasia", "TH": "Tailandia", "PH": "Filipinas",
}
EU27 = ("AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU", "IE", "IT", "LT",
        "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK")
# Agregados de Eurostat. Las composiciones fijas (EA20, EA21) cubren todo el periodo con los mismos países.
EUROSTAT_AGGREGATES = {
    "EU27_2020": "Unión Europea (27 países)",
    "EU28": "Unión Europea (28 países, 2013-2020)",
    "EU27_2007": "Unión Europea (27 países, 2007-2013)",
    "EU": "Unión Europea (composición de cada momento)",
    "EA": "Zona del euro (composición de cada momento)",
    "EA21": "Zona del euro (21 países)",
    "EA20": "Zona del euro (20 países)",
    "EA19": "Zona del euro (19 países)",
    "EA18": "Zona del euro (18 países)",
}
# OCDE: código ISO de tres letras -> código de Eurostat.
ISO3 = {
    "AUT": "AT", "BEL": "BE", "BGR": "BG", "CYP": "CY", "CZE": "CZ", "DEU": "DE", "DNK": "DK", "EST": "EE",
    "GRC": "EL", "ESP": "ES", "FIN": "FI", "FRA": "FR", "HRV": "HR", "HUN": "HU", "IRL": "IE", "ITA": "IT",
    "LTU": "LT", "LUX": "LU", "LVA": "LV", "MLT": "MT", "NLD": "NL", "POL": "PL", "PRT": "PT", "ROU": "RO",
    "SWE": "SE", "SVN": "SI", "SVK": "SK", "ISL": "IS", "NOR": "NO", "CHE": "CH", "LIE": "LI", "GBR": "UK",
    "TUR": "TR", "MNE": "ME", "MKD": "MK", "ALB": "AL", "SRB": "RS", "BIH": "BA", "UKR": "UA", "MDA": "MD",
    "GEO": "GE", "ARM": "AM", "USA": "US", "CAN": "CA", "MEX": "MX", "CHL": "CL", "COL": "CO", "CRI": "CR",
    "JPN": "JP", "KOR": "KR", "AUS": "AU", "NZL": "NZ", "ISR": "IL", "RUS": "RU", "BRA": "BR", "CHN": "CN",
    "IND": "IN", "IDN": "ID", "ZAF": "ZA", "SAU": "SA", "ARG": "AR", "PER": "PE", "HKG": "HK", "SGP": "SG",
    "MYS": "MY", "THA": "TH", "PHL": "PH",
}
# Los 38 países de la OCDE, con su código ISO de tres letras (el de la OCDE).
OECD_MEMBERS = ("AUS", "AUT", "BEL", "CAN", "CHL", "COL", "CRI", "CZE", "DNK", "EST", "FIN", "FRA", "DEU", "GRC",
                "HUN", "ISL", "IRL", "ISR", "ITA", "JPN", "KOR", "LVA", "LTU", "LUX", "MEX", "NLD", "NZL", "NOR",
                "POL", "PRT", "SVK", "SVN", "ESP", "SWE", "CHE", "TUR", "GBR", "USA")
OECD_AGGREGATES = {
    "OECD": "OCDE (total)",
    "EA": "Zona del euro (agregado de la OCDE)",
    "EA17": "Zona del euro (17 países)",
}
# Estado del dato en Eurostat (una o varias letras por valor).
FLAGS = {
    "b": "ruptura de serie", "c": "confidencial", "d": "definición distinta", "e": "estimado",
    "f": "previsión", "n": "no significativo", "p": "provisional", "r": "revisado",
    "s": "estimación de Eurostat", "u": "fiabilidad baja", "z": "no aplicable",
}
PERIODS = (
    (re.compile(r"^(\d{4})-Q([1-4])$"), lambda m: f"{m[1]}T{m[2]}"),
    (re.compile(r"^(\d{4})-?M?(0[1-9]|1[0-2])$"), lambda m: f"{m[1]}M{m[2]}"),
    (re.compile(r"^(\d{4})-S([12])$"), lambda m: f"{m[1]}S{m[2]}"),
    (re.compile(r"^(\d{4})$"), lambda m: m[1]),
)
BASE = ["periodo", "nivel", "codigo", "territorio"]


def normalize_period(code: str) -> str:
    """Periodo de Eurostat o de la OCDE (`2026-Q2`, `2026-09`, `2025`) en el formato del proyecto (`2026T2`)."""
    for pattern, convert in PERIODS:
        match = pattern.match(code.strip())
        if match:
            return convert(match)
    raise ValueError(f"Periodo con un formato desconocido: {code!r}")


def place(code: str, aggregates: Mapping[str, str]) -> tuple[str, str, str]:
    """(nivel, código, nombre) de un territorio con código de Eurostat."""
    if code in aggregates:
        return "agregado", code, aggregates[code]
    if code in COUNTRIES:
        return "pais", code, COUNTRIES[code]
    raise ValueError(f"Territorio sin nombre en español: {code!r}")


def flag_summary(flags: Iterable[str]) -> str:
    """Recuento de banderas por letra: "p (provisional) en 12 valores; b (ruptura de serie) en 3"."""
    counts: dict[str, int] = {}
    for flag in flags:
        for letter in flag:
            counts[letter] = counts.get(letter, 0) + 1
    return "; ".join(f"{letter} ({FLAGS.get(letter, 'sin descripción')}) en {count} valores"
                     for letter, count in sorted(counts.items()))


def check_keep(keep: Mapping[str, Iterable[str]], categories: Mapping[str, list[str]]) -> dict[str, list[str]]:
    """Códigos pedidos por dimensión. Falla si una dimensión o un código no está en el fichero."""
    wanted = {dim: list(dict.fromkeys(codes)) for dim, codes in keep.items()}
    missing_dims = [dim for dim in wanted if dim not in categories]
    if missing_dims:
        raise ValueError(f"Dimensiones que no están en el fichero: {missing_dims}. Dimensiones: {list(categories)}")
    absent = {dim: [c for c in codes if c not in categories[dim]] for dim, codes in wanted.items()}
    absent = {dim: codes for dim, codes in absent.items() if codes}
    if absent:
        raise ValueError(f"Códigos que no están en el fichero: {absent}")
    return wanted


def finish(data: pd.DataFrame, area: str, time: str, keep: Mapping[str, Iterable[str]],
           places: Iterable[str] | None, codes: Mapping[str, str], aggregates: Mapping[str, str]) -> pd.DataFrame:
    """Filtra, pasa el territorio y el periodo al formato del proyecto y ordena las columnas.

    `codes` pasa el código de territorio de la fuente al de Eurostat (la OCDE usa ISO de tres letras).
    """
    for dim, values in keep.items():
        data = data[data[dim].isin(list(values))]
    absent: list[str] = []
    if places is not None:
        wanted = list(dict.fromkeys(places))
        present = set(data[area])
        absent = [code for code in wanted if code not in present]
        data = data[data[area].isin(wanted)]
    resolved = {code: place(codes.get(code, code), aggregates) for code in data[area].unique()}
    periods = {code: normalize_period(code) for code in data[time].unique()}
    out = data.assign(
        periodo=data[time].map(periods),
        nivel=data[area].map(lambda c: resolved[c][0]),
        codigo=data[area].map(lambda c: resolved[c][1]),
        territorio=data[area].map(lambda c: resolved[c][2]),
    ).drop(columns=[area, time])
    dims = [c for c in out.columns if c not in (*BASE, "bandera", "valor")]
    tail = ["bandera", "valor"] if "bandera" in out.columns else ["valor"]
    out = out[dims + BASE + tail].reset_index(drop=True)
    out.attrs["sin_dato"] = absent
    return out


# --- Eurostat (JSON-stat 2.0) --------------------------------------------------------------------

def category_codes(category: Mapping[str, object]) -> list[str]:
    """Códigos de una dimensión en el orden del índice (el índice puede ser una lista o un diccionario)."""
    index = category.get("index")
    if isinstance(index, list):
        return [str(code) for code in index]
    if isinstance(index, dict):
        return [str(code) for code, _ in sorted(index.items(), key=lambda item: item[1])]
    labels = category.get("label", {})
    if isinstance(labels, dict) and len(labels) == 1:  # una sola categoría puede venir sin índice
        return [str(next(iter(labels)))]
    raise ValueError(f"Categoría sin índice: {category}")


def cells(container: object, size: int) -> dict[int, object]:
    """Valores o banderas de JSON-stat por posición: lista, diccionario {"posición": valor} o texto común."""
    if container is None:
        return {}
    if isinstance(container, list):
        return {i: v for i, v in enumerate(container) if v is not None}
    if isinstance(container, dict):
        return {int(k): v for k, v in container.items() if v is not None}
    if isinstance(container, str):
        return dict.fromkeys(range(size), container)
    raise ValueError(f"Contenedor de JSON-stat desconocido: {type(container).__name__}")


def read_jsonstat(path: Path, keep: Mapping[str, Iterable[str]] | None = None,
                  places: Iterable[str] | None = None) -> pd.DataFrame:
    """Tabla larga de un fichero JSON-stat 2.0 de Eurostat, con la columna `bandera`."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    dims, sizes = list(doc["id"]), [int(s) for s in doc["size"]]
    if "geo" not in dims or "time" not in dims:
        raise ValueError(f"El fichero no tiene las dimensiones geo y time: {dims}")
    categories = {dim: category_codes(doc["dimension"][dim]["category"]) for dim in dims}
    if [len(categories[dim]) for dim in dims] != sizes:
        raise ValueError(f"El tamaño no cuadra con las categorías: {sizes}")
    wanted = check_keep(keep or {}, categories)
    total = int(np.prod(sizes))
    values = cells(doc.get("value"), total)
    flags = cells(doc.get("status"), total)
    positions = sorted(values)
    if positions and positions[-1] >= total:
        raise ValueError(f"Posición {positions[-1]} fuera de la tabla ({total} celdas)")
    coords = np.unravel_index(np.array(positions, dtype=np.int64), sizes) if positions else [[] for _ in dims]
    frame = {dim: np.asarray(categories[dim], dtype=object)[coords[k]] if positions else []
             for k, dim in enumerate(dims)}
    frame["bandera"] = [str(flags.get(p, "")) for p in positions]
    frame["valor"] = [float(values[p]) for p in positions]
    data = pd.DataFrame(frame, columns=[*dims, "bandera", "valor"])
    data = data.astype({dim: str for dim in dims})
    out = finish(data, "geo", "time", wanted, places, {}, EUROSTAT_AGGREGATES)
    out.attrs["detalle"] = {"titulo": doc.get("label", ""), "actualizado": doc.get("updated", ""),
                            "fuente": doc.get("source", "")}
    return out


# --- OCDE (SDMX-JSON) ----------------------------------------------------------------------------

def sdmx_structure(doc: Mapping[str, object]) -> tuple[Mapping[str, object], Mapping[str, object]]:
    """La parte `data` y la estructura: `structures` (SDMX-JSON 2.0) o `structure` (1.0)."""
    data = doc.get("data", doc)
    structures = data.get("structures") or [data.get("structure")]
    if not structures or not structures[0]:
        raise ValueError("El fichero SDMX-JSON no tiene estructura")
    return data, structures[0]


def observation_attributes(structure: Mapping[str, object], observations: Mapping[str, list]) -> list[dict]:
    """Atributos de observación (id, nombre y hasta 10 valores distintos), para saber qué trae el fichero."""
    attributes = structure.get("attributes", {}).get("observation", []) or []
    found = []
    for position, attribute in enumerate(attributes, start=1):
        values = attribute.get("values", []) or []
        used = {obs[position] for obs in observations.values() if len(obs) > position and obs[position] is not None}
        ids = sorted({str(values[i].get("id", values[i].get("name", ""))) for i in used
                      if isinstance(i, int) and i < len(values)})
        found.append({"id": attribute.get("id", ""), "nombre": attribute.get("name", ""), "valores": ids[:10]})
    return found


def status_reader(structure: Mapping[str, object]) -> tuple[int, list]:
    """Posición del atributo OBS_STATUS en cada observación (0 si no hay) y sus valores."""
    attributes = structure.get("attributes", {}).get("observation", []) or []
    for position, attribute in enumerate(attributes, start=1):
        if attribute.get("id") == "OBS_STATUS":
            return position, attribute.get("values", []) or []
    return 0, []


def obs_flag(obs: list, position: int, values: list) -> str:
    """Bandera de una observación: el código OBS_STATUS en minúscula (`A`, dato normal, queda vacío)."""
    index = obs[position] if position and len(obs) > position else None
    if not isinstance(index, int) or index >= len(values):
        return ""
    code = str(values[index].get("id", ""))
    return "" if code == "A" else code.lower()


def read_sdmx(path: Path, keep: Mapping[str, Iterable[str]] | None = None,
              places: Iterable[str] | None = None) -> pd.DataFrame:
    """Tabla larga de un fichero SDMX-JSON de la OCDE pedido con `dimensionAtObservation=AllDimensions`."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    data, structure = sdmx_structure(doc)
    dimensions = structure.get("dimensions", {})
    if dimensions.get("series"):
        raise ValueError("Dimensiones de serie: el lector espera dimensionAtObservation=AllDimensions")
    observation_dims = dimensions.get("observation", [])
    dims = [dim["id"] for dim in observation_dims]
    if "REF_AREA" not in dims or "TIME_PERIOD" not in dims:
        raise ValueError(f"El fichero no tiene las dimensiones REF_AREA y TIME_PERIOD: {dims}")
    categories = {dim["id"]: [str(v["id"]) for v in dim.get("values", [])] for dim in observation_dims}
    wanted = check_keep(keep or {}, categories)
    datasets = data.get("dataSets", [])
    observations = datasets[0].get("observations", {}) if datasets else {}
    position, statuses = status_reader(structure)
    rows = []
    for key, obs in observations.items():
        if not obs or obs[0] is None or not math.isfinite(value := float(obs[0])):
            continue
        indices = [int(i) for i in key.split(":")]
        if len(indices) != len(dims):
            raise ValueError(f"Clave de observación {key!r} con {len(indices)} posiciones; dimensiones: {dims}")
        rows.append([categories[dim][i] for dim, i in zip(dims, indices)] + [obs_flag(obs, position, statuses), value])
    frame = pd.DataFrame(rows, columns=[*dims, "bandera", "valor"])
    frame = frame.astype({dim: str for dim in dims})
    out = finish(frame, "REF_AREA", "TIME_PERIOD", wanted, places, ISO3, OECD_AGGREGATES)
    out.attrs["detalle"] = {
        "nombre": structure.get("name", ""),
        "preparado": (doc.get("meta") or doc.get("header") or {}).get("prepared", ""),
        "atributos": observation_attributes(structure, observations),
    }
    return out


# --- Affordable Housing Database de la OCDE (O11, T05e) -------------------------------------------

AHD_SHEET = "Figure PH4.2.1"
AHD_VALUE_HEADER = "% of total housing stock"
AHD_REFERENCE = re.compile(r"(\d{4}) or latest year available")
# Medias del gráfico: las de la OCDE y la UE, de los países con dato. No son los agregados de Eurostat.
AHD_AGGREGATES = {"OECD": "Media de la OCDE (países con dato)", "EU": "Media de la UE (países con dato)"}
# Nombre en inglés de la base -> código de Eurostat. Un nombre que falta hace fallar la lectura.
ENGLISH = {
    "Australia": "AU", "Austria": "AT", "Belgium": "BE", "Bulgaria": "BG", "Canada": "CA", "Chile": "CL",
    "Colombia": "CO", "Costa Rica": "CR", "Croatia": "HR", "Cyprus": "CY", "Czechia": "CZ", "Czech Republic": "CZ",
    "Denmark": "DK", "Estonia": "EE", "Finland": "FI", "France": "FR", "Germany": "DE", "Greece": "EL",
    "Hungary": "HU", "Iceland": "IS", "Ireland": "IE", "Israel": "IL", "Italy": "IT", "Japan": "JP", "Korea": "KR",
    "Latvia": "LV", "Lithuania": "LT", "Luxembourg": "LU", "Malta": "MT", "Mexico": "MX", "Netherlands": "NL",
    "New Zealand": "NZ", "Norway": "NO", "Poland": "PL", "Portugal": "PT", "Romania": "RO", "Slovak Republic": "SK",
    "Slovenia": "SI", "Spain": "ES", "Sweden": "SE", "Switzerland": "CH", "Türkiye": "TR", "Turkey": "TR",
    "United Kingdom": "UK", "United States": "US",
}


def ahd_place(name: str) -> tuple[str, str, str]:
    """(nivel, código de Eurostat, nombre en español) de un nombre de la base. Falla si no lo conoce."""
    if name in AHD_AGGREGATES:
        return "agregado", name, AHD_AGGREGATES[name]
    code = {key.casefold(): value for key, value in ENGLISH.items()}.get(name.casefold())
    if code is None:
        raise ValueError(f"País de la OCDE sin código: {name!r}")
    return "pais", code, COUNTRIES[code]


def ahd_text(sheet: pd.DataFrame, start: str) -> str:
    """El texto de la celda que empieza por `start`, o el de la celda de su derecha si es solo la etiqueta."""
    for _, row in sheet.iterrows():
        cells = list(row)
        for column, cell in enumerate(cells):
            if isinstance(cell, str) and cell.strip().startswith(start):
                rest = cell.strip()[len(start):].strip(" :")
                after = cells[column + 1] if column + 1 < len(cells) else None
                return rest or ("" if pd.isna(after) else str(after).strip())
    return ""


def read_ahd(path: Path) -> pd.DataFrame:
    """Gráfico PH4.2.1 de la Affordable Housing Database: vivienda social en alquiler (% del parque), por país.

    Los datos del gráfico van en tres columnas (país, %, año) bajo la cabecera "% of total housing stock". Cada país
    lleva el año de su dato; las medias de la OCDE y de la UE no lo traen ("-") y van con el año del título ("2022 or
    latest year available"). `attrs`: comprobaciones y detalle (título, actualización y cita que pide la OCDE).
    """
    sheet = pd.read_excel(path, sheet_name=AHD_SHEET, header=None, dtype=object, engine="openpyxl")
    found = [(r, c) for r, row in sheet.iterrows() for c, cell in enumerate(row)
             if isinstance(cell, str) and cell.strip() == AHD_VALUE_HEADER]
    if len(found) != 1:
        raise ValueError(f"{path.name}: la hoja {AHD_SHEET!r} no tiene una cabecera {AHD_VALUE_HEADER!r}")
    header, value_column = found[0]
    texts = [cell for row in sheet.itertuples(index=False) for cell in row if isinstance(cell, str)]
    titles = [text for text in texts if AHD_REFERENCE.search(text)]
    if not titles:
        raise ValueError(f"{path.name}: sin título con el año de referencia ('AAAA or latest year available')")
    reference = AHD_REFERENCE.search(titles[-1])[1]
    records, years = [], {}
    for row in range(header + 1, len(sheet)):
        name, value, year = (sheet.iat[row, value_column + offset] for offset in (-1, 0, 1))
        if pd.isna(name) or not str(name).strip():
            if records:
                break
            continue
        level, code, territory = ahd_place(str(name).strip())
        if isinstance(year, (int, float)) and not pd.isna(year) and float(year).is_integer():
            period = str(int(year))
            years[code] = period
        elif level == "agregado" and str(year).strip() in ("-", "", "nan"):
            period = reference
        else:
            raise ValueError(f"{path.name}: {name} sin año del dato ({year!r})")
        try:
            records.append((period, level, code, territory, float(value)))
        except (TypeError, ValueError):
            raise ValueError(f"{path.name}: {name}: valor que no es una cifra ({value!r})") from None
    data = pd.DataFrame(records, columns=["periodo", "nivel", "codigo", "territorio", "valor"])
    if data.duplicated(["nivel", "codigo"]).any():
        raise ValueError(f"{path.name}: un país sale dos veces")
    countries = data[data["nivel"] == "pais"]
    data.attrs["comprobaciones"] = [
        f"{len(countries)} países y {len(data) - len(countries)} medias ({', '.join(data.loc[data['nivel'] == 'agregado', 'codigo'])}). "
        f"Año del dato de los países: {min(years.values())} … {max(years.values())}"
        + (f" (España: {years['ES']})" if "ES" in years else "")
        + f". Las medias no traen año: van con {reference}, el del título del gráfico."
    ]
    data.attrs["detalle"] = {"titulo": titles[-1].strip(), "actualizado": ahd_text(sheet, "Last updated")[:10],
                             "cita": ahd_text(sheet, "Please cite this as")}
    return data
