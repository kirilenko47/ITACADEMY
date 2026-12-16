"""Prueba el lector de los CSV del MIVAU y los territorios sin código (`src/data/mivau.py`, T05d): sin red.

Los nombres salen de G01 tal como está en `data/processed/g01.csv`: los nombres del MIVAU se comparan con los reales.
"""
import re
from pathlib import Path

import pandas as pd
import pytest

from src.data import boletin, mivau, process
from src.data.mivau import COMBINED, NO_PROVINCE, PlaceIndex, place_key
from src.data.series_mivau import O01, O02, O03, O03_PARTS, O06, O09
from src.data.sources import by_key
from src.data.specs import Table

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
PROFILES = ROOT / "data" / "raw" / "perfiles"
G01 = pd.read_csv(ROOT / "data" / "processed" / "g01.csv", dtype=str, keep_default_na=False)
NAMES = process.g01_names(G01)
INDEX = PlaceIndex(NAMES)
CSV_TABLES = [(series, table) for series in process.SERIES for table in series.tables
              if process.method_of(table) == "MIVAU-CSV"]


def read(name: str, **options: object) -> pd.DataFrame:
    return mivau.read_csv(FIXTURES / name, names=NAMES, **options)


def write(folder: Path, lines: list[str]) -> Path:
    path = folder / "mivau.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return path


def rows(data: pd.DataFrame, columns: list[str]) -> list[tuple]:
    return sorted(data[columns].itertuples(index=False, name=None))


@pytest.mark.parametrize(("mivau_name", "g01_name"), [
    ("Asturias (Principado de )", "Asturias, Principado de"),
    ("Castilla-La Mancha", "Castilla - La Mancha"),
    ("Murcia, Region de", "Murcia, Región de"),
    ("Andalucía (1)", "Andalucía"),
    ("(**) Madrid (Comunidad de)", "Madrid, Comunidad de"),
    ("Alicante / Alacant", "Alicante/Alacant"),
    ("Vizcaya", "Bizkaia"),
    ("Córdaba", "Córdoba"),
])
def test_place_key_folds_mivau_names_into_g01_names(mivau_name: str, g01_name: str) -> None:
    assert place_key(mivau_name) == place_key(g01_name)


def test_place_index_finds_codes_and_g01_names() -> None:
    assert INDEX.find("ccaa", "Comunidad Valenciana") == ("10", "Comunitat Valenciana")
    assert INDEX.find("provincia", "Valencia") == ("46", "Valencia/València")
    assert INDEX.find("provincia", "Las Palmas") == ("35", "Palmas, Las")
    assert INDEX.find("ccaa", "Ceuta y Melilla") is None
    assert INDEX.name_of("ccaa", "13") == "Madrid, Comunidad de"


def test_single_province_communities_match_g01() -> None:
    provinces = G01[G01["nivel"] == "provincia"]
    counts = provinces.groupby("codigo_ccaa")["codigo"].agg(list)
    single = {ccaa: codes[0] for ccaa, codes in counts.items() if len(codes) == 1}
    assert single == mivau.SINGLE_PROVINCE


def profile_labels() -> list[tuple[str, str]]:
    """Etiquetas de fila de los perfiles del Boletín (hojas anchas y por trimestre) y valores de las columnas de
    territorio de los perfiles de los CSV del MIVAU, cuando el perfil las lista enteras."""
    found = []
    for path in sorted(PROFILES.glob("bol_*.md")):
        if path.stem == "bol_35103500":  # municipios: los prueba test_boletin.py
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if match := re.match(r"^Etiquetas de fila \(\d+\): (.*)$", line):
                found += [(path.stem, label) for label in match[1].split("; ") if not label.startswith("…")]
    for path in sorted(PROFILES.glob("mivau_vdp*.md")):
        column = ""
        for line in path.read_text(encoding="utf-8").splitlines():
            if match := re.match(r"^- \*\*(.+?)\*\*", line):
                column = match[1]
            elif column in (*mivau.CCAA_NAME, *mivau.PROVINCE_NAME) and line.startswith("  - Valores: "):
                values = line.removeprefix("  - Valores: ")
                if "… y" not in values:
                    found += [(path.stem, re.sub(r" \(\d+\)$", "", v)) for v in values.split("; ")]
    return found


