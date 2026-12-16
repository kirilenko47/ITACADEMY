"""Registro de los ficheros que descarga el flujo `datos.yml` (T05a).

Un registro por fichero: clave, fuente, método, URL, formato esperado y series del catálogo.
Los métodos son las claves de `docs/DATASETS.md`, sección 2. Las series son los ID de la sección 3.
Solo fuentes oficiales (`CLAUDE.md`). Registradores no entra: no declara licencia abierta
y el repositorio no guarda sus ficheros (`docs/DECISIONS.md`). Sus cifras (P05 y F03 a) se transcriben de los
informes, con su página y, en F03 (a), la frase que las da, en `data/transcritas/` (`src/data/transcritas.py`, T05e).
"""
from dataclasses import dataclass
from urllib.parse import quote, urlencode

INE_CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{code}.csv"
INE_PX = "https://www.ine.es/jaxi/files/tpx/es/csv_bdsc/{code}.csv"
MIVAU_CSV = "https://cdn.mivau.gob.es/portal-web-mivau/Datos_MIVAU/CSV/{code}.csv"
BOL_XLS = "https://apps.fomento.gob.es/BoletinOnline2/sedal/{code}.XLS"
BOLC_XLS = "https://apps.fomento.gob.es/BoletinOnline/sedal/{code}.XLS"
BDE_CSV = "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/si_1_5.csv"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{code}"
# Todos los países: CAU-18 compara España con otros países de la OCDE.
OCDE = (
    "https://sdmx.oecd.org/public/rest/data/OECD.ECO.MPD,DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES,1.0/"
    ".Q..?format=jsondata&dimensionAtObservation=AllDimensions"
)
# Lista de tablas de una operación del INE (API JSON). Da los números de tabla que el catálogo
# no tiene, como el IPC por comunidad autónoma (`DATASETS.md`, sección 8).
INE_API_TABLES = "https://servicios.ine.es/wstempus/js/ES/TABLAS_OPERACION/{code}"
SERPAVI_XLSX = (
    "https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/"
    "2026-03_09_bd_SERPAVI_2011-2024%20-%20DEFINITIVO%20WEB_v2.xlsx"
)
G02_ZIP = "https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/{code}.zip"
# G01 por municipio: relación de municipios del INE a 1 de enero de 2026 ("Fichero completo" de la página de INEbase
# "Relación de municipios y sus códigos por provincias"). Cambia cada año: diccionario27.xlsx en 2027.
INE_CODMUN = "https://www.ine.es/daco/daco42/codmun/diccionario26.xlsx"
# F09: series trimestrales del CGPJ "Efecto de la crisis en los órganos judiciales". El nombre del fichero lleva el
# último trimestre: cambia cada trimestre (la página "Efecto de la crisis en los órganos judiciales" lista los ficheros).
CGPJ_XLSX = "https://www.poderjudicial.es/stfls/ESTADISTICA/FICHEROS/Crisis/{name}"
CGPJ_FILES = {
    "provincias": "Series - Efecto de la crisis en los organos judiciales por provincias 2T-2026.xlsx",
    "tsj": "Series - Efecto de la crisis en los organos judiciales por TSJ 2T-2026.xlsx",
}
# O11: Affordable Housing Database de la OCDE, indicador PH4.2 (actualizado el 24/11/2025).
OCDE_AHD_XLSX = "https://webfs.oecd.org/els-com/Affordable_Housing_Database/{name}"
# D08: microdatos del Censo 2021 (INEbase, Censos de Población y Viviendas, resultados: "Fichero de microdatos"). El
# fichero de personas trae a todas las personas de una muestra del 10 % de los hogares, en texto de ancho fijo, CSV
# (con tabulador), Parquet, R, SAS, SPSS y Stata; el diseño de registro da sus variables y sus valores válidos. El de
# personas pesa 1,3 GB y tardó 29 minutos en bajar (ejecución 38940872916): se vuelve a bajar solo si cambia
# (`revalidate`). El INE no publica en tablas predefinidas la población por tamaño del hogar, sexo y edad, y su API
# del Censo 2021 dio 404 a todas las consultas desde GitHub Actions, también a la de su ejemplo (T05g, 2026-10-16;
# `docs/DECISIONS.md`).
CENSO21_MICRODATA = "https://www.ine.es/ftp/microdatos/censopv/cen21/{name}"
CENSO21_FILES = {
    "personas": (
        "CensoPersonas_2021.zip", "Microdatos del Censo 2021: personas de una muestra del 10 % de los hogares",
    ),
    "personas_diseno": (
        "dr_CensoPersonas_2021.zip", "Diseño de registro y valores válidos del fichero de personas del Censo 2021",
    ),
}
# R14: estadística de titularidad del Catastro, "Padrón urbano - Uso residencial": sujetos pasivos del IBI e inmuebles
# de uso residencial por tramo de número de inmuebles y personalidad (T03e). La página de titularidad
# (https://www.catastro.hacienda.gob.es/es-ES/estadisticas_3_1.html) arma la URL con JavaScript, en `abrecsv()`:
# carpeta `propietarios`, año y fichero (T05h, 2026-10-26; `docs/HALLAZGOS-T05.md`). Un fichero por año y ámbito:
# España (`total`), comunidades (`aut`) y provincias (`prov`); el de municipios (`mun`) no entra. Cada otoño (octubre o
# noviembre) sale un año nuevo: hay que añadirlo a `CATASTRO_YEARS`.
CATASTRO_CSV = "https://www.catastro.hacienda.gob.es/documentos/estadisticas/propietarios/{year}/{name}.csv"
CATASTRO_YEARS = (2024, 2025, 2026)
CATASTRO_LEVELS = {
    "total": "España sin el País Vasco ni Navarra",
    "aut": "comunidades autónomas",
    "prov": "provincias",
}

