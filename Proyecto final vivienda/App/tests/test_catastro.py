"""Prueba el lector de la estadística de titularidad del Catastro (`src/data/catastro.py`) y la serie R14 (T05i): sin red.

Los CSV de ejemplo se crean al vuelo con la forma de los perfiles de la descarga (`data/raw/perfiles/catastro_*.md`):
`;`, CRLF, Windows-1252 (el de España, sin acentos) y la columna de año `EJERCICIO` en el de España de 2024 y `AREF`
en los demás. Sus cifras son inventadas y cuadran como las reales en un país de juguete con la G01 de ejemplo
(`tests/fixtures/ine_6150.csv`) sin el País Vasco: Andalucía (solo con Almería), Ceuta y Melilla. En el fichero de
España, dos titulares con una vivienda en dos comunidades cuentan como uno con dos viviendas (tramo de 2 a 5), como en
los ficheros reales. Los perfiles de la descarga y la G01 real (`data/processed/g01.csv`) sirven para comprobar la
cabecera y los nombres de los ficheros reales.
"""
import csv
import re
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from src.data import catastro, loaders, process
from src.data.fetch import FIELDS
from src.data.mivau import PlaceIndex
from src.data.series_ficheros import R14
from src.data.sources import CATASTRO_YEARS, REGISTRY, by_key
from src.data.specs import Table
from tests.conftest import CONSULTED, make_raw
from tests.test_process import PROFILES, ROOT, read_profile

FIXTURES = Path(__file__).parent / "fixtures"
G01 = ROOT / "data" / "processed" / "g01.csv"
HOMES_PER_HOLDER = {"HASTA_1": 1, "HASTA_5": 3, "HASTA_10": 7, "HASTA_25": 15, "HASTA_100": 40, "MAYOR_100": 150}
# Titulares de cada tipo por tramo (de 1 a más de 100), que se multiplican por la escala de cada territorio.
BASE = {"PF": (100, 30, 3, 1, 0, 0), "PJ": (10, 4, 2, 1, 1, 1), "PE": (2, 1, 0, 0, 0, 0), "PD": (3, 1, 0, 0, 0, 0)}
REGIONS = [("Andalucía",), ("Ceuta",), ("Melilla",)]
PROVINCES = [("Andalucía", "Almería"), ("Ceuta", "Ceuta"), ("Melilla", "Melilla")]
PROVINCE_CCAA = {"04": "01", "48": "16", "51": "18", "52": "19"}  # la G01 de ejemplo
FILES = {"nacional": "total", "ccaa": "aut", "provincia": "prov"}


@pytest.fixture(scope="module")
def names() -> dict:
    return process.g01_names(process.build_regions(FIXTURES))


def with_totals(cells: dict[str, int]) -> dict[str, int]:
    measures = (catastro.HOLDERS, catastro.HOMES)
    return {**cells, **{catastro.TOTALS[m]: sum(cells[name] for name in catastro.cells(m)) for m in measures}}


def row(scale: int) -> dict[str, int]:
    """Cifras de un territorio: `BASE` por `scale`, con las viviendas por titular de cada tramo."""
    cells = {}
    for kind, counts in BASE.items():
        for bracket, count in zip(catastro.BRACKETS, counts):
            cells[catastro.column(catastro.HOLDERS, kind, bracket)] = count * scale
            cells[catastro.column(catastro.HOMES, kind, bracket)] = count * scale * HOMES_PER_HOLDER[bracket]
    return with_totals(cells)


def spain(parts: list[dict[str, int]]) -> dict[str, int]:
    """La suma de las comunidades, con dos personas físicas de una vivienda contadas como una de dos."""
    cells = {name: sum(part[name] for part in parts) for name in catastro.cells(catastro.HOLDERS)
             + catastro.cells(catastro.HOMES)}
    for measure, one, few in ((catastro.HOLDERS, 2, 1), (catastro.HOMES, 2, 2)):
        cells[catastro.column(measure, "PF", "HASTA_1")] -= one
        cells[catastro.column(measure, "PF", "HASTA_5")] += few
    return with_totals(cells)


