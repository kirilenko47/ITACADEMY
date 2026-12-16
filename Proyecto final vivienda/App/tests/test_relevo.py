"""Prueba el modelo del relevo generacional (`src/models/relevo.py`, T08b) y sus insumos (`src/data/indicadores.py`,
sección T08b).

Las pruebas del modelo usan tablas de ejemplo con cifras redondas; las de los insumos, los datos de `data/processed/`
y los valores de control de `docs/PLAN-APP.md` (7.5 y 7.6), del catálogo y de la revisión de T05g. Los valores de
control salen de la proyección del INE de 2026 (Y01, Y02 e Y06), del Censo 2021 (D08) y de los nacimientos (D09):
cambian solo con una edición nueva de la proyección, y entonces hay que revisar el modelo. El año de cruce (7.6)
depende de las viviendas terminadas (O03), que se actualizan cada mes: se compara con `tests/oraculo.py`.
"""
import numpy as np
import pandas as pd
import pytest

from src.data import indicadores as ind
from src.data import loaders, series_ine
from src.models import escenarios as esc
from src.models import relevo
from tests import oraculo
from tests.graficos import needs_data

DEMAND = pd.Series([300.0, 200.0, 100.0], index=["2026", "2027", "2028"])
SIZES = ("1 persona", "2 personas", "3 personas", "4 personas o más")


def _index(pairs: list[tuple[str, object]], second: str = "edad") -> pd.MultiIndex:
    return pd.MultiIndex.from_tuples(pairs, names=["sexo", second])


# --- Hogares que se disuelven por fallecimiento --------------------------------------------------

def test_cap_ages_adds_the_oldest_ages_into_the_last_one() -> None:
    table = pd.DataFrame({"2026": [1.0, 2.0, 3.0, 4.0]},
                         index=_index([("Mujeres", 97), ("Mujeres", 98), ("Mujeres", 99), ("Mujeres", 100)]))
    capped = relevo.cap_ages(table, 98)
    assert capped.index.tolist() == [("Mujeres", 97), ("Mujeres", 98)] and capped.index.names == ["sexo", "edad"]
    assert capped["2026"].tolist() == [1.0, 9.0]


def test_share_alone_counts_the_collective_population_in_the_denominator() -> None:
    people = pd.DataFrame({"1 persona": [2.0, 0.0], "2 personas": [6.0, 3.0], relevo.COLLECTIVE: [2.0, 1.0]},
                          index=_index([("Hombres", 80), ("Mujeres", 80)]))
    assert relevo.share_alone(people, "1 persona").tolist() == [0.2, 0.0]
    with pytest.raises(ValueError, match="Filas sin personas"):
        relevo.share_alone(people * 0, "1 persona")


def test_dissolved_households_multiply_each_death_by_the_share_living_alone() -> None:
    index = _index([("Hombres", 80), ("Mujeres", 80)])
    deaths = pd.DataFrame({"2026": [10.0, 20.0], "2027": [30.0, 40.0]}, index=index)
    shares = pd.Series([0.5, 0.25], index=index)
    assert relevo.dissolved_households(deaths, shares).tolist() == [10.0, 25.0]
    with pytest.raises(ValueError, match="Sin proporción"):
        relevo.dissolved_households(deaths, shares.iloc[:1])


def _boom_example() -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """Edades de 0 a 3 (la última, "3 y más") y tramo 2000–2001: la generación más antigua de cada año, t − 4, suma
    también las anteriores, y entra en el tramo en 2004. La población llega a 5 años ("5 y más")."""
    shares = pd.Series([0.0, 0.1, 0.2, 0.4], index=_index([("Mujeres", age) for age in range(4)]))
    deaths = pd.concat({"Mujeres": pd.DataFrame({
        "2003": {1999: 50.0, 2000: 10.0, 2001: 6.0, 2002: 1.0},
        "2004": {2000: 40.0, 2001: 8.0, 2002: 2.0, 2003: 1.0},
        "2005": {2001: 30.0, 2002: 3.0, 2003: 1.0, 2004: 1.0},
    })}, names=["sexo", "generacion"])
    population = pd.DataFrame({"2003": [10.0, 10, 10, 30, 12, 8], "2004": [10.0, 10, 10, 30, 12, 8],
                               "2005": [10.0, 10, 10, 20, 12, 8]},
                              index=_index([("Mujeres", age) for age in range(6)]))
    return deaths, shares, population