# Dominios oficiales que usa hoy el registro: una parte de la lista de `CLAUDE.md` (reglas de datos).
# Amplíala cuando entre una fuente nueva.
OFFICIAL_DOMAINS = (
    "ine.es",
    "bde.es",
    "mivau.gob.es",
    "transportes.gob.es",
    "fomento.gob.es",
    "ec.europa.eu",
    "oecd.org",
    "poderjudicial.es",
    "catastro.hacienda.gob.es",
)

# Formato esperado de cada método. `xls`: el Boletín online puede servir XLS, XLSX o HTML.
FORMATS = {
    "INE-CSV": "csv",
    "INE-PX": "csv",
    "MIVAU-CSV": "csv",
    "BOL-XLS": "xls",
    "BOLC-XLS": "xls",
    "BDE-CSV": "csv",
    "EUROSTAT": "json",
    "OCDE": "json",
    "INE-API": "json",
    "XLSX": "xlsx",
    "ZIP": "zip",
    "CATASTRO-CSV": "csv",
}
EXTENSIONS = {"csv": "csv", "json": "json", "xls": "xls", "xlsx": "xlsx", "zip": "zip"}


@dataclass(frozen=True)
class Source:
    """Un fichero que se descarga tal cual en `data/raw/`."""

    key: str
    agency: str
    method: str
    url: str
    series: tuple[str, ...]
    note: str = ""
    # Fichero grande que casi no cambia: se vuelve a bajar solo si el servidor da otra fecha o tamaño (`fetch.py`).
    revalidate: bool = False

    @property
    def format(self) -> str:
        return FORMATS[self.method]

    @property
    def filename(self) -> str:
        return f"{self.key}.{EXTENSIONS[self.format]}"


