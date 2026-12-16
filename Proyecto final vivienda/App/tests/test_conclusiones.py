"""Prueba las conclusiones (`src/charts/conclusiones.py` y `views/conclusiones.py`, T09; `docs/PLAN-APP.md`, 8.1).

Con los datos de `data/processed/`: cada cifra de una conclusión es la que da el subtítulo de su gráfico, con sus
selectores por defecto; cada conclusión tiene su frase, su tipo de evidencia, sus gráficos (los que cita y los de 8.1),
sus límites y su pie; y la página enseña las siete, con un enlace a la pestaña de cada gráfico. Sin datos: las frases
cambian con los datos ("supera" o "no llega a", "se cerraría durante").
"""
import re
from collections.abc import Callable
from pathlib import Path
from urllib.parse import parse_qs

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.charts import (acceso, alquiler, consecuencias, demanda, demanda_oferta, financiacion, hogares_brecha,
                        precio_renta, situacion)
from src.charts import conclusiones as con
from src.charts.estilo import Chart
from src.ui import CHART_TABS
from tests.graficos import ENGLISH_DECIMAL, LINK, needs_data
from tests.test_plan_app import PLAN, cells, read, section

APP = Path(__file__).resolve().parents[1] / "app.py"
CHART_REF = re.compile(r"\b(?:SIT|CAU|PRO)-\d{2}\b")
FIGURE = re.compile(r"\d{1,3}(?:\.\d{3})+|\d+,\d+")  # una cifra: con miles ("754.613") o con decimales ("12,2")
MODULES = (situacion, alquiler, acceso, consecuencias, demanda_oferta, demanda, financiacion, precio_renta,
           hogares_brecha)
KEYS = ["precio", "acceso", "alquiler", "jovenes", "hogares", "credito", "proyecciones"]


def chart_function(chart_id: str) -> Callable[[], Chart]:
    module = next(module for module in MODULES if chart_id in module.TITLES)
    return getattr(module, chart_id.lower().replace("-", "_"))


@pytest.fixture(scope="module")
def items() -> list[con.Conclusion]:
    return [build() for build in con.BUILDERS]


@pytest.fixture(scope="module")
def subtitles(items: list[con.Conclusion]) -> dict[str, str]:
    """Subtítulo de cada gráfico que da cifras a una conclusión, con sus selectores por defecto."""
    charts = {chart_id for item in items for chart_id, _ in item.figures}
    return {chart_id: chart_function(chart_id)().subtitle for chart_id in sorted(charts)}


# --- Con los datos ------------------------------------------------------------------------------

@needs_data
def test_there_are_seven_conclusions_in_the_page_order(items: list[con.Conclusion]) -> None:
    assert 5 <= len(items) <= 7  # 8.1: de 5 a 7 conclusiones
    assert [item.key for item in items] == KEYS
    assert [item.key for item in con.conclusions()] == KEYS
    assert len({item.topic for item in items}) == len(items)


@needs_data
def test_each_conclusion_has_a_claim_its_kinds_charts_limits_and_note(items: list[con.Conclusion]) -> None:
    for item in items:
        assert item.claim.endswith(".") and ". " not in item.claim, item.claim  # una frase
        for text in (item.claim, item.evidence, item.limits):
            assert text.endswith(".") and "  " not in text, text
            assert not re.search(r"\b(nan|NaN|None|inf)\b", text), text
            assert not ENGLISH_DECIMAL.search(text), text
        assert re.search(r"\d", item.evidence)
        assert item.kinds and set(item.kinds) <= set(con.KINDS)
        assert item.charts and len(set(item.charts)) == len(item.charts)
        assert set(item.charts) <= set(CHART_TABS) and set(item.charts) <= set(con.CHART_TITLES)
        note = item.note
        assert note.startswith(("Fuente:", "Elaboración propia")) and "último periodo" in note
        assert re.search(r"Consulta: \d{1,2} de \w+ de \d{4}", note), note
        assert all(url.startswith("https://") for _, url in LINK.findall(note))
        if {"cruce", "escenario"} & set(item.kinds):  # un cálculo propio
            assert note.startswith("Elaboración propia"), item.key
        if "escenario" in item.kinds:
            assert "Proyección, no dato observado." in note and "no previsiones" in item.limits


