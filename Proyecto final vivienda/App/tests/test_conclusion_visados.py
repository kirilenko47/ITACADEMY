"""La conclusión 7 da también el escenario de los visados (revisión del 2026-11-09, X4).

«Hasta 2041» solo contaba la brecha con la construcción fija de 2021–2025 (PRO-03), el más pesimista de los dos
escenarios de construcción de la app. Desde T13f da también el de PRO-09 con sus valores por defecto: las viviendas que
saldrían de los visados del último año completo.

Con los datos de `data/processed/`: las frases dicen lo mismo que el subtítulo y los avisos de PRO-09, y la comparación
con la construcción fija sale de las cifras de PRO-03 y PRO-09. Sin datos: las frases cambian con los datos (más o
menos viviendas, la brecha se cierra o no). Ningún test compara aquí con una cifra de hoy: los datos cambian.
"""
import re

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.charts import conclusiones as con
from src.charts import hogares_brecha
from src.charts.estilo import NBSP
from src.ui import CHART_TABS
from tests.graficos import needs_data
from tests.test_conclusiones import APP

SPAN = "2021–2025"
INE_END = re.compile(r"a (\S+) el (1 de enero de \d{4}) con la proyección del INE, y a (\S+) al ritmo de")


def _whole(text: str) -> int:
    """"1.533.992" → 1533992; "−12.345" → −12345."""
    return int(text.replace(".", "").replace("−", "-"))


def _path(*values: float) -> pd.Series:
    """Una brecha a 1 de enero de cada año desde 2026."""
    return pd.Series(values, index=[str(2026 + year) for year in range(len(values))], dtype=float)


def _defaults(**changes: object) -> hogares_brecha.PermitsDefaults:
    values = {"year": "2025", "permits": 139_016.0, "lag": 2, "fit": 0.97, "span": ("1994", "2025"), "share": 95,
              "recent_share": 90}
    return hogares_brecha.PermitsDefaults(**{**values, **changes})


@pytest.fixture(scope="module")
def outlook() -> con.Conclusion:
    return con.outlook()


@pytest.fixture(scope="module")
def pro_09():
    return hogares_brecha.pro_09()


# --- Con los datos ------------------------------------------------------------------------------

@needs_data
def test_the_outlook_cites_the_permits_chart_and_its_series(outlook: con.Conclusion, pro_09) -> None:
    assert outlook.key == "proyecciones" and "PRO-09" in outlook.charts
    assert CHART_TABS["PRO-09"] == CHART_TABS["PRO-03"]  # el panel está en la misma pestaña que la brecha
    assert "(O05)" in outlook.note and "(O03)" in outlook.note  # los visados y las viviendas terminadas
    cited = [text for chart_id, text in outlook.figures if chart_id == "PRO-09"]
    assert len(cited) >= 3 and all(text in pro_09.subtitle and text in outlook.evidence for text in cited)


@needs_data
def test_the_permits_scenario_is_the_default_one_of_pro_09(outlook: con.Conclusion, pro_09) -> None:
    """Las mismas viviendas visadas, el mismo paso y el mismo retardo que el panel sin tocar sus controles."""
    said = re.search(rf"Si cada año se visan (\S+) viviendas de obra nueva, como en (\d{{4}}), y el (\d+){NBSP}% se "
                     r"termina (.+?), se terminarían (\S+) al año(?: desde (\d{4}))?: (.+? que) las", pro_09.subtitle)
    assert said, pro_09.subtitle
    permits, year, share, after, yearly, since, change = said.groups()
    start = f" desde {since}" if since else ""
    assert (f"Si cada año se visaran {permits} viviendas de obra nueva, como en {year}, y el {share}{NBSP}% se "
            f"terminara {after}, se terminarían {yearly} al año{start}, {change} en ") in outlook.evidence


@needs_data
def test_the_gap_with_permits_is_the_one_of_pro_09_and_is_compared_with_pro_03(outlook: con.Conclusion,
                                                                              pro_09) -> None:
    """Si la brecha no se cierra con ninguna senda, la conclusión da las dos cifras de PRO-09 y dice si son más o menos
    que con la construcción fija de PRO-03; si se cierra, dice cuándo."""
    with_permits, fixed = INE_END.search(pro_09.subtitle), INE_END.search(hogares_brecha.pro_03().subtitle)
    assert with_permits and fixed
    if "Con las dos sendas, la brecha no se cerraría antes" not in pro_09.subtitle:
        assert "Con esas viviendas, la brecha se cerraría durante " in outlook.evidence
        return
    assert (f"Con esas viviendas, la brecha del {with_permits[2]} sería de {with_permits[1]} con la proyección del INE "
            f"y de {with_permits[3]} con el ritmo de ") in outlook.evidence
    gap = _whole(with_permits[1]) - _whole(fixed[1])
    size = "menor" if gap < 0 else "mayor" if gap > 0 else "igual"
    assert f": {size} que con la construcción de " in outlook.evidence
    assert outlook.evidence.endswith(("tampoco se cerraría.", "no se cerraría."))


@needs_data
def test_the_limits_say_that_the_pass_rate_and_the_lag_are_assumptions(outlook: con.Conclusion, pro_09) -> None:
    """Con las cifras del aviso de PRO-09: el paso por defecto, el de los años recientes y los años del cálculo."""
    warning = next(text for text in pro_09.warnings if "son supuestos del usuario" in text)
    said = re.search(rf"en (\d{{4}}–\d{{4}}) \(correlación de \S+\), y un paso del (\d+){NBSP}%.+ese cociente fue del "
                     rf"(\d+){NBSP}%", warning)
    assert said, warning
    years, share, recent = said.groups()
    assert (f"el paso de vivienda visada a vivienda terminada ({share}{NBSP}%) y el retardo "
            f"({hogares_brecha.years_text(hogares_brecha.permits_defaults().lag)}) son supuestos propios, calculados "
            f"con las series de {years}, no datos oficiales") in outlook.limits
    assert f"el paso fue del {recent}{NBSP}%." in outlook.limits
    assert "no previsiones" in outlook.limits


