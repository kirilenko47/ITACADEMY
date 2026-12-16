"""Cálculos propios del tratamiento (T05d), con insumos oficiales: el IPC enlazado antes de 2002 y O03.

Funciones puras sobre las tablas largas del tratamiento (`periodo`, `nivel`, `codigo`, `territorio`, `valor`...).
`src/data/process.py` las usa en los constructores de P09 y O03. Cada una devuelve también sus comprobaciones.
"""
from __future__ import annotations

import pandas as pd

from src.data.ine import frequency

CHAINED = "Índice enlazado"
CHAIN_TOLERANCE = 0.01  # error relativo máximo que se acepta al rehacer el índice oficial con las tasas anuales


def month_number(period: str) -> int:
    return int(period[:4]) * 12 + int(period[5:7]) - 1


def month_label(number: int) -> str:
    return f"{number // 12}M{number % 12 + 1:02d}"


def national(data: pd.DataFrame, measure: str) -> dict[int, float]:
    rows = data[(data["nivel"] == "nacional") & (data["medida"] == measure)]
    rows = rows[rows["periodo"].map(frequency) == "M"]
    return {month_number(p): float(v) for p, v in zip(rows["periodo"], rows["valor"])}


def chain_back(index: dict[int, float], rates: dict[int, float], first: int) -> dict[int, float]:
    """Índice de los meses anteriores a `first` con las tasas anuales: I(t − 12) = I(t) / (1 + a(t) / 100).

    Parte de los doce meses oficiales desde `first` y baja de año en año mientras haya tasa.
    """
    chained = {month: value for month, value in index.items() if month >= first}
    month = first - 1
    while month + 12 in chained and month + 12 in rates:
        chained[month] = chained[month + 12] / (1 + rates[month + 12] / 100)
        month -= 1
    return chained


def chained_cpi(data: pd.DataFrame) -> tuple[pd.DataFrame, list[str], list[str]]:
    """P09: el índice nacional enlazado hacia atrás con las tasas anuales de la 76134 (medida "Índice enlazado").

    Desde 2002M01 es el índice oficial; antes, cálculo propio. Para medir el error del método, rehace el índice
    oficial desde sus últimos doce meses con las mismas tasas y lo compara: el error máximo va en las comprobaciones
    y un error mayor de `CHAIN_TOLERANCE` da un aviso.
    """
    index, rates = national(data, "Índice"), national(data, "Variación anual")
    if not index:
        raise ValueError("P09 no tiene índice nacional para enlazar")
    first, last = min(index), max(index)
    chained = chain_back(index, rates, first)
    rebuilt = chain_back(index, rates, last - 11)
    errors = [abs(rebuilt[m] / index[m] - 1) for m in index if m in rebuilt and m < last - 11]
    worst = max(errors, default=0.0)
    official = data[(data["nivel"] == "nacional") & (data["medida"] == "Índice")].iloc[0]
    rows = pd.DataFrame({
        "tabla": ["76125" if m >= first else "76134" for m in sorted(chained)],
        "periodo": [month_label(m) for m in sorted(chained)],
        "nivel": "nacional", "codigo": official["codigo"], "territorio": official["territorio"],
        "medida": CHAINED, "valor": [chained[m] for m in sorted(chained)],
    })
    checks = [f"Índice enlazado: {first - min(chained)} meses antes de {month_label(first)}, con las tasas anuales "
              f"de la 76134. Rehecho así desde {month_label(last - 11)}–{month_label(last)}, el índice oficial de "
              f"{month_label(first)}–{month_label(last - 12)} sale con un error máximo del {100 * worst:.2f} %."]
    warnings = [f"El índice enlazado se aparta del oficial hasta un {100 * worst:.2f} %."] if worst > CHAIN_TOLERANCE else []
    return rows[[c for c in data.columns if c in rows.columns]], checks, warnings


def sum_parts(parts: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, list[str]]:
    """Suma fila a fila varias series sin columnas propias (O03: libres terminadas + calificaciones definitivas).

    Solo quedan los periodos y territorios que tienen todas las partes; los demás se cuentan en las comprobaciones.
    `tabla` dice de qué tablas sale cada suma ("32101000+31205000").
    """
    key = ["periodo", "nivel", "codigo"]
    merged = None
    for name, data in parts.items():
        frame = data[[*key, "territorio", "tabla", "valor"]].rename(
            columns={"tabla": f"tabla_{name}", "valor": f"valor_{name}"})
        merged = frame if merged is None else merged.merge(frame.drop(columns="territorio"), on=key, how="outer",
                                                           indicator=False)
    assert merged is not None
    values = [f"valor_{name}" for name in parts]
    complete = merged[values].notna().all(axis=1)
    checks = []
    if (~complete).any():
        alone = merged.loc[~complete]
        periods = sorted(alone["periodo"].unique())
        checks.append(f"{int((~complete).sum())} filas con una sola parte no se suman (periodos {periods[0]} … "
                      f"{periods[-1]}).")
    merged = merged.loc[complete]
    tables = merged[[f"tabla_{name}" for name in parts]].astype(str).agg("+".join, axis=1)
    result = merged[key].assign(territorio=merged["territorio"], tabla=tables, valor=merged[values].sum(axis=1))
    if result["territorio"].isna().any():
        raise ValueError("Filas sin territorio al sumar las partes")
    columns = ["tabla", "periodo", "nivel", "codigo", "territorio", "valor"]
    return result[columns].reset_index(drop=True), checks


def annual_vs_months(data: pd.DataFrame) -> list[str]:
    """Compara cada año con la suma de sus doce meses (total nacional): el fichero anual y el mensual pueden diferir
    por revisiones. Devuelve la comprobación con la mayor diferencia."""
    rows = data[data["nivel"] == "nacional"]
    years = rows[rows["periodo"].map(frequency) == "A"].set_index("periodo")["valor"]
    monthly = rows[rows["periodo"].map(frequency) == "M"]
    sums = monthly.groupby(monthly["periodo"].str[:4])["valor"].agg(["sum", "count"])
    sums = sums[sums["count"] == 12]
    common = sorted(set(years.index) & set(sums.index))
    if not common:
        return []
    gaps = {year: float(years[year] - sums.loc[year, "sum"]) for year in common}
    worst = max(gaps, key=lambda year: abs(gaps[year]))
    return [f"Total nacional, {common[0]}–{common[-1]}: el dato anual menos la suma de sus doce meses va de "
            f"{min(gaps.values()):.0f} a {max(gaps.values()):.0f} (mayor diferencia en {worst})."]
