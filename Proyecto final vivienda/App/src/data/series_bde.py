"""Series del Banco de España (T05c): tabla 1.5 de la Síntesis de indicadores (`si_1_5.csv`).

Cada serie lee columnas por su alias (`SI_1_5.43`) con `src/data/bde.py`, que solo acepta columnas cuya FUENTE está
en la lista de fuentes oficiales del perfil (`BDE_OFFICIAL`). Si una serie lee varias columnas, `medida` dice cuál es
cada fila.
Los controles salen del catálogo (`docs/DATASETS.md`, tabla 1.5 en PDF del 08/10/2026), del Boletín Oficial del
Estado o del perfil de la descarga (`data/raw/perfiles/bde_si_1_5.md`). Los del perfil comprueban el lector (la
columna y el periodo: `JUN 2026` es `2026T2`), no la cifra: salen del mismo fichero.
"""
from __future__ import annotations

from collections.abc import Callable

import pandas as pd

from src.data.specs import Control, Series, Table

BDE = "Banco de España"
MITMS = "Ministerio de Transportes y Movilidad Sostenible"
BDE_CITATION = "Fuente: Banco de España, Síntesis de indicadores, tabla 1.5 (Indicadores del mercado inmobiliario)"
TABLE_NAME = "tabla 1.5 de la Síntesis de indicadores"  # el pie ya dice "Banco de España" (la fuente)
PDF = "DATASETS.md (tabla 1.5 en PDF, 08/10/2026)"
PROFILE = "perfil de la descarga (data/raw/perfiles/bde_si_1_5.md)"
METHOD_NOTE = "https://www.bde.es/webbe/es/estadisticas/compartido/docs/s15-nm.pdf"
# Precio por m² de R01 y A08 (nota metodológica, p. 7). El usuario decidió mantener las dos series (docs/DECISIONS.md).
PRICE_NOTE = (
    "El precio por m² enlaza fuentes distintas (nota metodológica del Banco de España, p. 7): valor tasado del "
    "Ministerio de Fomento de 1987 a 2004 (extendido hasta 1980 con información de Tecnigrama, empresa privada), "
    "índice IMIE de Tinsa (tasadora privada) en 2005 y 2006, e IPV del INE desde 2007. La nota pide «especial "
    "cautela» al interpretar la riqueza inmobiliaria, que usa este precio (p. 7). Las piezas no oficiales son Tinsa "
    "y Tecnigrama; Tecnigrama solo toca el primer dato de A08 (1987T4), que usa el precio de doce meses antes "
    "(inferido). El resto de insumos son del INE, del MIVAU, del Banco de España y del Colegio de Registradores."
)


def annual_mean(measure: str, year: str) -> Callable[[pd.DataFrame], float]:
    """Media de los cuatro trimestres de un año: la cifra anual de la tabla 1.5 en PDF (R01 y la relación
    préstamo-valor). En A08, que ya acumula doce meses, la cifra anual parece la del cuarto trimestre, con reserva:
    solo 2025 distingue las dos lecturas, y por poco (3,05 redondea a 3,1; la media da 3,16)."""
    def compute(data: pd.DataFrame) -> float:
        rows = data[(data["medida"] == measure) & data["periodo"].str.fullmatch(rf"{year}T[1-4]")]
        if len(rows) != 4:
            raise ValueError(f"{len(rows)} trimestres de {year}")
        return float(rows["valor"].mean())
    return compute


def bde_table(*aliases: str, labels: dict[str, str] | None = None, name: str = TABLE_NAME) -> Table:
    """Columnas de la tabla 1.5 por alias. Con `labels`, el alias pasa a la columna `medida` con su nombre."""
    if labels is None:
        return Table("bde_si_1_5", keep={"alias": aliases}, name=name)
    return Table("bde_si_1_5", keep={"alias": aliases}, labels={"alias": labels}, rename={"alias": "medida"},
                 name=name)


