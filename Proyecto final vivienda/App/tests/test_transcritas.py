"""Prueba las cifras transcritas de la ERI de Registradores (T05e) y de las notas de prensa del INE (T05f)
(`data/transcritas/`, `src/data/transcritas.py`).

Lee los ficheros reales del repositorio: un error de transcripción (una cifra que no sale en su cita, una media que
no es la de los cuatro métodos, dos informes que no coinciden, dos años de un gráfico cambiados) hace fallar el test
antes que el flujo. Los fallos se prueban con copias cambiadas en una carpeta temporal.
"""
import shutil
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import pytest

from src.data import process, transcritas
from src.data.series_ficheros import P05
from src.data.series_mivau import F03, REGISTRY_SHARE

SOURCES = transcritas.read_sources()


def copy_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "transcritas"
    shutil.copytree(transcritas.FOLDER, folder)
    return folder


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


# Web y comienzo del título de los documentos de cada organismo.
AGENCIES = {transcritas.REGISTRADORES: ("www.registradores.org", "Colegio de Registradores"),
            transcritas.INE: ("www.ine.es", "INE, nota de prensa")}


def test_every_report_is_an_official_url_with_a_consult_date() -> None:
    used = set()
    for item in transcritas.TRANSCRIPTIONS:
        keys = set(pd.read_csv(transcritas.FOLDER / item.file, dtype=str)["fuente"])
        host, title = AGENCIES[item.agency]
        for key in keys:
            row = SOURCES.loc[key]
            url = urlparse(row["url"])
            assert url.scheme == "https" and url.netloc == host, key
            assert pd.Timestamp(row["fecha_consulta"]) <= pd.Timestamp.today(), key
            assert row["edicion"] and row["documento"].startswith(title), key
        used |= keys
    assert used == set(SOURCES.index)  # ningún informe sin cifras, ninguna cifra sin informe


def test_transcriptions_are_not_registry_files() -> None:
    from src.data.sources import by_key
    assert not set(transcritas.by_key()) & set(by_key())
    assert {series for item in transcritas.TRANSCRIPTIONS for series in item.series} == {"P05", "F03", "R11", "R12",
                                                                                         "R13", "D08"}


def test_p05_has_four_methods_and_their_mean_for_every_quarter() -> None:
    data = transcritas.read("eri_p05")
    assert len(data) == 46 * 5 and set(data["metodo"]) == set(transcritas.P05_METHODS.values())
    last = data[data["periodo"] == "2026T2"].set_index("metodo")["valor"]
    assert last.to_dict() == {"Aritmético": 187.6, "Aritmético suavizado": 187.9, "Geométrico": 181.1,
                              "Geométrico suavizado": 181.4, "Media de los cuatro métodos": 184.5}
    assert set(data["nivel"]) == {"nacional"}
    assert [item["clave"] for item in data.attrs["detalle"]["fuentes"]] == ["eri_2026_2t"]


def test_p05_and_f03_controls_pass_on_the_transcriptions() -> None:
    p05, _, _, _ = process.build_series(P05, Path("."), None)
    assert [process.check_control(c, p05)["estado"] for c in P05.controls] == ["ok", "ok", "ok"]
    registry = Path(".")
    table = next(t for t in F03.tables if t.key == "eri_f03a")
    data, checks, details = process.read_spec_table(table, registry, None)
    data = process.shape_table(F03, table, data)
    controls = [c for c in F03.controls if c.where.get("medida") == REGISTRY_SHARE]
    assert len(controls) == 2 and all(process.check_control(c, data)["estado"] == "ok" for c in controls)
    assert any("2022T1" in check for check in checks)


def test_f03a_keeps_the_newest_report_and_checks_the_stated_changes() -> None:
    data = transcritas.read("eri_f03a")
    assert data["periodo"].is_unique and len(data) == 24
    assert data.set_index("periodo").loc["2024T4", "valor"] == 14.48
    checks = " ".join(data.attrs["comprobaciones"])
    assert "Trimestres sin cifra en los informes leídos: 2022T1." in checks
    assert "variaciones trimestrales del texto cuadran" in checks
    fuentes = data.attrs["detalle"]["fuentes"]
    assert fuentes[0]["clave"] == "eri_2026_2t"
    assert all(item["paginas"] for item in fuentes if "(PDF)" in item["documento"])  # las notas web no tienen página