# Tablas del INE: tabla -> (series, nota). Todas las de la columna "Fuente y tabla" del catálogo.
INE_TABLES: dict[str, tuple[tuple[str, ...], str]] = {
    "79563": (("P01",), "IPV, base 2025, trimestral"),
    "79540": (("P02",), "IPV, medias anuales por CCAA"),
    "76125": (("P09",), "IPC general, base 2025"),
    "76136": (("P09",), "IPC por CCAA, base 2025: deflactor del IPV de cada comunidad (SIT-01)"),
    "76134": (("P09",), "Tasas del IPC general nacional desde 1961: valor tasado real antes de 2002 (SIT-04)"),
    "59056": (("A01",), "IPVA por tipo de edificación"),
    "59057": (("A01",), "IPVA por tamaño"),
    "59004": (("A01",), "IPVA por antigüedad del contrato"),
    "59058": (("A02",), "IPVA por provincias, tipo de edificación"),
    "59059": (("A02",), "IPVA por provincias, tamaño"),
    "59005": (("A02",), "IPVA por provincias, antigüedad del contrato"),
    "59060": (("A03",), "IPVA por municipios"),
    "59061": (("A03",), "IPVA por distritos"),
    "76127": (("A05",), "IPC por clases ECOICOP; buscar la clase 04.1.1"),
    "72975": (("A06",), "IRAV, variación anual"),
    "6150": (("F01",), "Compraventas registradas, mensual"),
    "6155": (("F01",), "Compraventas registradas, anual"),
    "13896": (("F04",), "Hipotecas, nacional y CCAA"),
    "3200": (("F04",), "Hipotecas, nacional y provincias"),
    "24457": (("F05",), "Hipotecas: tipo de interés medio"),
    "24456": (("F05",), "Hipotecas: tipo fijo y variable"),
    "24458": (("F05",), "Hipotecas: plazo medio"),
    "39364": (("O08",), "Viviendas turísticas: nacional, CCAA y provincias"),
    "39363": (("O08",), "Viviendas turísticas: municipios"),
    "39365": (("O08",), "Viviendas turísticas: porcentaje"),
    "39366": (("O08",), "Viviendas turísticas: porcentaje"),
    "60135": (("D01",), "Hogares por tamaño, nacional"),
    "60131": (("D01",), "Hogares por tamaño, CCAA"),
    "60133": (("D01",), "Hogares por tamaño, provincias"),
    "60136": (("D01",), "Tamaño medio del hogar, nacional"),
    "60132": (("D01",), "Tamaño medio del hogar, CCAA"),
    "60134": (("D01",), "Tamaño medio del hogar, provincias"),
    "65269": (("D02",), "Hogares de la EPA"),
    "56934": (("D03",), "Población residente, definitiva, nacional"),
    "56945": (("D03",), "Población residente, definitiva, provincias"),
    "59583": (("D03",), "Población residente, provisional, nacional"),
    "79276": (("D04",), "Población por país de nacimiento, definitiva"),
    "79273": (("D04",), "Población por país de nacimiento, provisional"),
    "69758": (("D05",), "Saldo migratorio exterior"),
    "62275": (("R02",), "Renta disponible bruta de hogares e ISFLSH"),
    "9949": (("R03",), "Renta neta media por hogar (ECV)"),
    "53689": (("R04",), "Atlas de Distribución de Renta: provincias e islas"),
    "28192": (("R05",), "Ganancia media anual por trabajador"),
    "9994": (("R06",), "Tenencia por edad y sexo: ¿hogares o personas?"),
    "9997": (("R06",), "Tenencia por CCAA"),
    "54562": (("Y01",), "Proyección de hogares"),
    "36643": (("Y02",), "Proyección de población, nacional"),
    "36680": (("Y02",), "Proyección de población, CCAA"),
    "36649": (("Y03",), "Proyección: inmigraciones"),
    "36651": (("Y03",), "Proyección: emigraciones"),
    # Relevo generacional (T03d): las trata T05g.
    "36647": (("Y06",), "Proyección: defunciones por sexo, edad y año"),
    "36646": (("Y06",), "Proyección: defunciones por sexo, generación y año"),
    "6526": (("D09",), "Nacimientos por lugar de inscripción, mensual, serie histórica 1941-1974"),
    "6524": (("D09",), "Nacimientos por residencia de la madre, mensual, desde 1975"),
    "6506": (("D09",), "Nacimientos por residencia de la madre y sexo, anual"),
    "6149": (("F10",), "Viviendas transmitidas según título de adquisición, mensual"),
    "6154": (("F10",), "Viviendas transmitidas según título de adquisición, anual"),
}
INE_PX_TABLES: dict[str, tuple[tuple[str, ...], str]] = {
    "59531": (("O07",), "Censo 2021: viviendas por intensidad de uso"),
    # Apartado Consecuencias (T03c): las trató T05f.
    "59515": (("R11",), "Censo 2021: viviendas familiares (convencionales y alojamientos) por tamaño del municipio"),
    "59519": (("R10",), "Censo 2021: viviendas principales por tamaño del hogar y superficie, nacional"),
    "59524": (("R10",), "Censo 2021: viviendas principales por tamaño del hogar y superficie, CCAA y provincias"),
    "54265": (("R12",), "Personas sin hogar 2022 por sexo y comunidad"),
    "54070": (("R12",), "Personas sin hogar 2022 por lugar de pernoctación y sexo"),
    "75682": (("R13",), "Centros para personas sin hogar 2024: plazas existentes y ocupadas por comunidad"),
    # Relevo generacional (T03d): las trata T05g.
    "59552": (("D08",), "Censo 2021: población en establecimientos colectivos por edad (año a año) y sexo"),
    "59535": (("D08",), "Censo 2021: hogares según su tamaño por estructura del hogar (personas solas por sexo y edad)"),
}