def regions(year: int) -> list[dict[str, int]]:
    return [row(10 + year - 2024), row(1), row(2)]


def write_csv(path: Path, year: int, level: str, places: list[tuple[str, ...]], rows: list[dict[str, int]],
              year_column: str = "AREF") -> Path:
    header = catastro.expected_columns(level, year_column)
    lines = [";".join(header)]
    for place, cells in zip(places, rows):
        lines.append(";".join([str(year), *place, *(str(cells[name]) for name in header[1 + len(place):])]))
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii" if level == "nacional" else "cp1252"))
    return path


def sample_files(raw: Path) -> list[Path]:
    """Los nueve ficheros de R14 con el nombre del registro."""
    paths = []
    for year in CATASTRO_YEARS:
        files = {"nacional": ([()], [spain(regions(year))]), "ccaa": (REGIONS, regions(year)),
                 "provincia": (PROVINCES, regions(year))}
        for level, (places, rows) in files.items():
            column = "EJERCICIO" if (level, year) == ("nacional", 2024) else "AREF"
            path = raw / by_key()[f"catastro_p_spi_{FILES[level]}_v_{year}"].filename
            paths.append(write_csv(path, year, level, places, rows, column))
    return paths


def value(data: pd.DataFrame, code: str, measure: str, kind: str, bracket: str) -> float:
    rows = data[(data["codigo"] == code) & (data["medida"] == measure) & (data["tipo_titular"] == kind)
                & (data["tramo"] == bracket)]
    return rows["valor"].item()


# --- El lector --------------------------------------------------------------------------------------

def test_a_file_gives_its_totals_and_each_type_and_bracket_in_long_format(tmp_path: Path, names: dict) -> None:
    path = write_csv(tmp_path / "aut.csv", 2026, "ccaa", REGIONS, regions(2026))
    data = catastro.read_csv(path, names, "2026")
    assert list(data.columns) == catastro.COLUMNS and len(data) == 3 * 2 * 25
    assert set(data["periodo"]) == {"2026"} and set(data["nivel"]) == {"ccaa"}
    assert data.drop_duplicates("codigo")[["codigo", "territorio"]].values.tolist() == [
        ["01", "Andalucía"], ["18", "Ceuta"], ["19", "Melilla"]]
    assert set(data["tramo"]) == {"Total", "1", "2 a 5", "6 a 10", "11 a 25", "26 a 100", "Más de 100"}
    assert set(data["tipo_titular"]) == {"Total", *catastro.TYPES.values()}
    assert value(data, "01", "Titulares", "Persona física", "1") == 100 * 12
    assert value(data, "01", "Viviendas", "Persona jurídica privada", "Más de 100") == 12 * 150
    assert value(data, "19", "Titulares", "Total", "Total") == 2 * sum(sum(counts) for counts in BASE.values())
    assert data.attrs["comprobaciones"] == [
        "3 comunidades y ciudades autónomas, 2026: en cada fila, los tramos suman el total de titulares y el de "
        "viviendas, y las viviendas por titular de cada tramo caen dentro de él."]
    assert data.attrs["detalle"] == {"columna_periodo": "AREF", "codificacion": "cp1252"}


def test_the_spain_file_of_2024_names_its_year_ejercicio(tmp_path: Path, names: dict) -> None:
    path = write_csv(tmp_path / "total.csv", 2024, "nacional", [()], [spain(regions(2024))], "EJERCICIO")
    data = catastro.read_csv(path, names, "2024")
    assert set(zip(data["nivel"], data["codigo"], data["territorio"])) == {("nacional", "00", "España")}
    assert data.attrs["detalle"] == {"columna_periodo": "EJERCICIO", "codificacion": "utf-8"}