@needs_data
def test_every_figure_is_the_one_its_chart_gives(items: list[con.Conclusion], subtitles: dict[str, str]) -> None:
    """Regla 3: cada cifra sale del mismo cálculo que el gráfico que cita, y ninguna cifra queda sin gráfico."""
    for item in items:
        assert item.figures, item.key
        for chart_id, text in item.figures:
            assert chart_id in item.charts, (item.key, chart_id)
            assert text and text in subtitles[chart_id], (item.key, chart_id, text)
            assert text in item.claim or text in item.evidence, (item.key, text)
        shown = [text for _, text in item.figures]
        for figure in FIGURE.findall(f"{item.claim} {item.evidence}"):
            assert any(figure in text for text in shown), (item.key, figure)


@needs_data
def test_every_chart_a_conclusion_mentions_is_linked(items: list[con.Conclusion]) -> None:
    for item in items:
        mentioned = set(CHART_REF.findall(f"{item.claim} {item.evidence} {item.limits}"))
        assert mentioned <= set(item.charts), (item.key, mentioned - set(item.charts))


@needs_data
def test_the_plan_lists_each_conclusion_with_its_charts_and_kinds(items: list[con.Conclusion]) -> None:
    """8.1 tiene una fila por conclusión: tema, gráficos y tipo de evidencia, como el código."""
    rows = [cells(line) for line in section(read(PLAN), "8.1").splitlines() if line.startswith("| ")]
    names = {name.lower(): kind for kind, (name, _) in con.KINDS.items()}  # "Dato y cruce"
    planned = {row[0]: (tuple(row[1].split(", ")), tuple(names[name.lower()] for name in re.split(r", | y ", row[2])))
               for row in rows if row[0] != "Conclusión"}
    assert planned == {item.topic: (item.charts, item.kinds) for item in items}


@needs_data
def test_the_claims_read_the_data(items: list[con.Conclusion], subtitles: dict[str, str]) -> None:
    """Las frases dicen lo mismo que los subtítulos de sus gráficos."""
    claims = {item.key: item.claim for item in items}
    sit_01 = subtitles["SIT-01"]
    if "supera en un" in sit_01 and "queda un" in sit_01:  # por encima del máximo; descontada la inflación, debajo
        assert "supera su máximo" in claims["precio"] and "pero no si se descuenta la inflación" in claims["precio"]
    later = re.search(r"\d+,\d años (?:más tarde|antes) que", subtitles["SIT-17"])
    if later:
        assert claims["jovenes"] == f"Los jóvenes de España dejan el hogar de sus padres {later[0]} en la UE."
    assert ("tienden a tener subidas mayores" in subtitles["CAU-03"]) == ("tiende a subir más" in claims["hogares"])
    pro_03 = subtitles["PRO-03"]
    top = re.search(r"Con la proyección del INE, la brecha llega a su máximo el 1 de enero de (\d{4})", pro_03)
    if top:
        assert f"crecería hasta {top[1]}" in claims["proyecciones"]


@needs_data
def test_the_page_shows_each_conclusion_with_links_to_its_charts(items: list[con.Conclusion]) -> None:
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.switch_page("views/conclusiones.py").run()
    assert not at.exception and at.title[0].value == "Conclusiones"
    assert [header.value for header in at.subheader] == [item.claim for item in items]
    assert [c.value for c in at.caption if re.fullmatch(r"\d · .+", c.value)] == [
        f"{n} · {item.topic}" for n, item in enumerate(items, start=1)]
    notes = [c.value for c in at.caption if "Consulta: " in c.value]
    assert notes == [item.note for item in items]
    assert sum(text.value.startswith("**Límites.**") for text in at.markdown) == len(items)
    links = [link.proto for link in at.get("page_link")]
    assert [link.label for link in links] == [chart_id for item in items for chart_id in item.charts]
    for link in links:
        page, tab = CHART_TABS[link.label]
        assert page == f"views/{link.page}.py"
        assert parse_qs(link.query_string) == {"seccion": [tab], "grafico": [link.label.lower()]}


# --- Las frases cambian con los datos (sin datos) -----------------------------------------------

def test_price_claim_follows_the_two_gaps_to_the_peak() -> None:
    span = "2007–2013"
    assert con._price_claim(31.7, -10.6, span) == ("El precio de compra supera su máximo de 2007–2013, pero no "
                                                   "si se descuenta la inflación.")  # revisión final, 2026-10-22
    assert "también descontada la inflación" in con._price_claim(5.0, 0.2, span)
    assert con._price_claim(-3.0, -20.0, span).startswith("El precio de compra no llega a su máximo de 2007–2013")
    assert con._price_claim(0.04, -5.0, span) == ("El precio de compra está al nivel de su máximo de 2007–2013 y, "
                                                  "descontada la inflación, por debajo de su máximo real.")