def test_boom_part_takes_the_mean_share_of_the_two_ages_of_each_generation() -> None:
    deaths, shares, population = _boom_example()
    part = relevo.boom_part(deaths, shares, (2000, 2001), population, oldest=3)
    # 2003: la generación 2000 tiene 2 o 3 años (media de 0,2 y 0,4) y la 2001, 1 o 2 (media de 0,1 y 0,2).
    assert part.deaths["2003"] == 16 and part.households["2003"] == pytest.approx(10 * 0.3 + 6 * 0.15)
    assert part.earlier["2003"] == 0


def test_boom_part_separates_the_earlier_generations_of_the_open_group() -> None:
    """La trampa de la revisión de T05g: la generación más antigua de cada año suma también las anteriores."""
    deaths, shares, population = _boom_example()
    part = relevo.boom_part(deaths, shares, (2000, 2001), population, oldest=3)
    # 2004: el grupo abierto "2000 y anteriores" muere a 40 / 50 (sus defunciones entre su población, de 3 años o
    # más); las generaciones anteriores al tramo son las que ya tenían 4 años o más el 1 de enero (20 personas).
    assert part.earlier["2004"] == pytest.approx(16)  # 20 × 40 / 50
    assert part.deaths["2004"] == pytest.approx(8 + 40 - 16)
    assert part.households["2004"] == pytest.approx(8 * 0.3 + 24 * 0.4)
    # 2005: quedan 4 de esas personas, y el grupo abierto "2001 y anteriores" muere a 30 / 40.
    assert part.earlier["2005"] == pytest.approx(3) and part.deaths["2005"] == pytest.approx(27)
    assert part.households["2005"] == pytest.approx(27 * 0.4)


def test_boom_part_fails_without_a_generation_or_once_the_open_group_passes_the_tramo() -> None:
    deaths, shares, population = _boom_example()
    missing = deaths.copy()
    missing.loc[("Mujeres", 2001), "2003"] = np.nan
    with pytest.raises(ValueError, match="generación 2001 en 2003"):
        relevo.boom_part(missing, shares, (2000, 2001), population, oldest=3)
    later = deaths.assign(**{"2006": deaths["2005"]})
    with pytest.raises(ValueError, match="grupo abierto ya suma generaciones posteriores"):
        relevo.boom_part(later, shares, (2000, 2001), population.assign(**{"2006": population["2005"]}), oldest=3)
    with pytest.raises(ValueError, match="Y02 no llega"):
        relevo.boom_part(deaths, shares, (2000, 2001), population.iloc[:4], oldest=3)


def test_adjusted_gap_adds_the_homes_that_do_not_return_to_main_residence() -> None:
    dissolved = pd.Series([100.0, 50.0, 10.0, 999.0], index=["2026", "2027", "2028", "2029"])
    base = esc.gap_path(1000, DEMAND, 150)
    assert relevo.adjusted_gap(1000, DEMAND, 150, dissolved, 1.0).equals(base)  # todas vuelven: la brecha de 7.2
    half = relevo.adjusted_gap(1000, DEMAND, 150, dissolved, 0.5)
    assert (half - base).tolist() == [0, 50, 75, 80]  # la mitad de los hogares disueltos, acumulada
    with pytest.raises(ValueError, match="de 0 a 1"):
        relevo.adjusted_gap(1000, DEMAND, 150, dissolved, 1.5)
    with pytest.raises(ValueError, match="Faltan hogares disueltos"):
        relevo.adjusted_gap(1000, DEMAND, 150, dissolved.iloc[:2], 0.5)


# --- Hogares con el método del INE --------------------------------------------------------------

def test_age_groups_add_single_ages_into_the_groups_of_the_ine() -> None:
    assert relevo.group_label(0, 19) == "0-19" and relevo.group_label(80, None) == "80 y más"
    table = pd.DataFrame({"2026": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]},
                         index=_index([("Hombres", age) for age in (0, 19, 20, 79, 80, 100)]))
    groups = relevo.age_groups(table)
    assert groups.index.names == ["sexo", "grupo"]
    assert groups["2026"].to_dict() == {("Hombres", "0-19"): 3.0, ("Hombres", "20-39"): 3.0,
                                        ("Hombres", "60-79"): 4.0, ("Hombres", "80 y más"): 11.0}
    with pytest.raises(ValueError, match="Edades fuera de los grupos"):
        relevo.age_groups(table, groups=((0, 79),))


