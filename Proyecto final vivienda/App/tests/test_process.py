"""Prueba el tratamiento (`src/data/process.py`) y la descripción de las series (`src/data/series_ine.py`,
`src/data/series_bde.py` y `src/data/series_internacional.py`).

Sin red: el tratamiento corre sobre los ficheros de `tests/fixtures/` (`tests/conftest.py`). Las series se
comparan con el registro (`src/data/sources.py`), el catálogo y los perfiles de la descarga (`data/raw/perfiles/`):
si una categoría, una columna o un alias no está en el fichero de la fuente, el test falla antes de que falle el flujo.
"""
import json
import re
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from src.data import bde, ine, internacional, loaders, mivau, process, transcritas
from src.data.ine import frequency, normalize_period, period_start
from src.data.profile import BDE_OFFICIAL
from src.data.sources import REGISTRY, by_key
from src.data.specs import Control, Series, Table
from tests.conftest import SUBSET, make_raw
from tests.shapes import shapefile_zip, square

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / "data" / "raw" / "perfiles"
TABLES = [(series, table) for series in process.SERIES if series.id != "G01" for table in series.tables]
UNTREATED = process.UNTREATED


def method(table: Table) -> str:
    return process.method_of(table)


INE_TABLES = [(series, table) for series, table in TABLES if method(table) in process.INE_METHODS]


def table_id(value: object) -> str:
    return value.key if isinstance(value, Table) else value.id if isinstance(value, Series) else str(value)


def metadata(folder: Path) -> dict[str, dict]:
    return json.loads((folder / process.METADATA).read_text(encoding="utf-8"))


def output(folder: Path, series_id: str) -> pd.DataFrame:
    return pd.read_csv(folder / f"{series_id.lower()}.csv", dtype=str, keep_default_na=False)


# --- La ejecución sobre los ficheros de ejemplo ----------------------------------------------------

def test_g01_gives_each_province_its_community(processed_folder: Path) -> None:
    g01 = output(processed_folder, "G01")
    assert list(g01.columns) == list(process.G01_COLUMNS)
    assert g01.iloc[0].tolist() == ["nacional", "00", "España", "", ""]
    almeria = g01[(g01["nivel"] == "provincia") & (g01["codigo"] == "04")]
    assert almeria[["territorio", "codigo_ccaa", "ccaa"]].values.tolist() == [["Almería", "01", "Andalucía"]]
    assert g01.loc[g01["nivel"] == "provincia", "codigo"].tolist() == ["04", "48", "51", "52"]
    towns = g01[g01["nivel"] == "municipio"]
    assert towns.values.tolist()[:2] == [["municipio", "04001", "Abla", "01", "Andalucía"],
                                         ["municipio", "04013", "Almería", "01", "Andalucía"]]
    assert g01["nivel"].tolist()[-5:] == ["municipio"] * 5  # tras las provincias
    g01_meta = metadata(processed_folder)["G01"]
    assert [t["clave"] for t in g01_meta["tablas"]] == ["ine_6150", "ine_codmun"]
    assert g01_meta["comprobaciones"] == ["4 comunidades, 4 provincias y 5 municipios; cada municipio, en la comunidad "
                                          "de su provincia."]


def test_g01_fails_if_a_municipality_is_in_another_community(tmp_path: Path) -> None:
    from tests.books import MUNICIPALITIES, municipalities_book
    raw, _ = make_raw(tmp_path)
    municipalities_book(raw / by_key()["ine_codmun"].filename, [*MUNICIPALITIES, ("16", "04", "900", "1", "Errata")])
    with pytest.raises(ValueError, match="1 municipios con otra comunidad que la de su provincia"):
        process.build_g01(raw)


def test_one_table_per_series_with_the_declared_columns(processed_folder: Path) -> None:
    meta = metadata(processed_folder)
    assert set(meta) == SUBSET | {"G01"}
    for series in process.SERIES:
        if series.id in SUBSET:
            assert list(output(processed_folder, series.id).columns) == list(series.output_columns)
            assert meta[series.id]["estado"] == "ok", meta[series.id]
    assert not (processed_folder / "p02.csv").exists()


def test_d01_joins_six_tables_and_names_places_from_g01(processed_folder: Path) -> None:
    d01 = output(processed_folder, "D01")
    national = d01[(d01["codigo"] == "00") & (d01["periodo"] == "2026-07-01")]
    assert national[["tabla", "tamano_hogar", "valor"]].values.tolist() == [
        ["60136", "Tamaño medio", "2.49"], ["60135", "Total", "19884367"]
    ]
    # La 60132 no trae códigos: Andalucía y Ceuta los toman de G01.
    mean = d01[(d01["tabla"] == "60132")]
    assert mean[["codigo", "territorio", "valor"]].values.tolist() == [["01", "Andalucía", "2.6"], ["18", "Ceuta", "3.34"]]
    assert d01.duplicated(["periodo", "nivel", "codigo", "tamano_hogar"]).sum() == 0
    checks = metadata(processed_folder)["D01"]["comprobaciones"]
    assert checks == ["2 filas repetidas entre tablas (60135+60131+60133, 60136+60132+60134), 2 con el mismo valor: "
                      "se queda la primera tabla."]
    assert metadata(processed_folder)["D01"]["avisos"] == []


def test_o07_keeps_three_categories_without_municipalities(processed_folder: Path) -> None:
    o07 = output(processed_folder, "O07")
    assert set(o07["periodo"]) == {"2021"} and set(o07["nivel"]) == {"nacional", "provincia"}
    assert "Mediana consumo anual" not in set(o07["categoria"])


def test_controls_compare_the_output_with_the_catalog(processed_folder: Path) -> None:
    meta = metadata(processed_folder)
    states = {sid: [c["estado"] for c in meta[sid]["controles"]] for sid in SUBSET}
    assert states["P01"] == ["ok", "ok", "ok"]
    assert states["O07"] == ["ok", "ok", "ok"]
    assert states["R06"] == ["ok", "ok"]
    assert states["D01"] == ["ok", "sin dato", "sin dato", "ok", "ok"]  # los ficheros de ejemplo no traen 2025
    assert meta["P01"]["controles"][0] == {
        "control": "codigo = 00, tipo_vivienda = General, medida = Índice, periodo = 2026T2",
        "esperado": "111,095", "fuente": "DATASETS.md", "obtenido": 111.095, "estado": "ok",
    }


def test_metadata_keeps_source_dates_periods_and_units(processed_folder: Path) -> None:
    p01 = metadata(processed_folder)["P01"]
    assert p01["fuente"] == "INE" and p01["cita"] == "Fuente: Sitio web del INE: www.ine.es"
    assert p01["tablas"] == [{
        "tabla": "79563", "clave": "ine_79563", "url": by_key()["ine_79563"].url, "fecha_consulta": "2026-10-12",
        "last_modified": "", "sha256": p01["tablas"][0]["sha256"], "coincide_con_manifiesto": True,
    }]
    assert p01["periodos"] == {"trimestral": ["2025T2", "2026T2"]} and p01["ultimo_periodo"] == "2026T2"
    assert p01["unidad"] == {"columna": "medida", "valores": {"Índice": "Índice, base 2025 = 100", "*": "%"}}
    d01 = metadata(processed_folder)["D01"]
    assert d01["periodos"] == {"fecha": ["2021-01-01", "2026-07-01"]} and d01["ultimo_periodo"] == "2026-07-01"


def test_values_are_written_without_trailing_zeros(processed_folder: Path) -> None:
    text = (processed_folder / "d01.csv").read_text(encoding="utf-8")
    assert ",19884367\n" in text and ",2.49\n" in text and ".0\n" not in text
    assert process.format_value(1e-7) == "1e-07" and process.format_value(float("nan")) == ""


def test_index_lists_series_problems_and_untreated_tables(processed_folder: Path) -> None:
    index = (processed_folder / process.INDEX).read_text(encoding="utf-8")
    assert "| P01 | Índice de Precios de Vivienda (IPV), base 2025 | [p01.csv](p01.csv) | 6 |" in index
    assert "- D01: codigo = 00, tamano_hogar = Total, periodo = 2025-01-01. Esperado 19.520.751" in index
    assert "- G01: Número de provincias. Esperado 52" in index  # los ficheros de ejemplo solo traen cuatro
    assert "repetidas" not in index  # filas repetidas con el mismo valor: no es un problema
    assert all(f"- `{key}`:" in index for key in UNTREATED)