def test_every_place_label_in_the_downloads_resolves() -> None:
    """Cada territorio de los perfiles tiene código en G01, es el total nacional, un total de comunidad o
    "Ceuta y Melilla" (que se quita y se dice)."""
    labels = profile_labels()
    assert len({label for _, label in labels}) > 60
    unknown = sorted({f"{key}: {label}" for key, label in labels
                      if boletin.place(label, INDEX) is None and place_key(label) not in COMBINED
                      and mivau.fold(label) not in NO_PROVINCE})
    assert unknown == []


def test_csv_resolves_national_community_and_province_rows() -> None:
    data = read("mivau_vdp006_01.csv")
    assert rows(data[data["nivel"] != "provincia"], ["nivel", "codigo", "territorio", "Régimen", "valor"]) == [
        ("ccaa", "01", "Andalucía", "Libre", 1981.6),
        ("ccaa", "03", "Asturias, Principado de", "Libre", 1700.4),
        ("ccaa", "06", "Cantabria", "Protegida", 1049.1),  # copia de la provincia 39
        ("ccaa", "14", "Murcia, Región de", "Libre", 1400.6),  # sin CODAUTO
        ("ccaa", "15", "Navarra, Comunidad Foral de", "Libre", 1850.1),
        ("nacional", "00", "España", "Libre", 2355.0),
        ("nacional", "00", "España", "Protegida", 1247.0),
    ]
    provinces = dict(zip(data.loc[data["nivel"] == "provincia", "codigo"], data.loc[data["nivel"] == "provincia",
                                                                                    "territorio"]))
    assert provinces == {"04": "Almería", "03": "Alicante/Alacant", "39": "Cantabria", "33": "Asturias",
                         "30": "Murcia", "31": "Navarra"}
    assert set(data["periodo"]) == {"2026T2", "2019T2"}  # las celdas vacías no son dato
    assert data.attrs["sin_codigo"] == ["0 / Ceuta y Melilla / null / Ceuta y Melilla (1 filas)"]
    assert data.attrs["comprobaciones"] == ["4 filas de comunidades de una sola provincia copiadas al otro nivel."]
    assert data.attrs["detalle"] == {"separador": ";", "columna_valor": "Valor"}


def test_csv_months_years_keep_and_drop() -> None:
    months = read("mivau_vdp005_01_hasta_2026-10.csv",
                  keep={"Tipo_de_Vivienda": ("Libre",), "Estado": ("Terminadas",)})
    assert rows(months[months["nivel"] == "provincia"], ["periodo", "codigo", "valor"]) == [
        ("2008M04", "51", 1.0), ("2025M01", "04", 1357.0), ("2025M01", "28", 1377.0), ("2025M02", "52", 0.0)]
    qualified = read("mivau_vdp007_01_hasta_2026-10.csv",
                     keep={"Estado": ("Certificación Definitiva", "Certificación Provisional")}, drop=("Descripción",))
    assert "Descripción" not in qualified.columns
    assert rows(qualified[qualified["nivel"] == "provincia"], ["Estado", "codigo", "valor"]) == [
        ("Certificación Definitiva", "04", 1153.0), ("Certificación Definitiva", "28", 1173.0),
        ("Certificación Provisional", "04", 40.0)]
    stock = read("mivau_vdp002_01.csv")
    assert set(stock["periodo"]) == {"2025"} and set(stock["nivel"]) == {"ccaa", "provincia"}
    assert stock.attrs["sin_codigo"] == ["0 / Ceuta y Melilla (3 filas)"]


