"""Prueba los cálculos de las páginas (`src/data/indicadores.py`) con tablas de ejemplo pequeñas, sin ficheros."""
import numpy as np
import pandas as pd
import pytest

from src.data import catastro
from src.data import indicadores as ind


def quarters(first: str, values: list[float]) -> pd.Series:
    """Serie trimestral seguida desde `first` ("2024T1")."""
    start = ind.period_number(first)
    return pd.Series(values, index=[f"{(start + i) // 4}T{(start + i) % 4 + 1}" for i in range(len(values))],
                     dtype=float)


def months(first: str, values: list[float]) -> pd.Series:
    """Serie mensual seguida desde `first` ("2024M01")."""
    start = ind.period_number(first)
    return pd.Series(values, index=[f"{(start + i) // 12}M{(start + i) % 12 + 1:02d}" for i in range(len(values))],
                     dtype=float)


def rows(values: pd.Series, **columns: str) -> pd.DataFrame:
    """Tabla larga de `data/processed/` con una serie: `periodo`, `valor` y las columnas fijas de `columns`."""
    return pd.DataFrame({"periodo": values.index, **columns, "valor": values.to_numpy()})


# --- Periodos -----------------------------------------------------------------------------------

def test_period_numbers_are_consecutive_across_years() -> None:
    assert ind.period_number("2026T1") - ind.period_number("2025T4") == 1
    assert ind.period_number("2026M01") - ind.period_number("2025M12") == 1
    assert ind.period_number("2026") - ind.period_number("2025") == 1
    with pytest.raises(ValueError, match="sin orden"):
        ind.period_number("2026S1")
    assert (ind.quarter_of("2026M01"), ind.quarter_of("2026M08"), ind.quarter_of("2026M12")) == ("2026T1", "2026T3",
                                                                                                "2026T4")
    assert (ind.last_month_of("2026T2"), ind.last_month_of("2025T4")) == ("2026M06", "2025M12")


# --- Tasas, sumas y referencias -----------------------------------------------------------------

def test_annual_change_compares_each_period_with_the_same_one_a_year_before() -> None:
    rates = ind.annual_change(quarters("2024T1", [100, 102, 104, 106, 110, 112.2]))
    assert rates["2025T1"] == pytest.approx(10.0) and rates["2025T2"] == pytest.approx(10.0)
    assert rates.loc["2024T1":"2024T4"].isna().all()
    assert ind.annual_change(months("2024M01", [100] * 12 + [105]))["2025M01"] == pytest.approx(5.0)
    assert ind.annual_change(pd.Series([200.0, 210.0], index=["2024", "2025"]))["2025"] == pytest.approx(5.0)
    assert ind.annual_change(pd.Series([], dtype=float)).empty


def test_annual_change_is_empty_without_the_period_a_year_before() -> None:
    """Sin el 2T 2024, el 2T 2025 no se compara con el periodo anterior que haya (el 3T 2024)."""
    rates = ind.annual_change(pd.Series([100.0, 104.0, 110.0, 120.0], index=["2024T1", "2024T3", "2025T1", "2025T2"]))
    assert rates["2025T1"] == pytest.approx(10.0) and np.isnan(rates["2025T2"])
    assert list(rates.index) == ["2024T1", "2024T3", "2025T1", "2025T2"]


def test_series_with_mixed_frequencies_or_repeated_periods_fail() -> None:
    with pytest.raises(ValueError, match="mezcla"):
        ind.annual_change(pd.Series([1.0, 2.0], index=["2025T1", "2025M01"]))
    with pytest.raises(ValueError, match="repite"):
        ind.annual_change(pd.Series([1.0, 2.0], index=["2025T1", "2025T1"]))


def test_rolling_sum_needs_the_whole_window() -> None:
    sums = ind.rolling_sum(months("2024M01", [1.0] * 14), 12)
    assert sums.loc["2024M01":"2024M11"].isna().all()
    assert (sums["2024M12"], sums["2025M02"]) == (12.0, 12.0)
    assert ind.rolling_sum(quarters("2024T1", [1, 2, 3, 4, 5]), 4).tolist()[3:] == [10.0, 14.0]
    gap = ind.rolling_sum(months("2024M01", [1.0] * 14).drop("2024M06"), 12)  # las tres ventanas incluyen junio
    assert gap.isna().all() and "2024M06" not in gap.index


def test_change_extreme_and_last_point() -> None:
    values = quarters("2006T4", [90, 120, 100, 80, 95])
    assert ind.change(110, 100) == pytest.approx(10.0)
    assert ind.extreme(values, "2007T1", "2013T4") == ind.Point("2007T1", 120.0)
    assert ind.extreme(values, "2007T2", None, highest=False) == ind.Point("2007T3", 80.0)
    assert ind.extreme(values) == ind.Point("2007T1", 120.0)
    with pytest.raises(ValueError, match="Sin datos"):
        ind.extreme(values, "2010T1", "2011T4")
    assert ind.last_point(pd.Series([1.0, 2.0, np.nan], index=["2025T1", "2025T2", "2025T3"])) == ind.Point("2025T2",
                                                                                                           2.0)
    assert ind.last_point(pd.Series([2.0, 1.0], index=["2025T2", "2025T1"])) == ind.Point("2025T2", 2.0)
    with pytest.raises(ValueError):
        ind.last_point(pd.Series([np.nan], index=["2025T1"]))


def test_rebase_and_series_of() -> None:
    assert ind.rebase(quarters("2015T1", [50, 100, 150]), "2015T1").tolist() == [100.0, 200.0, 300.0]
    data = pd.DataFrame({"periodo": ["2025T2", "2025T1", "2025T1"], "codigo": ["00", "00", "01"],
                         "valor": [2.0, 1.0, 5.0]})
    picked = ind.series_of(data, codigo="00")
    assert list(picked.index) == ["2025T1", "2025T2"] and picked.tolist() == [1.0, 2.0]
    with pytest.raises(ValueError, match="repetidos"):
        ind.series_of(data)


# --- Precios reales -----------------------------------------------------------------------------

def cpi_rows() -> pd.DataFrame:
    """IPC de España (enero a mayo de 2025) y de la Comunidad de Madrid (primer trimestre), más una tasa."""
    return pd.concat([
        rows(months("2025M01", [109, 110, 111, 103, 104]), nivel="nacional", codigo="00", medida=ind.P09_INDEX),
        rows(months("2025M01", [110, 110, 110]), nivel="ccaa", codigo="13", medida=ind.P09_INDEX),
        rows(months("2025M01", [3.0, 3.0, 3.0]), nivel="nacional", codigo="00", medida="Variación anual"),
    ], ignore_index=True)


def test_quarterly_cpi_averages_three_months_and_drops_incomplete_quarters() -> None:
    cpi = ind.quarterly_cpi(cpi_rows()).set_index(["nivel", "codigo", "periodo"])["ipc"]
    assert cpi.to_dict() == {("ccaa", "13", "2025T1"): 110.0, ("nacional", "00", "2025T1"): 110.0}


def test_real_price_index_divides_by_the_cpi_of_the_same_place() -> None:
    p01 = pd.concat([
        rows(quarters("2025T1", [110, 112]), nivel="nacional", codigo="00", territorio="España",
             tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_INDEX),
        rows(quarters("2025T1", [121]), nivel="ccaa", codigo="13", territorio="Madrid, Comunidad de",
             tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_INDEX),
        rows(quarters("2025T1", [7.5]), nivel="nacional", codigo="00", territorio="España",
             tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_ANNUAL),
    ], ignore_index=True)
    real = ind.real_price_index(p01, cpi_rows()).set_index(["codigo", "periodo"])
    assert real.loc[("00", "2025T1"), "real"] == pytest.approx(100.0)
    assert real.loc[("13", "2025T1"), "real"] == pytest.approx(110.0)  # con el IPC de Madrid, no el de España
    assert np.isnan(real.loc[("00", "2025T2"), "real"])  # el 2T 2025 aún no tiene los tres meses del IPC
    assert len(real) == 3


def test_real_values_move_euros_to_the_last_period() -> None:
    nominal = quarters("2024T1", [100, 200])
    cpi = pd.Series({"2024T1": 50.0, "2024T2": 100.0, "2024T3": 999.0})
    assert ind.real_values(nominal, cpi).tolist() == [200.0, 200.0]


def test_real_values_use_the_last_period_with_cpi_when_the_cpi_is_late() -> None:
    nominal = quarters("2024T1", [100, 200, 300])
    cpi = pd.Series({"2024T1": 50.0, "2024T2": 100.0})  # el IPC del 2024T3 aún no está
    assert ind.real_base(nominal, cpi) == "2024T2"
    real = ind.real_values(nominal, cpi)
    assert real.iloc[:2].tolist() == [200.0, 200.0] and pd.isna(real.iloc[2])
    assert ind.real_values(nominal, cpi, base="2024T1").iloc[:2].tolist() == [100.0, 100.0]
    with pytest.raises(ValueError, match="IPC"):
        ind.real_base(nominal, pd.Series({"2023T4": 10.0}))


# --- Las tres medidas del precio ----------------------------------------------------------------

def test_price_measures_and_their_common_start() -> None:
    p01 = pd.concat([
        rows(quarters("2024T1", [100, 101, 102, 103, 110]), nivel="nacional", tipo_vivienda=ind.P01_GENERAL,
             medida=ind.P01_INDEX),
        rows(quarters("2025T1", [10.0]), nivel="nacional", tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_ANNUAL),
        rows(quarters("2024T1", [90] * 5), nivel="ccaa", tipo_vivienda=ind.P01_GENERAL, medida=ind.P01_INDEX),
    ], ignore_index=True)
    p03 = pd.concat([
        rows(quarters("2023T4", [1000, 1000, 1010, 1020, 1030, 1100]), nivel="nacional", regimen=ind.P03_FREE,
             antiguedad=ind.P03_ALL_AGES),
        rows(quarters("2023T4", [700] * 6), nivel="nacional", regimen="Protegida", antiguedad=ind.P03_ALL_AGES),
    ], ignore_index=True)
    p05 = rows(quarters("2024T1", [100, 100, 100, 100, 105, 106]), nivel="nacional", metodo=ind.P05_MEAN)
    measures = ind.price_measures(p01, p03, p05)
    assert list(measures) == ["IPV", "Valor tasado", "Ventas repetidas"]
    assert measures["IPV"]["variacion"].dropna().to_dict() == {"2025T1": 10.0}  # la tasa que publica el INE
    assert measures["Valor tasado"]["variacion"].dropna().round(6).to_dict() == {"2024T4": 3.0, "2025T1": 10.0}
    assert measures["Ventas repetidas"]["variacion"].dropna().round(6).to_dict() == {"2025T1": 5.0, "2025T2": 6.0}
    assert ind.common_start(measures, "variacion") == "2025T1"
    assert ind.common_start(measures, "nivel") == "2024T1"
    apart = {"a": pd.DataFrame({"nivel": quarters("2020T1", [1])}),
             "b": pd.DataFrame({"nivel": quarters("2021T1", [1])})}
    with pytest.raises(ValueError, match="no comparten"):
        ind.common_start(apart, "nivel")


