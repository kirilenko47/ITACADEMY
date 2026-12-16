"""Prueba los escenarios de la página Proyecciones (`src/models/escenarios.py`) y sus insumos
(`src/data/indicadores.py`, secciones T08 y T08c).

Las pruebas del modelo usan series de ejemplo con cifras redondas; las de los insumos, los datos de `data/processed/`
comparados con las cifras de control de `tests/oraculo.py`, calculadas sin `src/` con las definiciones de
`docs/PLAN-APP.md` (7.2, 7.3 y 7.4). Las cifras del plan (754.613, 1,53 millones…) son las de los datos de T08: los
tests ya no las fijan, para seguir valiendo con cada descarga.
"""
import numpy as np
import pandas as pd
import pytest

from src.data import indicadores as ind
from src.data import loaders
from src.models import escenarios as esc
from tests import oraculo
from tests.graficos import needs_data

DEMAND = pd.Series([300.0, 200.0, 100.0], index=["2026", "2027", "2028"])


# --- Modelo de la brecha (7.2) -------------------------------------------------------------------

def test_gap_path_adds_households_and_subtracts_completed_homes_each_year() -> None:
    path = esc.gap_path(1000, DEMAND, 150)
    assert path.index.tolist() == ["2026", "2027", "2028", "2029"]  # del 1 de enero de 2026 al de 2029
    assert path.tolist() == [1000, 1150, 1200, 1150]


def test_gap_path_can_close_and_go_below_zero() -> None:
    path = esc.gap_path(100, DEMAND, 400)
    assert path.tolist() == [100, 0, -200, -500]
    assert esc.closing_year(path) == "2026"  # llega a cero durante 2026: el 1 de enero de 2027 ya es 0


def test_closing_year_is_none_while_the_gap_stays_open() -> None:
    assert esc.closing_year(esc.gap_path(1000, DEMAND, 150)) is None
    assert esc.closing_year(pd.Series([-5.0, 10.0], index=["2026", "2027"])) == "2026"  # cerrada desde el principio


def test_needed_construction_closes_the_gap_in_each_year() -> None:
    needed = esc.needed_construction(1000, DEMAND)
    assert needed.index.tolist() == ["2027", "2028", "2029"]
    assert np.allclose(needed, [1300, 750, 1600 / 3])
    for year, built in needed.items():  # con esa construcción, la brecha de ese 1 de enero es cero
        path = esc.gap_path(1000, DEMAND, built)
        assert path[year] == pytest.approx(0, abs=1e-9)


def test_constant_path_repeats_the_same_increase() -> None:
    path = esc.constant_path(250, ["2026", "2027", "2028"])
    assert path.tolist() == [250, 250, 250] and path.index.tolist() == ["2026", "2027", "2028"]


@pytest.mark.parametrize("index", [["2026", "2028"], ["2027", "2026"], []])
def test_paths_need_consecutive_years(index: list[str]) -> None:
    with pytest.raises(ValueError):
        esc.gap_path(0, pd.Series([1.0] * len(index), index=index, dtype=float), 0)


# --- Visados (PRO-09, 7.4) -----------------------------------------------------------------------

GRANTED = pd.Series([80.0, 100.0], index=["2024", "2025"])  # visados ya concedidos


def test_built_from_permits_starts_with_the_permits_already_granted() -> None:
    """Con 2 años de retardo, las viviendas terminadas de 2026 y 2027 salen de los visados de 2024 y 2025; desde
    2028, de los del escenario."""
    built = esc.built_from_permits(GRANTED, 200, 0.5, 2, ["2026", "2027", "2028"])
    assert built.index.tolist() == ["2026", "2027", "2028"] and built.tolist() == [40, 50, 100]
    assert esc.built_from_permits(GRANTED, 200, 0.5, 1, ["2026", "2027"]).tolist() == [50, 100]
    assert esc.built_from_permits(GRANTED, 200, 0.5, 0, ["2026", "2027"]).tolist() == [100, 100]