MIVAU_FILES: dict[str, tuple[tuple[str, ...], str]] = {
    "VDP006_01": (("P03",), "Valor tasado por provincias, con filas 'Total nacional'"),
    "VDP003_01": (("F02",), "Transacciones; el catálogo vio solo ceros en una parte del fichero"),
    "VDP005_01": (("O01", "O03"), "Libres iniciadas y terminadas por provincias"),
    "VDP007_01": (("O02", "O03"), "Calificaciones de vivienda protegida"),
    "VDP002_01": (("O06",), "Parque de viviendas"),
    "VDP004_01": (("O09",), "Precio del suelo urbano; separador coma"),
}

# Boletín online del MIVAU (vivienda): código -> (series, nota).
BOL_FILES: dict[str, tuple[tuple[str, ...], str]] = {
    "35101000": (("P03",), "Valor tasado, vivienda libre: total nacional"),
    "35102500": (("P03",), "Valor tasado, vivienda protegida"),
    "35101500": (("P03",), "Valor tasado por antigüedad"),
    "35102000": (("P03",), "Valor tasado por antigüedad"),
    "35103500": (("P04",), "Valor tasado en municipios de más de 25.000 habitantes"),
    "34010110": (("F02",), "Transacciones: total"),
    "34010180": (("F02",), "Transacciones: vivienda nueva"),
    "34010190": (("F02",), "Transacciones: segunda mano"),
    "34020150": (("F02",), "Transacciones: valor medio"),
    "340101d0": (("F03",), "Transacciones según residencia del comprador"),
    "32100500": (("O01",), "Libres iniciadas, mensual"),
    "32101000": (("O01", "O03"), "Libres terminadas, mensual"),
    "32200500": (("O01",), "Libres iniciadas, anual"),
    "32201000": (("O01", "O03"), "Libres terminadas, anual"),
    "31202000": (("O02",), "Calificaciones provisionales, mensual"),
    "31205000": (("O02", "O03"), "Calificaciones definitivas, mensual"),
    "31303000": (("O02",), "Calificaciones provisionales, anual"),
    "31306000": (("O02", "O03"), "Calificaciones definitivas, anual"),
    "33100500": (("O06",), "Parque de viviendas"),
    "33102000": (("O06",), "Parque de viviendas"),
}

# Boletín online del MITMS (construcción). El ejemplo provincial 09030810 no entra.
BOLC_FILES: dict[str, tuple[tuple[str, ...], str]] = {
    "09011600": (("O04",), "Certificados de fin de obra"),
    "09010600": (("O05",), "Visados de dirección de obra: nacional"),
}

# Eurostat: dataset -> (series, filtros, nota). Los filtros siguen los gráficos del plan.
EUROSTAT_DATASETS: dict[str, tuple[tuple[str, ...], dict[str, tuple[str, ...]], str]] = {
    "prc_hpi_q": (("P06",), {}, "Sin filtro de país: SIT-05 tiene selector de países"),
    "irt_st_m": (("F06",), {"geo": ("EA",)}, "Euríbor: int_rt=IRT_M12"),
    "yth_demo_030": (("D06",), {"geo": ("ES", "EU27_2020")}, "SIT-17: España y UE"),
    "ilc_lvho02": (
        ("R07",),
        {"hhcomp": ("TOTAL",), "rskpovth": ("TOTAL",)},
        "SIT-16: todos los países, solo el total de hogares y de renta",
    ),
    "ilc_lvho07a": (("R08",), {"geo": ("ES", "EU27_2020")}, "SIT-15: España y UE"),
    "ilc_lvho07c": (("R08",), {"geo": ("ES", "EU27_2020")}, "SIT-15: España y UE"),
    # Apartado Consecuencias (T03c): las trató T05f.
    "ilc_lvps08": (("D07",), {"geo": ("ES", "EU27_2020"), "sex": ("T",)}, "SIT-19: España y UE, todas las edades"),
    "ilc_lvho05a": (
        ("R09",),
        {"geo": ("ES", "EU27_2020"), "sex": ("T",)},
        "SIT-20: España y UE, todas las edades y los dos lados del umbral de pobreza",
    ),
}


def eurostat_url(dataset: str, filters: dict[str, tuple[str, ...]]) -> str:
    params = [("format", "JSON")] + [(dim, code) for dim, codes in filters.items() for code in codes]
    return f"{EUROSTAT.format(code=dataset)}?{urlencode(params)}"


def _from_tables(prefix: str, agency: str, method: str, pattern: str, files: dict) -> list[Source]:
    return [
        Source(f"{prefix}_{code.lower()}", agency, method, pattern.format(code=code), series, note)
        for code, (series, note) in files.items()
    ]