def test_a_figure_missing_from_its_quote_fails(tmp_path: Path) -> None:
    folder = copy_folder(tmp_path)
    edit(folder / "f03a.csv", "2026T2,porcentaje,15.98", "2026T2,porcentaje,15.89")
    with pytest.raises(ValueError, match="no salen en su cita"):
        transcritas.read("eri_f03a", folder)


def test_two_reports_that_disagree_fail(tmp_path: Path) -> None:
    folder = copy_folder(tmp_path)
    table = pd.read_csv(folder / "f03a.csv", dtype=str, keep_default_na=False)
    repeated = table[(table["tipo"] == transcritas.SHARE) & table.duplicated("periodo", keep=False)]
    row = repeated.index[0]
    old = table.at[row, "valor"]
    new = f"{float(old) + 1:.{transcritas.decimals(old)}f}"
    table.at[row, "valor"] = new
    table.at[row, "cita"] = table.at[row, "cita"].replace(transcritas.spanish(old), transcritas.spanish(new))
    table.to_csv(folder / "f03a.csv", index=False)
    with pytest.raises(ValueError, match="según el informe"):
        transcritas.read("eri_f03a", folder)


def test_a_change_that_does_not_match_the_levels_fails() -> None:
    shares = pd.DataFrame({"periodo": ["2026T1", "2026T2"], "valor": ["13.92", "15.98"]})
    good = pd.DataFrame({"periodo": ["2026T2"], "valor": ["2.06"]})
    assert transcritas.check_changes(good, shares, "f03a.csv")[0].startswith("1 variaciones")
    with pytest.raises(ValueError, match="el texto da 2.6 puntos"):
        transcritas.check_changes(good.assign(valor="2.6"), shares, "f03a.csv")


def test_p05_rejects_a_wrong_mean_a_gap_and_mixed_reports(tmp_path: Path) -> None:
    folder = copy_folder(tmp_path)
    edit(folder / "p05.csv", "187.6,187.9,181.1,181.4,184.5", "187.6,187.9,181.1,181.4,185.5")
    with pytest.raises(ValueError, match="la media no es la de los cuatro métodos en \\['2026T2'\\]"):
        transcritas.read("eri_p05", folder)
    table = pd.read_csv(transcritas.FOLDER / "p05.csv", dtype=str, keep_default_na=False)
    table[table["periodo"] != "2020T1"].to_csv(folder / "p05.csv", index=False)
    with pytest.raises(ValueError, match="faltan trimestres"):
        transcritas.read("eri_p05", folder)
    table.assign(fuente=["eri_2025_4t"] + ["eri_2026_2t"] * (len(table) - 1)).to_csv(folder / "p05.csv", index=False)
    with pytest.raises(ValueError, match="mezcla informes"):
        transcritas.read("eri_p05", folder)


# --- Notas de prensa del INE (T05f) ----------------------------------------------------------------

def test_ine_notes_give_the_figures_their_tables_lack() -> None:
    r11 = transcritas.read("notaine_censo2021").set_index("tipo_vivienda")["valor"]
    assert r11["1.12 Alojamientos"] == 7199 and len(r11) == 3
    d08 = transcritas.read("notaine_censo2021_miembros").set_index("tamano_hogar")["valor"]
    assert len(d08) == 6 and d08["5 o más personas"] == 7651498 and d08.sum() == 47400798  # población del censo
    r12 = transcritas.read("notaine_epsh2022")
    assert r12[["periodo", "valor"]].values.tolist() == [["2012", 22938.0]]
    r13 = transcritas.read("notaine_ecapsh")
    for indicator in ("Número medio de plazas existentes", "Número medio de plazas ocupadas"):
        rows = r13[r13["indicador"] == indicator]
        assert rows["periodo"].tolist() == [str(year) for year in range(2006, 2025, 2)], indicator
    assert set(r13["nivel"]) == {"nacional"}
    checks = r13.attrs["comprobaciones"]
    assert "2 citas dan varios periodos (los datos de un gráfico), en su orden." in checks
    assert "6 cifras salen en dos sitios y coinciden: vale la de la nota más reciente." in checks
    assert [item["clave"] for item in r13.attrs["detalle"]["fuentes"]] == ["nota_ecapsh_2024", "nota_ecapsh_2022",
                                                                          "nota_ecapsh_2020"]