# --- Valor tasado por provincia -----------------------------------------------------------------

def test_provincial_appraisal_gives_value_change_and_square_metres_per_year_of_income() -> None:
    free = {"regimen": ind.P03_FREE, "antiguedad": ind.P03_ALL_AGES}
    p03 = pd.concat([
        rows(quarters("2023T1", [1000, 1000, 1000, 1000, 1100]), nivel="nacional", codigo="00", territorio="España",
             **free),
        rows(quarters("2023T1", [2000, 2000, 2000, 2000, 2400]), nivel="provincia", codigo="28", territorio="Madrid",
             **free),
        rows(quarters("2023T1", [500, 500, 500, 500, 450]).drop("2023T2"), nivel="provincia", codigo="13",
             territorio="Ciudad Real", **free),
        rows(quarters("2023T1", [800] * 5), nivel="ccaa", codigo="13", territorio="Madrid, Comunidad de", **free),
        rows(quarters("2023T1", [600] * 5), nivel="provincia", codigo="28", territorio="Madrid", regimen="Protegida",
             antiguedad=ind.P03_ALL_AGES),
    ], ignore_index=True)
    income = {"indicador": ind.R04_NET_PER_HOUSEHOLD}
    r04 = pd.DataFrame([
        {"periodo": "2023", "nivel": "nacional", "codigo": "00", **income, "valor": 30000.0},
        {"periodo": "2023", "nivel": "provincia", "codigo": "28", **income, "valor": 40000.0},
        {"periodo": "2023", "nivel": "provincia", "codigo": "13", **income, "valor": 25000.0},
        {"periodo": "2024", "nivel": "nacional", "codigo": "00", **income, "valor": np.nan},  # año sin dato: no cuenta
        {"periodo": "2024", "nivel": "nacional", "codigo": "00", "indicador": "Renta bruta media por hogar",
         "valor": 36000.0},
    ])
    table, periods = ind.provincial_appraisal(p03, r04)
    assert periods == {"ultimo": "2024T1", "anterior": "2023T1", "renta": "2023"}
    found = table.set_index("codigo")
    assert set(found.index) == {"00", "13", "28"}  # fuera la comunidad y la vivienda protegida
    assert found.loc["00", ["valor", "variacion", "renta", "valor_anual", "m2_renta"]].tolist() == pytest.approx(
        [1100.0, 10.0, 30000.0, 1000.0, 30.0])
    assert found.loc["28", ["valor", "variacion", "m2_renta"]].tolist() == pytest.approx([2400.0, 20.0, 20.0])
    assert found.loc["13", "variacion"] == pytest.approx(-10.0)
    assert np.isnan(found.loc["13", "valor_anual"]) and np.isnan(found.loc["13", "m2_renta"])  # le falta el 2T 2023


def test_ranks_share_the_highest_place_on_ties() -> None:
    values = pd.Series([10.0, 30.0, 30.0, 5.0])
    assert ind.ranks(values).tolist() == [3, 1, 1, 4]
    assert ind.ranks(values, descending=False).tolist() == [2, 3, 3, 1]


# --- Compraventas -------------------------------------------------------------------------------

def test_registered_sales_sum_twelve_months_by_type() -> None:
    national = {"nivel": "nacional"}
    f01 = pd.concat([
        rows(months("2024M01", [10.0] * 13), **national, regimen_estado="Viviendas: Total"),
        rows(months("2024M01", [3.0] * 13), **national, regimen_estado="Vivienda nueva"),
        rows(months("2024M01", [7.0] * 13), **national, regimen_estado="Vivienda usada"),
        rows(months("2024M01", [9.0] * 13), **national, regimen_estado="Vivienda libre"),
        rows(pd.Series([120.0], index=["2024"]), **national, regimen_estado="Viviendas: Total"),
        rows(months("2024M01", [1.0] * 13), nivel="ccaa", regimen_estado="Viviendas: Total"),
    ], ignore_index=True)
    sales = ind.registered_sales(f01)
    assert list(sales.columns) == ["periodo", "tipo", "mensual", "suma_12m"]
    assert sorted(sales["tipo"].unique()) == ["Nueva", "Segunda mano", "Total"] and len(sales) == 39
    total = sales[sales["tipo"] == "Total"].set_index("periodo")["suma_12m"]
    assert total.loc["2024M01":"2024M11"].isna().all() and (total["2024M12"], total["2025M01"]) == (120.0, 120.0)
    assert sales[sales["tipo"] == "Segunda mano"].set_index("periodo").loc["2025M01", "suma_12m"] == 84.0


def test_notarial_sales_mark_sums_with_a_provisional_quarter() -> None:
    count = {"nivel": "nacional", "medida": ind.F02_COUNT}
    flags = ["", "", "", "", "p", ""]  # el 1T 2025, provisional
    f02 = pd.concat([
        *[rows(quarters("2024T1", [100.0] * 6), **count, tipo_vivienda=kind).assign(bandera=flags)
          for kind in ("Total", "Nueva", "Segunda mano")],
        rows(quarters("2024T1", [50.0] * 6), **count, tipo_vivienda="Libre").assign(bandera=""),
        rows(quarters("2024T1", [1.5e5] * 6), nivel="nacional", medida="Valor medio",
             tipo_vivienda="Total").assign(bandera=""),
    ], ignore_index=True)
    sales = ind.notarial_sales(f02)
    assert list(sales.columns) == ["periodo", "tipo", "trimestral", "suma_4t", "provisional"]
    total = sales[sales["tipo"] == "Total"].set_index("periodo")
    assert total["suma_4t"].loc["2024T1":"2024T3"].isna().all()
    assert total["suma_4t"].loc["2024T4":].tolist() == [400.0, 400.0, 400.0]
    assert total["provisional"].to_dict() == {"2024T1": False, "2024T2": False, "2024T3": False, "2024T4": False,
                                              "2025T1": True, "2025T2": True}
    assert len(sales) == 18


def test_calendar_years_keep_only_complete_years() -> None:
    assert ind.calendar_years(months("2024M01", [1.0] * 12 + [2.0] * 3)).to_dict() == {"2024": 12.0}
    assert ind.calendar_years(quarters("2023T3", [1.0] * 7)).to_dict() == {"2024": 4.0}


# --- Municipios grandes -------------------------------------------------------------------------

def municipal_rows(code: str, period: str, value: float, count: float, age: str = ind.P03_ALL_AGES) -> pd.DataFrame:
    return pd.DataFrame([{"periodo": period, "nivel": "municipio", "codigo": code, "medida": measure,
                          "antiguedad": age, "valor": number}
                         for measure, number in ((ind.P04_VALUE, value), (ind.P04_COUNT, count))])


def test_large_municipalities_take_names_and_regions_from_g01() -> None:
    p04 = pd.concat([
        municipal_rows("28079", "2025T1", 5000.0, 900.0), municipal_rows("28079", "2025T2", 5100.0, 950.0),
        municipal_rows("08019", "2025T2", 4800.0, 700.0),
        municipal_rows("08019", "2025T2", 9999.0, 10.0, "Hasta 5 años"),
        municipal_rows("45168", "2025T2", np.nan, 40.0),  # sin valor publicado: fuera
    ], ignore_index=True)
    g01 = pd.DataFrame(
        [("municipio", "28079", "Madrid", "13", "Madrid, Comunidad de"),
         ("municipio", "08019", "Barcelona", "09", "Cataluña"),
         ("municipio", "45168", "Toledo", "08", "Castilla - La Mancha"),
         ("provincia", "28", "Madrid", "13", "Madrid, Comunidad de")],
        columns=["nivel", "codigo", "territorio", "codigo_ccaa", "ccaa"])
    table, last = ind.large_municipalities(p04, g01)
    assert last == "2025T2"
    found = table.set_index("codigo")
    assert sorted(found.index) == ["08019", "28079"]
    madrid = found.loc["28079"]
    assert (madrid["valor"], madrid["tasaciones"], madrid["territorio"], madrid["codigo_ccaa"]) == (5100.0, 950.0,
                                                                                                    "Madrid", "13")
    assert found.loc["08019", "valor"] == 4800.0  # la vivienda de todas las edades, no la de hasta 5 años
    with pytest.raises(ValueError, match="28079"):
        ind.large_municipalities(p04, g01[g01["codigo"] != "28079"])


# --- Alquiler (T06b) ----------------------------------------------------------------------------

def years(first: int, values: list[float]) -> pd.Series:
    """Serie anual seguida desde `first`."""
    return pd.Series(values, index=[str(first + i) for i in range(len(values))], dtype=float)


def place(nivel: str, codigo: str, territorio: str) -> dict[str, str]:
    return {"nivel": nivel, "codigo": codigo, "territorio": territorio}


def test_rebase_by_place_sets_the_base_of_each_place_to_100() -> None:
    data = pd.concat([rows(years(2014, [90.0, 100.0, 110.0]), nivel="nacional", codigo="00"),
                      rows(years(2014, [40.0, 50.0, 60.0]), nivel="ccaa", codigo="13"),
                      rows(years(2016, [70.0]), nivel="ccaa", codigo="01")], ignore_index=True)
    rebased = ind.rebase_by_place(data, "2015")
    assert rebased.tolist()[:6] == pytest.approx([90.0, 100.0, 110.0, 80.0, 100.0, 120.0])
    assert np.isnan(rebased.iloc[6])  # sin el año base, vacío