def test_dropping_a_column_that_tells_rows_apart_fails(tmp_path: Path) -> None:
    path = write(tmp_path, ["CODAUTO;Comunidad Autónoma;CPRO;Provincia;Mes;Año;Número de viviendas;Estado;Descripción",
                            "1;Andalucía;4;Almería;1;2025;10;Definitiva;Tabla1.6",
                            "1;Andalucía;4;Almería;1;2025;12;Definitiva;Tabla2.6"])
    with pytest.raises(ValueError, match="junta filas distintas"):
        mivau.read_csv(path, names=NAMES, drop=("Descripción",))
    with pytest.raises(ValueError, match="no están"):
        mivau.read_csv(path, names=NAMES, drop=("Tipología",))


@pytest.mark.parametrize(("line", "options", "error"), [
    ("2025;1;5;Libre;;Inventada;Andalucía;1", {}, "territorios sin código"),
    ("2025;1;5;Libre;;Total;Andalucía;2", {}, "lleva el código 2"),
    ("2025;1;5,5;Libre;4;Almería;Andalucía;1", {}, "no son números"),
    ("2025;5;5;Libre;4;Almería;Andalucía;1", {}, "Trimestre"),
    ("2025;1;5;Libre;4;Almería;Andalucía;1", {"keep": {"Régimen": ("Libre", "Protegida")}}, "no están en el fichero"),
])
def test_csv_errors(tmp_path: Path, line: str, options: dict, error: str) -> None:
    path = write(tmp_path, ["Año;Trimestre;Valor;Régimen;CPRO;Provincia;Comunidad_Autónoma;CODAUTO", line])
    with pytest.raises(ValueError, match=error):
        mivau.read_csv(path, names=NAMES, **options)


def test_unknown_places_are_dropped_and_reported_on_request(tmp_path: Path) -> None:
    path = write(tmp_path, ["Año;Trimestre;Valor;Régimen;CPRO;Provincia;Comunidad_Autónoma;CODAUTO",
                            "2025;1;5;Libre;;Inventada;Andalucía;1",
                            "2025;1;7;Libre;4;Almeria;Andalucía;1",
                            "2025;1;9;Libre;8;Barcelona;Cataluña;9",
                            "2025;1;8;Libre;5;Avila;Castilla y León;7"])
    data = mivau.read_csv(path, names=NAMES, drop_uncoded=True)
    assert data.attrs["sin_codigo"] == ["1 / Andalucía / Inventada (1 filas)"]
    assert rows(data, ["codigo", "territorio", "valor"]) == [("04", "Almería", 7.0), ("05", "Ávila", 8.0),
                                                             ("08", "Barcelona", 9.0)]


def test_the_province_code_wins_over_its_name(tmp_path: Path) -> None:
    path = write(tmp_path, ["Año;Trimestre;Valor;Régimen;CPRO;Provincia;Comunidad_Autónoma;CODAUTO",
                            "2025;1;5;Libre;4;Almeria capital;Andalucía;1"])
    data = mivau.read_csv(path, names=NAMES)
    assert rows(data, ["codigo", "territorio"]) == [("04", "Almería")]
    assert data.attrs["comprobaciones"] == ["provincia 04: el fichero la llama 'Almeria capital' y G01, 'Almería'"]


def test_single_province_rows_are_copied_once_with_g01_names() -> None:
    data = pd.DataFrame({"periodo": ["2025", "2025", "2025"], "nivel": ["ccaa", "provincia", "provincia"],
                         "codigo": ["13", "28", "04"], "territorio": ["Madrid, Comunidad de", "Madrid", "Almería"],
                         "valor": [1.0, 1.0, 2.0]})
    same, added = mivau.complete_single_province(data, [], INDEX)
    assert added == 0 and len(same) == 3
    alone = data.iloc[[0, 2]]
    completed, added = mivau.complete_single_province(alone, [], INDEX)
    assert added == 1 and rows(completed, ["nivel", "codigo", "territorio"])[-1] == ("provincia", "28", "Madrid")