R01_LABELS = {
    "SI_1_5.43": "Precio entre renta bruta por hogar",
    "SI_1_5.44": "Esfuerzo teórico anual sin deducciones",
}
F08_LABELS = {
    "SI_1_5.56": "Crédito para vivienda, % del PIB",
    "SI_1_5.55": "Crédito para vivienda, tasa interanual",
    "SI_1_5.59": "Ratio de dudosidad",
    "SI_1_5.38": "Relación préstamo-valor",
    "SI_1_5.39": "Préstamos con relación préstamo-valor > 80 %",
}

R01 = Series(
    "R01",
    "Accesibilidad: precio de la vivienda entre renta por hogar y esfuerzo teórico anual",
    (bde_table(*R01_LABELS, labels=R01_LABELS),),
    columns=("medida",),
    unit={"Precio entre renta bruta por hogar": "Años de renta bruta del hogar mediano",
          "Esfuerzo teórico anual sin deducciones": "% de la renta anual disponible del hogar mediano"},
    unit_column="medida",
    agency=BDE,
    citation=BDE_CITATION,
    notes=(
        "Precio entre renta: precio medio de una vivienda libre de superficie media (93,75 m² al principio) entre la "
        "renta bruta estimada del hogar mediano (nota de la serie SI_1_5.43 y nota metodológica, p. 6).",
        "Esfuerzo: cuotas del primer año de un préstamo por el 80 % del valor de la vivienda, en % de la renta anual "
        "del hogar mediano, sin deducciones fiscales; tipo de interés de las operaciones nuevas del Banco de España y "
        "plazo medio de las hipotecas del Colegio de Registradores (nota metodológica, p. 6).",
        "Renta del hogar mediano: Encuesta Financiera de las Familias del Banco de España, movida con la renta por "
        "hogar de la Contabilidad Nacional y los hogares de la EPA del INE (nota metodológica, p. 6).",
        PRICE_NOTE,
        f"Nota metodológica de la tabla 1.5: {METHOD_NOTE} (consultada el 2026-10-12).",
    ),
    controls=(
        Control({"medida": "Precio entre renta bruta por hogar", "periodo": "2026T2"}, "8,4", PDF),
        Control({"medida": "Esfuerzo teórico anual sin deducciones", "periodo": "2026T2"}, "38,0", PDF),
        Control({"medida": "Precio entre renta bruta por hogar", "periodo": "2026T2"}, "8,36", PROFILE),
        Control({}, "7,6", PDF, compute=annual_mean("Precio entre renta bruta por hogar", "2025"),
                label="Precio entre renta bruta por hogar, media de 2025"),
        Control({}, "34,3", PDF, compute=annual_mean("Esfuerzo teórico anual sin deducciones", "2025"),
                label="Esfuerzo teórico anual sin deducciones, media de 2025"),
    ),
)

A08 = Series(
    "A08",
    "Rentabilidad bruta por alquiler",
    (bde_table("SI_1_5.63"),),
    unit="%",
    agency=BDE,
    citation=BDE_CITATION,
    notes=(
        "Alquiler medio anual por m² entre el precio medio por m² de doce meses antes (nota metodológica, p. 10).",
        "El alquiler parte de la Encuesta sobre la vivienda en alquiler de los hogares en España 2006 (Ministerio de "
        "Fomento) y se mueve con el índice del alquiler del IPC del INE: sigue a todos los contratos en vigor, no "
        "solo a los nuevos (nota metodológica, p. 10).",
        PRICE_NOTE,
        "No es la rentabilidad del Boletín 57 del MIVAU (T5.2, p. 44: 5,49 % en el 4T 2025), que cita al Banco de "
        "España sin decir qué serie usa: contraste 6 de docs/DATASETS.md.",
        f"Nota metodológica de la tabla 1.5: {METHOD_NOTE} (consultada el 2026-10-12).",
    ),
    controls=(
        Control({"periodo": "2026T2"}, "2,9", PDF),
        Control({"periodo": "2025T4"}, "3,1", PDF),
    ),
)