def test_rent_versus_purchase_keeps_the_years_and_places_with_rent_index() -> None:
    def ipva(where: dict, breakdown: str, category: str, measure: str, values: pd.Series) -> pd.DataFrame:
        return rows(values, **where, desglose=breakdown, categoria=category, medida=measure)

    spain, madrid = place("nacional", "00", "España"), place("ccaa", "13", "Madrid, Comunidad de")
    building, contract = ind.IPVA_BUILDING, ind.IPVA_CONTRACT
    a01 = pd.concat([
        ipva(spain, building, ind.IPVA_TOTAL, ind.INDEX, years(2014, [98.0, 100.0, 104.0])),
        ipva(spain, building, "Vivienda colectiva", ind.INDEX, years(2014, [1.0, 1.0, 1.0])),
        ipva(spain, contract, ind.IPVA_NEW, ind.INDEX, years(2016, [108.0])),
        ipva(spain, contract, ind.IPVA_NEW, ind.ANNUAL, years(2016, [6.0])),
        ipva(spain, contract, ind.IPVA_EXISTING, ind.ANNUAL, years(2016, [2.0])),
        ipva(madrid, building, ind.IPVA_TOTAL, ind.INDEX, years(2015, [100.0, 103.0])),
    ], ignore_index=True)
    general = {"tipo_vivienda": ind.P01_GENERAL, "medida": ind.P02_MEAN}
    p02 = pd.concat([
        rows(years(2014, [45.0, 50.0, 55.0, 60.0]), **spain, **general),  # 2017: sin IPVA, fuera
        rows(years(2015, [20.0, 30.0]), **madrid, **general),
        rows(years(2015, [10.0, 11.0]), **place("ccaa", "15", "Navarra, Comunidad Foral de"), **general),
        rows(years(2015, [1.0, 1.0]), **spain, tipo_vivienda=ind.P01_GENERAL, medida="Variación anual"),
    ], ignore_index=True)
    table = ind.rent_versus_purchase(a01, p02)
    assert list(table.columns) == ["nivel", "codigo", "territorio", "periodo", "compra", "alquiler", "nuevos",
                                   "var_nuevos", "var_existentes"]
    found = table.set_index(["codigo", "periodo"]).sort_index()
    assert found.index.tolist() == [("00", "2014"), ("00", "2015"), ("00", "2016"), ("13", "2015"), ("13", "2016")]
    assert found["compra"].tolist() == pytest.approx([90.0, 100.0, 110.0, 100.0, 150.0])
    assert found.loc[("00", "2016"), ["alquiler", "nuevos", "var_nuevos", "var_existentes"]].tolist() == [
        104.0, 108.0, 6.0, 2.0]
    assert found.loc[("00", "2015"), ["nuevos", "var_nuevos"]].isna().all()


def test_change_between_compares_two_years_where_both_exist() -> None:
    data = pd.concat([rows(years(2015, [100.0, 105.0, 120.0]), **place("provincia", "28", "Madrid")),
                      rows(years(2016, [100.0, 90.0]), **place("provincia", "08", "Barcelona")),
                      rows(pd.Series([100.0, 80.0], index=["2015", "2017"]), **place("provincia", "41", "Sevilla")),
                      ], ignore_index=True)
    data.loc[(data["codigo"] == "41") & (data["periodo"] == "2017"), "territorio"] = "Sevilla (nuevo nombre)"
    table = ind.change_between(data, "2015", "2017").set_index("codigo")
    assert sorted(table.index) == ["28", "41"]  # Barcelona no tiene 2015
    assert table.loc["28", ["inicio", "fin", "variacion"]].tolist() == pytest.approx([100.0, 120.0, 20.0])
    assert table.loc["41", "variacion"] == pytest.approx(-20.0)
    assert table.loc["41", "territorio"] == "Sevilla (nuevo nombre)"  # el nombre de su última fila


def serpavi(code: str, name: str, measure: str, values: pd.Series, typology: str = ind.A04_FLATS,
            statistic: str = ind.A04_MEDIAN) -> pd.DataFrame:
    return rows(values, **place("provincia", code, name), medida=measure, tipologia=typology, estadistico=statistic)


def test_rent_effort_uses_the_last_year_with_rent_and_income() -> None:
    a04 = pd.concat([
        serpavi("28", "Madrid", ind.A04_RENT_M2, years(2023, [11.0, 12.0])),
        serpavi("28", "Madrid", ind.A04_RENT, years(2023, [750.0, 800.0])),
        serpavi("28", "Madrid", ind.A04_RENT, years(2023, [900.0, 950.0]), typology=ind.A04_HOUSES),
        serpavi("28", "Madrid", ind.A04_RENT, years(2023, [600.0, 650.0]), statistic="Percentil 25"),
        serpavi("01", "Araba/Álava", ind.A04_RENT_M2, years(2024, [9.0])),
        serpavi("01", "Araba/Álava", ind.A04_RENT, years(2024, [700.0])),  # sin 2023: sin esfuerzo
    ], ignore_index=True)
    income = {"indicador": ind.R04_NET_PER_HOUSEHOLD}
    r04 = pd.concat([
        rows(years(2022, [44000.0, 45000.0, np.nan]), **place("provincia", "28", "Madrid"), **income),
        rows(years(2022, [40000.0, 41000.0, np.nan]), **place("provincia", "01", "Araba/Álava"), **income),
        rows(years(2023, [30000.0]), **place("nacional", "00", "España"), **income),
    ], ignore_index=True)
    table, periods = ind.rent_effort(a04, r04)
    assert periods == {"ultimo": "2024", "renta": "2023"}
    found = table.set_index("codigo")
    assert found.loc["28", ["m2", "alquiler_ultimo", "alquiler", "renta", "esfuerzo"]].tolist() == pytest.approx(
        [12.0, 800.0, 750.0, 45000.0, 20.0])  # 750 × 12 / 45.000
    assert found.loc["01", "m2"] == 9.0 and np.isnan(found.loc["01", "esfuerzo"])
    with pytest.raises(ValueError, match="ningún año"):
        ind.rent_effort(a04, r04.assign(periodo="2019"))


def test_share_of_flats_uses_the_last_year_with_both_counts() -> None:
    count = {"nivel": "nacional", "codigo": "00", "medida": ind.A04_COUNT, "estadistico": "Total"}
    a04 = pd.concat([rows(years(2023, [900.0, 950.0]), **count, tipologia=ind.A04_FLATS),
                     rows(years(2023, [100.0]), **count, tipologia=ind.A04_HOUSES)], ignore_index=True)
    year, share = ind.share_of_flats(a04)
    assert year == "2023" and share == pytest.approx(90.0)


# --- Consecuencias (T06c) -----------------------------------------------------------------------

def test_last_common_takes_the_last_period_with_every_series() -> None:
    spain = pd.Series([1.0, 2.0, 3.0], index=["2023", "2024", "2025"])
    eu = pd.Series([1.0, 2.0, np.nan], index=["2023", "2024", "2025"])  # la UE, un año por detrás
    assert ind.last_common(spain, eu) == "2024" and ind.last_common(spain) == "2025"
    with pytest.raises(ValueError, match="ningún periodo"):
        ind.last_common(spain, pd.Series([1.0], index=["2010"]))


def test_lowest_quarters_names_the_lowest_quarter_of_each_complete_year() -> None:
    values = quarters("2024T1", [10, 12, 7, 11, 9, 4, 8, 10, 6])  # 2026 solo tiene el 1T: no entra
    assert ind.lowest_quarters(values).to_dict() == {"2024": 3, "2025": 2}
    with pytest.raises(ValueError, match="trimestral"):
        ind.lowest_quarters(pd.Series([1.0], index=["2024"]))


def r10_rows(values: dict[str, float], unknown: float, size: str, code: str = "00") -> pd.DataFrame:
    """Filas de R10 de un tamaño del hogar: un valor por tramo de superficie, el de "No consta" y su total."""
    total = sum(values.values()) + unknown
    cells = {**values, ind.R10_NO_AREA: unknown, ind.R10_ALL_AREAS: total}
    return pd.DataFrame({"nivel": "nacional" if code == "00" else "provincia", "codigo": code,
                         "territorio": "España" if code == "00" else "Ceuta", "tamano_hogar": size,
                         "superficie": list(cells), "valor": list(cells.values())})


def test_small_space_counts_the_areas_that_surely_give_15_m2_or_less_per_person() -> None:
    """Valor de control: 10 hogares por tramo y tamaño. 2 personas: 1 tramo seguro (menos de 30 m²); 3: 2 tramos;
    4: 3; 5 o más: 4. Una persona no tiene tramo seguro."""
    areas = list(ind.R10_AREA_TOPS)
    parts = [r10_rows(dict.fromkeys(areas, 10.0), 5.0, size) for size in ind.R10_PEOPLE]
    parts.append(r10_rows(dict.fromkeys(areas, 50.0), 25.0, ind.R10_ALL_SIZES))
    table = ind.small_space(pd.concat(parts, ignore_index=True)).set_index("tamano_hogar")
    assert np.isnan(table.loc["1 persona", "poco_espacio"]) and np.isnan(table.loc["1 persona", "porcentaje"])
    assert table.loc[["2 personas", "3 personas", "4 personas", "5 o más personas"], "poco_espacio"].tolist() == [
        10, 20, 30, 40]
    assert table.loc["2 personas", "porcentaje"] == pytest.approx(10 / 105 * 100)
    total = table.loc[ind.R10_ALL_SIZES]
    assert (total["hogares"], total["poco_espacio"], total["sin_superficie"]) == (525, 100, 25)  # "No consta", fuera
    assert total["porcentaje"] == pytest.approx(100 / 525 * 100)


def test_small_space_needs_every_area_and_works_by_territory() -> None:
    areas = list(ind.R10_AREA_TOPS)
    ceuta = [r10_rows(dict.fromkeys(areas, 1.0), 0.0, size, "51") for size in [*ind.R10_PEOPLE, ind.R10_ALL_SIZES]]
    spain = [r10_rows(dict.fromkeys(areas, 2.0), 0.0, size) for size in [*ind.R10_PEOPLE, ind.R10_ALL_SIZES]]
    table = ind.small_space(pd.concat([*ceuta, *spain], ignore_index=True))
    totals = table[table["tamano_hogar"] == ind.R10_ALL_SIZES].set_index("codigo")["poco_espacio"]
    assert totals.to_dict() == {"00": 20, "51": 10}  # cada territorio con sus tramos
    incomplete = pd.concat(spain, ignore_index=True)
    with pytest.raises(ValueError, match="Más de 180m2"):
        ind.small_space(incomplete[incomplete["superficie"] != "Más de 180m2"])


def test_sure_areas_divide_the_top_of_each_area_by_the_people() -> None:
    assert ind.sure_areas(1) == [] and ind.sure_areas(2) == ["Menos de 30m2"]
    assert ind.sure_areas(5) == ["Menos de 30m2", "Entre 30 y 45m2", "Entre 46 y 60m2", "Entre 61 y 75m2"]
    assert ind.sure_areas(1, limit=30) == ["Menos de 30m2"]  # menos de 30 m² para una persona: menos de 30 m²