@pytest.mark.parametrize(("series", "table"), CSV_TABLES, ids=lambda value: getattr(value, "key", getattr(value, "id", "")))
def test_csv_tables_match_the_downloaded_profiles(series: process.Series, table: Table) -> None:
    """Lo que cada serie pide al CSV (`keep`, `drop`, `rename`, `labels`) está en el fichero descargado."""
    columns: dict[str, set[str] | None] = {}
    column = ""
    for line in (PROFILES / f"{table.key}.md").read_text(encoding="utf-8").splitlines():
        if match := re.match(r"^- \*\*(.+?)\*\*: \d+ valores distintos", line):
            column = match[1]
            columns[column] = None
        elif column and line.startswith("  - Valores: ") and "… y" not in line:
            columns[column] = {re.sub(r" \(\d+\)$", "", v) for v in line.removeprefix("  - Valores: ").split("; ")}
    for name, values in table.keep.items():
        assert name in columns
        assert columns[name] is None or set(values) <= columns[name], set(values) - columns[name]
    assert set(table.drop) | set(table.rename) | set(table.labels) <= set(columns)
    for name, mapping in table.labels.items():
        listed = columns[name]
        wanted = set(table.keep.get(name, listed or ()))
        assert wanted <= set(mapping), wanted - set(mapping)


def test_csv_format_since_october_2026() -> None:
    """VDP005_01 y VDP007_01 desde el 2026-10-22: cabeceras en mayúsculas, "VALOR" y "NUM_VIVIENDAS"."""
    months = read("mivau_vdp005_01_hasta_2026-11.csv",
                  keep={"TIPO_VIVIENDA": ("Libre", "Libres"), "ESTADO": ("Terminadas",)})
    assert rows(months[months["nivel"] == "provincia"], ["periodo", "codigo", "valor"]) == [
        ("2008M04", "51", 1.0), ("2025M01", "04", 1357.0), ("2025M01", "28", 1377.0), ("2025M02", "52", 0.0)]
    assert months.attrs["detalle"] == {"separador": ";", "columna_valor": "VALOR"}
    final = read("mivau_vdp007_01_hasta_2026-11.csv",
                 keep={"TIPO_VIVIENDA": ("Protegida",), "TIPO_TRAMITE": ("Calificación",), "ESTADO": ("Definitiva",)})
    assert rows(final[final["nivel"] == "provincia"], ["ESTADO", "codigo", "valor"]) == [
        ("Definitiva", "04", 1153.0), ("Definitiva", "28", 1173.0)]
    assert final.attrs["detalle"] == {"separador": ";", "columna_valor": "NUM_VIVIENDAS"}


def test_o02_takes_only_final_qualifications_from_the_csv() -> None:
    """Desde el 2026-10-22 la calificación provisional del CSV junta las solicitudes (dos filas por mes y provincia):
    O02 y O03 toman del CSV solo la definitiva. La columna se llama ESTADO_TRAMITACION desde noviembre de 2026."""
    for series in (O02, O03):
        for table in series.tables:
            if table.key == "mivau_vdp007_01":
                assert table.keep["ESTADO_TRAMITACION"] == ("Definitiva",)


# Cabeceras de noviembre de 2026, copiadas de los perfiles de la descarga del 2026-11-30 (data/raw/perfiles/).
NOVEMBER_HEADERS = {
    "mivau_vdp002_01": "COD_CCAA;NOM_CCAA;COD_PROV;NOM_PROV;ANIO;CATEGORIA_PARQUE;NUM_VIVIENDAS",
    "mivau_vdp004_01": ("COD_CCAA;NOM_CCAA;COD_PROV;NOM_PROV;ANIO;TRIMESTRE;TRAMO_POBLACION;PRECIO_MEDIO_SUELO_EUR_M2;"
                        "NIVEL_TERRITORIAL"),
    "mivau_vdp005_01": "COD_CCAA;NOM_CCAA;COD_PROV;NOM_PROV;ANIO;MES;REGIMEN_VIVIENDA;ESTADO_CONSTRUCCION;NUM_VIVIENDAS",
    "mivau_vdp007_01": ("COD_CCAA;NOM_CCAA;COD_PROV;NOM_PROV;ANIO;MES;TIPO_VIVIENDA;TIPO_TRAMITE;ESTADO_TRAMITACION;"
                        "NUM_VIVIENDAS"),
}