@needs_data
def test_the_page_links_the_permits_chart_from_the_last_conclusion() -> None:
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.switch_page("views/conclusiones.py").run()
    assert not at.exception
    links = {link.proto.label: link.proto.page for link in at.get("page_link")}
    assert links.get("PRO-09") == "proyecciones"


# --- Las frases cambian con los datos (sin datos) -----------------------------------------------

@pytest.mark.parametrize(("changes", "built", "text"), [
    ({}, 93_645.0, f"Si cada año se visaran 139.016 viviendas de obra nueva, como en 2025, y el 95{NBSP}% se terminara "
                   f"2 años después, se terminarían 132.065 al año desde 2028, un 41,0{NBSP}% más que en 2021–2025."),
    ({"lag": 0, "share": 100}, 93_645.0,
     f"Si cada año se visaran 139.016 viviendas de obra nueva, como en 2025, y el 100{NBSP}% se terminara el mismo "
     f"año, se terminarían 139.016 al año, un 48,4{NBSP}% más que en 2021–2025."),
    ({"lag": 1, "year": "2030", "permits": 80_000.0, "share": 90}, 93_645.0,
     f"Si cada año se visaran 80.000 viviendas de obra nueva, como en 2030, y el 90{NBSP}% se terminara 1 año después, "
     f"se terminarían 72.000 al año desde 2027, un 23,1{NBSP}% menos que en 2021–2025."),
    ({"permits": 100_000.0, "share": 100}, 100_000.0,
     f"Si cada año se visaran 100.000 viviendas de obra nueva, como en 2025, y el 100{NBSP}% se terminara 2 años "
     "después, se terminarían 100.000 al año desde 2028, lo mismo que en 2021–2025."),
])
def test_permits_sentence_follows_the_defaults_of_the_panel(changes: dict, built: float, text: str) -> None:
    figures = con._Figures()
    assert con._from_permits(figures, _defaults(**changes), built, "2026", SPAN) == text
    assert [chart_id for chart_id, _ in figures.items] == ["PRO-09"] * 4
    assert all(figure in text for _, figure in figures.items)


OPEN_A, OPEN_B = _path(754_613, 800_000, 900_000), _path(754_613, 900_000, 1_200_000)
SHUT = _path(754_613, 100_000, -50_000)  # llega a cero durante 2027


@pytest.mark.parametrize(("fixed", "reading"), [
    ((_path(754_613, 900_000, 1_000_000), _path(754_613, 950_000, 1_300_000)),
     "menor que con la construcción de 2021–2025, pero tampoco se cerraría"),
    ((_path(754_613, 780_000, 800_000), _path(754_613, 850_000, 1_100_000)),
     "mayor que con la construcción de 2021–2025, y tampoco se cerraría"),
    ((OPEN_A, OPEN_B), "igual que con la construcción de 2021–2025, y tampoco se cerraría"),
    ((SHUT, _path(754_613, 500_000, 250_000)), "mayor que con la construcción de 2021–2025, y no se cerraría"),
])
def test_an_open_gap_is_compared_with_the_one_of_fixed_construction(fixed: tuple[pd.Series, pd.Series],
                                                                   reading: str) -> None:
    figures = con._Figures()
    assert con._permits_gap(figures, (OPEN_A, OPEN_B), fixed, SPAN) == (
        "Con esas viviendas, la brecha del 1 de enero de 2028 sería de 900.000 con la proyección del INE y de 1.200.000 "
        f"con el ritmo de 2021–2025: {reading}.")
    assert figures.items == [("PRO-09", "900.000"), ("PRO-09", "1.200.000")]


@pytest.mark.parametrize(("permits", "text", "cited"), [
    ((SHUT, _path(754_613, 200_000, -10)),
     "Con esas viviendas, la brecha se cerraría durante 2027 con las dos sendas de hogares.", []),
    ((_path(754_613, -10, -20, -30), _path(754_613, 500_000, 100_000, -5)),
     "Con esas viviendas, la brecha se cerraría durante 2026 con la proyección del INE y se cerraría durante 2028 con "
     "el ritmo de 2021–2025.", []),
    ((SHUT, OPEN_A), "Con esas viviendas, la brecha se cerraría durante 2027 con la proyección del INE; con el ritmo de "
                     "2021–2025, sería de 900.000 el 1 de enero de 2028.", ["900.000"]),
    ((OPEN_B, SHUT), "Con esas viviendas, la brecha se cerraría durante 2027 con el ritmo de 2021–2025; con la "
                     "proyección del INE, sería de 1.200.000 el 1 de enero de 2028.", ["1.200.000"]),
    ((_path(-10, -20, -30), _path(-10, -5, -1)),
     "Con esas viviendas, la brecha ya estaría cerrada con las dos sendas de hogares.", []),
])
def test_a_gap_that_closes_says_when_and_gives_no_negative_figure(permits: tuple[pd.Series, pd.Series], text: str,
                                                                 cited: list[str]) -> None:
    figures = con._Figures()
    fixed = (_path(*[754_613] * len(permits[0])), _path(*[754_613] * len(permits[1])))
    assert con._permits_gap(figures, permits, fixed, SPAN) == text
    assert [figure for _, figure in figures.items] == cited and "−" not in text
