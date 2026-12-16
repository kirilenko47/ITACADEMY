"""Comprueba el registro de ficheros (`src/data/sources.py`) contra el catálogo (`docs/DATASETS.md`).

Sin red: compara texto. Falla si una tabla del INE o un código del Boletín online del catálogo
no está en el registro (o al revés), si un fichero apunta a la serie equivocada, si una URL no
sigue el patrón de su método o sale de los dominios oficiales, o si entra una serie excluida.
"""
import re
from urllib.parse import parse_qs, urlparse

from src.data.sources import CATASTRO_YEARS, CENSO21_MICRODATA, FORMATS, OFFICIAL_DOMAINS, REGISTRY
from tests.test_datasets_catalog import method_keys, section, series_rows

BOL_CODE = re.compile(r"\b\d[0-9a-z]{7}\b")
INE_TABLE = re.compile(r"(?<![\d–])\d{4,5}(?![\d–])")  # los años de un rango ("2026–2076") no son tablas
PROVINCIAL_EXAMPLE = "09030810"  # tabla 21 de Barcelona: ejemplo de O05, no se descarga
# Métodos con patrón de URL fijo. XLSX y ZIP son URL directas (sección 9): una carpeta por fuente.
AUTOMATIC = {"INE-CSV", "INE-PX", "MIVAU-CSV", "BOL-XLS", "BOLC-XLS", "BDE-CSV", "EUROSTAT", "OCDE", "CATASTRO-CSV"}
URL_PATTERNS = {
    "INE-CSV": "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/",
    "INE-PX": "https://www.ine.es/jaxi/files/tpx/es/csv_bdsc/",
    "INE-API": "https://servicios.ine.es/wstempus/js/ES/",
    "MIVAU-CSV": "https://cdn.mivau.gob.es/portal-web-mivau/Datos_MIVAU/CSV/",
    "BOL-XLS": "https://apps.fomento.gob.es/BoletinOnline2/sedal/",
    "BOLC-XLS": "https://apps.fomento.gob.es/BoletinOnline/sedal/",
    "BDE-CSV": "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/",
    "EUROSTAT": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/",
    "OCDE": "https://sdmx.oecd.org/public/rest/data/",
    "CATASTRO-CSV": "https://www.catastro.hacienda.gob.es/documentos/estadisticas/propietarios/",
    "XLSX": (
        "https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/",
        "https://www.ine.es/daco/daco42/codmun/",
        "https://www.poderjudicial.es/stfls/ESTADISTICA/FICHEROS/Crisis/",
        "https://webfs.oecd.org/els-com/Affordable_Housing_Database/",
    ),
    "ZIP": (
        "https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/",
        "https://www.ine.es/ftp/microdatos/censopv/cen21/",
    ),
}
# Series con fichero de URL directa (sección 9): el catálogo no da un patrón que el test pueda buscar.
DIRECT = ("A04", "G01", "G02", "F09", "O11")


def catalog() -> dict[str, list[str]]:
    return {row[0]: row for row in series_rows()}


def code_of(url: str) -> str:
    """Último tramo de la ruta, sin extensión: tabla del INE, código de fichero o dataset."""
    return urlparse(url).path.rsplit("/", 1)[-1].rsplit(".", 1)[0]


def registry_codes(*methods: str) -> set[str]:
    return {code_of(s.url) for s in REGISTRY if not methods or s.method in methods}


def by_dataset(name: str):
    return next(s for s in REGISTRY if s.method == "EUROSTAT" and code_of(s.url) == name)


def test_keys_urls_and_filenames_are_unique() -> None:
    for attribute in ("key", "url", "filename"):
        values = [getattr(s, attribute) for s in REGISTRY]
        repeated = sorted({v for v in values if values.count(v) > 1})
        assert not repeated, f"Valores de {attribute} repetidos en el registro: {repeated}"


def test_methods_exist_in_catalog_section_2() -> None:
    keys = method_keys()
    for source in REGISTRY:
        assert source.method in keys, f"{source.key}: método {source.method!r} no definido en DATASETS.md"
        assert source.method in FORMATS, f"{source.key}: método sin formato esperado"


def test_urls_follow_the_pattern_of_their_method() -> None:
    for source in REGISTRY:
        assert source.url.startswith(URL_PATTERNS[source.method]), f"{source.key}: {source.url}"


def test_series_exist_and_are_not_excluded() -> None:
    rows = catalog()
    for source in REGISTRY:
        assert source.series, f"{source.key}: sin series"
        for sid in source.series:
            assert sid in rows, f"{source.key}: la serie {sid} no está en el catálogo"
            assert not rows[sid][6].endswith("excluida"), f"{source.key}: la serie {sid} está excluida"


def test_each_code_is_in_the_catalog_row_of_its_series() -> None:
    """Un fichero apunta a la serie cuya fila del catálogo cita su tabla, código o dataset."""
    rows = catalog()
    for source in REGISTRY:
        if source.method in {"BDE-CSV", "INE-API", "XLSX", "ZIP", "OCDE"}:
            continue
        code = code_of(source.url)
        cited = [sid for sid in source.series if code in rows[sid][2] + " " + rows[sid][4]]
        assert cited, f"{source.key}: {code} no sale en la fila de {source.series} del catálogo"