def write_november(folder: Path, key: str, lines: list[str]) -> None:
    """Escribe una muestra con la cabecera de noviembre de 2026 donde el tratamiento busca ese fichero."""
    text = "\n".join([NOVEMBER_HEADERS[key], *lines]) + "\n"
    (folder / by_key()[key].filename).write_text(text, encoding="utf-8-sig")


def test_land_prices_since_november_2026(tmp_path: Path) -> None:
    """VDP004_01 desde noviembre de 2026: coma decimal, marcas sin dato, filas repetidas (cada comunidad, una vez por
    provincia), un año con un espacio detrás y el nivel de cada fila, que no se guarda."""
    write_november(tmp_path, "mivau_vdp004_01", [
        "00;TOTAL NACIONAL;00;TOTAL NACIONAL;2004;3;PMS Menor 1000 hab;68,45;NACIONAL",
        "01;Andalucía;;;2011 ;1;PMS General;217,19;CCAA",
        "01;Andalucía;;;2011 ;1;PMS General;217,19;CCAA",
        "01;Andalucía;04;Almería;2011 ;1;PMS Entre 5000 y 10000 hab;121,1;PROVINCIA",
        "01;Andalucía;04;Almería;2011 ;2;PMS Entre 5000 y 10000 hab;n.s.;PROVINCIA",
        "01;Andalucía;04;Almería;2011 ;3;PMS Entre 5000 y 10000 hab;.;PROVINCIA",
        "01;Andalucía;04;Almería;2011 ;4;PMS Entre 5000 y 10000 hab;n.s;PROVINCIA",
        "03;Asturias, Principado de;;;2010;1;PMS Mayor 50000 hab;353,02;CCAA",
        "03;Asturias, Principado de;33;Asturias;2010;1;PMS Mayor 50000 hab;353,02;PROVINCIA",
        ";Ceuta y Melilla;;;2010;1;PMS General;98,5;CCAA",
    ])
    data, checks, details = process.read_spec_table(O09.tables[0], tmp_path, NAMES)
    assert rows(data, ["periodo", "nivel", "codigo", "tamano_municipio", "valor"]) == [
        ("2004T3", "nacional", "00", "Menos de 1.000 habitantes", 68.45),
        ("2010T1", "ccaa", "03", "Más de 50.000 habitantes", 353.02),  # Asturias, en los dos niveles: no se copia
        ("2010T1", "provincia", "33", "Más de 50.000 habitantes", 353.02),
        ("2011T1", "ccaa", "01", "Todos", 217.19),
        ("2011T1", "provincia", "04", "De 5.000 a 10.000 habitantes", 121.1),
    ]
    assert "NIVEL_TERRITORIAL" not in data.columns
    assert checks == [
        "mivau_vdp004_01: fuera las filas de 1 territorios sin código: Ceuta y Melilla (1 filas).",
        "mivau_vdp004_01: Celdas sin dato: 1 «.», 1 «n.s» y 1 «n.s.». No son cero: se quitan.",
        "mivau_vdp004_01: 1 filas repetidas con el mismo valor en el fichero: se quitan.",
    ]
    assert details == {"separador": ";", "columna_valor": "PRECIO_MEDIO_SUELO_EUR_M2", "decimal": "coma"}