def test_cumulative_brackets_make_the_reading_fail(tmp_path: Path, names: dict) -> None:
    """Si "HASTA_5" contara también a los de una vivienda (intervalos acumulados), los tramos no sumarían el total o
    las viviendas por titular no cabrían en el tramo: el lector falla en vez de dar cifras malas."""
    cumulative = dict(row(1))
    for measure in (catastro.HOLDERS, catastro.HOMES):
        cumulative[catastro.column(measure, "PF", "HASTA_5")] += cumulative[catastro.column(measure, "PF", "HASTA_1")]
    with pytest.raises(ValueError, match=r"3 cifras no cuadran con tramos no acumulados \(¿tramos acumulados"):
        catastro.read_csv(write_csv(tmp_path / "a.csv", 2026, "nacional", [()], [cumulative]), names, "2026")
    adjusted = with_totals({name: number for name, number in cumulative.items()
                            if name not in catastro.TOTALS.values()})
    with pytest.raises(ValueError, match="España: 130 titulares PF del tramo 2 a 5 con 190 viviendas"):
        catastro.read_csv(write_csv(tmp_path / "b.csv", 2026, "nacional", [()], [adjusted]), names, "2026")


def test_another_year_header_or_number_format_makes_the_reading_fail(tmp_path: Path, names: dict) -> None:
    path = write_csv(tmp_path / "aut.csv", 2026, "ccaa", REGIONS, regions(2026))
    with pytest.raises(ValueError, match=r"el año del fichero \(2026\) no es el del registro \(2025\)"):
        catastro.read_csv(path, names, "2025")
    with pytest.raises(ValueError, match="necesita G01"):
        catastro.read_csv(path, None, "2026")
    text = path.read_bytes().decode("cp1252")
    short = tmp_path / "corto.csv"
    short.write_bytes("\r\n".join(line.rsplit(";", 1)[0] for line in text.splitlines()).encode("cp1252"))
    with pytest.raises(ValueError, match=r"Faltan: \['I_U_PD_MAYOR_100'\]\. Sobran: ninguna"):
        catastro.read_csv(short, names, "2026")
    both = tmp_path / "dos_anos.csv"
    both.write_bytes(text.replace("AREF;", "AREF;EJERCICIO;").replace("2026;", "2026;2026;").encode("cp1252"))
    with pytest.raises(ValueError, match=r"una columna de año \(AREF o EJERCICIO\) y hay \['AREF', 'EJERCICIO'\]"):
        catastro.read_csv(both, names, "2026")
    thousands = tmp_path / "miles.csv"
    cells = dict(regions(2026)[0], NUM_SUJETOS_PASIVOS="1.234")
    write_csv(thousands, 2026, "ccaa", REGIONS, [cells, *regions(2026)[1:]])
    with pytest.raises(ValueError, match="1 celdas no son enteros, como NUM_SUJETOS_PASIVOS = '1.234'"):
        catastro.read_csv(thousands, names, "2026")


@pytest.mark.parametrize(("places", "message"), [
    ([("Andalucia Oriental",), ("Ceuta",), ("Melilla",)], r"sin código en G01 \(ccaa\): Andalucia Oriental"),
    ([("Andalucía",), ("Ceuta",)], r"Faltan: \['19'\]"),
    ([*REGIONS, ("País Vasco",)], r"Forales: \['16'\]"),
    ([*REGIONS, ("Ceuta",)], r"Repetidos: \['18'\]"),
])
def test_places_outside_the_scope_of_the_statistic_make_the_reading_fail(tmp_path: Path, names: dict,
                                                                         places: list, message: str) -> None:
    """Fuera de G01, sin un territorio de régimen común, con el País Vasco o Navarra o con un territorio repetido."""
    rows = [row(index + 1) for index in range(len(places))]
    with pytest.raises(ValueError, match=message):
        catastro.read_csv(write_csv(tmp_path / "aut.csv", 2026, "ccaa", places, rows), names, "2026")


def test_the_community_of_each_province_must_be_in_g01(tmp_path: Path, names: dict) -> None:
    places = [("Andalusia", "Almería"), ("Ceuta", "Ceuta"), ("Melilla", "Melilla")]
    path = write_csv(tmp_path / "prov.csv", 2026, "provincia", places, regions(2026))
    with pytest.raises(ValueError, match=r"sin código en G01 \(provincia\): comunidad Andalusia"):
        catastro.read_csv(path, names, "2026")


