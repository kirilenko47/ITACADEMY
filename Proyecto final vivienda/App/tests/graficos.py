"""Comprobaciones comunes de los gráficos de las páginas (`src/charts/`), para los tests de cada sección.

Miran la forma y la coherencia, no cifras fijas: los datos cambian con cada descarga. El subtítulo de cada gráfico
debe dar las cifras de su tabla (regla 3), cada columna con decimales debe tener su formato español (regla 10), cada
pie debe citar solo las tablas usadas, con su fecha de consulta, y ningún gráfico usa dos ejes y. Las pruebas con
datos se saltan si no hay salidas del tratamiento (`needs_data`).
"""
import re
from pathlib import Path

import pandas as pd
import pytest

from src.charts.estilo import Chart
from src.data import loaders

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"
needs_data = pytest.mark.skipif(not (PROCESSED / loaders.METADATA).exists(), reason="sin salidas del tratamiento")

ENGLISH_DECIMAL = re.compile(r"\d\.\d{1,2}(?!\d)")  # "12.5" (en español, el punto solo separa miles)
LINK = re.compile(r"\[([^\]]+)\]\((https://[^)\s]+)\)")


def check_chart(chart: Chart, chart_id: str) -> None:
    """Lo que cumple todo gráfico: textos en español y con cifras, tabla con formato, pie con fuente y fecha, y
    un solo eje y en cada panel."""
    assert chart.chart_id == chart_id
    for text in (chart.subtitle, *chart.warnings):
        assert text.endswith(".") and "  " not in text, text
        assert not re.search(r"\b(nan|NaN|None|inf)\b", text), text
        assert not ENGLISH_DECIMAL.search(LINK.sub(r"\1", text)), text  # sin mirar las URL de los enlaces
    assert re.search(r"\d", chart.subtitle), chart.subtitle
    assert chart.note.startswith(("Fuente:", "Elaboración propia")) and "último periodo" in chart.note
    assert re.search(r"Consulta: \d{1,2} de \w+ de \d{4}", chart.note), chart.note
    assert all(url.startswith("https://") for _, url in LINK.findall(chart.note))
    table = chart.table
    assert len(table) and not table.columns.duplicated().any()
    decimals = [column for column in table.columns if pd.api.types.is_float_dtype(table[column])]
    assert set(decimals) <= set(chart.formats) <= set(table.columns), (decimals, list(chart.formats))
    table.style.format(chart.formats, na_rep="").to_html()  # lo mismo que `show_chart()`
    for figure in chart.figures:
        layout = figure.to_plotly_json()["layout"]
        assert not any(axis.get("overlaying") for name, axis in layout.items() if name.startswith("yaxis"))
        assert figure.data


def lines(chart: Chart, index: int = 0) -> dict[str, str]:
    """Nombre y color de las líneas con leyenda de una figura (la primera, si no se dice)."""
    return {trace.name: trace.line.color for trace in chart.figures[index].data
            if getattr(trace, "mode", None) == "lines" and trace.showlegend is not False}  # las barras no tienen `mode`


def cited_tables(note: str) -> set[str]:
    return {text for text, _ in LINK.findall(note)}


def year_of(label: str) -> int:
    return int(label[-4:])


def end_texts(chart: Chart, index: int = 0) -> list[str]:
    """Textos de las etiquetas finales (anotaciones con un punto de la serie, a la derecha de su línea)."""
    return [note.text for note in chart.figures[index].layout.annotations if note.xanchor == "left"]