def test_households_by_size_divide_people_by_the_persons_of_each_household() -> None:
    index = pd.MultiIndex.from_tuples([("Mujeres", "60-79"), ("Mujeres", "80 y más")], names=["sexo", "grupo"])
    people = pd.DataFrame({SIZES[0]: [10.0, 30.0], SIZES[1]: [30.0, 30.0], SIZES[2]: [0.0, 0.0],
                           SIZES[3]: [60.0, 0.0], relevo.COLLECTIVE: [0.0, 40.0]}, index=index)
    shares = relevo.propensities(people, SIZES)
    assert shares.loc[("Mujeres", "60-79")].tolist() == [0.1, 0.3, 0.0, 0.6]
    collective = relevo.collective_share(people)
    assert collective.tolist() == [0.0, 0.4]
    population = pd.DataFrame({"2026": [100.0, 100.0], "2027": [200.0, 50.0]}, index=index)
    model = relevo.households_by_size(population, shares, collective, dict(zip(SIZES, (1.0, 2.0, 3.0, 4.5))))
    assert model.index.tolist() == ["2026", "2027"] and list(model.columns) == list(SIZES)
    # En viviendas familiares: 100 y 60 personas en 2026. Una persona: 100 × 0,1 + 60 × 0,5 hogares.
    assert model.loc["2026"].tolist() == pytest.approx([40.0, 30.0, 0.0, 60 / 4.5])
    assert (model.loc["2026"] * [1, 2, 3, 4.5]).sum() == pytest.approx(160)  # las personas cuadran
    target = model * [1.1, 1.0, 1.0, 0.9]
    assert relevo.calibration(model, target, "2027").tolist() == pytest.approx([1.1, 1.0, np.nan, 0.9], nan_ok=True)
    with pytest.raises(ValueError, match="Sin hogares de 2041"):
        relevo.calibration(model, target, "2041")
    with pytest.raises(ValueError, match="sin propensión"):
        relevo.households_by_size(population, shares.iloc[:1], collective, {SIZES[0]: 1.0})


def test_peak_year_is_none_while_the_series_still_grows() -> None:
    assert relevo.peak_year(pd.Series([1.0, 3.0, 2.0], index=["2041", "2042", "2043"])) == "2042"
    assert relevo.peak_year(pd.Series([1.0, 2.0, 3.0], index=["2041", "2042", "2043"])) is None


# --- Año de cruce -------------------------------------------------------------------------------

YEARS = ["2026", "2027", "2028", "2029", "2030"]


def test_first_below_needs_the_growth_to_stay_below() -> None:
    path = pd.Series([5.0, 3.0, 4.0, 2.0, 1.0], index=YEARS)
    assert relevo.first_below(path, 3.5) == "2029"  # en 2027 baja, pero en 2028 vuelve a superarla
    assert relevo.first_below(path, 9.0) == "2026"  # ya por debajo el primer año
    assert relevo.first_below(path, 5.0) == "2027"  # igual no es por debajo
    assert relevo.first_below(path, 0.5) is None


def test_stops_growing_is_the_year_after_the_last_increase() -> None:
    growth = pd.Series([2.0, -1.0, 1.0, 0.0, -2.0], index=YEARS)
    assert relevo.stops_growing(growth) == "2029"
    assert relevo.stops_growing(-growth.abs()) == "2026"
    assert relevo.stops_growing(growth.abs() + 1) is None


def test_crossing_years_give_both_years_of_each_territory() -> None:
    increases = pd.DataFrame([[5.0, 3.0, 4.0, 2.0, 1.0], [-1.0, -2.0, -3.0, -4.0, -5.0]], index=["01", "02"],
                             columns=YEARS).rename_axis("codigo")
    years = relevo.crossing_years(increases, pd.Series({"01": 3.5, "02": np.nan}))
    assert years.index.name == "codigo" and list(years.columns) == ["cruce", "sin_crecer"]
    assert years.loc["01", "cruce"] == "2029" and pd.isna(years.loc["01", "sin_crecer"])
    assert pd.isna(years.loc["02", "cruce"]) and years.loc["02", "sin_crecer"] == "2026"  # sin construcción, sin cruce


# --- Insumos con los datos reales ---------------------------------------------------------------