def test_shelter_places_give_the_occupancy_of_each_edition() -> None:
    rows = pd.DataFrame({
        "nivel": ["nacional"] * 5 + ["ccaa"],
        "periodo": ["2024", "2024", "2022", "2022", "2020", "2024"],
        "indicador": [ind.R13_PLACES, ind.R13_USED, ind.R13_USED, ind.R13_PLACES, ind.R13_PLACES, ind.R13_PLACES],
        "valor": [39888.0, 34145.0, 21684.0, 26690.0, 20613.0, 5305.0],
    })
    table = ind.shelter_places(rows)
    assert table["periodo"].tolist() == ["2022", "2024"]  # 2020 sin plazas ocupadas; las comunidades, fuera
    assert table["ocupacion"].round(1).tolist() == [81.2, 85.6]  # control: notas de 2022 y 2024 del INE
    with pytest.raises(ValueError, match="sin plazas"):
        ind.shelter_places(rows[rows["nivel"] == "ccaa"])


def test_value_before_undoes_a_growth_rate() -> None:
    """Control: 21.298 plazas en centros para inmigrantes en 2024, un 100,9 % más que en 2022 (nota del INE)."""
    before = ind.value_before(21298, 100.9)
    assert before == pytest.approx(10601.3, abs=0.1) and 21298 - before == pytest.approx(10696.7, abs=0.1)


# --- Demanda frente a oferta y demanda (T07a) ---------------------------------------------------

def dated(values: dict[str, float], **columns: str) -> pd.DataFrame:
    """Tabla larga con fechas puntuales ("2021-01-01"), como D01, D03 y D04, de España."""
    return pd.DataFrame({"periodo": list(values), "nivel": "nacional", "codigo": "00", "territorio": "España",
                         **columns, "valor": list(values.values())})


# Hogares de España el 1 de enero (D01, tabla 60135): los valores de control de los contrastes 3 y 4.
HOUSEHOLDS = {"2021-01-01": 18539223.0, "2022-01-01": 18822103.0, "2023-01-01": 19103050.0,
              "2024-01-01": 19314630.0, "2025-01-01": 19521046.0, "2026-01-01": 19762059.0}
BUILT = {"2021": 94728.0, "2022": 89545.0, "2023": 89320.0, "2024": 100980.0, "2025": 93650.0}  # O03, BOL57 T1.4


def built_rows(values: dict[str, float], nivel: str = "nacional", codigo: str = "00") -> pd.DataFrame:
    return pd.DataFrame({"periodo": list(values), "nivel": nivel, "codigo": codigo, "valor": list(values.values())})


def test_dated_values_keep_the_first_of_january_and_their_yearly_changes() -> None:
    values = ind.dated_series(dated({"2022-01-01": 12.0, "2021-07-01": 11.0, "2021-01-01": 10.0, "2024-01-01": 20.0},
                              tamano_hogar="Total"), tamano_hogar="Total")
    assert values.index.tolist() == ["2021-01-01", "2021-07-01", "2022-01-01", "2024-01-01"]  # en orden
    january = ind.january_values(values)
    assert january.to_dict() == {"2021": 10.0, "2022": 12.0, "2024": 20.0}
    assert ind.changes_in_year(january).to_dict() == {"2021": 2.0}  # 2022 y 2024 no son seguidos
    with pytest.raises(ValueError, match="fechas puntuales"):
        ind.dated_series(rows(years(2021, [1.0, 2.0])))


def test_household_growth_switches_from_the_epa_fourth_quarters_to_the_ecp() -> None:
    """La EPA cae en el 1T 2021 (cambio de base de población): el aumento de 2020 va del 4T 2019 al 4T 2020."""
    epa = quarters("2006T4", [100.0 + i for i in range(56)])  # miles de hogares, +1 por trimestre hasta el 3T 2020
    epa["2020T4"] = 160.0  # 4T 2019 = 152,0: +8,0 en 2020
    epa["2021T1"] = 40.0  # la base nueva, más baja
    d02 = rows(epa, nivel="nacional", personas_hogar=ind.D02_TOTAL)
    d01 = dated({"2021-01-01": 1000.0, "2021-07-01": 1500.0, "2022-01-01": 2000.0, "2023-01-01": 2600.0},
                tamano_hogar=ind.D01_TOTAL)
    table = ind.household_growth(d01, d02).set_index("periodo")
    assert table.index.tolist() == [str(year) for year in range(2008, 2023)]
    assert table.loc["2008", "hogares"] == 4000.0 and table.loc["2019", "hogares"] == 4000.0  # 4 trimestres × 1.000
    assert table.loc["2020", "hogares"] == 8000.0 and table.loc["2020", "fuente"] == "D02"
    assert table.loc[["2021", "2022"], "hogares"].tolist() == [1000.0, 600.0]
    assert set(table.loc[["2021", "2022"], "fuente"]) == {"D01"}
    assert ind.household_growth(d01, d02, first="2021").index.size == 2
    with pytest.raises(ValueError, match="D01 sin dos"):
        ind.household_growth(d01[d01["periodo"] != "2022-01-01"].iloc[:1], d02)


def test_housing_gap_gives_the_control_and_the_year_so_far() -> None:
    """Valor de control (contraste 3): 1.222.836 hogares más y 468.223 viviendas terminadas de 2021 a 2025: 754.613."""
    d01 = dated({**HOUSEHOLDS, "2026-04-01": 19816066.0, "2026-07-01": 19874860.0}, tamano_hogar=ind.D01_TOTAL)
    first_half = {f"2026M{month:02d}": 1000.0 * month for month in range(1, 7)}  # 21.000 de enero a junio
    o03 = built_rows({**BUILT, **first_half})
    table = ind.housing_gap(d01, o03).set_index("periodo")
    complete = table[table["completo"]]
    assert complete.index.tolist() == ["2021", "2022", "2023", "2024", "2025"]
    assert complete["hogares"].sum() == 1222836 and complete["terminadas"].sum() == 468223
    assert complete.loc["2025", "acumulada"] == 754613 and complete.loc["2025", "hogares"] == 241013  # IA: 240.000
    now = table.loc["2026"]
    assert (now["inicio"], now["fin"], bool(now["completo"])) == ("2026-01-01", "2026-07-01", False)
    assert (now["hogares"], now["terminadas"], now["acumulada"]) == (112801, 21000, 754613 + 112801 - 21000)
    without_june = built_rows({**BUILT, **{k: v for k, v in first_half.items() if k != "2026M06"}})
    now = ind.housing_gap(d01, without_june).set_index("periodo").loc["2026"]
    assert (now["fin"], now["hogares"], now["terminadas"]) == ("2026-04-01", 54007, 6000)  # enero a marzo
    by_months = {**{k: v for k, v in BUILT.items() if k != "2025"}, **{f"2025M{m:02d}": 1.0 for m in range(1, 13)}}
    assert ind.housing_gap(d01, built_rows(by_months)).set_index("periodo").loc["2025", "terminadas"] == 12
    assert ind.housing_gap(d01, o03, start="2027").empty


def test_completed_in_needs_every_month() -> None:
    annual, monthly = pd.Series({"2025": 50.0}), months("2026M01", [1.0, 2.0, 4.0])
    assert ind.completed_in(annual, monthly, 2025) == 50.0
    assert ind.completed_in(annual, monthly, 2026, 3) == 7.0 and ind.completed_in(annual, monthly, 2026, 2) == 3.0
    assert ind.completed_in(annual, monthly, 2026, 4) is None and ind.completed_in(annual, monthly, 2026) is None


def test_provincial_gap_is_per_thousand_households_with_the_appraisal_change() -> None:
    def households(code: str, start: float, end: float) -> pd.DataFrame:
        return dated({"2021-01-01": start, "2026-01-01": end, "2023-01-01": 0.0}, tamano_hogar=ind.D01_TOTAL).assign(
            nivel="provincia", codigo=code, territorio=f"P{code}")

    d01 = pd.concat([households("01", 1000.0, 1100.0), households("02", 2000.0, 2050.0),
                     households("03", 500.0, 520.0)], ignore_index=True)
    o03 = pd.concat([built_rows(dict.fromkeys(BUILT, 10.0), "provincia", "01"),  # 50 en cinco años
                     built_rows(dict.fromkeys(BUILT, 20.0), "provincia", "02"),
                     built_rows({k: 1.0 for k in BUILT if k != "2024"}, "provincia", "03")], ignore_index=True)

    def appraisal(code: str, low: float, high: float, quarters_2025: int = 4) -> pd.DataFrame:
        values = {f"2021T{q}": low for q in range(1, 5)} | {f"2025T{q}": high for q in range(1, quarters_2025 + 1)}
        return built_rows(values, "provincia", code).assign(regimen=ind.P03_FREE, antiguedad=ind.P03_ALL_AGES)

    p03 = pd.concat([appraisal("01", 1000.0, 1300.0), appraisal("02", 2000.0, 2200.0, 3), appraisal("03", 900.0, 999.0),
                     appraisal("01", 1.0, 1.0).assign(regimen="Protegida")], ignore_index=True)
    table = ind.provincial_gap(d01, o03, p03).set_index("codigo")
    assert table.loc["01", ["aumento", "terminadas", "brecha", "brecha_1000"]].tolist() == [100, 50, 50, 50]
    assert table.loc["02", "brecha_1000"] == pytest.approx(-25.0)  # 50 hogares y 100 viviendas por 2.000 hogares
    assert np.isnan(table.loc["03", "terminadas"]) and np.isnan(table.loc["03", "brecha_1000"])  # sin 2024
    assert table.loc["01", "variacion"] == pytest.approx(30.0) and table.loc["03", "variacion"] == pytest.approx(11.0)
    assert np.isnan(table.loc["02", "variacion"])  # 2025 sin el cuarto trimestre
    assert table.loc["01", "territorio"] == "P01"


def test_linear_fit_gives_the_slope_and_the_correlation() -> None:
    x = pd.Series([0.0, 1.0, 2.0, 3.0, np.nan])
    fit = ind.linear_fit(x, 2 * x + 1)
    assert (fit.slope, fit.intercept, fit.r, fit.n) == (pytest.approx(2.0), pytest.approx(1.0), pytest.approx(1.0), 4)
    noisy = ind.linear_fit(pd.Series([1.0, 2.0, 3.0, 4.0]), pd.Series([2.0, 1.0, 4.0, 3.0]))
    assert noisy.r == pytest.approx(0.6) and noisy.slope == pytest.approx(0.6) and noisy.intercept == pytest.approx(1.0)
    with pytest.raises(ValueError, match="tres pares"):
        ind.linear_fit(pd.Series([1.0, 2.0]), pd.Series([1.0, 3.0]))


