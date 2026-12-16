"""Prueba los perfiles (`src/data/profile.py`) con los ficheros de `tests/fixtures/`: sin red."""
import io
import shutil
import zipfile
from pathlib import Path

from openpyxl import Workbook

from src.data import profile
from src.data.sources import by_key
from tests.shapes import shapefile_zip, square

FIXTURES = Path(__file__).parent / "fixtures"
ROW = {"fecha_utc": "2026-10-12T00:00:00Z", "sha256": "0" * 64}


def make_profile(key: str, content: bytes | None = None) -> str:
    data = content if content is not None else (FIXTURES / by_key()[key].filename).read_bytes()
    text, _ = profile.profile_text(by_key()[key], data, ROW)
    return text


def xlsx_bytes(book: Workbook) -> bytes:
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def test_ine_csv_profile_lists_columns_and_periods() -> None:
    text = make_profile("ine_79563")
    assert "Separador: `;`" in text and "utf-8-sig" in text and "punto de miles y coma decimal" in text
    assert "**Periodo**" in text and "01 Andalucía (2)" in text
    assert "Columna del valor: **Total** (7 filas con dato)" in text
    assert "Series: P01" in text


def test_periods_with_data_exclude_empty_values() -> None:
    """El INE publica el periodo siguiente vacío (`""`): no es el último dato."""
    text = make_profile("ine_79563")
    assert "Periodos: 2025T2 … 2026T3" in text
    assert "Periodos con dato: 2025T2 … 2026T2" in text


def test_ine_periods_are_sorted_by_date() -> None:
    text = make_profile("ine_60135")
    assert "Periodos: 1 de enero de 2021 … 1 de julio de 2026" in text
    assert "Lista: 1 de enero de 2021, 1 de octubre de 2025, 1 de enero de 2026, 1 de abril de 2026" in text


def test_numeric_columns_give_min_max_and_zeros() -> None:
    many = "Periodo;Total\n" + "".join(f"{2000 + i}M01;{i}.{i:03d},5\n" for i in range(1, 60)) + "2060M01;0\n"
    text = make_profile("ine_79563", ("﻿" + many).encode("utf-8"))
    assert "Numérica: mínimo 0, máximo 59059.5, 1 ceros." in text
    assert "Ejemplos distintos: 1.001,5, 2.002,5" in text


def test_mivau_csv_with_comma_separator() -> None:
    text = make_profile("mivau_vdp004_01")
    assert "Separador: `,`" in text and "Números: punto decimal" in text
    assert "TOTAL NACIONAL" in text and "PMS Menor 1000 hab (2)" in text


def test_bde_profile_lists_official_series_with_first_and_last_value() -> None:
    text = make_profile("bde_si_1_5")
    assert "cp1252" in text and "Separador: `,`" in text and "Decimal: punto" in text
    assert "SI_1_5.43" in text and "Años" in text
    assert "| Primera fecha con dato | Último dato | Fecha del último dato |" in text
    assert "| MAR 2026 | 8.36 | JUN 2026 |" in text  # primera fecha, último dato y su fecha
    assert "| MAR 2026 | 3.0 | MAR 2026 |" in text  # la serie 2 no tiene dato en junio ("_")
    assert "Última fecha: JUN 2026" in text  # las filas FUENTE y NOTAS no son datos
    assert "- SI_1_5.63: Elaborado por el Banco de España a partir de datos del INE" in text


def test_bde_profile_hides_values_of_unofficial_or_unlicensed_sources() -> None:
    """Regla de fuentes oficiales: el perfil no guarda cifras de portales ni de Registradores."""
    text = make_profile("bde_si_1_5")
    assert "| Idealista |  | omitido: fuente no oficial |  |" in text
    assert "omitido: fuente oficial sin licencia abierta declarada" in text
    assert "3136" not in text and "2999" not in text and "305" not in text
    assert "Nota de un portal privado" not in text
    assert "Columnas con cifras omitidas (fuente no oficial o sin licencia abierta): 2." in text


