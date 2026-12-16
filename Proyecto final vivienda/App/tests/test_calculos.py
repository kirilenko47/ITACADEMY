"""Prueba los cálculos propios de T05d (`src/data/calculos.py`) y el tratamiento de O03 con los ficheros de ejemplo."""
import shutil
from pathlib import Path

import pandas as pd
import pytest

from src.data import calculos, process
from src.data.series_mivau import O03
from src.data.sources import by_key

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
NAMES = process.g01_names(pd.read_csv(ROOT / "data" / "processed" / "g01.csv", dtype=str, keep_default_na=False))


def month_rows(measure: str, first: str, values: list[float], table: str = "76125") -> pd.DataFrame:
    start = calculos.month_number(first)
    return pd.DataFrame({"tabla": table, "periodo": [calculos.month_label(start + i) for i in range(len(values))],
                         "nivel": "nacional", "codigo": "00", "territorio": "España", "medida": measure,
                         "valor": values})


def cpi(rate_2003: float = 3.0) -> pd.DataFrame:
    """Índice oficial de 2002M01 a 2003M12 que crece un 3 % al año, y tasas anuales desde 2001M01."""
    index = [100 * 1.03 ** (i / 12) for i in range(24)]
    rates = [3.0] * 24 + [rate_2003] * 12
    return pd.concat([month_rows("Índice", "2002M01", index), month_rows("Variación anual", "2001M01", rates, "76134"),
                      month_rows("Variación mensual", "2002M01", [0.25] * 24)], ignore_index=True)


def test_month_numbers_round_trip() -> None:
    assert calculos.month_label(calculos.month_number("2002M01") - 1) == "2001M12"
    assert calculos.month_label(calculos.month_number("1995M12")) == "1995M12"


def test_chain_back_walks_a_year_at_a_time_while_there_are_rates() -> None:
    first = calculos.month_number("2002M01")
    index = {first + i: 100.0 + i for i in range(12)}
    rates = {first + i: 10.0 for i in range(12)}
    chained = calculos.chain_back(index, rates, first)
    assert len(chained) == 24 and chained[first - 12] == pytest.approx(100 / 1.1)
    assert chained[first - 1] == pytest.approx(111 / 1.1)


def test_chained_cpi_extends_the_official_index_with_annual_rates() -> None:
    rows, checks, warnings = calculos.chained_cpi(cpi())
    assert set(rows["medida"]) == {calculos.CHAINED}
    assert rows["periodo"].iloc[0] == "2000M01" and rows["periodo"].iloc[-1] == "2003M12"
    assert rows.loc[rows["periodo"] < "2002", "tabla"].unique().tolist() == ["76134"]
    assert rows.loc[rows["periodo"] >= "2002", "tabla"].unique().tolist() == ["76125"]
    first = rows.set_index("periodo")["valor"]
    assert first["2002M01"] == 100 and first["2001M01"] == pytest.approx(100 / 1.03)
    assert first["2000M06"] == pytest.approx(100 * 1.03 ** (5 / 12) / 1.03 ** 2)
    assert list(rows.columns) == ["tabla", "periodo", "nivel", "codigo", "territorio", "medida", "valor"]
    assert checks == ["Índice enlazado: 24 meses antes de 2002M01, con las tasas anuales de la 76134. Rehecho así "
                      "desde 2003M01–2003M12, el índice oficial de 2002M01–2002M12 sale con un error máximo del 0.00 %."]
    assert warnings == []


def test_chained_cpi_warns_when_rates_do_not_rebuild_the_index() -> None:
    _, checks, warnings = calculos.chained_cpi(cpi(rate_2003=5.0))
    assert "error máximo del 1.90 %" in checks[0]
    assert warnings == ["El índice enlazado se aparta del oficial hasta un 1.90 %."]
    with pytest.raises(ValueError, match="no tiene índice nacional"):
        calculos.chained_cpi(cpi().query("medida != 'Índice'"))


def part(rows: list[tuple[str, str, float]], table: str) -> pd.DataFrame:
    return pd.DataFrame([{"tabla": table, "periodo": period, "nivel": "provincia", "codigo": code, "territorio": code,
                          "valor": value} for period, code, value in rows])


def test_sum_parts_keeps_rows_with_every_part() -> None:
    free = part([("2025M01", "04", 10), ("2025M01", "11", 20), ("2025M02", "04", 30)], "32101000")
    protected = part([("2025M01", "04", 1), ("2025M01", "11", 2), ("2025M03", "04", 3)], "31205000")
    data, checks = calculos.sum_parts({"libres": free, "protegidas": protected})
    assert data.values.tolist() == [["32101000+31205000", "2025M01", "provincia", "04", "04", 11.0],
                                    ["32101000+31205000", "2025M01", "provincia", "11", "11", 22.0]]
    assert checks == ["2 filas con una sola parte no se suman (periodos 2025M02 … 2025M03)."]


def test_annual_vs_months_reports_the_widest_gap() -> None:
    months = [(f"2024M{m:02d}", "00", 10.0) for m in range(1, 13)] + [(f"2025M{m:02d}", "00", 10.0) for m in range(1, 13)]
    data = part([*months, ("2024", "00", 120.0), ("2025", "00", 125.0), ("2026", "00", 1.0)], "x").assign(
        nivel="nacional")
    assert calculos.annual_vs_months(data) == [
        "Total nacional, 2024–2025: el dato anual menos la suma de sus doce meses va de 0 a 5 (mayor diferencia en 2025)."]
    assert calculos.annual_vs_months(data[data["periodo"].str.len() == 4]) == []


def raw_folder(tmp_path: Path, keys: list[str]) -> Path:
    raw = tmp_path / "raw"
    raw.mkdir()
    for key in keys:
        shutil.copy(FIXTURES / by_key()[key].filename, raw / by_key()[key].filename)
    return raw


def test_o03_adds_free_completions_and_protected_qualifications(tmp_path: Path) -> None:
    raw = raw_folder(tmp_path, sorted({table.key for table in O03.tables}))
    outcome = process.process_one(O03, raw, NAMES)
    assert outcome.status == "ok", outcome.error
    data = outcome.data
    assert list(data.columns) == ["tabla", "periodo", "nivel", "codigo", "territorio", "valor"]
    almeria = data[(data["codigo"] == "04") & (data["periodo"] == "2025M01")]
    assert almeria[["tabla", "valor"]].values.tolist() == [["vdp005_01+31205000", 1357 + 1153]]
    for control in O03.controls:
        assert process.check_control(control, data)["estado"] == "ok", control.describe()
    assert outcome.warnings == []
    assert any("filas con una sola parte no se suman" in check for check in outcome.checks)
    assert any(check.startswith("Total nacional, 2025–2025") for check in outcome.checks)