@pytest.mark.parametrize(("share", "lag"), [(1.2, 1), (-0.1, 1), (0.5, -1), (0.5, 3)])  # 3: faltan los de 2023
def test_built_from_permits_checks_its_assumptions(share: float, lag: int) -> None:
    with pytest.raises(ValueError):
        esc.built_from_permits(GRANTED, 200, share, lag, ["2026"])


def test_gap_path_takes_different_completed_homes_each_year() -> None:
    built = pd.Series([100.0, 200.0, 300.0], index=DEMAND.index)
    assert esc.gap_path(1000, DEMAND, built).tolist() == [1000, 1200, 1200, 1000]
    with pytest.raises(ValueError):
        esc.gap_path(1000, DEMAND, built.iloc[:2])


def test_needed_permits_close_the_gap_in_each_year() -> None:
    """Con 1 año de retardo, las terminadas de 2026 salen de los 100 visados de 2025 (50 con el paso del 50 %): el 1 de
    enero de 2028, (1000 + 300 + 200 − 50) / (0,5 × 1) = 2900; el de 2029, (1000 + 600 − 50) / (0,5 × 2) = 1550. El
    1 de enero de 2027 no se puede: ninguna vivienda de un visado nuevo se termina antes."""
    needed = esc.needed_permits(1000, DEMAND, GRANTED, 0.5, 1)
    assert needed.index.tolist() == ["2027", "2028", "2029"]
    assert np.isnan(needed["2027"]) and np.allclose(needed[["2028", "2029"]], [2900, 1550])
    for year, permits in needed.dropna().items():  # con esos visados, la brecha de ese 1 de enero es cero
        built = esc.built_from_permits(GRANTED, permits, 0.5, 1, DEMAND.index)
        assert esc.gap_path(1000, DEMAND, built)[year] == pytest.approx(0, abs=1e-9)


def test_needed_permits_without_lag_are_the_needed_construction_over_the_step() -> None:
    assert np.allclose(esc.needed_permits(1000, DEMAND, GRANTED, 0.5, 0), esc.needed_construction(1000, DEMAND) / 0.5)
    with pytest.raises(ValueError):
        esc.needed_permits(1000, DEMAND, GRANTED, 0, 1)


# --- Accesibilidad (PRO-08) ----------------------------------------------------------------------

def test_ratio_path_stays_flat_when_price_and_income_grow_alike() -> None:
    path = esc.ratio_path(8.0, 4.0, 4.0, 10)
    assert path.index.tolist() == list(range(11)) and np.allclose(path, 8.0)


def test_ratio_path_compounds_the_growth_difference() -> None:
    path = esc.ratio_path(8.0, 10.0, 0.0, 2)
    assert np.allclose(path, [8.0, 8.8, 9.68])


def test_price_growth_for_reaches_the_target_ratio() -> None:
    growth = esc.price_growth_for(8.0, 6.0, 10, 3.0)
    assert esc.ratio_path(8.0, growth, 3.0, 10).iloc[-1] == pytest.approx(6.0)
    assert esc.price_growth_for(8.0, 8.0, 10, 3.0) == pytest.approx(3.0)  # el mismo cociente: crece como la renta
    with pytest.raises(ValueError):
        esc.price_growth_for(8.0, 6.0, 0, 3.0)


# --- Insumos con los datos (T08) -------------------------------------------------------------------

@needs_data
def test_gap_inputs_reproduce_the_control_values() -> None:
    """7.2: la brecha inicial es la de CAU-02 hasta el 1 de enero del primer año de Y01; 7.3: la senda B y la
    construcción por defecto son las medias de 2021 al año anterior, y la senda A, el aumento anual de hogares del INE.
    Con los datos de T08: 754.613, 244.567,2, 93.644,6 y +2.184.048 de 2026 a 2041 (PROH p. 1)."""
    gap = oraculo.gap()
    inputs = ind.gap_inputs(loaders.load_d01(), loaders.load_y01(), loaders.load_o03())
    assert inputs.start == str(gap.start) and inputs.recent == gap.recent
    assert inputs.initial == pytest.approx(gap.initial)
    assert inputs.recent_growth.sum() == pytest.approx(gap.growth.sum())
    assert inputs.path_b.iloc[0] == pytest.approx(gap.mean_growth) and (inputs.path_b == inputs.path_b.iloc[0]).all()
    assert inputs.recent_built.sum() == pytest.approx(gap.built.sum()) and inputs.built == pytest.approx(gap.mean_built)
    assert inputs.path_a.index.tolist() == [str(year) for year in gap.path_a.index]
    assert np.allclose(inputs.path_a, gap.path_a) and inputs.path_b.index.equals(inputs.path_a.index)