def test_bde_decimal_example_comes_from_an_official_column() -> None:
    rows = [
        '"CÓDIGO DE LA SERIE","D_PORTAL","D_IPV"',
        '"ALIAS DE LA SERIE","SI_1_5.12","SI_1_5.1"',
        '"MAR 2026","2999.5","12"',
        '"JUN 2026","3001.5","12.2"',
        '"FUENTE","Idealista","Instituto Nacional de Estadística"',
    ]
    text = make_profile("bde_si_1_5", "\n".join(rows).encode("cp1252"))
    assert "Decimal: punto (ejemplo: `12.2`)" in text  # el primer valor con punto de una columna oficial
    assert "2999" not in text and "3001" not in text


def test_eurostat_profile_lists_dimensions() -> None:
    text = make_profile("eurostat_ilc_lvho07a")
    assert "Actualizado: 2026-09-30" in text and "EU27_2020" in text and "2024 … 2025" in text


def test_ocde_profile_lists_dimensions() -> None:
    text = make_profile("ocde_house_prices")
    assert "Observaciones: 7" in text and "RHP (Real house prices)" in text
    assert "Periodos: 2026-Q1 … 2026-Q2" in text and "**UNIT_MEASURE**" in text


def test_ine_api_list_profile() -> None:
    content = b'[{"Id": 50902, "Nombre": "Indices nacionales: general y de grupos ECOICOP", "Codigo": "",' \
              b' "Anyo_Periodo_ini": "2002", "FechaRef_fin": null, "Ultima_Modificacion": 1760000000000},' \
              b' {"Id": 50913, "Nombre": "Indices por comunidades autonomas: general y de grupos ECOICOP", "Codigo": "CCAA"}]'
    text = make_profile("ine_api_tablas_ipc", content)
    assert "Lista de la API del INE: 2 elementos" in text
    assert "- 50902: Indices nacionales: general y de grupos ECOICOP. Desde 2002; fin: —; modificada: 2025-10-09." in text
    assert "- 50913: Indices por comunidades autonomas: general y de grupos ECOICOP (código CCAA). Desde —" in text


def test_wide_bulletin_xls_keeps_titles_letters_last_columns_and_notes() -> None:
    """Hoja con un mes por columna (forma de 32101000): lo que T05d necesita para escribir el lector."""
    text = make_profile("bol_32101000")
    assert "Formato real: XLS" in text and "224 columnas usadas" in text
    assert "B: Número de viviendas libres terminadas. Series mensuales." in text
    assert "HK=2026 por meses" in text  # cabecera con la letra de cada celda, sin cortar
    assert "C=Ene.; D=Feb." in text
    assert "B=Cádiz; C=1163" in text and "(221 celdas con dato) … HL=1380; HM=1381; HN=1382" in text
    assert "HP=1354" in text  # última columna de la fila TOTAL NACIONAL
    assert "B: NOTA.- Datos estimados de viviendas libres terminadas." in text
    assert "B: Fuente: Ministerio de Vivienda y Agenda Urbana." in text
    assert "Etiquetas de fila (5): TOTAL NACIONAL; Andalucía; Almería; Cádiz; Madrid (Comunidad de)" in text
    assert "Celdas con dato por columna: A: 0; B–HN: 5; HO–HP: 4" in text
    assert "1354.0" not in text  # enteros sin ".0"


def test_quarterly_bulletin_xls_paints_first_last_and_new_structures() -> None:
    """Una hoja por trimestre (forma de 340101d0): la hoja con otra forma se pinta entera.

    Una fila de datos menos no cambia la forma: la hoja va a la lista, sin aviso.
    """
    text = make_profile("bol_340101d0")
    assert "Hojas: 5. Se pintan 3" in text
    assert "Celdas con dato por columna: A: 0; B: 3; C: 0; D–J: 3" in text  # 3t 2025, sin "No consta"
    assert "- `4t 2025`: 6 filas con dato, 11 columnas usadas, datos desde la fila 14 (2 filas). Textos propios: Cuarto trimestre de 2025." in text
    assert "Estructura sin pintar" not in text
    for name in ("1t 2025", "3t 2025", "1t 2026"):
        assert f"### Hoja `{name}`" in text
    assert "- `2t 2025`: 7 filas con dato, 11 columnas usadas, datos desde la fila 14 (3 filas). Textos propios: Segundo trimestre de 2025." in text
    assert "B: Tabla 1.6. Número de transacciones inmobiliarias según residencia del comprador y nacionalidad" in text
    assert "   14  | TOTAL NACIONAL |  | 1404 | 1405" in text  # número de fila y celdas en su sitio
    assert "Celdas con dato por columna: A: 0; B: 3; C: 0; D–K: 3" in text


