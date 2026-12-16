"""Prueba el lector de la tabla 1.5 del Banco de España (`src/data/bde.py`) sin red."""
from pathlib import Path

import pytest

from src.data import bde

FIXTURE = Path(__file__).parent / "fixtures" / "bde_si_1_5.csv"
HEADER = [
    '"CÓDIGO DE LA SERIE","D_A","D_B"',
    '"ALIAS DE LA SERIE","SI_1_5.1","SI_1_5.2"',
    '"DESCRIPCIÓN DE LA SERIE","EstadÃ\xadsticas generales","Otra"',
    '"FRECUENCIA","TRIMESTRAL","MENSUAL"',
]
FOOTER = ['"FUENTE","Banco de España","Instituto Nacional de Estadística"']


def write(tmp_path: Path, rows: list[str]) -> Path:
    path = tmp_path / "si_1_5.csv"
    path.write_bytes("\n".join(HEADER + rows + FOOTER).encode("cp1252"))
    return path


def test_reads_columns_by_alias_with_periods_from_their_frequency() -> None:
    data = bde.read_table(FIXTURE, {"alias": ("SI_1_5.43", "SI_1_5.40")})
    assert list(data.columns) == ["alias", "periodo", "nivel", "codigo", "territorio", "valor"]
    assert data[["alias", "periodo", "valor"]].values.tolist() == [
        ["SI_1_5.43", "2026T1", 8.2], ["SI_1_5.43", "2026T2", 8.36],
        ["SI_1_5.40", "2026M03", 3.05], ["SI_1_5.40", "2026M06", 3.1],
    ]
    assert set(zip(data["nivel"], data["codigo"], data["territorio"])) == {("nacional", "00", "España")}
    columns = data.attrs["detalle"]["columnas"]
    assert [c["alias"] for c in columns] == ["SI_1_5.43", "SI_1_5.40"]
    assert columns[0]["unidades"] == "Años" and columns[0]["fuente"] == "Banco de España"


def test_missing_values_are_skipped() -> None:
    data = bde.read_table(FIXTURE, {"alias": ("SI_1_5.63",)})
    assert data[["periodo", "valor"]].values.tolist() == [["2026T1", 3.0]]  # "_" en junio


def test_unofficial_or_unlicensed_columns_are_refused() -> None:
    with pytest.raises(ValueError, match=r"'Idealista' no está entre las fuentes oficiales .*\(BDE_OFFICIAL\)"):
        bde.read_table(FIXTURE, {"alias": ("SI_1_5.12",)})
    with pytest.raises(ValueError, match="Colegio de Registradores"):
        bde.read_table(FIXTURE, {"alias": ("SI_1_5.37",)})


def test_unknown_aliases_and_keys_fail() -> None:
    with pytest.raises(ValueError, match=r"Alias que no están en el fichero: \['SI_1_5.99'\]"):
        bde.read_table(FIXTURE, {"alias": ("SI_1_5.43", "SI_1_5.99")})
    with pytest.raises(ValueError, match="se lee por alias"):
        bde.read_table(FIXTURE, {"Periodo": ("2026T1",)})
    with pytest.raises(ValueError, match="se lee por alias"):
        bde.read_table(FIXTURE, {})


@pytest.mark.parametrize(
    ("label", "frequency", "period"),
    [("MAR 2026", "TRIMESTRAL", "2026T1"), ("DIC 2025", "TRIMESTRAL", "2025T4"), ("AGO 2026", "MENSUAL", "2026M08"),
     ("DIC 2021", "ANUAL", "2021"), ("JUN 2026", "SEMESTRAL", "2026S1"), ("DIC 2025", "Trimestral", "2025T4")],
)
def test_dates_become_periods(label: str, frequency: str, period: str) -> None:
    assert bde.to_period(label, frequency) == period


def test_a_value_outside_the_end_of_its_period_fails(tmp_path: Path) -> None:
    """Una serie trimestral con dato en febrero: el fichero cambió de forma."""
    with pytest.raises(ValueError, match="Dato de FEB 2026 en una serie de frecuencia 'TRIMESTRAL'"):
        bde.read_table(write(tmp_path, ['"FEB 2026","1.5","2"']), {"alias": ("SI_1_5.1",)})
    with pytest.raises(ValueError, match="Fecha desconocida"):
        bde.to_period("XYZ 2026", "MENSUAL")


@pytest.mark.parametrize("label", ["Mar 2026", "2026T1", "31/03/2026"])
def test_a_date_in_another_format_fails_instead_of_being_dropped(tmp_path: Path, label: str) -> None:
    with pytest.raises(ValueError, match="Filas con una fecha en un formato desconocido"):
        bde.read_table(write(tmp_path, ['"MAR 2026","1.5","2"', f'"{label}","1.6","2"']), {"alias": ("SI_1_5.1",)})


def test_unknown_rows_without_a_date_are_kept_in_the_detail(tmp_path: Path) -> None:
    data = bde.read_table(write(tmp_path, ['"MAR 2026","1.5","2"', '"NOTA GENERAL","Ver web",""']),
                          {"alias": ("SI_1_5.1",)})
    assert data["valor"].tolist() == [1.5]
    assert data.attrs["detalle"]["filas_sin_reconocer"] == ["NOTA GENERAL"]


def test_non_numbers_fail_and_descriptions_are_repaired(tmp_path: Path) -> None:
    path = write(tmp_path, ['"MAR 2026","1.5","2"', '"ABR 2026","_","2,5"'])
    data = bde.read_table(path, {"alias": ("SI_1_5.1",)})
    assert data["valor"].tolist() == [1.5]
    assert data.attrs["detalle"]["columnas"][0]["descripcion"] == "Estadísticas generales"
    with pytest.raises(ValueError, match="SI_1_5.2, ABR 2026: '2,5' no es un número"):
        bde.read_table(path, {"alias": ("SI_1_5.2",)})


def test_a_file_without_metadata_or_dates_fails(tmp_path: Path) -> None:
    path = tmp_path / "x.csv"
    path.write_bytes('"ALIAS DE LA SERIE","SI_1_5.1"\n"MAR 2026","1"\n'.encode("cp1252"))
    with pytest.raises(ValueError, match="Faltan las filas de metadatos"):
        bde.read_table(path, {"alias": ("SI_1_5.1",)})
    with pytest.raises(ValueError, match="sin filas de datos|no tiene filas de datos"):
        bde.parse_rows("\n".join(HEADER + FOOTER))


def test_utf8_files_are_read_too(tmp_path: Path) -> None:
    path = tmp_path / "utf8.csv"
    path.write_text("\n".join(HEADER[:2] + ['"FRECUENCIA","MENSUAL","MENSUAL"', '"ENE 2026","1","2"'] + FOOTER),
                    encoding="utf-8")
    assert bde.read_table(path, {"alias": ("SI_1_5.2",)})["valor"].tolist() == [2.0]