def test_population_changes_and_foreign_born_share() -> None:
    d03 = dated({"2021-01-01": 100.0, "2021-07-01": 101.0, "2022-01-01": 103.0, "2023-01-01": 102.0}, sexo="Total")
    d03 = pd.concat([d03, dated({"2021-01-01": 1.0}, sexo="Hombres")], ignore_index=True)
    assert ind.population_changes(d03).to_dict() == {"2021": 3.0, "2022": -1.0}
    parts = {"Total": {"2002-01-01": 200.0, "2026-07-01": 250.0}, ind.D04_ABROAD: {"2002-01-01": 10.0,
                                                                                    "2026-07-01": 50.0}}
    d04 = pd.concat([dated(values, sexo="Total", nacionalidad="Total", pais_nacimiento=place)
                     for place, values in parts.items()], ignore_index=True)
    assert ind.foreign_born_share(d04).to_dict() == {"2002-01-01": 5.0, "2026-07-01": 20.0}


def test_migration_balance_gives_foreigners_as_total_minus_spanish() -> None:
    """Valores de control: 2021, saldo 191.094 (DATASETS.md), de españoles −19.882."""
    d05 = pd.DataFrame({"periodo": ["2021", "2021", "2021", "2022"], "nivel": "nacional",
                        "nacionalidad": ["Total", ind.D05_SPANISH, "Total", "Total"],
                        "sexo": [ind.D05_BOTH, ind.D05_BOTH, ind.D05_BOTH, ind.D05_BOTH],
                        "tipo_saldo": [ind.D05_EXTERNAL, ind.D05_EXTERNAL, "Saldo interior", ind.D05_EXTERNAL],
                        "valor": [191094.0, -19882.0, 0.0, 727005.0]})
    table = ind.migration_balance(d05).set_index("periodo")
    assert table.loc["2021", ["total", "espanoles", "extranjeros"]].tolist() == [191094, -19882, 210976]
    assert table.loc["2022", "total"] == 727005 and np.isnan(table.loc["2022", "extranjeros"])


def test_household_sources_split_the_increase_into_population_and_size() -> None:
    households = {"2021-01-01": 100.0, "2022-01-01": 110.0, "2023-01-01": 121.0, "2024-01-01": 121.0}
    people = {"2021-01-01": 250.0, "2022-01-01": 275.0, "2023-01-01": 275.0, "2024-01-01": 302.5,
              "2021-07-01": 260.0}
    d01 = dated(households, tamano_hogar=ind.D01_TOTAL)
    d03 = dated(people, sexo="Total")
    table = ind.household_sources(d01, d03).set_index("periodo")
    assert table.index.tolist() == ["2021", "2022", "2023"]
    total = table["efecto_poblacion"] + table["efecto_tamano"]
    assert total.tolist() == pytest.approx(table["aumento"].tolist())  # Shapley: suman el aumento exacto
    assert table.loc["2021", ["efecto_poblacion", "efecto_tamano"]].tolist() == pytest.approx([10.0, 0.0])  # 2,5
    assert table.loc["2022", "efecto_poblacion"] == pytest.approx(0.0) and table.loc["2022", "efecto_tamano"] == \
        pytest.approx(11.0)  # la misma población en hogares más pequeños
    # más población y hogares más grandes: los dos efectos se anulan (½ × 27,5 × (121/275 + 121/302,5) = 11,55)
    assert table.loc["2023", "aumento"] == 0
    assert table.loc["2023", ["efecto_poblacion", "efecto_tamano"]].tolist() == pytest.approx([11.55, -11.55])
    assert table.loc["2021", "tamano"] == pytest.approx(2.5)


def test_foreign_purchases_add_resident_and_non_resident_foreigners() -> None:
    """Valor de control: 4T 2025, 16,1 % en el Boletín 57 (T2.11): (19.596 + 12.593) / 200.250."""
    def notary(period: str, residence: str, nationality: str, value: float, flag: str = "") -> dict:
        return {"periodo": period, "nivel": "nacional", "medida": ind.F03_NOTARY, "residencia": residence,
                "nacionalidad": nationality, "bandera": flag, "valor": value}

    cells = [notary("2025T4", "Total", "Total", 200250.0), notary("2025T4", ind.F03_RESIDENT, ind.F03_FOREIGN, 19596.0),
             notary("2025T4", ind.F03_NON_RESIDENT, ind.F03_FOREIGN, 12593.0),
             notary("2025T4", ind.F03_NON_RESIDENT, "Total", 13652.0),
             notary("2026T1", "Total", "Total", 100.0, "p"),
             notary("2026T1", ind.F03_RESIDENT, ind.F03_FOREIGN, 10.0, "p"),
             notary("2026T1", ind.F03_NON_RESIDENT, ind.F03_FOREIGN, 5.0, "p"),
             {"periodo": "2025T3", "nivel": "nacional", "medida": "Compras inscritas en el registro (% del total)",
              "residencia": "Total", "nacionalidad": ind.F03_FOREIGN, "bandera": "", "valor": 13.58},
             {"periodo": "2025T4", "nivel": "nacional", "medida": "Compras inscritas en el registro (% del total)",
              "residencia": "Total", "nacionalidad": ind.F03_FOREIGN, "bandera": "", "valor": 13.52}]
    table = ind.foreign_purchases(pd.DataFrame(cells)).set_index("periodo")
    assert table.index.tolist() == ["2025T3", "2025T4", "2026T1"]
    assert round(table.loc["2025T4", "notario"], 1) == 16.1 and table.loc["2025T4", "registro"] == 13.52
    assert table.loc["2026T1", ["residentes", "no_residentes", "notario"]].tolist() == pytest.approx([10.0, 5.0, 15.0])
    assert table["provisional"].tolist() == [False, False, True]
    assert np.isnan(table.loc["2025T3", "notario"]) and np.isnan(table.loc["2026T1", "registro"])


# --- Oferta (T07b) ------------------------------------------------------------------------------

def national(values: pd.Series, **columns: str) -> pd.DataFrame:
    """Tabla larga de España (`nivel` nacional) con una serie."""
    return rows(values, nivel="nacional", codigo="00", **columns)


def test_national_series_keeps_one_frequency_of_spain() -> None:
    data = pd.concat([national(years(2024, [10.0, 20.0])), national(months("2025M11", [1.0, 2.0])),
                      rows(years(2024, [5.0, 6.0]), nivel="ccaa", codigo="13")], ignore_index=True)
    assert ind.national_series(data, "A").to_dict() == {"2024": 10.0, "2025": 20.0}
    assert ind.national_series(data, "M").index.tolist() == ["2025M11", "2025M12"]
    assert ind.national_series(data, "T").empty


def test_record_since_finds_the_last_period_that_reached_the_last_value() -> None:
    values = months("2024M01", [5.0, 9.0, 3.0, 7.0, 8.0])
    assert ind.record_since(values) == "2024M02"  # 8: la cifra más alta desde febrero (9)
    assert ind.record_since(values, highest=False) == "2024M04"  # y la más baja desde abril (7)
    assert ind.record_since(months("2024M01", [5.0, 8.0, 3.0, 8.0])) == "2024M02"  # un empate cuenta
    assert ind.record_since(months("2024M01", [1.0, 2.0, 3.0, np.nan])) is None  # 3 es el récord: no hay periodo


def construction_rows(annual: dict[str, float], monthly: list[float], **columns: str) -> pd.DataFrame:
    """Años y meses (desde enero de 2025) de una serie de construcción de España."""
    return pd.concat([national(pd.Series(annual, dtype=float), **columns),
                      national(months("2025M01", monthly), **columns)], ignore_index=True)


def test_construction_adds_free_and_protected_homes_by_year_and_in_twelve_months() -> None:
    """Valor de control (BOL57 T1.2 y T1.4): en 2025, 93.650 viviendas terminadas = 80.792 libres + 12.858
    protegidas, y 121.827 libres iniciadas."""
    o03 = construction_rows({"2024": 100980.0, "2025": 93650.0}, [7800.0] * 11 + [7850.0, 8000.0])
    o01 = pd.concat([construction_rows({"2025": 80792.0}, [6700.0] * 11 + [7092.0, 7000.0], estado=ind.O01_FINISHED),
                     construction_rows({"2025": 121827.0}, [10000.0] * 11 + [11827.0, 12000.0],
                                       estado=ind.O01_STARTED)], ignore_index=True)
    o02 = pd.concat([construction_rows({"2025": 12858.0}, [1100.0] * 11 + [758.0, 1000.0],
                                       calificacion=ind.O02_FINAL),
                     construction_rows({"2025": 5.0}, [1.0] * 13, calificacion="Provisional")], ignore_index=True)
    years_table, sums = ind.construction(o01, o02, o03)
    assert list(years_table.columns) == ["periodo", *ind.CONSTRUCTION]
    by_year = years_table.set_index("periodo")
    assert by_year.loc["2025"].tolist() == [93650.0, 80792.0, 12858.0, 121827.0]
    assert by_year.loc["2024", "terminadas"] == 100980.0 and by_year.loc["2024"].isna().sum() == 3
    by_month = sums.set_index("periodo")
    assert by_month.index.tolist() == ["2025M12", "2026M01"]  # solo con los 12 meses
    assert by_month.loc["2025M12"].tolist() == by_year.loc["2025"].tolist()  # la suma de diciembre es el año
    assert by_month.loc["2026M01"].tolist() == [93850.0, 81092.0, 12758.0, 123827.0]