@needs_data
def test_inputs_pair_the_labels_of_d08_y02_and_y06() -> None:
    people = ind.census_people(loaders.load_d08())
    assert people.index.names == ["sexo", "edad"] and list(people.index.levels[0]) == ["Hombres", "Mujeres"]
    assert people.index.get_level_values("edad").tolist()[:2] == [0, 1] and people.index[-1] == ("Mujeres", 100)
    assert list(people.columns) == [*ind.Y01_SIZES, ind.COLLECTIVE_SIZE] == [*SIZES, relevo.COLLECTIVE]
    deaths = ind.deaths_by_age(loaders.load_y06())
    assert deaths.index[-1] == ("Mujeres", relevo.OLDEST_DEATH_AGE) and (deaths.columns[0], deaths.columns[-1]) == (
        "2026", "2075")
    population = ind.population_by_age(loaders.load_y02())
    assert population.index[-1] == ("Mujeres", 100) and population.columns[-1] == "2076"
    by_generation = ind.deaths_by_generation(loaders.load_y06())
    for year in ("2026", "2058", "2075"):  # las dos tablas de Y06 dan las mismas defunciones
        assert by_generation[year].sum() == pytest.approx(deaths[year].sum())


@needs_data
def test_census_sample_reproduces_the_households_of_the_full_census() -> None:
    """Contraste 13: la muestra, por 10, da los hogares del censo completo (tabla 59535) con el tamaño medio del grupo
    de 4 o más de la nota de prensa (4,48)."""
    d08 = loaders.load_d08()
    large = ind.large_household_size(d08)
    assert large == pytest.approx(4.48, abs=0.005)
    people = ind.census_people(d08)
    sample = pd.Series({size: people[size].sum() / persons for size, persons in zip(SIZES, (1, 2, 3, large))})
    full = d08[(d08["tabla"] == ind.D08_HOUSEHOLDS) & (d08["sexo"] == ind.D08_ALL[0])
               & (d08["edad"] == ind.D08_ALL[1])].set_index("tamano_hogar")["valor"]
    full = pd.Series({**full[list(SIZES[:3])], SIZES[3]: full[list(ind.D08_LARGE)].sum()})
    assert ((sample / full - 1).abs() < 0.005).all()  # cada tamaño, a menos de un 0,5 %
    assert sample.sum() / full.sum() - 1 == pytest.approx(0, abs=1e-4)  # 18.538.648 frente a 18.539.223


@needs_data
def test_baby_boom_is_the_tramo_fixed_by_t05g() -> None:
    assert ind.baby_boom(loaders.load_d09()) == series_ine.BABY_BOOM == (1958, 1977)
    assert ind.BOOM_BIRTHS == series_ine.BOOM_BIRTHS


def _shares() -> pd.Series:
    people = relevo.cap_ages(ind.census_people(loaders.load_d08()), relevo.OLDEST_DEATH_AGE)
    return relevo.share_alone(people, SIZES[0])


@needs_data
def test_dissolved_households_keep_their_control_values() -> None:
    households = relevo.dissolved_households(ind.deaths_by_age(loaders.load_y06()), _shares())
    assert households.index[0] == "2026" and households.index[-1] == "2075"
    assert round(households["2026"]) == 117_231 and round(households["2041"]) == 147_704
    assert households.idxmax() == "2067" and round(households["2067"]) == 201_952
    assert round(households["2075"]) == 193_527
    assert round(households.loc["2026":"2040"].sum()) == 1_944_307


@needs_data
def test_boom_part_keeps_the_earlier_generations_out_of_the_tramo() -> None:
    y06 = loaders.load_y06()
    by_generation = ind.deaths_by_generation(y06)
    shares = _shares()
    part = relevo.boom_part(by_generation, shares, series_ine.BABY_BOOM, ind.population_by_age(loaders.load_y02()))
    households = relevo.dissolved_households(ind.deaths_by_age(y06), shares)
    assert (part.earlier.loc[:"2057"] == 0).all() and (part.earlier.loc["2058":] > 0).all()
    assert round(part.earlier["2058"]) == 34_686 and round(part.earlier["2075"]) == 218
    first, last = series_ine.BABY_BOOM
    for year in ("2026", "2057", "2058", "2075"):  # el tramo y las anteriores suman lo que da la tabla 36646
        generations = list(range(max(first, int(year) - 100), last + 1))
        total = by_generation.loc[(slice(None), generations), year].sum()
        assert part.deaths[year] + part.earlier[year] == pytest.approx(total)
    assert (part.households < households).all()
    assert round(part.households["2026"]) == 8_779 and part.households.idxmax() == "2060"
    share = part.households / households * 100
    assert share.idxmax() == "2059" and round(share.max(), 1) == 80.5
    assert share[share > 50].index.tolist() == [str(year) for year in range(2048, 2070)]