@needs_data
def test_scenarios_reproduce_the_provisional_figures_of_the_plan() -> None:
    """7.3: la brecha a 1 de enero del último año de Y01 con la construcción de 2021 al año anterior, en las dos
    sendas, y lo que pide cerrarla ese día. Con los datos de T08: 1,53 o 3,02 millones en 2041, y unas 196.000 o
    295.000 viviendas terminadas al año."""
    gap = oraculo.gap()
    inputs = ind.gap_inputs(loaders.load_d01(), loaders.load_y01(), loaders.load_o03())
    last = str(gap.path_a.index[-1] + 1)
    path_a = esc.gap_path(inputs.initial, inputs.path_a, inputs.built)
    path_b = esc.gap_path(inputs.initial, inputs.path_b, inputs.built)
    path_b_oracle = pd.Series(gap.mean_growth, index=gap.path_a.index)
    assert np.allclose(path_a, gap.path(gap.path_a, gap.mean_built))
    assert np.allclose(path_b, gap.path(path_b_oracle, gap.mean_built))
    assert esc.needed_construction(inputs.initial, inputs.path_a)[last] == pytest.approx(
        gap.needed(gap.path_a, int(last)))
    assert esc.needed_construction(inputs.initial, inputs.path_b)[last] == pytest.approx(
        gap.needed(path_b_oracle, int(last)))
    tramos = {first: inputs.path_a[str(first):str(first + 4)].sum() for first in range(gap.start, int(last), 5)}
    assert tramos == {first: pytest.approx(gap.path_a.loc[first:first + 4].sum()) for first in tramos}  # PROH p. 1


@needs_data
def test_household_change_compares_two_years_of_the_projection() -> None:
    y01 = loaders.load_y01()
    projected = oraculo.projected_households()
    first, last = str(projected.index[0]), str(projected.index[-1])
    provinces = ind.household_change(y01, "provincia", first, last)
    regions = ind.household_change(y01, "ccaa", first, last)
    assert len(provinces) == 52 and len(regions) == 19  # con Ceuta y Melilla
    for table in (provinces, regions):
        assert table["inicio"].sum() == pytest.approx(projected.iloc[0], rel=1e-6)
        assert table["fin"].sum() == pytest.approx(projected.iloc[-1], rel=1e-6)
        assert np.allclose(table["variacion"], (table["fin"] / table["inicio"] - 1) * 100)


@needs_data
def test_households_by_size_add_up_to_the_total() -> None:
    y01 = loaders.load_y01()
    projected = oraculo.projected_households()
    years = [str(projected.index[0]), str(projected.index[-1])]
    sizes = ind.households_by_size(y01, years)
    assert sizes["tamano_hogar"].tolist() == list(ind.Y01_SIZES)
    for year in years:
        assert sizes[f"{year}_pct"].sum() == pytest.approx(100)


@needs_data
def test_projected_migration_gives_the_balance_of_each_year() -> None:
    migration = ind.projected_migration(loaders.load_y03()).set_index("periodo")
    y03 = oraculo.read("Y03")
    flows = y03[(y03["nivel"] == "nacional") & (y03["sexo"] == "Total")]
    flows = flows.assign(valor=flows["valor"].astype(float)).pivot_table(
        index="periodo", columns="flujo", values="valor", aggfunc="first")
    assert migration.index.tolist() == sorted(flows.index, key=int)
    immigration = next(column for column in flows.columns if column.startswith("Inmigraciones"))
    assert np.allclose(migration["inmigraciones"], flows.loc[migration.index, immigration])  # control del catálogo
    assert np.allclose(migration["saldo"], migration["inmigraciones"] - migration["emigraciones"])