def test_stock_per_household_uses_the_fourth_quarter_of_the_epa() -> None:
    """Valor de control: a 31 de diciembre de 2025, 27.099.556 viviendas (MIVAU) y 19.853.400 hogares en el 4T 2025
    (EPA): 1,365 viviendas por hogar, y el 27,8 % no son principales."""
    o06 = pd.concat([national(years(2024, [26_900_000.0, 27_099_556.0]), tipo=ind.O06_TOTAL),
                     national(years(2024, [19_300_000.0, 19_571_428.0]), tipo=ind.O06_MAIN),
                     national(years(2024, [7_600_000.0, 7_528_128.0]), tipo=ind.O06_OTHER),
                     rows(years(2025, [1.0]), nivel="ccaa", codigo="13", tipo=ind.O06_TOTAL)], ignore_index=True)
    epa = quarters("2025T1", [19_600.0, 19_700.0, 19_800.0, 19_853.4])  # miles de hogares; sin el 4T 2024
    d02 = pd.concat([rows(epa, nivel="nacional", personas_hogar=ind.D02_TOTAL),
                     rows(epa / 4, nivel="nacional", personas_hogar="1 persona")], ignore_index=True)
    table = ind.stock_per_household(o06, d02).set_index("periodo")
    assert table.index.tolist() == ["2025"]  # 2024 no tiene el 4T de la EPA
    row = table.loc["2025"]
    assert row["parque"] == 27_099_556 and row["hogares"] == pytest.approx(19_853_400)
    assert round(row["por_hogar"], 3) == 1.365 and round(row["no_principales_pct"], 1) == 27.8
    without_main = o06[~((o06["tipo"] == ind.O06_MAIN) & (o06["periodo"] == "2025"))]
    assert ind.stock_per_household(without_main, d02).empty  # un año sin todos los datos no sale


def test_non_habitual_gives_the_census_shares_and_the_last_tourist_period() -> None:
    """Valor de control: en España, 3.828.307 viviendas vacías (14,38 %) y 2.517.628 de uso esporádico (9,46 %) de
    26.623.708 (Censo 2021), y 341.001 viviendas turísticas (1,28 %) en mayo de 2026."""
    def census(nivel: str, codigo: str, name: str, counts: list[float]) -> pd.DataFrame:
        return pd.DataFrame({"periodo": "2021", **place(nivel, codigo, name),
                             "categoria": [ind.O07_ALL, ind.O07_EMPTY, ind.O07_SPORADIC], "valor": counts})

    def tourist(nivel: str, codigo: str, period: str, count: float, share: float) -> pd.DataFrame:
        return pd.DataFrame({"periodo": period, "nivel": nivel, "codigo": codigo,
                             "medida": [ind.O08_COUNT, ind.O08_SHARE, "Plazas"], "valor": [count, share, 9.0]})

    o07 = pd.concat([census("provincia", "28", "Madrid", [1000.0, 100.0, 50.0]),
                     census("nacional", "00", "Total Nacional", [26_623_708.0, 3_828_307.0, 2_517_628.0]),
                     census("ccaa", "13", "Madrid, Comunidad de", [1000.0, 100.0, 50.0]),
                     census("provincia", "01", "Araba/Álava", [200.0, 30.0, 10.0])], ignore_index=True)
    o08 = pd.concat([tourist("nacional", "00", "2026M05", 341_001.0, 1.28),
                     tourist("nacional", "00", "2025M11", 300_000.0, 1.13),
                     tourist("provincia", "28", "2026M05", 20.0, 2.0),
                     tourist("provincia", "01", "2025M11", 4.0, 2.0)], ignore_index=True)
    table, period = ind.non_habitual(o07, o08)
    assert period == "2026M05"
    assert table["codigo"].tolist() == ["00", "01", "28"]  # España y las provincias, sin las comunidades
    spain = table.iloc[0]
    assert round(spain["vacias_pct"], 2) == 14.38 and round(spain["esporadico_pct"], 2) == 9.46
    assert (spain["turisticas"], spain["turisticas_pct"]) == (341_001.0, 1.28)
    alava = table.set_index("codigo").loc["01"]
    assert (alava["territorio"], alava["vacias_pct"], alava["esporadico_pct"]) == ("Araba/Álava", 15.0, 5.0)
    assert pd.isna(alava["turisticas"]) and pd.isna(alava["turisticas_pct"])  # sin dato de mayo de 2026


def test_non_habitual_takes_the_last_period_with_both_tourist_figures() -> None:
    """El número (tabla 39364) y el % (39365) de turísticas pueden no llegar al mismo periodo: vale el último con los
    dos de España; sin España, el último con los dos de algún territorio. Un territorio que solo está en O08 sale con
    sus turísticas."""
    def tourist(nivel: str, codigo: str, name: str, period: str, count: float, share: float) -> pd.DataFrame:
        return pd.DataFrame({"periodo": period, **place(nivel, codigo, name), "medida": [ind.O08_COUNT, ind.O08_SHARE],
                             "valor": [count, share]})

    o07 = pd.DataFrame({"periodo": "2021", **place("nacional", "00", "Total Nacional"),
                        "categoria": [ind.O07_ALL, ind.O07_EMPTY, ind.O07_SPORADIC], "valor": [1000.0, 100.0, 50.0]})
    o08 = pd.concat([tourist("nacional", "00", "Total Nacional", "2025M11", 30.0, 3.0),
                     tourist("provincia", "44", "Teruel", "2025M11", 5.0, 0.5),
                     tourist("nacional", "00", "Total Nacional", "2026M05", 40.0, 4.0).iloc[:1]],  # sin el %
                    ignore_index=True)
    table, period = ind.non_habitual(o07, o08)
    assert period == "2025M11"
    rows = table.set_index("codigo")
    assert (rows.loc["00", "turisticas"], rows.loc["00", "turisticas_pct"]) == (30.0, 3.0)
    teruel = rows.loc["44"]
    assert (teruel["territorio"], teruel["turisticas"]) == ("Teruel", 5.0) and pd.isna(teruel["vacias_pct"])
    table, period = ind.non_habitual(o07, o08[o08["nivel"] != "nacional"])
    assert period == "2025M11" and pd.isna(table.set_index("codigo").loc["00", "turisticas"])


def test_quarterly_mean_averages_complete_quarters() -> None:
    assert ind.quarterly_mean(months("2025M01", [1.0, 2.0, 3.0, 4.0, 5.0])).to_dict() == {"2025T1": 2.0}
    with pytest.raises(ValueError, match="no es mensual"):
        ind.quarterly_mean(quarters("2025T1", [1.0]))


def test_base_year_sets_the_mean_of_the_year_to_100() -> None:
    values = quarters("2015T1", [90.0, 100.0, 110.0, 100.0, 120.0])
    assert ind.base_year(values, "2015").tolist() == pytest.approx([90.0, 100.0, 110.0, 100.0, 120.0])
    assert ind.base_year(values * 2, "2015")["2016T1"] == pytest.approx(120.0)
    with pytest.raises(ValueError, match="2016 no tiene todos"):
        ind.base_year(values, "2016")


def test_building_costs_start_with_the_three_series_and_index_them_to_the_base() -> None:
    o09 = pd.concat([national(quarters("2014T4", [80.0, 100.0, 100.0, 100.0, 100.0, 100.0, 150.0]),
                              tamano_municipio=ind.O09_ALL),
                     national(quarters("2014T4", [1.0] * 7), tamano_municipio="Menos de 1.000 habitantes")],
                    ignore_index=True)
    o10 = national(months("2015M01", [100.0] * 12 + [110.0] * 3))  # 2015 y el 1T 2016
    p09 = pd.concat([national(months("2015M01", [100.0] * 12 + [102.0, 103.0, 104.0, 105.0]), medida=ind.P09_INDEX),
                     national(months("2015M01", [9.0] * 16), medida="Variación anual")], ignore_index=True)
    table = ind.building_costs(o09, o10, p09).set_index("periodo")
    # Desde el 1T 2015 (el 4T 2014 solo tiene suelo) hasta el 2T 2016 (solo suelo: al IPC le falta un mes).
    assert table.index.tolist() == ["2015T1", "2015T2", "2015T3", "2015T4", "2016T1", "2016T2"]
    assert table.loc["2016T1", ["suelo_100", "costes_100", "ipc_100"]].tolist() == pytest.approx([100.0, 110.0, 103.0])
    assert table.loc["2016T2", "suelo_100"] == 150.0 and table.loc["2016T2", ["costes", "ipc"]].isna().all()


def test_finished_homes_compare_complete_years_of_certificates_with_completed_homes() -> None:
    """Valor de control: en 2025, 88.254 viviendas con certificado de fin de obra (BOL57 T1.4) y 93.650 terminadas:
    el 94,2 %."""
    o04 = national(months("2025M01", [7354.0] * 11 + [7360.0] + [1.0] * 3))  # 2026, incompleto
    o03 = pd.concat([national(years(2024, [100_980.0, 93_650.0])), national(months("2025M01", [5.0] * 12))],
                    ignore_index=True)
    table = ind.finished_homes(o04, o03).set_index("periodo")
    assert table.index.tolist() == ["2025"]
    assert table.loc["2025", "certificados"] == 88_254 and round(table.loc["2025", "certificados_pct"], 1) == 94.2


# --- Financiación y renta (T07c) ----------------------------------------------------------------

def test_annual_mean_averages_complete_years_only() -> None:
    assert ind.annual_mean(months("2024M01", [1.0] * 12 + [2.0] * 3)).to_dict() == {"2024": 1.0}
    assert ind.annual_mean(quarters("2020T1", [10.0, 20.0, 30.0, 40.0, 50.0])).to_dict() == {"2020": 25.0}


def test_mortgage_costs_join_the_euribor_with_the_rate_and_fixed_share_of_home_mortgages() -> None:
    """Valor de control (nota de prensa H0726 del INE y BOE-A-2026-20519): julio de 2026, tipo medio al inicio del
    3,01 % y 62,3 % a tipo fijo; Euríbor del 2,855 % en julio y del 3,247 % en septiembre."""
    def f05(measure: str, kind: str, values: list[float], nature: str = ind.F_HOMES) -> pd.DataFrame:
        return national(months("2026M06", values), medida=measure, tipo_interes=kind, naturaleza=nature)

    data = pd.concat([f05(ind.F05_RATE, ind.F05_ALL, [2.95, 3.01]), f05(ind.F05_SHARE, ind.F05_FIXED, [63.0, 62.3]),
                      f05(ind.F05_SHARE, "Variable", [37.0, 37.7]), f05(ind.F05_RATE, "Fijo", [3.2, 3.1]),
                      f05(ind.F05_RATE, ind.F05_ALL, [9.0, 9.0], nature="Total fincas")], ignore_index=True)
    euribor = rows(months("2026M07", [2.85509, 2.95367, 3.247]), nivel="agregado", codigo="EA")
    table = ind.mortgage_costs(data, euribor).set_index("periodo")
    assert table.index.tolist() == ["2026M06", "2026M07", "2026M08", "2026M09"]
    assert table.loc["2026M07"].tolist() == pytest.approx([2.85509, 3.01, 62.3])
    assert table.loc["2026M09", "euribor"] == 3.247 and table.loc["2026M09", ["tipo", "fijo_pct"]].isna().all()
    assert np.isnan(table.loc["2026M06", "euribor"]) and table.loc["2026M06", "tipo"] == 2.95