def _by_size() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    d08 = loaders.load_d08()
    people = relevo.age_groups(ind.census_people(d08))
    population = relevo.age_groups(ind.population_by_age(loaders.load_y02()))
    sizes = dict(zip(SIZES, (1.0, 2.0, 3.0, ind.large_household_size(d08))))
    model = relevo.households_by_size(population, relevo.propensities(people, SIZES),
                                      relevo.collective_share(people), sizes)
    y01 = loaders.load_y01()
    ine = pd.DataFrame({size: ind.projected_households(y01, size) for size in SIZES})
    return model, ine, relevo.calibration(model, ine, "2041")


@needs_data
def test_method_of_the_ine_reproduces_its_household_projection() -> None:
    """La prueba de 7.5: sin ajuste, el método con las propensiones del Censo 2021 da los hogares de Y01 a menos de
    un 1 % y se acerca hasta 2041; el ajuste mueve poco las propensiones."""
    model, ine, factors = _by_size()
    total = ind.projected_households(loaders.load_y01())
    gap = model.sum(axis=1).reindex(total.index) / total - 1
    assert gap.round(4)[["2026", "2031", "2036", "2041"]].tolist() == [-0.0095, -0.006, -0.003, -0.0004]
    assert factors.round(4).tolist() == [1.0565, 1.0132, 0.9476, 0.9545]
    extension = (model.loc["2041":] * factors).sum(axis=1)
    assert extension["2041"] == pytest.approx(total["2041"]) and extension.index[-1] == "2076"
    assert relevo.peak_year(extension) == "2055" and round(extension["2055"]) == 22_502_200
    assert round(extension["2076"]) == 21_988_236


@needs_data
def test_crossing_years_repeat_the_provisional_calculation_of_7_6() -> None:
    """El cálculo provisional de 7.6 con los datos de hoy, rehecho con las cifras de `tests/oraculo.py`. Con los de
    T08b (O03 hasta 2025), España cruzaba en 2038 (aumento de 92.739), 39 de 52 provincias antes de 2041, ya en 2026
    Cáceres, Palencia, Soria y Zamora, y a Canarias le faltaba 2024."""
    y01, o03 = loaders.load_y01(), loaders.load_o03()
    inputs = ind.gap_inputs(loaders.load_d01(), y01, o03)
    gap = oraculo.gap()
    path = pd.Series(gap.path_a.to_numpy(), index=[str(year) for year in gap.path_a.index])
    assert inputs.built == pytest.approx(gap.mean_built)
    cross = relevo.first_below(inputs.path_a, inputs.built)
    assert cross == oraculo.year_from(path < gap.mean_built)
    if cross is not None:
        assert inputs.path_a[cross] == path[cross]
    assert relevo.stops_growing(inputs.path_a) == oraculo.year_from(path <= 0)
    increases, names = ind.province_increases(y01)
    pd.testing.assert_frame_equal(increases, oraculo.province_increases(), check_names=False)
    assert names.tolist() == oraculo.province_names().reindex(increases.index).tolist()
    built = ind.province_built(o03, *inputs.recent)
    expected = oraculo.province_built().reindex(built.index)
    assert built["media"].to_numpy() == pytest.approx(expected["media"].to_numpy(), nan_ok=True)
    assert built["anos"].tolist() == expected["anos"].tolist()
    assert built["faltan"].tolist() == expected["faltan"].tolist()
    assert (expected["anos"] + expected["faltan"].str.split(", ").map(lambda years: len([y for y in years if y]))
            == int(gap.recent[1]) - int(gap.recent[0]) + 1).all()  # cada año reciente, con dato o en la lista
    years = relevo.crossing_years(increases, built["media"])
    assert len(years) == 52
    # El año de cruce, calculado en el oráculo por su cuenta (revisión de código del 2026-10-22, aprobado por el usuario)
    pd.testing.assert_frame_equal(years, oraculo.crossing_years(oraculo.province_increases(), expected["media"]),
                                  check_names=False)