# --- España, comunidades y provincias ----------------------------------------------------------------

def read_all(raw: Path, names: dict) -> pd.DataFrame:
    frames = [catastro.read_csv(path, names, path.stem.rsplit("_", 1)[1]) for path in sample_files(raw)]
    return pd.concat(frames, ignore_index=True)


def test_levels_check_compares_homes_holders_and_single_province_regions(tmp_path: Path, names: dict) -> None:
    data = read_all(tmp_path, names)
    checks, warnings = catastro.levels_check(data, PROVINCE_CCAA)
    assert warnings == []
    assert checks == [
        "Viviendas: comunidades y provincias suman las de España, y las provincias de cada comunidad, las de su "
        "comunidad, en total y por tipo de titular (75 de 75 sumas cuadran).",
        "Titulares: cada ámbito cuenta a un titular una vez dentro de su territorio, así que las partes suman más que "
        "España: las comunidades, 1 en 2024, 1 en 2025 y 1 en 2026; las provincias, 1 en 2024, 1 en 2025 y 1 en 2026.",
        "Las 2 comunidades de una sola provincia dan las mismas cifras en el fichero de comunidades y en el de "
        "provincias."]


def test_levels_check_warns_when_the_files_do_not_add_up(tmp_path: Path, names: dict) -> None:
    data = read_all(tmp_path, names)
    almeria = (data["codigo"] == "04") & (data["periodo"] == "2026") & (data["medida"] == "Viviendas")
    data.loc[almeria & (data["tipo_titular"] == "Persona física") & (data["tramo"] == "1"), "valor"] += 5
    ceuta = (data["nivel"] == "ccaa") & (data["codigo"] == "18") & (data["periodo"] == "2025")
    data.loc[ceuta & (data["medida"] == "Titulares") & (data["tipo_titular"] == "Total"), "valor"] = 0
    checks, warnings = catastro.levels_check(data, PROVINCE_CCAA)
    assert "(73 de 75 sumas cuadran)" in checks[0] and checks[-1].endswith("provincias, salvo 1.")
    # Andalucía (escala 12) tiene 12 × 226 = 2.712 viviendas de personas físicas; Ceuta, 226, y Melilla, 452.
    assert warnings[0] == ("Viviendas: hay sumas que no cuadran (2), como 2026, provincias y España, Persona física: "
                           "3.395 y 3.390; 2026, provincias de 01 y su comunidad, Persona física: 2.717 y 2.712.")
    # 2025: Andalucía (escala 11), 1.760 titulares; Melilla, 320; España, 2.239 (las tres comunidades menos uno).
    assert warnings[1] == ("Titulares: hay sumas por debajo del territorio que las contiene (1), como 2025, "
                           "comunidades: 159 menos que España. ¿Cambió la forma de contar?")
    assert warnings[2] == "Comunidades de una sola provincia con cifras distintas en los dos ficheros: 18."


# --- La serie en el tratamiento -----------------------------------------------------------------------