def test_mortgage_boom_sums_twelve_months_and_compares_them_with_registered_sales() -> None:
    """Valor de control (nota de prensa H0726 del INE): julio de 2026, 43.372 hipotecas sobre viviendas con un importe
    medio de 180.785 €. F04 da el importe en miles de euros."""
    count = months("2025M07", [40_000.0] * 12 + [43_372.0])
    amount = months("2025M07", [6_000_000.0] * 12 + [43_372 * 180.785])
    f04 = pd.concat([national(count, naturaleza=ind.F_HOMES, medida=ind.F04_COUNT),
                     national(amount, naturaleza=ind.F_HOMES, medida=ind.F04_AMOUNT),
                     national(count * 2, naturaleza="Total fincas", medida=ind.F04_COUNT)], ignore_index=True)
    f01 = pd.concat([national(months("2025M07", [60_000.0] * 13), regimen_estado=ind.F01_ALL),
                     national(years(2025, [1.0]), regimen_estado=ind.F01_ALL),  # el dato anual no cuenta
                     national(months("2025M07", [1.0] * 13), regimen_estado="Vivienda nueva")], ignore_index=True)
    p09 = national(months("2025M07", [100.0] * 12 + [112.0]), medida=ind.P09_INDEX)
    table, base = ind.mortgage_boom(f04, f01, p09)
    table = table.set_index("periodo")
    assert base == "2026M07" and table.index[0] == "2025M07"
    july = table.loc["2026M07"]
    assert july["hipotecas_mes"] == 43_372 and round(july["importe_medio_mes"]) == 180_785
    assert table.loc["2026M05", ["hipotecas", "importe_medio", "por_100"]].isna().all()  # sin 12 meses
    june = table.loc["2026M06"]  # sumas de julio de 2025 a junio de 2026, con un IPC medio de 100 frente a 101
    assert june[["hipotecas", "importe", "importe_medio", "compraventas"]].tolist() == pytest.approx(
        [480_000, 72e9, 150_000, 720_000])
    assert june["importe_real"] == pytest.approx(151_500) and june["por_100"] == pytest.approx(200 / 3)
    assert july["importe_real"] == pytest.approx(july["importe_medio"]) and july["hipotecas"] == 483_372


def test_price_and_incomes_divide_income_by_households_and_index_every_series() -> None:
    """Valor de control: renta disponible bruta por hogar de 37.658 € en 2015 (692.003 millones de euros entre
    18.375.975 hogares de media)."""
    p02 = pd.concat([national(years(2014, [50.0, 55.6, 58.38]), tipo_vivienda=ind.P01_GENERAL, medida=ind.P02_MEAN),
                     national(years(2014, [9.0, 9.0, 9.0]), tipo_vivienda=ind.P01_GENERAL, medida="Variación anual"),
                     national(years(2014, [1.0, 1.0, 1.0]), tipo_vivienda="Vivienda nueva", medida=ind.P02_MEAN)],
                    ignore_index=True)
    r02 = pd.concat([national(quarters("2015T1", [170_000.0, 172_000.0, 174_000.0, 176_003.0, 180_000.0]),
                              ajuste=ind.R02_RAW, medida=ind.R02_LEVEL),
                     national(quarters("2015T1", [1.0] * 5), ajuste="Datos ajustados de estacionalidad y calendario",
                              medida=ind.R02_LEVEL)], ignore_index=True)
    d02 = pd.concat([national(quarters("2015T1", [18_300.0, 18_350.0, 18_400.0, 18_453.9, 18_500.0]),
                              personas_hogar=ind.D02_TOTAL),
                     national(quarters("2015T1", [5_000.0] * 5), personas_hogar="Una persona")], ignore_index=True)
    r03 = pd.concat([national(years(2016, [26_730.0, 28_417.0]), indicador=ind.R03_NET),
                     national(years(2016, [1.0, 1.0]), indicador="Renta media por hogar (con alquiler imputado)")],
                    ignore_index=True)
    r05 = national(years(2015, [23_106.3, 23_156.3]), sector=ind.R05_ALL, sexo=ind.R05_BOTH)
    table = ind.price_and_incomes(p02, r02, d02, r03, r05).set_index("periodo")
    assert table.index.tolist() == ["2014", "2015", "2016"]
    assert round(table.loc["2015", "rdb_hogar"]) == 37_658 and table.loc["2015", "rdb"] == 692_003e6
    assert table.loc["2015", ["ipv_100", "rdb_hogar_100", "renta_ecv_100", "ganancia_100"]].tolist() == [100.0] * 4
    assert table.loc["2015", "renta_ecv"] == 26_730 and table.loc["2016", "renta_ecv"] == 28_417  # la ECV 2017
    assert table.loc["2016", "ipv_100"] == pytest.approx(105.0) and table.loc["2014", "ipv_100"] == pytest.approx(
        50 / 55.6 * 100)
    assert table.loc["2016", ["rdb", "hogares", "rdb_hogar"]].isna().all()  # 2016 no tiene sus cuatro trimestres
    without_base = ind.price_and_incomes(p02, r02, d02, r03, r05[r05["periodo"] != "2015"]).set_index("periodo")
    assert without_base["ganancia_100"].isna().all() and without_base.loc["2016", "ganancia"] == 23_156.3


def test_oecd_ratio_ranks_the_countries_of_the_last_quarter_of_spain() -> None:
    def p07(codigo: str, values: pd.Series, nivel: str = "pais", measure: str = ind.P07_INCOME) -> pd.DataFrame:
        return rows(values, nivel=nivel, codigo=codigo, territorio=codigo.lower(), medida=measure)

    data = pd.concat([p07("ES", quarters("2026T1", [120.0, 128.8])), p07("PT", quarters("2026T2", [144.7])),
                      p07("FR", quarters("2026T2", [105.0])), p07("DE", quarters("2026T1", [84.7])),
                      p07("EA", quarters("2026T2", [109.3]), nivel="agregado"),
                      p07("OECD", quarters("2025T3", [100.0]), nivel="agregado"),
                      p07("DE", quarters("2026T2", [1.0]), measure=ind.P07_RENT),
                      p07("PT", pd.Series([150.0], index=["2027"]))], ignore_index=True)  # un año no cuenta
    shown, quarter, missing = ind.oecd_ratio(data, ind.P07_INCOME)
    assert quarter == "2026T2"
    assert shown["codigo"].tolist() == ["PT", "ES", "EA", "FR"]
    assert shown["puesto"].tolist() == [1, 2, pd.NA, 3]
    assert missing[["codigo", "periodo"]].values.tolist() == [["DE", "2026T1"], ["OECD", "2025T3"]]
    shown, quarter, _ = ind.oecd_ratio(data, ind.P07_INCOME, spain="XX")  # sin el país, el último trimestre con dato
    assert quarter == "2026T2" and len(shown) == 4


# --- Propiedad (T06d) ---------------------------------------------------------------------------

HOMES_EACH = (1, 3, 8, 15, 50, 200)  # viviendas por titular de ejemplo en cada tramo de R14 (dentro de él)


def r14_file(year: str, holders: dict[str, list[float]], nivel: str = "nacional", codigo: str = "00",
             territorio: str = "España") -> pd.DataFrame:
    """Un fichero de R14 de ejemplo: los titulares de cada tipo por tramo (1 en cada tramo si el tipo no está en
    `holders`), sus viviendas (`HOMES_EACH` cada uno) y los totales del fichero, que los cálculos no usan."""
    fixed = {"tabla": f"p_spi_{nivel}_{year}", "periodo": year, "nivel": nivel, "codigo": codigo,
             "territorio": territorio}
    rows = []
    for kind in ind.R14_TYPES:
        for bracket, count, each in zip(ind.R14_BRACKETS, holders.get(kind, [1.0] * 6), HOMES_EACH):
            rows += [{**fixed, "medida": ind.R14_HOLDERS, "tipo_titular": kind, "tramo": bracket, "valor": count},
                     {**fixed, "medida": ind.R14_HOMES, "tipo_titular": kind, "tramo": bracket, "valor": count * each}]
    data = pd.DataFrame(rows)
    totals = [{**fixed, "medida": measure, "tipo_titular": ind.R14_TOTAL, "tramo": ind.R14_TOTAL, "valor": value}
              for measure, value in data.groupby("medida")["valor"].sum().items()]
    return pd.concat([data, pd.DataFrame(totals)], ignore_index=True)


PERSONS_2026 = [700.0, 280.0, 15.0, 4.0, 1.0, 0.0]  # personas físicas de ejemplo por tramo (suman 1.000)
COMPANIES_2026 = [50.0, 30.0, 10.0, 6.0, 3.0, 1.0]  # personas jurídicas privadas (suman 100)


def test_r14_names_are_those_of_the_catastro_reader() -> None:
    assert (ind.R14_HOLDERS, ind.R14_HOMES, ind.R14_TOTAL) == (catastro.HOLDERS, catastro.HOMES, catastro.TOTAL)
    assert ind.R14_TYPES == tuple(catastro.TYPES.values())
    assert ind.R14_BRACKETS == tuple(name for name, _, _ in catastro.BRACKETS.values())
    lowest = {name: low for name, low, _ in catastro.BRACKETS.values()}  # cada umbral: los tramos que lo superan
    assert ind.R14_LARGE == {"Más de 10": tuple(b for b in ind.R14_BRACKETS if lowest[b] > 10),
                             "Más de 100": tuple(b for b in ind.R14_BRACKETS if lowest[b] > 100)}


def test_r14_cells_orders_the_cells_and_leaves_out_the_totals() -> None:
    data = pd.concat([r14_file("2026", {}), r14_file("2024", {}),
                      r14_file("2026", {}, nivel="ccaa", codigo="13", territorio="Madrid, Comunidad de")],
                     ignore_index=True)
    cells = ind.r14_cells(data.sample(frac=1, random_state=1), "nacional", "00")
    assert cells.columns.tolist() == ["periodo", "tipo_titular", "tramo", "titulares", "viviendas"]
    assert len(cells) == 48 and ind.R14_TOTAL not in set(cells["tipo_titular"]) | set(cells["tramo"])
    assert cells["periodo"].tolist() == ["2024"] * 24 + ["2026"] * 24
    assert cells["tipo_titular"].tolist()[:24] == [kind for kind in ind.R14_TYPES for _ in ind.R14_BRACKETS]
    assert cells["tramo"].tolist()[:6] == list(ind.R14_BRACKETS)
    assert cells["viviendas"].tolist()[:6] == [float(each) for each in HOMES_EACH]