def test_figures_are_found_as_the_ine_writes_them() -> None:
    assert transcritas.written_forms("7199") == ("7.199", "7199") and transcritas.written_forms("85.6") == ("85,6",)
    row = "En alojamientos 2.607 7.199"
    assert transcritas.find_figure("7199", row) == len(row) and transcritas.find_figure("607", row) == -1
    assert transcritas.find_figure("2607", "son 12.607 hogares") == -1  # no vale dentro de otra cifra
    chart = '[ "13033", "13650" ]'
    assert transcritas.find_figure("13650", chart) > transcritas.find_figure("13033", chart) > 0


def test_a_chart_year_out_of_order_or_a_figure_out_of_its_quote_fails(tmp_path: Path) -> None:
    folder = copy_folder(tmp_path)
    table = pd.read_csv(folder / "r13.csv", dtype=str, keep_default_na=False)
    chart = table["cita"].str.startswith("Gráfico") & (table["indicador"] == "Número medio de plazas existentes")
    first, second = table.index[chart & table["periodo"].isin(["2008", "2010"])]
    table.loc[[first, second], "valor"] = table.loc[[second, first], "valor"].values  # 2008 y 2010 cambiados
    table.to_csv(folder / "r13.csv", index=False)
    with pytest.raises(ValueError, match="no sale en su cita en el orden de los periodos"):
        transcritas.read("notaine_ecapsh", folder)
    edit(folder / "r12.csv", "2012,22938", "2012,22983")
    with pytest.raises(ValueError, match="no salen en su cita"):
        transcritas.read("notaine_epsh2022", folder)


@pytest.mark.parametrize("year", ["2006", "2014", "2024"])
def test_a_chart_without_one_of_its_years_fails(tmp_path: Path, year: str) -> None:
    """El gráfico de la nota de 2024 da diez datos: una fila de menos (el primer año, uno del medio o el último) falla,
    aunque el resto salga en orden."""
    folder = copy_folder(tmp_path)
    table = pd.read_csv(folder / "r13.csv", dtype=str, keep_default_na=False)
    chart = table["cita"].str.startswith("Gráfico") & (table["indicador"] == "Número medio de plazas ocupadas")
    table.drop(table.index[chart & (table["periodo"] == year)]).to_csv(folder / "r13.csv", index=False)
    with pytest.raises(ValueError, match=r"el gráfico de la cita da 10 datos y hay 9 filas"):
        transcritas.read("notaine_ecapsh", folder)
    assert transcritas.chart_values('serie "Plazas": [ "13033", "13650" ]') == ["13033", "13650"]
    assert transcritas.chart_values("La capacidad media fue de 26.690 plazas diarias.") == []


def test_two_notes_that_disagree_or_a_pdf_row_without_page_fail(tmp_path: Path) -> None:
    folder = copy_folder(tmp_path)
    edit(folder / "r13.csv", "2022,Número medio de plazas existentes,26690,nota_ecapsh_2022,3,"
                             "La capacidad media de la red de alojamiento fue de 26.690 plazas diarias.",
         "2022,Número medio de plazas existentes,26609,nota_ecapsh_2022,3,"
         "La capacidad media de la red de alojamiento fue de 26.609 plazas diarias.")
    with pytest.raises(ValueError, match="2022, Número medio de plazas existentes vale .* según el informe"):
        transcritas.read("notaine_ecapsh", folder)
    folder = copy_folder(tmp_path / "otra")
    edit(folder / "r11.csv", "1.12 Alojamientos,7199,nota_censo_2021,2,", "1.12 Alojamientos,7199,nota_censo_2021,,")
    with pytest.raises(ValueError, match="llevan su página"):
        transcritas.read("notaine_censo2021", folder)