@pytest.fixture(scope="module")
def r14_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Tratamiento de R14 sobre los nueve ficheros de ejemplo, con su fila en el manifiesto."""
    folder = tmp_path_factory.mktemp("r14")
    raw, manifest = make_raw(folder, set())
    with manifest.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        for path in sample_files(raw):
            key = path.stem
            digest = process.sha256_of(path)
            writer.writerow({"clave": key, "url": by_key()[key].url, "estado": "ok", "sha256": digest,
                             "fecha_utc": CONSULTED, "sha256_ok": digest, "fecha_ok": CONSULTED})
    process.run({"R14"}, raw=raw, processed=folder / "processed", manifest_path=manifest, today=date(2026, 10, 26))
    return folder / "processed"


def test_r14_is_treated_with_the_checks_of_the_reader_and_of_the_levels(r14_folder: Path) -> None:
    meta = loaders.read_metadata(r14_folder)["R14"]
    assert (meta["estado"], meta["error"], meta["avisos"]) == ("ok", "", [])
    assert meta["columnas"] == list(R14.output_columns) and meta["filas"] == 3 * (1 + 3 + 3) * 50
    assert meta["fuente"] == "Dirección General del Catastro"
    assert meta["unidad"] == {"columna": "medida", "valores": {"Titulares": "Titulares", "Viviendas": "Viviendas"}}
    assert meta["periodos"] == {"anual": ["2024", "2026"]} and meta["ultimo_periodo"] == "2026"
    assert len(meta["tablas"]) == 9 and all(table["coincide_con_manifiesto"] for table in meta["tablas"])
    first = meta["tablas"][0]
    assert first["nombre"] == ("estadística de titularidad catastral, uso residencial, España sin el País Vasco ni "
                               "Navarra, 2024")
    assert first["detalle"] == {"columna_periodo": "EJERCICIO", "codificacion": "utf-8"}
    checks = meta["comprobaciones"]
    assert len(checks) == 9 + 3 and checks[0].startswith("catastro_p_spi_total_v_2024: España, 2024: en cada fila")
    assert checks[-3].endswith("(75 de 75 sumas cuadran).")
    index = (r14_folder / process.INDEX).read_text(encoding="utf-8")
    assert "catastro_p_spi" not in index.split("## Tablas del registro sin tratar")[1]


def test_r14_controls_find_their_cell_or_compute_their_figure(r14_folder: Path) -> None:
    """Los valores de control son los del fichero real: con las cifras de ejemplo difieren, pero cada uno encuentra su
    celda (Madrid no está en la G01 de ejemplo) o calcula su cifra."""
    controls = loaders.read_metadata(r14_folder)["R14"]["controles"]
    assert len(controls) == len(R14.controls)
    states = {control["control"]: control["estado"] for control in controls}
    assert states.pop("nivel = ccaa, codigo = 13, medida = Titulares, tipo_titular = Total, tramo = Total, "
                      "periodo = 2026") == "sin dato"
    assert set(states.values()) == {"difiere"}
    share = next(c for c in controls if c["control"].startswith("Personas físicas titulares con una sola vivienda"))
    # Personas físicas en España: 15 × 134 de las tres comunidades, menos una; con una vivienda, 15 × 100 menos dos.
    assert share["obtenido"] == round(100 * 1498 / 2009, 6)


def test_r14_loads_with_its_footnote(r14_folder: Path) -> None:
    data = loaders.read_series("R14", r14_folder)
    assert list(data.columns) == [*R14.output_columns, "fecha", "frecuencia"]
    assert set(data["frecuencia"]) == {"A"}
    meta = loaders.read_metadata(r14_folder)
    assert loaders.source_note("R14", meta=meta, tables={"R14": {"p_spi_total_v_2026", "p_spi_aut_v_2026"}}) == (
        "Fuente: Dirección General del Catastro, estadística de titularidad catastral, uso residencial, España sin el "
        "País Vasco ni Navarra, 2026, estadística de titularidad catastral, uso residencial, comunidades autónomas, "
        "2026 (R14), último periodo: 2026. Consulta: 12 de octubre de 2026.")


def test_the_reader_takes_only_the_year_of_each_file(tmp_path: Path, names: dict) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    sample_files(raw)
    for table in (Table("catastro_p_spi_total_v_2026"), Table("catastro_p_spi_total_v_2026", period="2026",
                                                              levels=("ccaa",))):
        with pytest.raises(ValueError, match="piden `period` \\(su año\\) y no admiten"):
            process.read_source(table, raw, names)
    data = process.read_source(Table("catastro_p_spi_total_v_2026", period="2026"), raw, names)
    assert set(data["periodo"]) == {"2026"}


def test_each_file_must_be_of_the_level_of_its_key(tmp_path: Path, names: dict) -> None:
    """El ámbito de la cabecera tiene que ser el de la clave: el fichero de comunidades bajo la clave de España no deja
    a R14 sin España ese año, hace fallar la lectura (revisión de T05i, 2026-10-27)."""
    assert {source.key: catastro.key_level(source.key) for source in CATASTRO_SOURCES} == {
        source.key: level_of(source.key) for source in CATASTRO_SOURCES}
    with pytest.raises(ValueError, match="no es la clave de un fichero de la estadística"):
        catastro.key_level("catastro_p_spi_mun_v_2026")
    raw = tmp_path / "raw"
    raw.mkdir()
    paths = {path.stem: path for path in sample_files(raw)}
    paths["catastro_p_spi_total_v_2025"].write_bytes(paths["catastro_p_spi_aut_v_2025"].read_bytes())
    with pytest.raises(ValueError, match="es un fichero de comunidades y su clave es la de España"):
        process.read_source(Table("catastro_p_spi_total_v_2025", period="2025"), raw, names)


def test_r14_reads_every_catastro_file_of_the_registry_with_its_year() -> None:
    registered = {source.key for source in REGISTRY if source.method == "CATASTRO-CSV"}
    assert {table.key: table.period for table in R14.tables} == {key: key.rsplit("_", 1)[1] for key in registered}


def test_the_data_workflow_runs_and_tests_the_catastro_reader() -> None:
    text = (ROOT / ".github" / "workflows" / "datos.yml").read_text(encoding="utf-8")
    assert '- "src/data/catastro.py"' in text and "tests/test_catastro.py" in text


# --- Los ficheros reales: perfiles de la descarga y G01 -------------------------------------------------

CATASTRO_SOURCES = [source for source in REGISTRY if source.method == "CATASTRO-CSV"]
LISTED = re.compile(r"^- \*\*CCAANOM\*\*: \d+ valores distintos.*\n  - Valores: (.+)$", re.M)


def level_of(key: str) -> str:
    return next(level for level, name in FILES.items() if f"_{name}_" in key)


@pytest.mark.parametrize("source", CATASTRO_SOURCES, ids=lambda source: source.key)
def test_downloaded_headers_and_years_are_the_ones_the_reader_expects(source) -> None:
    columns = read_profile(source.key)
    year = next(name for name in catastro.YEAR if name in columns)
    assert list(columns) == catastro.expected_columns(level_of(source.key), year)
    assert columns[year]["valores"] == {source.key.rsplit("_", 1)[1]}


def real_index() -> PlaceIndex:
    if not G01.exists():
        pytest.skip("sin G01 tratada")
    return PlaceIndex(process.g01_names(pd.read_csv(G01, dtype=str, keep_default_na=False)))


@pytest.mark.parametrize("source", [s for s in CATASTRO_SOURCES if level_of(s.key) != "nacional"],
                         ids=lambda source: source.key)
def test_downloaded_names_have_a_code_in_g01_and_cover_the_common_regime(source) -> None:
    """Las 17 comunidades del fichero (15 y Ceuta y Melilla) tienen código en G01 y son todas las de G01 salvo el País
    Vasco y Navarra. En el de provincias, cada comunidad trae tantas provincias como en G01 (el perfil no lista las 48)."""
    index = real_index()
    g01 = pd.read_csv(G01, dtype=str, keep_default_na=False)
    listed = LISTED.search((PROFILES / f"{source.key}.md").read_text(encoding="utf-8"))[1]
    counts = {name: int(count) for name, count in re.findall(r"(.+?) \((\d+)\)(?:; |$)", listed)}
    codes = {index.find("ccaa", name)[0]: count for name, count in counts.items() if index.find("ccaa", name)}
    assert len(codes) == len(counts), set(counts) - {name for name in counts if index.find("ccaa", name)}
    assert set(codes) == set(g01.loc[g01["nivel"] == "ccaa", "codigo"]) - catastro.FORAL["ccaa"]
    if level_of(source.key) == "provincia":
        provinces = g01[(g01["nivel"] == "provincia") & ~g01["codigo"].isin(catastro.FORAL["provincia"])]
        assert codes == provinces["codigo_ccaa"].value_counts().to_dict()
        assert read_profile(source.key)["PROVINCIA"]["distintos"] == len(provinces) == 48
    else:
        assert set(codes.values()) == {1}