def test_r14_cells_fail_without_the_territory_or_a_cell() -> None:
    data = r14_file("2026", {})
    with pytest.raises(ValueError, match="sin datos de ccaa 13"):
        ind.r14_cells(data, "ccaa", "13")
    gap = (data["tipo_titular"] == ind.R14_COMPANIES) & (data["tramo"] == "6 a 10") & (data["medida"] == ind.R14_HOMES)
    with pytest.raises(ValueError, match="sin 1 celdas"):
        ind.r14_cells(data[~gap], "nacional", "00")


def test_holdings_by_bracket_gives_each_bracket_its_share_of_the_type() -> None:
    data = pd.concat([r14_file("2026", {ind.R14_PERSONS: PERSONS_2026, ind.R14_COMPANIES: COMPANIES_2026}),
                      r14_file("2025", {ind.R14_PERSONS: [10.0] * 6})], ignore_index=True)
    persons = ind.holdings_by_bracket(data, "nacional", "00").set_index(["periodo", "tramo"])
    assert persons.columns.tolist() == ["titulares", "viviendas", "pct_titulares", "pct_viviendas"]
    last = persons.loc["2026"]
    assert last["titulares"].tolist() == PERSONS_2026
    assert last.loc["1", "pct_titulares"] == pytest.approx(70.0)  # 700 de 1.000
    homes = sum(c * e for c, e in zip(PERSONS_2026, HOMES_EACH))  # 700 + 840 + 120 + 60 + 50 + 0 = 1.770
    assert last.loc["2 a 5", "pct_viviendas"] == pytest.approx(840 / homes * 100)
    assert persons.groupby("periodo")[["pct_titulares", "pct_viviendas"]].sum().to_numpy() == pytest.approx(100.0)
    companies = ind.holdings_by_bracket(data, "nacional", "00", ind.R14_COMPANIES).set_index(["periodo", "tramo"])
    assert companies.loc[("2026", "Más de 100"), "pct_titulares"] == pytest.approx(1.0)


def test_holdings_by_type_adds_up_the_brackets_of_each_type() -> None:
    data = r14_file("2026", {ind.R14_PERSONS: PERSONS_2026, ind.R14_COMPANIES: COMPANIES_2026})
    types = ind.holdings_by_type(data, "nacional", "00").set_index("tipo_titular")
    assert types.index.tolist() == list(ind.R14_TYPES)
    assert types.loc[ind.R14_PERSONS, "titulares"] == 1_000 and types.loc[ind.R14_PERSONS, "viviendas"] == 1_770
    homes = data[(data["tipo_titular"] == ind.R14_TOTAL) & (data["medida"] == ind.R14_HOMES)]["valor"].item()
    assert types["viviendas"].sum() == homes and types["pct_viviendas"].sum() == pytest.approx(100.0)
    assert types.loc[ind.R14_PERSONS, "pct_viviendas"] == pytest.approx(1_770 / homes * 100)


def test_large_holders_add_up_the_brackets_over_each_threshold() -> None:
    data = pd.concat([r14_file("2026", {ind.R14_PERSONS: PERSONS_2026, ind.R14_COMPANIES: COMPANIES_2026}),
                      r14_file("2024", {})], ignore_index=True)
    large = ind.large_holders(data)
    assert large.columns.tolist() == ["periodo", "umbral", "tipo_titular", "titulares", "viviendas", "pct_viviendas"]
    assert len(large) == 16 and large["periodo"].tolist()[::8] == ["2024", "2026"]
    cells = large.set_index(["periodo", "umbral", "tipo_titular"])
    over_10 = cells.loc[("2026", "Más de 10", ind.R14_COMPANIES)]
    assert over_10["titulares"] == 10 and over_10["viviendas"] == 6 * 15 + 3 * 50 + 1 * 200
    assert cells.loc[("2026", "Más de 10", ind.R14_PERSONS), ["titulares", "viviendas"]].tolist() == [5, 110]
    assert cells.loc[("2026", "Más de 100", ind.R14_PERSONS), ["titulares", "viviendas"]].tolist() == [0, 0]
    homes = data[(data["periodo"] == "2026") & (data["tipo_titular"] == ind.R14_TOTAL)
                 & (data["medida"] == ind.R14_HOMES)]["valor"].item()
    assert over_10["pct_viviendas"] == pytest.approx(440 / homes * 100)


def test_owner_groups_split_every_cell_once() -> None:
    """T16d: los seis grupos del gráfico de propietarios no se solapan y juntos son todas las viviendas del año."""
    data = pd.concat([r14_file("2026", {ind.R14_PERSONS: PERSONS_2026, ind.R14_COMPANIES: COMPANIES_2026}),
                      r14_file("2024", {})], ignore_index=True)
    groups = ind.owner_groups(data)
    assert groups.columns.tolist() == ["periodo", "grupo", "tipo_titular", "titulares", "viviendas", "pct_viviendas"]
    assert groups["periodo"].tolist() == ["2024"] * 6 + ["2026"] * 6
    assert groups["grupo"].tolist()[:6] == list(ind.OWNER_GROUPS)
    last = groups[groups["periodo"] == "2026"].set_index("grupo")
    persons = [last.loc[name, ["titulares", "viviendas"]].tolist() for name in list(ind.OWNER_GROUPS)[:3]]
    assert persons == [[980, 700 + 840], [15, 120], [5, 60 + 50 + 0]]  # hasta 5, de 6 a 10 y más de 10
    companies = last.loc["Personas jurídicas privadas"]
    assert companies["titulares"] == 100 and companies["viviendas"] == 50 + 90 + 80 + 90 + 150 + 200
    homes = data[(data["periodo"] == "2026") & (data["tipo_titular"] == ind.R14_TOTAL)
                 & (data["medida"] == ind.R14_HOMES)]["valor"].item()
    assert last["viviendas"].sum() == homes and last["pct_viviendas"].sum() == pytest.approx(100.0)
    assert last["tipo_titular"].tolist() == [ind.R14_PERSONS] * 3 + list(ind.R14_TYPES[1:])


def test_holders_over_spain_are_what_the_parts_add_above_spain() -> None:
    def totals(year: str, nivel: str, codigo: str, value: float) -> dict:
        return {"tabla": "t", "periodo": year, "nivel": nivel, "codigo": codigo, "territorio": codigo,
                "medida": ind.R14_HOLDERS, "tipo_titular": ind.R14_TOTAL, "tramo": ind.R14_TOTAL, "valor": value}

    data = pd.DataFrame([totals("2026", "nacional", "00", 100.0), totals("2026", "ccaa", "01", 60.0),
                         totals("2026", "ccaa", "02", 55.0), totals("2024", "nacional", "00", 90.0),
                         totals("2024", "ccaa", "01", 50.0), totals("2024", "ccaa", "02", 41.0)])
    excess = ind.holders_over_spain(data, "ccaa")
    assert excess.to_dict() == {"2024": 1.0, "2026": 15.0} and excess.index.tolist() == ["2024", "2026"]
    with pytest.raises(ValueError, match="nivel provincia"):
        ind.holders_over_spain(data, "provincia")


# --- Revisión del 2026-11-09, X13: el ritmo medio de una serie trimestral en los años anteriores (PRO-08) --------

def test_growth_since_gives_the_mean_yearly_growth_and_the_first_quarter() -> None:
    values = pd.Series({"2016T2": 100.0, "2021T2": 150.0, "2026T1": 190.0, "2026T2": 200.0})
    growth, first = ind.growth_since(values, "2026T2", 10)
    assert first == "2016T2" and growth == pytest.approx((2 ** 0.1 - 1) * 100)  # se dobla en 10 años: 7,18 % al año
    assert ind.growth_since(values, "2026T2", 5) == (pytest.approx(((200 / 150) ** 0.2 - 1) * 100), "2021T2")
    with pytest.raises(ValueError, match="Falta el 2016T1"):
        ind.growth_since(values, "2026T1", 10)


def test_holder_share_by_place_gives_each_territory_its_share_of_homes() -> None:
    """SIT-27 (T17a): las viviendas de las personas jurídicas privadas de cada provincia y su % de las de la provincia,
    con el total de las 24 celdas; por año, del primero al último, y por código."""
    toledo = {ind.R14_COMPANIES: COMPANIES_2026}
    data = pd.concat([r14_file("2026", toledo, nivel="provincia", codigo="45", territorio="Toledo"),
                      r14_file("2026", {}, nivel="provincia", codigo="02", territorio="Albacete"),
                      r14_file("2024", {}, nivel="provincia", codigo="45", territorio="Toledo"),
                      r14_file("2026", {})], ignore_index=True)
    shares = ind.holder_share_by_place(data.sample(frac=1, random_state=3), "provincia")
    assert shares.columns.tolist() == ["periodo", "codigo", "territorio", "viviendas", "total", "pct_viviendas"]
    assert shares[["periodo", "codigo"]].values.tolist() == [["2024", "45"], ["2026", "02"], ["2026", "45"]]
    toledo_2026 = shares.iloc[2]
    companies = sum(count * each for count, each in zip(COMPANIES_2026, HOMES_EACH))
    others = 3 * sum(HOMES_EACH)  # los otros tres tipos, con un titular en cada tramo
    assert (toledo_2026["viviendas"], toledo_2026["total"]) == (companies, companies + others)
    assert toledo_2026["pct_viviendas"] == pytest.approx(companies / (companies + others) * 100)
    assert shares.iloc[1]["pct_viviendas"] == pytest.approx(25.0)  # Albacete: un titular de cada tipo en cada tramo
    persons = ind.holder_share_by_place(data, "provincia", ind.R14_PERSONS)
    assert persons.iloc[1]["viviendas"] == sum(HOMES_EACH)


def test_holder_share_by_place_fails_without_the_level_or_a_cell() -> None:
    data = r14_file("2026", {}, nivel="provincia", codigo="45", territorio="Toledo")
    with pytest.raises(ValueError, match="sin datos del ámbito ccaa"):
        ind.holder_share_by_place(data, "ccaa")
    gap = (data["tipo_titular"] == ind.R14_PERSONS) & (data["tramo"] == "1") & (data["medida"] == ind.R14_HOMES)
    with pytest.raises(ValueError, match="celdas de menos"):
        ind.holder_share_by_place(data[~gap], "provincia")