F07 = Series(
    "F07",
    "Tipo de interés de los préstamos libres a hogares para adquisición de vivienda",
    (bde_table("SI_1_5.40"),),
    unit="%",
    agency=BDE,
    citation=BDE_CITATION,
    notes=(
        "Tipo de los préstamos libres a hogares para adquisición de vivienda (descripción de la serie SI_1_5.40). "
        "Si mide operaciones nuevas o saldos, y si es TAE o TEDR: sin verificar.",
    ),
    controls=(Control({"periodo": "2026M08"}, "3,10", PROFILE),),
)

F08 = Series(
    "F08",
    "Crédito a hogares para vivienda, dudosidad y relación préstamo-valor",
    (bde_table(*F08_LABELS, labels=F08_LABELS),),
    columns=("medida",),
    unit={"Crédito para vivienda, % del PIB": "% del PIB",
          "Crédito para vivienda, tasa interanual": "% (tasa interanual)",
          "Ratio de dudosidad": "% del crédito a hogares para vivienda",
          "Relación préstamo-valor": "% del valor de tasación",
          "Préstamos con relación préstamo-valor > 80 %": "% de los préstamos"},
    unit_column="medida",
    agency=BDE,
    citation=BDE_CITATION,
    notes=(
        "Crédito a los hogares para adquisición de vivienda: saldo en % del PIB (trimestral) y tasa interanual "
        "(mensual). Ratio de dudosidad de los créditos a los hogares para vivienda (trimestral). Descripciones de las "
        "series SI_1_5.56, SI_1_5.55 y SI_1_5.59.",
        "Relación préstamo-valor: principal del préstamo nuevo entre el valor de tasación para subasta registrado "
        "con la hipoteca (nota metodológica de la tabla 1.5, p. 4). La elabora el Banco de España con datos del Colegio de "
        "Registradores (nota de las series SI_1_5.38 y SI_1_5.39); trimestral, desde 2004.",
    ),
    controls=(
        Control({"medida": "Crédito para vivienda, % del PIB", "periodo": "2026T2"}, "30,24", PROFILE),
        # El Banco de España revisó agosto de 2026 entre las descargas del 2026-11-30 y el 2026-12-07: daba 3,72 (T14e).
        Control({"medida": "Crédito para vivienda, tasa interanual", "periodo": "2026M08"}, "3,73", PROFILE),
        Control({"medida": "Ratio de dudosidad", "periodo": "2026T2"}, "1,45", PROFILE),
        Control({"medida": "Relación préstamo-valor", "periodo": "2026T2"}, "63,70", PROFILE),
        Control({"medida": "Préstamos con relación préstamo-valor > 80 %", "periodo": "2026T2"}, "9,60", PROFILE),
        Control({}, "64,8", PDF, compute=annual_mean("Relación préstamo-valor", "2025"),
                label="Relación préstamo-valor, media de 2025"),
    ),
)

O10 = Series(
    "O10",
    "Índice de costes de la construcción de edificios, base 2021",
    (bde_table("SI_1_5.14", name=f"{TABLE_NAME} del Banco de España"),),
    unit="Índice, base 2021 = 100",
    agency=MITMS,
    citation=f"Fuente: {MITMS}, a través de la Síntesis de indicadores del Banco de España (tabla 1.5)",
    notes=(
        "Índice de costes del sector de la construcción del MITMS: construcción de edificios, ponderado de mano de obra "
        "y consumo de materiales, base 2021 (descripción de la serie SI_1_5.14). El Banco de España lo reproduce.",
        "CAU-11 lo pide con 2015 = 100: el cambio de base es un cálculo de la app.",
    ),
    controls=(Control({"periodo": "2026M08"}, "126,56", PROFILE),),
)

BDE_SERIES: tuple[Series, ...] = (R01, A08, F07, F08, O10)