def test_access_claim_compares_price_with_income_and_the_years_of_income() -> None:
    assert con._price_income_claim(79.9, 42.3, "2015") == "Desde 2015, el precio de la vivienda ha subido más que la renta"
    assert con._price_income_claim(10.0, 20.0, "2015").endswith("ha subido menos que la renta")
    assert con._price_income_claim(10.0, -2.0, "2015") == ("Desde 2015 ha variado un +10,0 % el precio de la vivienda "
                                                           "y un −2,0 % la renta").replace(" %", " %")
    assert con._years_claim(0.9, -1.1, "2007–2013") == ("comprar cuesta más años de renta que hace un año, aunque "
                                                        "menos que en el máximo de 2007–2013")
    assert con._years_claim(-0.2, -1.0, "2007–2013").startswith("comprar cuesta menos años de renta que hace un año y")
    assert con._years_claim(0.0, 0.4, "2007–2013") == ("comprar cuesta los mismos años de renta que hace un año y más "
                                                       "que en el máximo de 2007–2013")


def test_youth_and_gap_claims_follow_the_sign() -> None:
    assert con._years_later(3.94) == "3,9 años más tarde que"
    assert con._years_later(-0.5) == "0,5 años antes que"
    assert con._years_later(0.04) == "a la misma edad que"
    assert con._gap_claim(754_613, 0.45).endswith("y el valor tasado tiende a subir más en las provincias donde la "
                                                  "brecha es mayor.")
    assert "apenas va unida" in con._gap_claim(754_613, 0.05)
    claim = con._gap_claim(-1_000, -0.3)
    assert claim.startswith("Desde 2021 se terminan más viviendas de las que se forman hogares") and "menos" in claim


def test_credit_claim_follows_the_price_and_the_peaks() -> None:
    assert con._peak_years("2006M08", "2008M02", "2010T2") == "2006–2010"
    assert con._peak_years("2008M02", "2008M05") == "2008"
    assert con._credit_claim(12.2, [], "2006–2010").startswith("La subida del precio coincide con menos crédito que "
                                                               "en sus máximos de 2006–2010: ")
    assert con._credit_claim(-1.0, [], "2006–2010").startswith("La bajada del precio coincide con")
    assert con._credit_claim(5.0, ["saldo"], "2006–2010") == ("El crédito para vivienda frente al PIB está en su máximo "
                                                             "de la serie.")
    assert con._credit_claim(5.0, ["hipotecas", "saldo"], "2006–2010") == (
        "Las hipotecas inscritas en 12 meses y el crédito para vivienda frente al PIB están en su máximo de la serie.")


@pytest.mark.parametrize(("values", "course", "contrast"), [
    ([754_613, 900_000, 1_000_000], "seguiría creciendo hasta 2028", True),
    ([754_613, 900_000, 850_000], "crecería hasta 2027 y seguiría abierta en 2028", True),
    ([754_613, 600_000, 500_000], "bajaría desde el principio y seguiría abierta en 2028", False),
    ([754_613, 100_000, -50_000], "se cerraría durante 2027", False),
    ([-10, -20, -30], "ya estaría cerrada", False),
])
def test_outlook_claim_follows_the_path_of_the_gap(values: list[float], course: str, contrast: bool) -> None:
    """"Aunque" solo si la brecha crece pese a tener menos hogares nuevos; si baja o se cierra, no hay contraste
    (cambio aprobado por el usuario en la tarjeta de decisión del 2026-10-20)."""
    path = pd.Series(values, index=["2026", "2027", "2028"], dtype=float)
    lead = ("Aunque el INE proyecta menos hogares nuevos que en 2021–2025, si se terminaran al año tantas viviendas como "
            "entonces" if contrast else
            "Con menos hogares nuevos que en 2021–2025, como proyecta el INE, y tantas viviendas terminadas al año como "
            "entonces")
    assert con._outlook_claim(path, True, "2021–2025") == f"{lead}, la brecha {course}."
    assert con._outlook_claim(path, False, "2021–2025").startswith("Con los hogares nuevos que proyecta el INE y")