@pytest.mark.parametrize(("line", "error"), [
    ("01;Andalucía;;;2025;1;PMS General;5;PROVINCIA", "declaran un nivel y sus códigos dan otro"),
    ("01;Andalucía;04;Almería;2025;1;PMS General;5;MUNICIPIO", "niveles territoriales desconocidos"),
    ("01;Andalucía;04;Almería;2025;1;PMS General;1.234;PROVINCIA", "no son números"),  # ¿miles o decimal?
    ("01;Andalucía;04;Almería;2025;1;PMS General;n/d;PROVINCIA", "no son números"),
])
def test_land_price_errors_since_november_2026(tmp_path: Path, line: str, error: str) -> None:
    write_november(tmp_path, "mivau_vdp004_01", [line])
    with pytest.raises(ValueError, match=error):
        process.read_spec_table(O09.tables[0], tmp_path, NAMES)


def test_dwellings_and_stock_since_november_2026(tmp_path: Path) -> None:
    """O01, O02, O03 y O06 leen VDP005_01, VDP007_01 y VDP002_01 con las columnas de noviembre de 2026: el estado de
    la obra en singular ("Iniciada"), ESTADO_TRAMITACION, CATEGORIA_PARQUE y Ceuta y Melilla juntas con el código 00."""
    write_november(tmp_path, "mivau_vdp005_01", [
        "01;Andalucía;04;Almería;2025;1;Libres;Iniciada;300",
        "01;Andalucía;04;Almería;2025;1;Libre;Terminada;1357",
        "13;Madrid, Comunidad de;28;Madrid;2025;2;Libre;Terminada;",
    ])
    write_november(tmp_path, "mivau_vdp007_01", [
        "01;Andalucía;04;Almería;2025;1;Protegida;Calificación;Definitiva;1153",
        "01;Andalucía;04;Almería;2025;1;Protegida;Calificación;Provisional;40",
        "01;Andalucía;04;Almería;2025;1;Protegida;Rehabilitación;Definitiva;7",
    ])
    write_november(tmp_path, "mivau_vdp002_01", [
        "00;Ceuta y Melilla;;;2025;Totales;171000",
        "01;Andalucía;;;2025;Totales;4500000",
        "01;Andalucía;04;Almería;2025;Principal;300000",
        "01;Andalucía;04;Almería;2025;No_Principal;120000",
    ])

    def read_table(table: Table) -> tuple[pd.DataFrame, list[str]]:
        data, checks, details = process.read_spec_table(table, tmp_path, NAMES)
        assert details["decimal"] == "coma"
        return data, checks

    started, _ = read_table(O01.tables[0])
    assert rows(started, ["periodo", "nivel", "codigo", "REGIMEN_VIVIENDA", "estado", "valor"]) == [
        ("2025M01", "provincia", "04", "Libre", "Iniciadas", 300.0),
        ("2025M01", "provincia", "04", "Libre", "Terminadas", 1357.0),
    ]  # Madrid, sin dato en febrero: ni provincia ni comunidad
    finished, _ = read_table(O03_PARTS["Viviendas libres terminadas"][0])
    assert rows(finished, ["periodo", "codigo", "valor"]) == [("2025M01", "04", 1357.0)]
    final, _ = read_table(next(table for table in O02.tables if table.key == "mivau_vdp007_01"))
    assert rows(final, ["periodo", "codigo", "calificacion", "valor"]) == [("2025M01", "04", "Definitiva", 1153.0)]
    stock, checks = read_table(O06.tables[0])
    assert rows(stock, ["periodo", "nivel", "codigo", "tipo", "valor"]) == [
        ("2025", "ccaa", "01", "Total", 4500000.0),
        ("2025", "provincia", "04", "No principales", 120000.0),
        ("2025", "provincia", "04", "Principales", 300000.0),
    ]
    assert checks == ["mivau_vdp002_01: fuera las filas de 1 territorios sin código: 00 / Ceuta y Melilla (1 filas)."]