def _files() -> list[Source]:
    """Ficheros sueltos (T05e y T05g): SERPAVI, mapas, municipios, CGPJ, vivienda social de la OCDE y microdatos del
    Censo 2021."""
    sources: list[Source] = []
    sources.append(
        Source("mivau_serpavi", "MIVAU", "XLSX", SERPAVI_XLSX, ("A04",), "SERPAVI 2011-2024, unos 68 MB")
    )
    sources += [
        Source(f"mivau_g02_{level}", "MIVAU", "ZIP", G02_ZIP.format(code=code), ("G02",), "Capa shapefile")
        for level, code in (("provincias", "EGRN_Provincias_WM_20201021"), ("ccaa", "EGRN_CCAA_WM_20201021"))
    ]
    sources.append(
        Source("ine_codmun", "INE", "XLSX", INE_CODMUN, ("G01",), "Relación de municipios a 1 de enero de 2026")
    )
    sources += [
        Source(f"cgpj_{level}", "CGPJ", "XLSX", CGPJ_XLSX.format(name=quote(name)), ("F09",),
               f"Efecto de la crisis en los órganos judiciales, series por {label}, hasta el 2T 2026")
        for (level, name), label in zip(CGPJ_FILES.items(), ("provincias", "TSJ (comunidades autónomas)"))
    ]
    sources.append(
        Source("ocde_ph4_2", "OCDE", "XLSX", OCDE_AHD_XLSX.format(name="PH4-2-Social-rental-housing-stock.xlsx"),
               ("O11",), "Affordable Housing Database, PH4.2: parque de vivienda social en alquiler")
    )
    sources += [
        Source(f"ine_censo21_{kind}", "INE", "ZIP", CENSO21_MICRODATA.format(name=name), ("D08",), note,
               revalidate=kind == "personas")
        for kind, (name, note) in CENSO21_FILES.items()
    ]
    return sources


def _catastro() -> list[Source]:
    """R14 (T05h): padrón urbano de uso residencial del Catastro, un fichero por año y ámbito."""
    return [
        Source(f"catastro_p_spi_{level}_v_{year}", "Catastro", "CATASTRO-CSV",
               CATASTRO_CSV.format(year=year, name=f"P_SPI_{level}_V"), ("R14",),
               f"Padrón urbano, uso residencial, {year}: sujetos pasivos e inmuebles por tramo y personalidad, {label}")
        for year in CATASTRO_YEARS
        for level, label in CATASTRO_LEVELS.items()
    ]


def build_registry() -> tuple[Source, ...]:
    sources: list[Source] = []
    sources += _from_tables("ine", "INE", "INE-CSV", INE_CSV, INE_TABLES)
    sources += _from_tables("ine", "INE", "INE-PX", INE_PX, INE_PX_TABLES)
    sources += _from_tables("mivau", "MIVAU", "MIVAU-CSV", MIVAU_CSV, MIVAU_FILES)
    sources += _from_tables("bol", "MIVAU", "BOL-XLS", BOL_XLS, BOL_FILES)
    sources += _from_tables("bolc", "MITMS", "BOLC-XLS", BOLC_XLS, BOLC_FILES)
    sources.append(
        Source(
            "bde_si_1_5",
            "Banco de España",
            "BDE-CSV",
            BDE_CSV,
            ("A05", "A08", "F07", "F08", "O05", "O10", "P03", "R01"),
            "Tabla 1.5, 92 series en columnas. P08 (portales) está en el fichero y queda excluida",
        )
    )
    sources += [
        Source(f"eurostat_{name}", "Eurostat", "EUROSTAT", eurostat_url(name, filters), series, note)
        for name, (series, filters, note) in EUROSTAT_DATASETS.items()
    ]
    sources.append(Source("ocde_house_prices", "OCDE", "OCDE", OCDE, ("P07",), "Indicadores analíticos, todos los países"))
    sources.append(
        Source(
            "ine_api_tablas_ipc",
            "INE",
            "INE-API",
            INE_API_TABLES.format(code="IPC"),
            ("P09", "A05"),
            "Lista de tablas del IPC: busca el IPC por comunidad autónoma (SIT-01)",
        )
    )
    sources += _files()
    sources += _catastro()
    return tuple(sources)


REGISTRY: tuple[Source, ...] = build_registry()


def by_key() -> dict[str, Source]:
    return {source.key: source for source in REGISTRY}