def test_census_microdata_serve_d08() -> None:
    """D08 sale de los microdatos del Censo 2021 y de su diseño de registro (T05g): la fila del catálogo los cita y la
    sección 9 da sus URL."""
    files = {s.key: s for s in REGISTRY if s.url.startswith(CENSO21_MICRODATA.format(name=""))}
    assert set(files) == {"ine_censo21_personas", "ine_censo21_personas_diseno"}
    assert all(s.method == "ZIP" and s.series == ("D08",) for s in files.values())
    row = catalog()["D08"]
    assert "microdatos" in row[2] and "ZIP" in row[4]
    assert all(s.url in section(9) for s in files.values())


def test_catastro_files_serve_r14() -> None:
    """R14 sale del padrón urbano de uso residencial del Catastro (T05h): los ficheros `_V` (los `_U` son de todo
    inmueble urbano), con la URL que arma la página (`abrecsv`), y por cada año los tres ámbitos de SIT-24: España,
    comunidades y provincias. La fila del catálogo cita el método y los años."""
    files = [s for s in REGISTRY if s.method == "CATASTRO-CSV"]
    assert files and all(s.series == ("R14",) for s in files)
    base = "https://www.catastro.hacienda.gob.es/documentos/estadisticas/propietarios/"
    assert f"{base}2026/P_SPI_total_V.csv" in {s.url for s in files}
    expected = {f"{base}{year}/P_SPI_{level}_V.csv" for year in CATASTRO_YEARS for level in ("total", "aut", "prov")}
    assert {s.url for s in files} == expected
    row = catalog()["R14"]
    assert "CATASTRO-CSV" in row[4] and all(str(year) in row[4] for year in CATASTRO_YEARS)


def test_only_official_domains() -> None:
    for source in REGISTRY:
        host = urlparse(source.url).hostname or ""
        assert source.url.startswith("https://"), f"{source.key}: la URL no usa https"
        assert any(host == d or host.endswith("." + d) for d in OFFICIAL_DOMAINS), f"{source.key}: {host}"
        assert "registradores" not in source.url, f"{source.key}: Registradores no declara licencia abierta"


def test_ine_tables_match_the_catalog_both_ways() -> None:
    catalog_tables: dict[str, str] = {}
    for sid, row in catalog().items():
        if row[2].startswith("INE") and not row[6].endswith("excluida"):
            catalog_tables.update({table: sid for table in INE_TABLE.findall(row[2])})
    registered = registry_codes("INE-CSV", "INE-PX")
    missing = sorted(f"{catalog_tables[t]}: {t}" for t in set(catalog_tables) - registered)
    extra = sorted(registered - set(catalog_tables))
    assert not missing, f"Tablas del INE del catálogo que faltan en el registro: {missing}"
    assert not extra, f"Tablas del INE del registro que el catálogo no cita: {extra}"


def test_every_bulletin_code_is_registered() -> None:
    codes = registry_codes("BOL-XLS", "BOLC-XLS")
    missing = []
    for sid, row in catalog().items():
        if row[6].endswith("excluida"):
            continue
        found = set(BOL_CODE.findall(row[2] + " " + row[4])) - {PROVINCIAL_EXAMPLE}
        missing += [f"{sid}: {c}" for c in sorted(found - codes)]
    assert not missing, f"Códigos del Boletín online del catálogo que faltan en el registro: {missing}"
    assert PROVINCIAL_EXAMPLE not in codes


def test_bulletin_paths_split_housing_and_construction() -> None:
    """Vivienda (MIVAU) va por BoletinOnline2; construcción (MITMS, códigos 09…) por BoletinOnline."""
    for source in REGISTRY:
        if source.method == "BOL-XLS":
            assert not code_of(source.url).startswith("09"), source.key
        if source.method == "BOLC-XLS":
            assert code_of(source.url).startswith("09"), source.key


def test_every_automatic_series_has_a_file() -> None:
    covered = {sid for source in REGISTRY for sid in source.series}
    missing = []
    for sid, row in catalog().items():
        methods = set(re.findall(r"[A-Z]+(?:-[A-Z]+)?", row[4])) & AUTOMATIC
        if methods and not row[6].endswith("excluida") and sid not in covered:
            missing.append(sid)
    for sid in DIRECT:
        if sid not in covered:
            missing.append(sid)
    assert not missing, f"Series con descarga automática sin fichero en el registro: {missing}"


def test_eurostat_filters_serve_the_plan() -> None:
    """SIT-05 y SIT-16 comparan países; SIT-15, SIT-17, SIT-19 y SIT-20, España y la UE; F06 es el Euríbor (zona del euro)."""
    for name in ("prc_hpi_q", "ilc_lvho02"):
        assert "geo" not in parse_qs(urlparse(by_dataset(name).url).query), name
    for name in ("ilc_lvho07a", "ilc_lvho07c", "yth_demo_030", "ilc_lvps08", "ilc_lvho05a"):
        assert set(parse_qs(urlparse(by_dataset(name).url).query)["geo"]) == {"ES", "EU27_2020"}, name
    assert parse_qs(urlparse(by_dataset("irt_st_m").url).query)["geo"] == ["EA"]


def test_ocde_query_covers_other_countries() -> None:
    """CAU-18 compara España con otros países de la OCDE: la consulta no fija el país."""
    ocde = next(s for s in REGISTRY if s.method == "OCDE")
    assert "/.Q..?" in ocde.url


def test_excluded_series_p08_is_not_registered() -> None:
    assert all("P08" not in source.series for source in REGISTRY)