@needs_data
def test_income_growth_starts_with_the_new_base_of_the_epa() -> None:
    r02, d02 = loaders.load_r02(), loaders.load_d02()
    income = ind.income_per_household(r02, d02)
    cau_17 = ind.price_and_incomes(loaders.load_p02(), r02, d02, loaders.load_r03(), loaders.load_r05())
    assert np.allclose(income, cau_17.set_index("periodo")["rdb_hogar"].dropna().reindex(income.index))
    growth, first, last = ind.income_growth(r02, d02)
    assert int(first) == max(int(last) - 5, ind.EPA_NEW_BASE)
    assert growth == pytest.approx(((income[last] / income[first]) ** (1 / (int(last) - int(first))) - 1) * 100)


def test_ratio_income_growth_is_the_ipv_over_the_ratio() -> None:
    periods = [f"{year}T{quarter}" for year in (2021, 2022) for quarter in range(1, 5)]
    ipv = pd.Series([100.0] * 4 + [110.0] * 4, index=periods)
    rising = pd.Series([8.0] * 4 + [8.8] * 4, index=periods)  # el cociente sube como el precio: la renta no crece
    assert ind.ratio_income_growth(rising, ipv, "2021", "2022") == pytest.approx(0.0)
    flat = pd.Series([8.0] * 8, index=periods)  # el cociente no cambia: la renta crece como el precio
    assert ind.ratio_income_growth(flat, ipv, "2021", "2022") == pytest.approx(10.0)


@needs_data
def test_completion_ratio_gives_the_default_step_of_pro_09() -> None:
    """7.4: viviendas terminadas (O03) por vivienda visada (O05) de `lag` años antes, en los años con las dos series.
    Con los datos de T08: 0,9673 (1992–2025), 0,9485 con dos años de retardo (1994–2025) y 0,7890 en 2021–2025."""
    o03, o05 = loaders.load_o03(), loaders.load_o05()
    for lag, first in ((0, None), (2, None), (0, 2021), (2, 2021)):
        built, permits = oraculo.built_and_permits(lag, first)
        expected = (pytest.approx(built.sum() / permits.sum()), str(built.index[0]), str(built.index[-1]))
        assert ind.completion_ratio(o03, o05, lag=lag, first=None if first is None else str(first)) == expected
    permits = oraculo.permits_by_year()
    assert ind.completion_ratio(o03, o05, lag=2)[1] == str(permits.index[0] + 2)  # empieza con los visados
    with pytest.raises(ValueError):
        ind.completion_ratio(o03, o05, first=str(oraculo.built_by_year().index[-1] + 5))


@needs_data
def test_annual_permits_add_up_the_complete_years() -> None:
    o05 = loaders.load_o05()
    permits, monthly = ind.annual_permits(o05), ind.national_series(o05, "M")
    oracle = oraculo.permits_by_year()
    assert permits.index.tolist() == [str(year) for year in oracle.index] and np.allclose(permits, oracle)
    last = permits.index[-1]
    months = [f"{last}M{month:02d}" for month in range(1, 13)]
    assert set(months) <= set(monthly.index) and permits[last] == pytest.approx(monthly[months].sum())
    assert str(int(last) + 1) not in permits.index  # el año en curso, sin acabar, no cuenta


@needs_data
def test_permits_lag_fit_gives_the_default_lag_of_pro_09() -> None:
    """7.4: la correlación entre las viviendas terminadas (O03) y los visados (O05) de cada retardo. Con los datos de
    T08, la más alta es la de dos años (0,9731, 1994–2025): es el retardo por defecto de PRO-09
    (`test_hogares_brecha.py` comprueba que el control usa el de la correlación más alta)."""
    o03, o05 = loaders.load_o03(), loaders.load_o05()
    for lag in range(5):
        built, permits = oraculo.built_and_permits(lag)
        assert ind.permits_lag_fit(o03, o05, lag) == (pytest.approx(np.corrcoef(built, permits)[0, 1]),
                                                       str(built.index[0]), str(built.index[-1]))