# --- Después de la revisión de T09 --------------------------------------------------------------

@needs_data
def test_the_figures_of_the_limits_are_the_ones_their_charts_give(items: list[con.Conclusion]) -> None:
    """Regla 3 también en los límites: cada cifra sale del subtítulo o de los avisos de un gráfico de la conclusión."""
    for item in items:
        figures = FIGURE.findall(item.limits)
        if not figures:
            continue
        charts = [chart_function(chart_id)() for chart_id in item.charts]
        texts = " ".join(text for chart in charts for text in (chart.subtitle, *chart.warnings))
        for figure in figures:
            assert figure in texts, (item.key, figure)


@needs_data
def test_the_access_limits_compare_from_the_first_year_of_the_ipv(items: list[con.Conclusion],
                                                                  subtitles: dict[str, str]) -> None:
    """La conclusión 2 dice que el año de partida cambia la comparación, con la frase de CAU-17 desde el primer año."""
    limits = next(item.limits for item in items if item.key == "acceso")
    since = re.search(r"Entre (\d{4}), el primer año del IPV, (.+?)\.(?: |$)", subtitles["CAU-17"])
    assert since, subtitles["CAU-17"]
    assert f"El año de partida cambia la comparación: entre {since[1]}, el primer año del IPV, {since[2]} (CAU-17)." \
        in limits
    assert "cuando la EPA pasa a usar la población del Censo 2021" in limits


@needs_data
def test_the_price_limits_explain_the_eurostat_rate_as_sit_05_does(items: list[con.Conclusion]) -> None:
    limits = next(item.limits for item in items if item.key == "precio")
    differs = any("no coincide con la que publica el INE" in warning for warning in situacion.sit_05().warnings)
    assert differs == ("no es del todo proporcional al del INE" in limits)
    assert "índice de Eurostat) no miden lo mismo" not in limits  # el de Eurostat es el IPV con otra base


@needs_data
def test_the_households_conclusion_cites_the_bank_and_its_pages(items: list[con.Conclusion]) -> None:
    item = next(item for item in items if item.key == "hogares")
    if "el Banco de España calcula unas" in item.evidence:
        assert "para 2021–2025 (Informe Anual 2025, p. 157)" in item.evidence
    assert item.limits.startswith("La brecha no es un número de viviendas que faltan. El Banco de España la llama "
                                  "déficit (Informe Anual 2025, p. 157)")  # regla 13
    assert "(p. 153)" in item.limits


@pytest.mark.parametrize(("values", "course"), [
    ([754_613, -10, -20], "se cerraría durante 2026"),  # se cierra durante el primer año: no estaba cerrada
    ([754_613, 754_613, 754_613], "se quedaría igual hasta 2028"),
    ([754_613, 600_000, 800_000], "bajaría hasta 2027 y volvería a crecer hasta 2028"),
    ([754_613, 900_000, 800_000, 900_000], "subiría y bajaría, y seguiría abierta en 2029"),
])
def test_course_reads_the_shape_of_the_path(values: list[float], course: str) -> None:
    path = pd.Series(values, index=[str(2026 + i) for i in range(len(values))], dtype=float)
    assert con._course(path) == course


def test_credit_claim_and_limits_agree_with_the_records_and_the_price() -> None:
    assert con._credit_claim(5.0, ["hipotecas"], "2006–2010") == ("Las hipotecas inscritas en 12 meses están en su "
                                                                  "máximo de la serie.")
    assert con._credit_claim(5.0, ["por_100"], "2006–2010").startswith("Las hipotecas por cada compraventa están")
    assert "Que la subida del precio coincida con menos crédito" in con._credit_limits(12.2, [])
    assert "Que la bajada del precio coincida con menos crédito" in con._credit_limits(-1.0, [])
    record = con._credit_limits(5.0, ["saldo"])
    assert "Menos crédito" not in record and "Que el crédito llegue a su máximo" in record


def test_outlook_claim_has_no_contrast_when_the_gap_closes_after_growing() -> None:
    path = pd.Series([754_613, 900_000, -50_000], index=["2026", "2027", "2028"], dtype=float)
    assert con._outlook_claim(path, True, "2021–2025") == (
        "Con menos hogares nuevos que en 2021–2025, como proyecta el INE, y tantas viviendas terminadas al año como "
        "entonces, la brecha se cerraría durante 2027.")