def test_bulletin_html_is_read_as_a_table() -> None:
    cells = "".join(f"<td>{1000 + i}</td>" for i in range(12))
    html = f"<html><body><table><tr><td>Total nacional</td>{cells}</tr></table></body></html>".encode("cp1252")
    text = make_profile("bol_32201000", html)
    assert "Formato detectado: html" in text and "Formato real: HTML" in text
    assert "Total nacional" in text


def test_xlsx_with_named_header_counts_by_name() -> None:
    book = Workbook()
    book.active.title = "Municipios"
    book.active.append(["CUMUN", "NMUN"] + [f"ALQ_{year}" for year in range(11, 31)])
    book.active.append(["28079", "Madrid"] + [1200 + i for i in range(20)])
    book.active.append(["28005", "Alcalá"] + [None] * 19 + [900])
    text = make_profile("mivau_serpavi", xlsx_bytes(book))
    assert "Formato real: XLSX" in text and "Hoja `Municipios`" in text
    assert "(cabecera: 22 nombres; ver «Celdas con dato por columna»)" in text
    assert "CUMUN (2), NMUN (2), ALQ_11 (1)" in text and "ALQ_30 (2)" in text


def zip_bytes(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    return buffer.getvalue()


def test_record_design_paints_every_row_of_its_workbook() -> None:
    """El diseño de registro de los microdatos del Censo 2021 (D08), un libro dentro de un ZIP, sale entero: el
    tratamiento necesita el código y el nombre de cada valor."""
    book = Workbook()
    book.active.title = "Valores"
    book.active.append(["Variable", "Código", "Descripción"])
    for number in range(profile.NARROW_FIRST_ROWS + 30):
        book.active.append(["EDAD", number, None if number == 3 else f"{number} años"])
    text = make_profile("ine_censo21_personas_diseno", zip_bytes({"dr_CensoPersonas_2021.xlsx": xlsx_bytes(book)}))
    assert "ZIP con 1 ficheros" in text and "## `dr_CensoPersonas_2021.xlsx`" in text
    assert "Fichero de referencia: se pintan todas las filas" in text
    assert f"Hoja `Valores`: {profile.NARROW_FIRST_ROWS + 31} filas con dato" in text
    assert "EDAD | 0 | 0 años" in text and "EDAD | 89 | 89 años" in text
    assert "    5 EDAD | 3\n" in text  # sin celdas vacías al final ni "None"


def test_microdata_csv_is_counted_by_blocks_with_every_value(monkeypatch) -> None:
    """Los microdatos del Censo 2021 (D08): el CSV, aquí dentro de un ZIP que va dentro del ZIP, se cuenta por bloques,
    con cada valor y su número de filas. Con más de MICRO_VALUES valores, mínimo, máximo y suma, exactos aunque el tope
    se pase a mitad de fichero. Los scripts de lectura dan sus primeras líneas; los datos de SPSS solo se listan."""
    monkeypatch.setattr(profile, "MICRO_CHUNK", 4)
    monkeypatch.setattr(profile, "MICRO_VALUES", 5)
    rows = [f"{1 if age % 2 else 6}\t{age}\t{age % 3 + 1}\t{'' if age == 9 else '10,5'}" for age in range(10)]
    csv = ("\ufeffSEXO\tEDAD\tTAMHOG\tFACTOR\n" + "\n".join(rows) + "\n").encode("utf-8")
    content = zip_bytes({
        "CSV/CensoPersonas_2021.zip": zip_bytes({"CensoPersonas_2021.csv": csv}),
        "R/leer_censo.R": "# Lectura de los microdatos\nnombres <- c('SEXO', 'EDAD')\n".encode("utf-8"),
        "SPSS/censo.sav": b"\x00" * 20,
    })
    text = make_profile("ine_censo21_personas", content)
    assert "ZIP con 3 ficheros" in text and "| SPSS/censo.sav | 20 |" in text and "## `SPSS/censo.sav`" not in text
    assert "## `CSV/CensoPersonas_2021.zip`" in text and "## `CensoPersonas_2021.csv`" in text
    assert "CSV de microdatos. Codificación: utf-8-sig. Separador: tabulador. Filas de datos: 10. Columnas: 4." in text
    assert "- **SEXO**: 2 valores distintos, 0 vacíos.\n  - Valores: 1 (5); 6 (5)\n" in text
    assert ("- **EDAD**: más de 5 valores distintos; 0 vacíos, 0 que no son números. "
            "Números: mínimo 0, máximo 9, suma 45.") in text
    assert "- **TAMHOG**: 3 valores distintos, 0 vacíos.\n  - Valores: 1 (4); 2 (3); 3 (3)\n" in text
    assert "- **FACTOR**: 2 valores distintos, 1 vacíos.\n  - Valores: 10,5 (9); (vacía) (1)\n" in text
    assert "## `R/leer_censo.R`" in text and "nombres <- c('SEXO', 'EDAD')" in text


def test_microdata_parquet_gives_each_column_with_its_type_and_values(monkeypatch) -> None:
    """El ZIP de los microdatos del Censo 2021 trae el fichero también en Parquet: se lee columna a columna."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    monkeypatch.setattr(profile, "MICRO_VALUES", 3)
    table = pa.table({"SEXO": ["1", "6", "6", None, "1"], "VAREDAD": ["0", "31", "100", "5", "31"],
                      "TAM_HOG": pa.array([1, 2, 5, 1, 1], pa.int8())})
    buffer = io.BytesIO()
    pq.write_table(table, buffer)
    text = make_profile("ine_censo21_personas", zip_bytes({"md_CensoPersonas_2021.parquet": buffer.getvalue()}))
    assert "## `md_CensoPersonas_2021.parquet`" in text and "Parquet de microdatos. Filas: 5. Columnas: 3." in text
    assert "- **SEXO** (string): 3 valores distintos, 1 vacíos.\n  - Valores: 1 (2); 6 (2); (vacía) (1)\n" in text
    assert ("- **VAREDAD** (string): más de 3 valores distintos; 0 vacíos, 0 que no son números. "
            "Números: mínimo 0, máximo 100, suma 167.") in text
    assert "- **TAM_HOG** (int8): 3 valores distintos, 0 vacíos.\n  - Valores: 1 (3); 2 (1); 5 (1)\n" in text


def test_microdata_numbers_accept_the_decimal_comma(monkeypatch) -> None:
    monkeypatch.setattr(profile, "MICRO_VALUES", 1)
    column = profile.MicroColumn()
    column.update({"10,5": 2, "1.5": 1, "": 4, "x": 1})
    assert column.overflow and (column.low, column.high, column.total) == (1.5, 10.5, 22.5)
    assert (column.empty, column.text) == (4, 1)


def test_profiles_of_keys_out_of_the_registry_are_removed(tmp_path: Path) -> None:
    """Un fichero que sale del registro deja de tener perfil (T05g: la API del Censo 2021); git guarda el último."""
    for name in ("ine_censo21_tablas.md", "ine_79563.md", "INDEX.md"):
        (tmp_path / name).write_text("perfil", encoding="utf-8")
    assert profile.remove_orphans(tmp_path) == ["ine_censo21_tablas"]
    assert sorted(path.name for path in tmp_path.iterdir()) == ["INDEX.md", "ine_79563.md"]


def test_zip_profile_lists_files() -> None:
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("provincias.shp", b"x" * 10)
        zf.writestr("provincias.prj", b"y")
    text = make_profile("mivau_g02_provincias", archive.getvalue())
    assert "ZIP con 2 ficheros" in text and "| provincias.shp | 10 |" in text


def test_shapefile_profile_gives_projection_fields_records_and_metadata() -> None:
    """G02: el perfil enseña lo que el lector necesita (proyección, campos y códigos) y la licencia de los metadatos."""
    xml = ("<metadata><dataIdInfo><idCitation><resTitle>Provincias</resTitle></idCitation>"
           "<resConst><Consts><useLimit>Uso libre citando la fuente</useLimit></Consts></resConst>"
           "</dataIdInfo><Binary><Thumbnail><Data>" + "A" * 300 + "</Data></Thumbnail></Binary></metadata>")
    content = shapefile_zip(
        "EGRN_Provincias",
        [("CODIGO", "C", 2), ("NOMBRE", "C", 40)],
        [(["01", "Araba/Álava"], [square(0, 0, 1000)]), (["51", "Ceuta"], [square(5000, 0, 100)])],
        xml=xml,
    )
    text = make_profile("mivau_g02_provincias", content)
    assert "### Capa `EGRN_Provincias`" in text
    assert '- Proyección (`.prj`): PROJCS["WGS_1984_Web_Mercator_Auxiliary_Sphere"' in text
    assert "- Codificación (`.cpg`): UTF-8" in text
    assert "- Geometría: polígono (tipo 5). Caja: x 0.0 … 5100.0; y 0.0 … 1000.0." in text
    assert "Campos del `.dbf` (2) y 2 registros:" in text and "| CODIGO | C | 2 | 0 |" in text
    assert "CODIGO | NOMBRE\n01 | Araba/Álava\n51 | Ceuta\n" in text
    assert "- useLimit: Uso libre citando la fuente" in text and "AAAA" not in text


def test_letters_follow_excel() -> None:
    assert [profile.letter(i) for i in (0, 25, 26, 51, 52, 224)] == ["A", "Z", "AA", "AZ", "BA", "HQ"]


def test_broken_file_gives_error_and_is_reported() -> None:
    text, error = profile.profile_text(by_key()["eurostat_ilc_lvho07a"], b"{no es json", ROW)
    assert "Error al perfilar" in text and error


def test_write_profiles_index_and_stale_warning(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    (raw / "perfiles").mkdir(parents=True)
    shutil.copy(FIXTURES / "ine_79563.csv", raw / "ine_79563.csv")
    (raw / "eurostat_ilc_lvho07a.json").write_bytes(b"{no es json")
    (raw / "perfiles" / "ine_79540.md").write_text("# Perfil de `ine_79540`\n\n- Fuente: INE.\n", encoding="utf-8")
    (raw / "manifest.csv").write_text(
        "clave,url,estado,http,formato,bytes,sha256,fecha_utc,content_type,last_modified,error,sha256_ok,fecha_ok\n"
        "ine_79563,u,ok,200,csv,1,abc,2026-10-12T00:00:00Z,,,,abc,2026-10-12T00:00:00Z\n"
        "ine_79540,u,error,404,html,1,abc,2026-11-03T05:20:00Z,,,HTTP 404,old,2026-10-12T00:00:00Z\n",
        encoding="utf-8",
    )
    done, failed = profile.write_profiles(raw=raw, profiles=raw / "perfiles")
    assert done == ["ine_79563", "eurostat_ilc_lvho07a"] and failed == ["eurostat_ilc_lvho07a"]
    index = (raw / "perfiles" / "INDEX.md").read_text(encoding="utf-8")
    assert "[ine_79563](ine_79563.md)" in index
    assert "| [ine_79540](ine_79540.md) | P02 | error | html | 1 | 2026-10-12T00:00:00Z | HTTP 404 |" in index
    stale = (raw / "perfiles" / "ine_79540.md").read_text(encoding="utf-8")
    assert "> Aviso: la descarga del 2026-11-03T05:20:00Z falló (HTTP 404). Este perfil es de la descarga del 2026-10-12T00:00:00Z." in stale
    profile.write_profiles(raw=raw, profiles=raw / "perfiles")  # el aviso no se repite
    assert (raw / "perfiles" / "ine_79540.md").read_text(encoding="utf-8").count("> Aviso") == 1