# --- Fallos: una serie que falla no borra la salida anterior ni para el resto -----------------------

def test_a_failing_series_keeps_its_previous_output(tmp_path: Path) -> None:
    raw, manifest = make_raw(tmp_path)
    processed = tmp_path / "processed"
    process.run(SUBSET, raw=raw, processed=processed, manifest_path=manifest)
    before = (processed / "r06.csv").read_text(encoding="utf-8")
    path = raw / by_key()["ine_9994"].filename
    path.write_text(path.read_text(encoding="utf-8-sig").replace("73,3", "73.3"), encoding="utf-8-sig")
    (raw / by_key()["ine_79563"].filename).unlink()
    outcomes = {o.series.id: o for o in process.run(SUBSET, raw=raw, processed=processed, manifest_path=manifest)}
    assert outcomes["R06"].status == "error" and "no son números del INE" in outcomes["R06"].error
    assert outcomes["P01"].status == "conservado" and "ine_79563" in outcomes["P01"].error
    assert outcomes["D01"].status == outcomes["O07"].status == "ok"
    assert (processed / "r06.csv").read_text(encoding="utf-8") == before and (processed / "p01.csv").exists()
    meta = metadata(processed)
    assert meta["R06"]["estado"] == "error" and meta["R06"]["controles"]  # conserva los metadatos de la salida
    assert "- R06: error: ValueError" in (processed / process.INDEX).read_text(encoding="utf-8")


def test_a_series_without_files_or_previous_output_has_no_data(tmp_path: Path) -> None:
    raw, manifest = make_raw(tmp_path, set())
    outcomes = process.run({"P02"}, raw=raw, processed=tmp_path / "processed", manifest_path=manifest)
    assert [(o.series.id, o.status) for o in outcomes] == [("G01", "ok"), ("P02", "sin datos")]
    assert "| P02 | IPV, medias anuales, base 2025 | sin fichero |" in (tmp_path / "processed" / process.INDEX).read_text(
        encoding="utf-8"
    )


def test_main_rejects_unknown_series(capsys: pytest.CaptureFixture[str]) -> None:
    assert process.main(["X99"]) == 2
    assert "X99" in capsys.readouterr().err


def test_a_control_that_does_not_match_gives_an_actions_warning(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Mejora de la auditoría del 2026-10-28: en Actions, un control que no da "ok" en una serie tratada sale como aviso,
    no solo en `INDEX.md`. Una serie conservada ya tiene su aviso, y sus controles son los de la salida anterior."""
    series = {s.id: s for s in process.SERIES}
    outcomes = [process.Outcome(series["P07"], "ok"), process.Outcome(series["P06"], "conservado"),
                process.Outcome(series["P09"], "ok")]
    metadata = {
        "P07": {"controles": [
            {"control": "codigo = ES, periodo = 2026T2", "esperado": "134,6", "obtenido": 134.708714, "estado": "difiere"},
            {"control": "codigo = ES, periodo = 1971T1", "esperado": "36,7", "obtenido": 36.739895, "estado": "ok"},
            {"control": "codigo = DE, periodo = 2026T2", "esperado": "1", "obtenido": None, "estado": "sin dato"},
        ]},
        "P06": {"controles": [{"control": "codigo = ES", "esperado": "1", "obtenido": None, "estado": "sin dato"}]},
        "P09": {"controles": [{"control": "codigo = 00", "esperado": "1", "obtenido": 1.0, "estado": "ok"}]},
    }
    warning = ("::warning title=Serie P07 (1 de 3 controles)::codigo = ES, periodo = 2026T2: esperado 134,6, obtenido "
               "134.708714 (difiere); codigo = DE, periodo = 2026T2: esperado 1, obtenido None (sin dato)")
    assert process.control_warnings(outcomes, metadata) == [warning]

    monkeypatch.setattr(process, "run", lambda ids: outcomes)
    monkeypatch.setattr(process, "load_metadata", lambda processed: metadata)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert process.main([]) == 0
    printed = capsys.readouterr().out.splitlines()
    assert warning in printed
    assert [line for line in printed if line.startswith("::warning")] == [
        "::warning title=Serie P06 (conservado)::", warning]


# --- Piezas sueltas -------------------------------------------------------------------------------

def frame(rows: list[tuple[str, str, float]]) -> pd.DataFrame:
    data = pd.DataFrame(rows, columns=["tabla", "periodo", "valor"])
    return data.assign(nivel="nacional", codigo="00")


def test_repeated_rows_with_different_values_give_a_warning() -> None:
    data = frame([("1", "2025", 10.0), ("2", "2025", 10.0), ("1", "2024", 9.0), ("2", "2024", 9.5)])
    kept, checks, warnings = process.drop_duplicates_checked(data, ["periodo", "nivel", "codigo"])
    assert kept["tabla"].tolist() == ["1", "1"]
    assert checks == ["2 filas repetidas entre tablas (1+2), 1 con el mismo valor: se queda la primera tabla."]
    assert len(warnings) == 1 and warnings[0].startswith("1 filas repetidas con valores distintos")


def test_a_dropped_flag_column_must_be_empty() -> None:
    """P03 no guarda `bandera`: si el Boletín llegara a marcar un trimestre, el tratamiento no lo pierde sin decirlo."""
    series = Series("X", "x", (Table("mivau_vdp006_01"),))
    data = pd.DataFrame({"periodo": ["2026T2"], "nivel": ["nacional"], "codigo": ["00"], "territorio": ["España"],
                         "bandera": [""], "valor": [1.0]})
    assert list(process.shape_table(series, series.tables[0], data).columns) == list(series.output_columns)
    with pytest.raises(ValueError, match="la tabla marca el dato \\(bandera 'p'\\)"):
        process.shape_table(series, series.tables[0], data.assign(bandera="p"))


def test_values_below_the_minimum_are_not_data() -> None:
    """P03: 0 €/m² en el CSV del MIVAU. P04: 15 €/m² en 2013T2; el número de tasaciones no tiene mínimo."""
    data = frame([("1", "2012T2", 0.0), ("1", "2012T3", 950.0), ("2", "2012T2", 940.0)]).assign(territorio="España")
    series = Series("X", "x", (), unit="€/m²", minimum=100)
    kept, checks = process.drop_implausible(data, series)
    assert kept["valor"].tolist() == [950.0, 940.0]
    assert checks == ["Fuera 1 valores por debajo del mínimo (100 €/m²), que no son dato: valen 0; tabla 1; 2012T2 … "
                      "2012T2; 1 territorios (España)."]
    towns = data.assign(medida=["Valor tasado", "Valor tasado", "Número de tasaciones"], valor=[15.0, 950.0, 12.0])
    by_measure = Series("X", "x", (), columns=("medida",), unit_column="medida", minimum={"Valor tasado": 100})
    assert process.drop_implausible(towns, by_measure)[0]["valor"].tolist() == [950.0, 12.0]
    kept, checks = process.drop_implausible(data, Series("X", "x", ()))
    assert kept.equals(data) and checks == []


def months_and_years(place: str, monthly: float, annual: float | None) -> list[dict[str, object]]:
    rows = [{"periodo": f"2024M{m:02d}", "valor": monthly} for m in range(1, 13)]
    rows += [{"periodo": "2023", "valor": 5.0}] + ([{"periodo": "2024", "valor": annual}] if annual is not None else [])
    return [{**row, "nivel": "provincia", "codigo": place, "territorio": place, "calificacion": "Definitiva"}
            for row in rows]


def test_zero_months_of_a_year_without_annual_data_are_dropped() -> None:
    """O02: la tabla anual dice "ND" en Canarias 2024 y la mensual pone 0 en cada mes. Un 0 que el año confirma queda."""
    data = pd.DataFrame(months_and_years("35", 0.0, None) + months_and_years("42", 0.0, 0.0)
                        + months_and_years("28", 1.0, None))
    kept, checks = process.drop_annual_gaps(data, ("calificacion",))
    assert set(kept.loc[kept["codigo"] == "35", "periodo"]) == {"2023"}
    assert len(kept[kept["codigo"] == "42"]) == 14 and len(kept[kept["codigo"] == "28"]) == 13
    assert checks == ["Fuera 12 meses de 1 años que valen 0 en cada mes y que la tabla anual no da: 35 2024 (Definitiva)."]
    others = data[data["codigo"] != "35"]
    kept, checks = process.drop_annual_gaps(others, ("calificacion",))
    assert kept.equals(others) and checks == []


def test_repeated_rows_that_differ_only_in_rounding_are_counted() -> None:
    """El CSV del MIVAU redondea a dos decimales y su Boletín no: no es un aviso, pero se dice."""
    data = frame([("1", "2025", 1033.35), ("2", "2025", 1033.3514076), ("1", "2024", 9.0), ("2", "2024", 9.4),
                  ("1", "2023", 1.25), ("2", "2023", 1.2649)])
    _, checks, warnings = process.drop_duplicates_checked(data, ["periodo", "nivel", "codigo"])
    assert checks == ["3 filas repetidas entre tablas (1+2), 0 con el mismo valor y 1 iguales salvo el redondeo: se "
                      "queda la primera tabla."]
    assert len(warnings) == 1 and warnings[0].startswith("2 filas repetidas con valores distintos")


def test_dropped_places_and_negative_values_are_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / by_key()["ine_59060"].filename).write_text(
        "\ufeffMunicipio;Tipo de dato;Periodo;Total\nTotal Nacional;Índice;2024;122,92\n"
        "39075 Santander;Índice;2024;-1,5\nResto Cantabria;Índice;2024;110,0\n", encoding="utf-8")
    series = Series("A03", "x", (Table("ine_59060", keep={"Tipo de dato": ("Índice",)}, drop_uncoded=True),),
                    non_negative=True)
    data, checks, warnings, _ = process.build_series(series, raw, {})
    assert data["codigo"].tolist() == ["00", "39075"]
    assert checks == ["ine_59060: fuera las filas de 1 territorios sin código: Resto Cantabria."]
    assert warnings == ["1 valores negativos en una serie que no debería tenerlos. Ejemplo: Santander, 2024 = -1.5."]


def test_a_series_can_end_at_the_last_index() -> None:
    """P09: las tasas del dato adelantado (2026M09) sin índice quedan fuera."""
    rows = [("1", "2026M07", 1.0), ("1", "2026M08", 1.0), ("1", "2026M08", 0.7), ("1", "2026M09", 0.3)]
    data = frame(rows).assign(medida=["Índice", "Índice", "Variación mensual", "Variación mensual"])
    kept, checks = process.align_periods(data, "medida", "Índice")
    assert kept["periodo"].tolist() == ["2026M07", "2026M08", "2026M08"]
    assert checks == ["Fuera 1 filas de periodos sin índice (2026M09): la serie acaba en el último índice."]
    assert process.align_periods(kept, "medida", "Índice")[1] == []
    with pytest.raises(ValueError, match="No hay filas"):
        process.align_periods(data, "medida", "Media anual")


def test_definitive_figures_come_before_provisional_ones() -> None:
    """Si un día se solapan, gana la cifra definitiva: la primera tabla de la serie."""
    tables = {series.id: [table.key for table in series.tables] for series in process.SERIES}
    assert tables["D03"][:2] == ["ine_56934", "ine_59583"] and tables["D04"] == ["ine_79276", "ine_79273"]


def test_projections_are_flagged(processed_folder: Path) -> None:
    assert {s.id for s in process.SERIES if s.projection} == {"Y01", "Y02", "Y03", "Y06"}
    assert metadata(processed_folder)["P01"]["proyeccion"] is False


def test_series_that_leave_the_catalog_leave_the_metadata(tmp_path: Path) -> None:
    raw, manifest = make_raw(tmp_path, set())
    processed = tmp_path / "processed"
    processed.mkdir()
    (processed / process.METADATA).write_text('{"X99": {"id": "X99"}}', encoding="utf-8")
    process.run({"P02"}, raw=raw, processed=processed, manifest_path=manifest)
    assert "X99" not in metadata(processed)


def test_last_period_by_unit(processed_folder: Path) -> None:
    """Cada medida tiene su último periodo: el índice del IPC puede acabar un mes antes que sus tasas."""
    p01 = metadata(processed_folder)["P01"]
    assert p01["ultimos_periodos"] == {"Variación anual": "2026T2", "Variación trimestral": "2026T2", "Índice": "2026T2"}
    assert metadata(processed_folder)["O07"]["ultimos_periodos"] == {}


@pytest.mark.parametrize(
    ("expected", "value", "state"),
    [("111,095", 111.0954, "ok"), ("111,095", 111.097, "difiere"), ("19.874.860", 19874860.4, "ok"),
     ("19.874.860", 19874861.0, "difiere")],
)
def test_control_tolerance_follows_the_catalog_decimals(expected: str, value: float, state: str) -> None:
    result = process.check_control(Control({"periodo": "2025"}, expected, "x"), frame([("1", "2025", value)]))
    assert result["estado"] == state


def test_control_needs_exactly_one_row() -> None:
    data = frame([("1", "2025", 1.0), ("2", "2025", 1.0)])
    assert process.check_control(Control({"periodo": "2024"}, "1", "x"), data)["estado"] == "sin dato"
    assert process.check_control(Control({"periodo": "2025"}, "1", "x"), data)["estado"] == "2 filas"


def test_a_column_the_series_does_not_keep_must_be_constant() -> None:
    series = Series("X01", "x", (Table("ine_79563"),))
    data = frame([("", "2025", 1.0), ("", "2024", 1.0)]).drop(columns="tabla").assign(territorio="España")
    assert process.shape_table(series, series.tables[0], data.assign(medida="Índice"))["tabla"].tolist() == ["79563"] * 2
    with pytest.raises(ValueError, match="tiene 2 valores"):
        process.shape_table(series, series.tables[0], data.assign(medida=["Índice", "Variación anual"]))


# --- Las series contra el registro, el catálogo y los perfiles --------------------------------------

def test_series_ids_are_unique_and_match_the_registry() -> None:
    ids = [series.id for series in process.SERIES]
    assert len(ids) == len(set(ids))
    for series, table in TABLES:
        source = transcritas.by_key().get(table.key) or by_key()[table.key]
        assert method(table) in (*process.TREATED_METHODS, process.TRANSCRIBED), table.key
        assert series.id in source.series, f"{table.key} es de {source.series}, no de {series.id}"


def test_every_file_with_a_reader_is_treated_or_listed_as_untreated() -> None:
    """Cada fichero del registro con lector sale en una serie o en `UNTREATED`; cada transcripción, en una serie."""
    used = {table.key for series in process.SERIES for table in series.tables}
    assert set(transcritas.by_key()) <= used
    treated = used - set(transcritas.by_key())
    registered = {source.key for source in REGISTRY if source.method in process.TREATED_METHODS}
    assert not treated & set(UNTREATED)
    assert treated | set(UNTREATED) == registered


def test_every_series_has_a_loader() -> None:
    names = {name for name in dir(loaders) if re.fullmatch(r"load_[a-z]\d\d", name)}
    assert names == {f"load_{series.id.lower()}" for series in process.SERIES}


@pytest.mark.parametrize("series", process.SERIES, ids=table_id)
def test_controls_and_units_use_output_columns(series: Series) -> None:
    columns = set(series.output_columns)
    for control in series.controls:
        assert set(control.where) <= columns, control
        assert re.fullmatch(r"-?\d{1,3}(\.\d{3})*(,\d+)?", control.expected), control.expected
    if not isinstance(series.unit, str):
        assert series.unit_column in series.columns


COLUMN = re.compile(r"^- \*\*(.+?)\*\*: (\d+) valores distintos")
VALUES = re.compile(r"^  - Valores: (.*?)( … y \d+ más)?$")
PERIODS = re.compile(r"^  - Periodos con dato: (.+?) … (.+)$")
COUNT = re.compile(r" \(\d+\)$")


def read_profile(key: str) -> dict[str, dict]:
    """Columnas del perfil de un fichero: valores distintos, lista de valores (si está completa) y periodos con dato."""
    columns: dict[str, dict] = {}
    current = ""
    for line in (PROFILES / f"{key}.md").read_text(encoding="utf-8").splitlines():
        if match := COLUMN.match(line):
            current = match[1].replace("\\|", "|")
            columns[current] = {"distintos": int(match[2]), "valores": None, "periodos": None}
        elif current and (match := VALUES.match(line)) and not match[2]:
            columns[current]["valores"] = {COUNT.sub("", value).replace("\\|", "|") for value in match[1].split("; ")}
        elif current and (match := PERIODS.match(line)):
            columns[current]["periodos"] = (match[1], match[2])
    return columns


@pytest.mark.parametrize(("series", "table"), INE_TABLES, ids=lambda value: table_id(value))
def test_tables_match_the_downloaded_profiles(series: Series, table: Table) -> None:
    """Lo que la serie lee y guarda de cada tabla está en el fichero descargado (`data/raw/perfiles/`)."""
    columns = read_profile(table.key)
    names = list(columns)
    assert names[-1] == "Total"
    assert ("Periodo" in columns) != bool(table.period), "Una tabla sin columna Periodo necesita `period`"
    geo = {name: ine.geo_level(name) for name in names if ine.geo_level(name)}
    assert set(table.levels) <= {*geo.values(), "nacional"}, (table.levels, geo)
    for column, values in table.keep.items():
        assert column in columns, column
        listed = columns[column]["valores"]
        assert listed is None or set(values) <= listed, set(values) - listed
    assert set(table.rename) <= set(columns)
    outputs = set(series.output_columns)
    for name in names:
        if name in geo or name in ("Periodo", "Total") or table.rename.get(name, name) in outputs:
            continue
        distinct = len(table.keep[name]) if name in table.keep else columns[name]["distintos"]
        assert distinct == 1, f"{name!r} no se guarda y tiene {distinct} valores"
    provided = {table.rename.get(name, name) for name in names} | set(table.add)
    assert set(series.columns) <= provided, set(series.columns) - provided


DIMENSION = re.compile(r"^- \*\*(.+?)\*\* \(.*\): (\d+) (?:códigos|valores)\.$")
CODE = re.compile(r"(?:^|; )(\S+) \(")
MORE = re.compile(r" … y \d+ más$")
FIELD_SPLIT = re.compile(r"(?<!\\)\|")


def read_json_profile(key: str) -> dict[str, dict]:
    """Dimensiones del perfil de Eurostat o de la OCDE: número de códigos, códigos listados y periodos.

    `completo` dice si el perfil lista todos los códigos (lista hasta 40).
    """
    dims: dict[str, dict] = {}
    current = ""
    for line in (PROFILES / f"{key}.md").read_text(encoding="utf-8").splitlines():
        if match := DIMENSION.match(line):
            current = match[1]
            dims[current] = {"distintos": int(match[2]), "codigos": set(), "completo": False, "periodos": None}
        elif current and line.startswith("  - Periodos: "):
            first, last = line.removeprefix("  - Periodos: ").split(" … ")
            dims[current]["periodos"] = (first, last)
        elif current and line.startswith("  - "):
            text = line.removeprefix("  - ")
            dims[current]["codigos"] = set(CODE.findall(text))
            dims[current]["completo"] = not MORE.search(text)
            current = ""
    return dims


def read_bde_profile() -> dict[str, dict[str, str]]:
    """Columnas del perfil de la tabla 1.5 por alias: frecuencia, fuente, primera fecha y fecha del último dato."""
    columns = {}
    for line in (PROFILES / "bde_si_1_5.md").read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in FIELD_SPLIT.split(line)[1:-1]]
        if len(cells) == 11 and cells[3].startswith("SI_1_5."):
            columns[cells[3]] = {"frecuencia": cells[6], "fuente": cells[7], "primera": cells[8], "ultima": cells[10]}
    return columns


def mivau_years(column: dict) -> tuple[int, int]:
    """Primer y último año de la columna del año de un CSV del MIVAU: sus periodos con dato o, si el perfil la da como
    valores (`ANIO`, formato de noviembre de 2026, con un "2011 " que lleva un espacio detrás), el menor y el mayor."""
    years = column["periodos"] or column["valores"]
    assert years, "El perfil no da los años"
    numbers = [int(year) for year in years]
    return min(numbers), max(numbers)


def table_ranges(table: Table) -> list[tuple[str, object, object]] | None:
    """(frecuencia, primer periodo, último periodo) de lo que una tabla lee, según el perfil de la descarga.

    None si el perfil no da los periodos de forma legible (XLS del Boletín online). En los CSV del MIVAU, el rango va
    del primer al último año con dato, enteros.
    """
    kind = method(table)
    if table.period:
        return [(frequency(table.period), period_start(table.period), period_start(table.period))]
    if kind in (*process.BOLETIN_METHODS, "XLSX", "ZIP"):  # libros y capas: el perfil no da un rango de periodos
        return None
    if kind == process.TRANSCRIBED:
        periods = sorted(transcritas.read(table.key)["periodo"].unique(), key=period_start)
        return [(frequency(periods[0]), period_start(periods[0]), period_start(periods[-1]))]
    if kind == "MIVAU-CSV":
        columns = read_profile(table.key)
        # Los nombres de columna de cada formato del MIVAU, los que acepta el lector ("Año", "AÑO" o "ANIO"...).
        year_column = next(name for name in mivau.YEAR if name in columns)
        first, last = mivau_years(columns[year_column])
        if set(mivau.QUARTER) & set(columns):
            return [("T", period_start(f"{first}T1"), period_start(f"{last}T4"))]
        if set(mivau.MONTH) & set(columns):
            return [("M", period_start(f"{first}M01"), period_start(f"{last}M12"))]
        return [("A", period_start(str(first)), period_start(str(last)))]
    if kind in process.INE_METHODS:
        periods = [normalize_period(p) for p in read_profile(table.key)["Periodo"]["periodos"]]
    elif kind == "BDE-CSV":
        ranges = []
        for alias in table.keep["alias"]:
            column = read_bde_profile()[alias]
            first, last = (bde.to_period(column[name], column["frecuencia"]) for name in ("primera", "ultima"))
            ranges.append((frequency(first), period_start(first), period_start(last)))
        return ranges
    else:
        time = "time" if kind == "EUROSTAT" else "TIME_PERIOD"
        periods = [internacional.normalize_period(p) for p in read_json_profile(table.key)[time]["periodos"]]
    first, last = periods
    return [(frequency(first), period_start(first), period_start(last))]


def period_ranges(series: Series) -> tuple[list[tuple[str, object, object]], bool]:
    """Rangos de periodos de las tablas de la serie y si alguna tabla no los da en su perfil."""
    found = [table_ranges(table) for table in series.tables]
    return [r for ranges in found if ranges for r in ranges], any(ranges is None for ranges in found)


@pytest.mark.parametrize("series", [s for s in process.SERIES if s.id != "G01"], ids=table_id)
def test_control_periods_have_data_in_the_download(series: Series) -> None:
    """El periodo de cada control está en el rango de alguna tabla. Con un XLS del Boletín (sin rango legible en el
    perfil), el control que no cae en otra tabla lo comprueba el tratamiento en el flujo."""
    ranges, unknown = period_ranges(series)
    for control in series.controls:
        period = control.where.get("periodo")
        if period:
            start = period_start(period)
            covered = any(kind == frequency(period) and first <= start <= last for kind, first, last in ranges)
            assert covered or unknown, period


BDE_TABLES = [(series, table) for series, table in TABLES if method(table) == "BDE-CSV"]
JSON_TABLES = [(series, table) for series, table in TABLES if method(table) in ("EUROSTAT", "OCDE")]


@pytest.mark.parametrize(("series", "table"), BDE_TABLES, ids=lambda value: table_id(value))
def test_bde_tables_match_the_downloaded_profile(series: Series, table: Table) -> None:
    """Cada alias está en el fichero, su fuente es oficial con licencia abierta y tiene nombre si hay `medida`."""
    columns = read_bde_profile()
    assert len(columns) == 92  # la tabla 1.5 del perfil de T05a
    aliases = table.keep["alias"]
    for alias in aliases:
        assert alias in columns, alias
        assert columns[alias]["fuente"] in BDE_OFFICIAL, (alias, columns[alias]["fuente"])
    if "medida" in series.columns:
        assert set(table.labels["alias"]) == set(aliases) and table.rename == {"alias": "medida"}
    else:
        assert len(aliases) == 1 and not table.labels, "Varias columnas necesitan `medida`"
    assert table.name


@pytest.mark.parametrize(("series", "table"), JSON_TABLES, ids=lambda value: table_id(value))
def test_international_tables_match_the_downloaded_profiles(series: Series, table: Table) -> None:
    """Dimensiones y códigos de `keep`, nombres de `labels` y territorios de `places` contra el perfil."""
    eurostat = method(table) == "EUROSTAT"
    area, time = ("geo", "time") if eurostat else ("REF_AREA", "TIME_PERIOD")
    dims = read_json_profile(table.key)
    assert area in dims and time in dims, list(dims)
    for dim, codes in table.keep.items():
        assert dim in dims, dim
        listed = dims[dim]["codigos"]
        assert not dims[dim]["completo"] or set(codes) <= listed, set(codes) - listed
    for dim, names in table.labels.items():
        wanted = set(table.keep.get(dim, ())) or dims[dim]["codigos"]
        assert dims[dim]["completo"] or dim in table.keep, f"{dim}: el perfil no lista todos los códigos"
        assert wanted <= set(names), wanted - set(names)
    outputs = set(series.output_columns)
    for dim, info in dims.items():
        if dim in (area, time) or table.rename.get(dim, dim) in outputs:
            continue
        distinct = len(table.keep[dim]) if dim in table.keep else info["distintos"]
        assert distinct == 1, f"{dim!r} no se guarda y tiene {distinct} códigos"
    places = set(table.places) or dims[area]["codigos"]
    present = places & dims[area]["codigos"]
    assert present, "Ningún territorio pedido está en el fichero"
    codes, aggregates = ({}, internacional.EUROSTAT_AGGREGATES) if eurostat else (internacional.ISO3,
                                                                                internacional.OECD_AGGREGATES)
    for code in present:
        internacional.place(codes.get(code, code), aggregates)  # falla si no tiene nombre en español
    if eurostat:
        assert "bandera" in series.attributes, "Eurostat: la serie guarda la bandera del dato"


def test_international_series_keep_spain_and_a_european_or_oecd_reference() -> None:
    """Las comparaciones del plan (SIT-05, SIT-15 a SIT-17, CAU-18) necesitan España y un agregado."""
    for series, table in JSON_TABLES:
        if series.id == "F06":
            assert table.places == ("EA",)
            continue
        assert ("ES" if method(table) == "EUROSTAT" else "ESP") in table.places, table.key
        assert {"EU27_2020", "OECD"} & set(table.places), table.key


def test_bank_of_spain_series_name_each_column(processed_folder: Path) -> None:
    r01 = output(processed_folder, "R01")
    assert r01[["periodo", "medida", "valor"]].values.tolist() == [
        ["2026T1", "Esfuerzo teórico anual sin deducciones", "37.5"],
        ["2026T2", "Esfuerzo teórico anual sin deducciones", "38.01"],
        ["2026T1", "Precio entre renta bruta por hogar", "8.2"],
        ["2026T2", "Precio entre renta bruta por hogar", "8.36"],
    ]
    assert set(r01["tabla"]) == {"si_1_5"} and set(zip(r01["nivel"], r01["codigo"])) == {("nacional", "00")}
    meta = metadata(processed_folder)
    table = meta["R01"]["tablas"][0]
    assert table["nombre"] == "tabla 1.5 de la Síntesis de indicadores"
    assert [(c["alias"], c["fuente"]) for c in table["detalle"]["columnas"]] == [
        ("SI_1_5.43", "Banco de España"), ("SI_1_5.44", "Banco de España")]
    states = [c["estado"] for c in meta["R01"]["controles"]]
    assert states[:3] == ["ok", "ok", "ok"]
    assert states[3:] == ["error: ValueError: 0 trimestres de 2025"] * 2  # el fichero de ejemplo no trae 2025
    # A08 no tiene dato en junio ("_") en el fichero de ejemplo: solo marzo, y sus controles quedan sin dato.
    assert output(processed_folder, "A08")[["periodo", "valor"]].values.tolist() == [["2026T1", "3"]]
    assert [c["estado"] for c in meta["A08"]["controles"]] == ["sin dato", "sin dato"]


def test_eurostat_series_keep_flags_and_compare_repeated_totals(processed_folder: Path) -> None:
    r08 = output(processed_folder, "R08")
    assert list(r08.columns) == ["tabla", "periodo", "nivel", "codigo", "territorio", "tenencia", "bandera", "valor"]
    places = set(zip(r08["nivel"], r08["codigo"], r08["territorio"]))
    assert places == {("pais", "ES", "España"), ("agregado", "EU27_2020", "Unión Europea (27 países)")}
    flagged = r08[r08["bandera"] != ""][["codigo", "tenencia", "periodo", "bandera"]].values.tolist()
    assert flagged == [["EU27_2020", "Total", "2025", "e"], ["ES", "Inquilinos a precio de mercado", "2025", "b"]]
    totals = r08[r08["tenencia"] == "Total"]
    assert set(totals["tabla"]) == {"ilc_lvho07a"}  # el total de ilc_lvho07c se compara y se quita
    meta = metadata(processed_folder)["R08"]
    assert meta["comprobaciones"] == [
        "4 filas repetidas entre tablas (ilc_lvho07a+ilc_lvho07c), 4 con el mismo valor: se queda la primera tabla.",
        "Banderas del dato: b (ruptura de serie) en 1 valores; e (estimado) en 1 valores.",
    ]
    assert meta["tablas"][1]["detalle"]["actualizado"] == "2026-09-17T23:00:00+0200"
    assert [c["estado"] for c in meta["controles"]] == ["ok", "ok", "sin dato"]


def test_oecd_series_use_eurostat_codes_and_spanish_names(processed_folder: Path) -> None:
    p07 = output(processed_folder, "P07")
    assert set(zip(p07["nivel"], p07["codigo"], p07["territorio"])) == {
        ("pais", "ES", "España"), ("pais", "DE", "Alemania"), ("agregado", "EA", "Zona del euro (agregado de la OCDE)")
    }  # Rusia no es de la OCDE: no se pide
    units = dict(zip(p07["medida"], p07["unidad"]))
    assert units["Precio entre renta disponible, % de la media de largo plazo"] == "% de la media de largo plazo"
    assert units["Precio real"] == "Índice"
    meta = metadata(processed_folder)["P07"]
    assert meta["comprobaciones"][0].startswith("ocde_house_prices: 37 territorios pedidos sin dato en el fichero: AUS")
    assert meta["tablas"][0]["detalle"]["atributos"] == [
        {"id": "OBS_STATUS", "nombre": "Observation status", "valores": ["A", "E"]}]
    assert [c["estado"] for c in meta["controles"]] == ["ok", "ok", "ok", "sin dato"]


def test_labels_must_name_every_code(tmp_path: Path) -> None:
    raw, _ = make_raw(tmp_path, {"R08"})
    table = Table("eurostat_ilc_lvho07c", keep={"tenure": ("TOTAL", "RENT_MKT")}, labels={"tenure": {"TOTAL": "Total"}},
                  rename={"tenure": "tenencia"})
    series = Series("R08", "x", (table,), columns=("tenencia",), attributes=("bandera",))
    with pytest.raises(ValueError, match=r"sin nombre en español: \['RENT_MKT'\]"):
        process.build_series(series, raw, None)
    with pytest.raises(ValueError, match="no está en la tabla"):
        process.apply_labels(pd.DataFrame({"a": ["x"]}), Table("bde_si_1_5", labels={"alias": {}}))


def test_readers_reject_options_of_other_sources(tmp_path: Path) -> None:
    raw, _ = make_raw(tmp_path, {"R01", "R08"})
    with pytest.raises(ValueError, match="`places` es para Eurostat"):
        process.read_source(Table("ine_9994", places=("ES",)), raw, None)
    with pytest.raises(ValueError, match="son para las tablas del INE"):
        process.read_source(Table("eurostat_ilc_lvho07c", levels=("ccaa",)), raw, None)
    with pytest.raises(ValueError, match="es nacional"):
        process.read_source(Table("bde_si_1_5", keep={"alias": ("SI_1_5.43",)}, places=("ES",)), raw, None)
    with pytest.raises(ValueError, match="las cifras transcritas solo admiten"):
        process.read_source(Table("eri_p05", keep={"metodo": ("Media",)}), raw, None)
    with pytest.raises(ValueError, match="no son para los libros XLSX"):
        process.read_source(Table("ocde_ph4_2", places=("ES",)), raw, None)
    with pytest.raises(ValueError, match="no hay lector para el método XLSX"):
        process.read_source(Table("ine_codmun"), raw, None)  # la relación de municipios la lee G01


def test_undeclared_eurostat_flags_make_the_series_fail(tmp_path: Path) -> None:
    """Si Eurostat marca un dato y la serie no guarda `bandera`, la serie falla: la marca no se pierde en silencio."""
    raw, _ = make_raw(tmp_path, {"R08"})
    table = Table("eurostat_ilc_lvho07c", keep={"tenure": ("RENT_MKT",)}, places=("ES",))
    with pytest.raises(ValueError, match="'bandera' tiene 2 valores"):
        process.build_series(Series("R08", "x", (table,)), raw, None)


def test_levels_of_international_series_sort_after_the_ine_ones() -> None:
    assert process.LEVEL_ORDER[-2:] == ("agregado", "pais")
    data = pd.DataFrame({"tabla": "x", "periodo": ["2025", "2025", "2025"], "nivel": ["pais", "agregado", "nacional"],
                         "codigo": ["ES", "EU27_2020", "00"], "valor": [1.0, 2.0, 3.0]})
    assert process.sort_output(data, ())["nivel"].tolist() == ["nacional", "agregado", "pais"]


def test_workflow_runs_when_a_reader_or_a_series_changes() -> None:
    """Un push que cambia un lector o una serie trata los datos, y el flujo corre sus tests antes de tratar."""
    text = (ROOT / ".github" / "workflows" / "datos.yml").read_text(encoding="utf-8")
    for name in ("ine", "bde", "internacional", "mivau", "boletin", "calculos", "serpavi", "cgpj", "mapas",
                 "transcritas", "specs", "series_ine", "series_bde", "series_internacional", "series_mivau",
                 "series_ficheros", "process"):
        assert f'- "src/data/{name}.py"' in text, name
    assert '- "data/transcritas/**"' in text  # una cifra transcrita nueva rehace su serie
    for name in ("test_ine", "test_bde", "test_internacional", "test_mivau", "test_boletin", "test_calculos",
                 "test_serpavi", "test_cgpj", "test_mapas", "test_transcritas", "test_process", "test_loaders"):
        assert f"tests/{name}.py" in text, name


def test_annual_figures_of_the_pdf_are_quarter_means() -> None:
    from src.data.series_bde import annual_mean

    data = pd.DataFrame({"medida": "x", "periodo": ["2025T1", "2025T2", "2025T3", "2025T4", "2026T1"],
                         "valor": [1.0, 2.0, 3.0, 4.0, 9.0]})
    assert annual_mean("x", "2025")(data) == 2.5
    with pytest.raises(ValueError, match="1 trimestres de 2026"):
        annual_mean("x", "2026")(data)


# --- T05e: libros XLSX, mapas y cifras transcritas -------------------------------------------------

T05E = {"G02", "P05", "F03", "A04", "F09", "O11"}


def mercator_square(lon: float, lat: float, side: float = 20000.0) -> list[tuple[float, float]]:
    import math
    x, y = 6378137.0 * math.radians(lon), 6378137.0 * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    return square(x, y, side)


@pytest.fixture(scope="module")
def t05e_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Tratamiento de las series de T05e sobre libros y capas de ejemplo (`tests/books.py`, `tests/shapes.py`)."""
    from tests.books import ahd_book, cgpj_book, serpavi_book
    folder = tmp_path_factory.mktemp("t05e")
    raw, manifest = make_raw(folder, {"F03"})
    serpavi_book(raw / by_key()["mivau_serpavi"].filename)
    cgpj_book(raw / by_key()["cgpj_provincias"].filename)
    cgpj_book(raw / by_key()["cgpj_tsj"].filename, "ccaa")
    ahd_book(raw / by_key()["ocde_ph4_2"].filename)
    fields = [("CodINE", "C", 2), ("NAMEUNIT", "C", 128)]
    provinces = [(["04", "Almería"], [mercator_square(-2.5, 37.0)]), (["48", "Bizkaia"], [mercator_square(-2.9, 43.2)]),
                 (["51", "Ceuta"], [mercator_square(-5.3, 35.88, 3000)]),
                 (["52", "Melilla"], [mercator_square(-2.95, 35.29, 3000)]),
                 (["54", "Territorio no asociado a ninguna provincia"], [mercator_square(-4.0, 35.2, 500)])]
    regions = [([{"04": "01", "48": "16", "51": "18", "52": "19"}.get(code, "20"), name], rings)
               for (code, name), rings in provinces]
    (raw / by_key()["mivau_g02_provincias"].filename).write_bytes(shapefile_zip("EGRN_Provincias_WM", fields, provinces))
    (raw / by_key()["mivau_g02_ccaa"].filename).write_bytes(shapefile_zip("EGRN_CCAA_WM", fields, regions))
    process.run(T05E, raw=raw, processed=folder / "processed", manifest_path=manifest)
    return folder / "processed"


def test_t05e_series_are_treated(t05e_folder: Path) -> None:
    meta = metadata(t05e_folder)
    assert {key: meta[key]["estado"] for key in T05E} == dict.fromkeys(T05E, "ok"), {k: meta[k]["error"] for k in T05E}
    for series_id in T05E - {"G02"}:
        series = next(s for s in process.SERIES if s.id == series_id)
        assert list(output(t05e_folder, series_id).columns) == list(series.output_columns), series_id


def test_g02_writes_one_geojson_per_level_with_the_ign_attribution(t05e_folder: Path) -> None:
    g02 = output(t05e_folder, "G02")
    assert list(g02.columns) == list(process.G02_COLUMNS)
    assert g02[["nivel", "codigo", "territorio"]].values.tolist()[:4] == [
        ["ccaa", "01", "Andalucía"], ["ccaa", "16", "País Vasco"], ["ccaa", "18", "Ceuta"], ["ccaa", "19", "Melilla"]]
    meta = metadata(t05e_folder)["G02"]
    assert meta["mapas"] == ["g02_ccaa.geojson", "g02_provincias.geojson"] == sorted(loaders.MAPS.values())
    provinces = loaders.read_map("provincia", t05e_folder)
    assert provinces["atribucion"] == process.G02_ATTRIBUTION and "CC-BY 4.0 ign.es" in process.G02_ATTRIBUTION
    assert [f["id"] for f in provinces["features"]] == ["04", "48", "51", "52"]
    assert any("fuera 1 registros con un código que no es de G01: 54" in c for c in meta["comprobaciones"])
    assert [c["estado"] for c in meta["controles"]] == ["difiere", "difiere"]  # 4 provincias de ejemplo, no 52


def test_g02_metadata_carries_the_short_ign_attribution_for_the_footnote(t05e_folder: Path) -> None:
    meta = metadata(t05e_folder)
    assert meta["G02"]["atribucion"] == process.G02_LICENCE == "Obra derivada de Líneas límite (SIGLIM) 2020 CC-BY 4.0 ign.es"
    assert loaders.source_note("G02", meta=meta).endswith(f"(G02). {process.G02_LICENCE}.")  # sin fecha en el ejemplo
    assert process.G02_ATTRIBUTION.startswith(process.G02_LICENCE + ": ")
    assert "atribucion" not in meta["F09"]


def test_stale_series_get_a_warning_per_last_period() -> None:
    series = Series("X01", "x", (), unit_column="medida", stale_after=(300, "mira la fuente"))
    data = pd.DataFrame({"periodo": ["2026T1", "2026T2", "2025T4"], "medida": ["a", "a", "b"], "valor": [1, 2, 3]})
    assert process.stale_warnings(series, data, date(2026, 10, 13)) == [
        "b: el último periodo, 4T 2025, empezó hace 377 días y la fuente ya debería tener otro (mira la fuente)."]
    assert process.stale_warnings(series, data, date(2026, 1, 1)) == []
    assert process.stale_warnings(series, data, date(2027, 2, 1)) == [
        "b: el último periodo, 4T 2025, empezó hace 488 días y la fuente ya debería tener otro (mira la fuente).",
        "a: el último periodo, 2T 2026, empezó hace 306 días y la fuente ya debería tener otro (mira la fuente)."]
    assert process.stale_warnings(series, data.assign(periodo="2026T1"), date(2027, 2, 1)) == [
        "el último periodo, 1T 2026, empezó hace 396 días y la fuente ya debería tener otro (mira la fuente)."]
    assert process.stale_warnings(Series("X02", "x", ()), data, date(2030, 1, 1)) == []  # sin `stale_after`


def test_transcribed_tables_cite_the_newest_report_and_skip_the_manifest(t05e_folder: Path) -> None:
    p05 = metadata(t05e_folder)["P05"]
    table = p05["tablas"][0]
    sources = transcritas.read_sources()
    assert table["transcrita"] and "coincide_con_manifiesto" not in table
    assert table["url"] == sources.loc["eri_2026_2t", "url"] and table["fecha_consulta"] == "2026-10-13"
    assert table["detalle"]["fuentes"][0]["paginas"] == "7"
    assert [c["estado"] for c in p05["controles"]] == ["ok", "ok", "ok"]
    f03 = metadata(t05e_folder)["F03"]
    assert [t["clave"] for t in f03["tablas"]] == ["bol_340101d0", "eri_f03a"]
    assert f03["unidad"]["valores"]["Compras inscritas en el registro (% del total)"] == "% de las compras de vivienda"
    assert [c["estado"] for c in f03["controles"]][-2:] == ["ok", "ok"]
    index = (t05e_folder / process.INDEX).read_text(encoding="utf-8")
    assert "tabla p05 no coincide" not in index and "tabla f03a no coincide" not in index
    assert "tabla serpavi no coincide con el manifiesto" in index  # el libro de ejemplo no está en el manifiesto


def test_f09_compares_provinces_with_their_high_court(t05e_folder: Path) -> None:
    f09 = metadata(t05e_folder)["F09"]
    assert "Suma de las provincias frente al TSJ de su comunidad: 49 de 49 cifras iguales." in f09["comprobaciones"]
    assert "España frente a la suma de las provincias: 25 de 25 cifras iguales." in f09["comprobaciones"]
    assert any(c.startswith("cgpj_provincias: Lanzamientos pract. Total prov: 2 territorios") for c in f09["comprobaciones"])
    data = output(t05e_folder, "F09")
    assert set(data["nivel"]) == {"nacional", "ccaa", "provincia"} and set(data["tabla"]) == {"provincias", "tsj"}
    assert any("filas repetidas entre tablas (provincias+tsj)" in c for c in f09["comprobaciones"])  # España, dos veces


def test_o11_and_a04_controls_and_notes(t05e_folder: Path) -> None:
    o11 = metadata(t05e_folder)["O11"]
    assert [c["estado"] for c in o11["controles"]] == ["ok", "ok"]
    assert o11["tablas"][0]["detalle"]["actualizado"] == "2025-11-24"
    a04 = output(t05e_folder, "A04")
    assert set(a04["tabla"]) == {"serpavi"} and "Vivienda unifamiliar" in set(a04["tipologia"])


# --- Apartado Consecuencias (T05f) -----------------------------------------------------------------

T05F = {"D07", "R09", "R10", "R11", "R12", "R13"}


@pytest.fixture(scope="module")
def t05f_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Tratamiento de las series de T05f sobre los ficheros de ejemplo, con las cifras transcritas del repositorio."""
    folder = tmp_path_factory.mktemp("t05f")
    raw, manifest = make_raw(folder, T05F)
    process.run(T05F, raw=raw, processed=folder / "processed", manifest_path=manifest)
    return folder / "processed"


def test_t05f_series_are_treated_and_pass_their_controls(t05f_folder: Path) -> None:
    meta = metadata(t05f_folder)
    assert {key: meta[key]["estado"] for key in T05F} == dict.fromkeys(T05F, "ok"), {k: meta[k]["error"] for k in T05F}
    for series_id in T05F:
        failed = [c for c in meta[series_id]["controles"] if c["estado"] != "ok"]
        assert not failed, (series_id, failed)
        series = next(s for s in process.SERIES if s.id == series_id)
        assert list(output(t05f_folder, series_id).columns) == list(series.output_columns), series_id
    index = (t05f_folder / process.INDEX).read_text(encoding="utf-8")
    assert "la trata T05f" not in index  # ninguna tabla de las seis queda sin tratar


def test_r10_takes_spain_from_59519_and_regions_and_provinces_from_59524(t05f_folder: Path) -> None:
    r10 = output(t05f_folder, "R10")
    assert set(r10.loc[r10["nivel"] == "nacional", "tabla"]) == {"59519"}
    assert set(r10.loc[r10["nivel"] != "nacional", "tabla"]) == {"59524"}
    places = set(zip(r10["nivel"], r10["codigo"], r10["territorio"]))
    assert {("ccaa", "18", "Ceuta"), ("provincia", "51", "Ceuta"), ("provincia", "04", "Almería")} <= places
    checks = metadata(t05f_folder)["R10"]["comprobaciones"]
    assert "3 filas repetidas entre tablas (59519+59524), 3 con el mismo valor: se queda la primera tabla." in checks


def test_press_release_figures_join_the_ine_tables(t05f_folder: Path) -> None:
    """R11, R12 y R13 llevan las cifras de las notas de prensa del INE (`data/transcritas/`) junto a las tablas."""
    r11 = output(t05f_folder, "R11")
    people = r11[r11["medida"] == "Personas residentes"]
    assert set(people["tabla"]) == {"censo2021"} and set(people["tamano_municipio"]) == {"Total (tamaño de municipio)"}
    r12 = output(t05f_folder, "R12")
    assert r12.loc[r12["periodo"] == "2012", ["tabla", "sexo", "lugar_pernoctacion", "valor"]].values.tolist() == [
        ["epsh2022", "Ambos sexos", "Total", "22938"]]
    r13 = output(t05f_folder, "R13")
    places = r13[(r13["codigo"] == "00") & (r13["indicador"] == "Número medio de plazas existentes")]
    assert places["periodo"].tolist() == [str(year) for year in range(2006, 2025, 2)]
    assert places["tabla"].tolist() == ["ecapsh"] * 9 + ["75682"]  # 2024, de la tabla; antes, de las notas
    meta = metadata(t05f_folder)
    assert "2 filas repetidas entre tablas (75682+ecapsh), 2 con el mismo valor: se queda la primera tabla." in meta[
        "R13"]["comprobaciones"]
    note = meta["R13"]["tablas"][1]
    assert note["transcrita"] and note["url"] == "https://www.ine.es/dyngs/Prensa/ECAPSH2024.htm"
    assert [(item["clave"], item["paginas"]) for item in note["detalle"]["fuentes"]] == [
        ("nota_ecapsh_2024", ""), ("nota_ecapsh_2022", "3"), ("nota_ecapsh_2020", "5")]
    assert loaders.source_note("R12", meta=meta) == (
        "Fuente: Sitio web del INE: www.ine.es. INE, tablas 54070, 54265, nota de prensa de la Encuesta a las "
        "personas sin hogar 2022 (p. 12), cifra de 2012 transcrita (R12), último periodo: 2022. Consulta: 12 de "
        "octubre de 2026, 14 de octubre de 2026.")


def test_eurostat_definitions_and_spanish_labels(t05f_folder: Path) -> None:
    meta = metadata(t05f_folder)
    assert any(note.startswith("Texto de Eurostat: \"In the survey, a person is counted as part of the parental")
               for note in meta["D07"]["notas"])
    assert any(note.startswith("Texto de Eurostat: \"The overcrowding rate is defined as the percentage")
               for note in meta["R09"]["notas"])
    r09 = output(t05f_folder, "R09")
    assert set(r09["umbral_pobreza"]) == {"Total", "Por debajo del 60 % de la renta mediana",
                                          "Por encima del 60 % de la renta mediana"}
    assert set(output(t05f_folder, "D07")["edad"]) == {"De 18 a 34 años", "De 25 a 29 años", "De 25 a 34 años"}


# --- Relevo generacional (T05g) -----------------------------------------------------------------

T05G = {"Y02", "Y06", "D09", "F10", "D08"}


@pytest.fixture(scope="module")
def t05g_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Tratamiento de las series de T05g sobre los ficheros de ejemplo, con los valores de control del catálogo."""
    folder = tmp_path_factory.mktemp("t05g")
    raw, manifest = make_raw(folder, T05G)
    process.run(T05G, raw=raw, processed=folder / "processed", manifest_path=manifest)
    return folder / "processed"


def test_t05g_series_are_treated_and_pass_their_controls(t05g_folder: Path) -> None:
    meta = metadata(t05g_folder)
    assert {key: meta[key]["estado"] for key in T05G} == dict.fromkeys(T05G, "ok"), {k: meta[k]["error"] for k in T05G}
    for series_id in T05G:
        failed = [c for c in meta[series_id]["controles"] if c["estado"] != "ok"]
        assert not failed, (series_id, failed)
        series = next(s for s in process.SERIES if s.id == series_id)
        assert list(output(t05g_folder, series_id).columns) == list(series.output_columns), series_id
    index = (t05g_folder / process.INDEX).read_text(encoding="utf-8")
    assert "la trata T05g" not in index and "cuando la descarga dé su perfil" not in index
    assert "- `ine_censo21_personas_diseno`: D08: diseño de registro" in index  # el fichero de referencia


def test_y06_keeps_ages_and_generations_and_one_total_per_year(t05g_folder: Path) -> None:
    y06 = output(t05g_folder, "Y06")
    totals = y06[(y06["edad"] == "Todas las edades") & (y06["generacion"] == "Total generación")]
    assert totals.groupby(["sexo", "periodo"]).size().eq(1).all() and set(totals["tabla"]) == {"36647"}
    assert set(y06.loc[y06["generacion"] != "Total generación", "tabla"]) == {"36646"}
    assert "2027" not in set(y06["generacion"])  # celda vacía del INE: generación sin defunciones ese año
    checks = metadata(t05g_folder)["Y06"]["comprobaciones"]
    assert "18 filas repetidas entre tablas (36647+36646), 18 con el mismo valor: se queda la primera tabla." in checks
    assert metadata(t05g_folder)["Y06"]["proyeccion"]


def series_control(series_id: str, label_start: str) -> Control:
    """El control de una serie del registro cuya etiqueta empieza así."""
    from src.data.series_ine import INE_SERIES
    series = next(s for s in INE_SERIES if s.id == series_id)
    return next(c for c in series.controls if c.label.startswith(label_start))


def test_y06_control_tells_an_open_oldest_generation_from_a_single_one() -> None:
    """Desde 2027, la 36646 llama "1927" a la generación más antigua, que suma también las anteriores (T05g)."""
    control = series_control("Y06", "La generación más antigua")

    def deaths(oldest: float) -> pd.DataFrame:
        rows = [("1927", "Todas las edades", oldest), ("1928", "Todas las edades", 5_500.0),
                ("Total generación", "99 y más años", 14_500.0)]
        return pd.DataFrame([{"codigo": "00", "sexo": "Total", "periodo": "2027", "generacion": generation,
                              "edad": age, "valor": value} for generation, age, value in rows])

    assert control.compute(deaths(12_000.0)) == 1.0  # con las anteriores: 12.000 <= 14.500 <= 12.000 + 5.500
    assert control.compute(deaths(5_000.0)) == 0.0  # una sola generación no llega a las defunciones de 99 y más


def test_d09_control_fixes_the_baby_boom_generations() -> None:
    control = series_control("D09", "Generaciones del baby boom")

    def births(by_year: dict[int, float]) -> pd.DataFrame:
        return pd.DataFrame([{"codigo": "00", "sexo": "Total", "periodo": f"{year}M{month:02d}", "valor": total / 12}
                             for year, total in by_year.items() for month in range(1, 13)])

    boom = {year: 660_000.0 for year in range(1958, 1978)} | {1957: 640_000.0, 1964: 690_000.0, 1978: 630_000.0}
    assert control.compute(births(boom)) == 1.0
    assert control.compute(births(boom | {1958: 649_000.0})) == 0.0  # 1958 por debajo: el tramo empezaría en 1959


def test_d09_joins_registration_and_residence_births(t05g_folder: Path) -> None:
    d09 = output(t05g_folder, "D09")
    assert set(d09["nivel"]) == {"nacional"} and set(d09["tabla"]) == {"6526", "6524", "6506"}
    assert set(d09.loc[d09["periodo"] < "1975", "tabla"]) == {"6526"}
    annual = d09[d09["periodo"].str.fullmatch(r"\d{4}")]
    assert set(annual["tabla"]) == {"6506"} and set(annual["sexo"]) == {"Total", "Hombres", "Mujeres"}


def test_f10_keeps_monthly_regions_and_annual_provinces(t05g_folder: Path) -> None:
    f10 = output(t05g_folder, "F10")
    monthly = f10[f10["periodo"].str.contains("M")]
    assert set(monthly["nivel"]) == {"nacional", "ccaa"} and set(monthly["tabla"]) == {"6149"}
    assert ("provincia", "04", "Almería") in set(zip(f10["nivel"], f10["codigo"], f10["territorio"]))
    assert set(f10["titulo"]) == {"Viviendas: Total", "Compraventa", "Donación", "Herencia", "Permuta", "Otros"}


def test_y02_keeps_ages_for_spain_and_totals_for_regions(t05g_folder: Path) -> None:
    y02 = output(t05g_folder, "Y02")
    assert set(y02.loc[y02["nivel"] == "ccaa", "edad"]) == {"Todas las edades"}
    assert {"0 años", "100 y más años", "Todas las edades"} <= set(y02.loc[y02["nivel"] == "nacional", "edad"])


def test_d08_joins_the_census_sample_the_collective_population_and_the_households(t05g_folder: Path) -> None:
    from src.data.series_ine import CENSUS_AGES, CENSUS_SIZES, COLLECTIVE
    d08 = output(t05g_folder, "D08")
    sample = d08[d08["tabla"] == "censo21_personas"]
    assert set(sample["medida"]) == {"Personas"} and set(sample["sexo"]) == {"Hombre", "Mujer"}
    assert sample.groupby(["sexo", "edad"])["tamano_hogar"].apply(set).eq(set(CENSUS_SIZES.values())).all()
    assert {"0 años", "1 año", "100 y más años"} <= set(sample["edad"]) <= set(CENSUS_AGES.values())
    assert (sample["valor"].astype(float) % 10 == 0).all()  # cada persona de la muestra cuenta por 10
    collective = d08[d08["tamano_hogar"] == COLLECTIVE]
    assert set(collective["tabla"]) == {"59552", "censo2021_miembros"} and len(collective) == 2 * 101 + 1
    households = d08[d08["medida"] == "Hogares"]
    assert set(households["tabla"]) == {"59535"} and len(households) == 5 + 4
    assert set(households.loc[households["sexo"] != "Ambos sexos", "edad"]) == {"Menos de 65 años", "65 años o más"}
    note = d08[d08["tabla"] == "censo2021_miembros"]
    assert len(note) == 6 and set(note["sexo"]) == {"Ambos sexos"} and set(note["edad"]) == {"Todas las edades"}
    meta = metadata(t05g_folder)["D08"]
    assert [t["tabla"] for t in meta["tablas"]] == ["censo21_personas", "59552", "59535", "censo2021_miembros"]
    assert meta["comprobaciones"][0].startswith("ine_censo21_personas: Microdatos del Censo 2021: 4.707.186 personas")
    assert loaders.source_note("D08", meta=metadata(t05g_folder)).startswith(
        "Fuente: Sitio web del INE: www.ine.es. INE, tablas 59552, 59535, microdatos del Censo 2021 (fichero de "
        "personas, muestra del 10 % de los hogares), nota de prensa del Censo 2021 (p. 2), cifras transcritas (D08), "
        "último periodo: 2021.")


PARQUET_COLUMN = re.compile(r"^- \*\*(.+?)\*\* \((.+?)\): (\d+) valores distintos, (\d+) vacíos\.$")


def read_parquet_profile(key: str) -> dict[str, set[str]]:
    """Valores de cada columna del Parquet de un ZIP de microdatos, según el perfil (lista completa: hasta 150)."""
    values: dict[str, set[str]] = {}
    current = ""
    lines = (PROFILES / f"{key}.md").read_text(encoding="utf-8").splitlines()
    for line in lines[lines.index("## `md_CensoPersonas_2021.parquet`"):]:
        if match := PARQUET_COLUMN.match(line):
            current = match[1] if match[4] == "0" else ""
        elif current and line.startswith("  - Valores: "):
            values[current] = {COUNT.sub("", value) for value in line.removeprefix("  - Valores: ").split("; ")}
            current = ""
    return values


def test_census_labels_name_every_code_of_the_downloaded_microdata() -> None:
    """Los nombres de D08 cubren justo los códigos del Parquet descargado (sin vacíos), y los de edad son los de 59552."""
    d08 = next(series for series in process.SERIES if series.id == "D08")
    table = next(table for table in d08.tables if table.key in process.CENSUS_MICRODATA)
    found = read_parquet_profile(table.key)
    for column, labels in table.labels.items():
        assert set(labels) == found[column], column
    collective = next(table for table in d08.tables if table.key == "ine_59552")
    assert set(table.labels["VAREDAD"].values()) == set(collective.keep["Edad"])
    assert set(table.labels["SEXO"].values()) == set(collective.keep["Sexo"]) <= read_profile("ine_59552")["Sexo"][
        "valores"]

