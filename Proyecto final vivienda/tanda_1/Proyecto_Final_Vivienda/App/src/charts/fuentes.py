"""Página 5, Fuentes y método (T10a; `docs/PLAN-APP.md`, 8.2).

Todo sale de los metadatos de `data/processed/` (tabla de series) o de las constantes de este módulo (regla de fuentes,
fuentes excluidas, método de los cálculos propios y condiciones de uso). La página solo llama a este módulo. Las
condiciones de uso son las de `docs/DATASETS.md`, sección 6; T10b confirmó las que estaban "por confirmar" (2026-10-21).
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.data import loaders
from src.data.ine import frequency, spanish_period

LICENSES = {  # por `fuente` de los metadatos (DATASETS.md, sección 6)
    "INE": "CC BY 4.0: se cita la fuente y la fecha de última actualización",
    "Eurostat": "Reutilización permitida citando la fuente e indicando los cambios; los datos de países de fuera de la "
                "UE, la AELC y los candidatos (como el Reino Unido) y los de terceros, solo para uso no comercial",
    "Banco de España": "Aviso legal del Banco de España: reproducción fiel con cita de la fuente; los cálculos derivados "
                       "dicen que la fuente es el Banco de España",
    "Ministerio de Vivienda y Agenda Urbana": "CC BY 4.0 en las fichas de datos abiertos; el resto, aviso legal del "
                                              "ministerio: se cita la fuente y la fecha de actualización",
    "Ministerio de Transportes y Movilidad Sostenible": "Aviso legal del ministerio: se cita la fuente y la fecha de "
                                                        "actualización, sin sugerir su apoyo",
    "OCDE": "Términos de la OCDE: uso libre, también comercial, citando la fuente. Cita del libro: OECD (2024), OECD "
            "Affordable Housing Database, https://oe.cd/ahd",
    "Consejo General del Poder Judicial": "Sin texto en su aviso legal: se cita la fuente con su enlace",
    "Instituto Geográfico Nacional": "CC BY 4.0: la atribución va al pie del mapa",
    "Colegio de Registradores": "Sin licencia abierta declarada: se cita la cifra con su fuente y su enlace",
    "Dirección General del Catastro": "Aviso legal del Catastro: reproducción permitida citando expresamente su "
                                      "origen; no nombra una licencia ni el uso comercial",
    "Ministerio de Vivienda y Agenda Urbana y Colegio de Registradores":
        "Las del Ministerio (CC BY 4.0 en las fichas de datos abiertos; el resto, su aviso legal) y las de Registradores (sin licencia abierta declarada)",
}
SERIES_LICENSES = {  # series con condiciones propias, además de las del organismo que las difunde
    "F06": "Dato de EMMI que difunde Eurostat: solo uso no comercial; el uso comercial pide una licencia de EMMI. "
           "Euribor® es marca registrada del European Money Markets Institute",
}
TABLE_COLUMNS = ["ID", "Serie", "Organismo", "Tabla o fichero", "Periodo", "Último dato", "Consulta", "Condiciones"]

RULE = (
    "Todo dato de la app viene de un organismo público que produce y publica la estadística: INE, Banco de España, "
    "ministerios (Vivienda y Agenda Urbana, Transportes y Movilidad Sostenible), Dirección General del Catastro "
    "(Ministerio de Hacienda), Consejo General del Poder Judicial, Instituto Geográfico Nacional, Eurostat, BCE y "
    "OCDE. También cuentan el Colegio de Registradores y el Consejo General del Notariado, que son corporaciones de "
    "derecho público. Una estadística oficial puede usar registros de "
    "terceros como insumo (las escrituras notariales del Ministerio, las tasaciones del valor tasado); cuenta como "
    "oficial si el organismo la produce y la publica. Un cálculo propio solo usa insumos oficiales y lo dice: "
    "\"Elaboración propia a partir de\" y las fuentes."
)
BORDER_CASES = (
    ("Euríbor (F06)", "Lo calcula el European Money Markets Institute, una entidad privada, y Eurostat lo difunde. "
                      "Cuenta como oficial porque el Banco de España lo publica cada mes en el BOE como tipo oficial de "
                      "referencia del mercado hipotecario. A las condiciones de Eurostat se suman las de EMMI: los datos con un día de "
                      "retraso solo se pueden usar con fines no comerciales, y Euribor® es marca registrada de EMMI."),
    ("Precio por m² del Banco de España (R01 y A08)", "El Banco de España lo enlaza con el índice de Tinsa, una "
                                                      "tasadora privada, en 2005 y 2006; antes de 1987 usa también datos "
                                                      "de Tecnigrama. Se mantienen por su productor, y el pie de cada "
                                                      "gráfico que las usa lo dice."),
    ("Registradores (P05 y F03 a)", "Solo publica informes en PDF: las cifras se transcriben a mano cada trimestre, con "
                                    "el informe y la página, y el repositorio no guarda los PDF."),
    ("Estadísticas experimentales del INE", "A01, A02, A03, O08 y R04 son experimentales: el INE aún las está "
                                            "validando. La app lo indica en cada gráfico que las usa."),
)
EXCLUDED = (  # ID, qué era, por qué no entra
    ("P08", "Precio de oferta por m² de segunda mano", "Datos de Idealista y Fotocasa que el Banco de España solo "
                                                          "redistribuye."),
    ("A07", "Precio de oferta del alquiler", "Informe de un portal privado."),
    ("Y04", "Escenarios de déficit de vivienda", "Informe de CaixaBank Research. La app lo sustituye por escenarios "
                                                 "propios con datos oficiales."),
    ("Y05", "Previsión del precio de la vivienda", "Informe de CaixaBank Research. La app no publica previsiones de "
                                                   "precio."),
)
EXCLUDED_OTHER = ("El Observatorio del Ciclo, informe de terceros, tampoco aporta cifras.",)


@dataclass(frozen=True)
class Method:
    """Un cálculo propio: lo que calcula, con qué series, cómo y qué no dice."""
    name: str
    charts: str
    series: str
    how: str
    limits: str


METHODS = (
    Method("Precios reales", "SIT-01",
           "P01 (IPV) y P09 (IPC)",
           "El índice real es el IPV dividido entre el IPC medio del trimestre, cada territorio con su IPC (el INE da "
           "el de cada comunidad). En euros, v(t) × IPC(base) / IPC(t): los euros reales son los del último periodo "
           "que tiene IPC.",
           "El IPC mide los precios de una cesta de consumo, no el coste de vivir en una casa."),
    Method("Viviendas terminadas totales", "CAU-02, CAU-03, CAU-07, PRO-02 a PRO-04",
           "O01 y O02 (O03 es el resultado)",
           "Viviendas libres terminadas más calificaciones definitivas de vivienda protegida, mes a mes y por "
           "provincia. Solo se suman los periodos y territorios que tienen las dos partes. Es la cifra del Boletín "
           "del Observatorio de Vivienda y Suelo (T1.4).",
           "No es la única cifra de viviendas terminadas: el Banco de España da otra para 2025 (contraste 2 del "
           "catálogo)."),
    Method("Brecha entre hogares y viviendas", "CAU-02, PRO-03, PRO-04",
           "D01, D02 y O03",
           "En cada año, el aumento de hogares del 1 de enero al 1 de enero siguiente (D01) menos las viviendas "
           "terminadas en el año (O03), acumulado. Antes de 2021 el aumento de hogares sale de la EPA (D02).",
           "No es un número de viviendas que faltan: no cuenta demolición, cambio de uso, vivienda vacía ni "
           "segunda residencia, y supone que en el año de partida no había brecha."),
    Method("Cruce provincial", "CAU-03",
           "D01, O03 y P03",
           "Por provincia: la brecha del periodo (aumento de hogares menos viviendas terminadas), la brecha por cada "
           "mil hogares y la variación de la media anual del valor tasado de la vivienda libre.",
           "Un cruce de dos variables: que vayan juntas no prueba que una cause la otra."),
    Method("Esfuerzo del alquiler", "SIT-10",
           "A04 y R04",
           "Alquiler mensual mediano de SERPAVI por vivienda × 12, entre la renta neta media por hogar del Atlas de "
           "Distribución de Renta de los Hogares del INE (R04), en el último año que tienen las dos series.",
           "Las dos fuentes miden cosas distintas (contratos de alquiler y renta de los registros tributarios): es un orden de "
           "magnitud, no el gasto real de cada hogar."),
    Method("Renta por hogar y años de renta", "CAU-17, SIT-13",
           "R02, D02, R03, R05 y R01",
           "Renta disponible bruta por hogar = renta disponible bruta de los hogares (cuatro trimestres) entre los "
           "hogares de la EPA. Los años de renta que cuesta una vivienda son los del Banco de España (R01): precio "
           "de la vivienda entre renta bruta por hogar.",
           "Cada fuente tiene su propia definición de renta; el cociente es un esfuerzo teórico, sin deducciones "
           "fiscales."),
    Method("Viviendas por hogar", "CAU-09",
           "O06 y D02",
           "Parque de viviendas a 31 de diciembre (estimación del Ministerio) entre los hogares de la EPA del cuarto "
           "trimestre. También el % de viviendas que no son principales.",
           "El parque y los hogares vienen de fuentes distintas y no tienen la misma fecha exacta."),
    Method("Descomposición del aumento de hogares", "CAU-05",
           "D01 y D03",
           "Hogares = población / tamaño medio. El aumento se reparte entre efecto población y efecto tamaño con "
           "una descomposición de Shapley de dos factores, que suma exactamente el aumento.",
           "Es un reparto aritmético, no una explicación de por qué cambian la población o el tamaño."),
    Method("Escenarios de brecha y construcción", "PRO-03, PRO-04, PRO-09",
           "D01, Y01 y O03; visados O05",
           "La brecha sigue con el aumento de hogares de cada senda (la proyección del INE o la media de 2021 a "
           "2025) y con viviendas terminadas constantes. La construcción necesaria para cerrarla en N años es "
           "(brecha inicial + aumento de hogares de esos años) / N. En PRO-09, las viviendas terminadas de un año "
           "son un % de los visados de obra nueva de unos años antes.",
           "Son escenarios, no previsiones: dicen qué pasa si se cumplen sus supuestos. El % y el retardo de los "
           "visados son supuestos, no datos."),
    Method("Relevo generacional y hogares hasta 2076", "PRO-10, PRO-11",
           "D08, D09, Y06, Y02, Y01 y O03",
           "Modelo de cohortes, el tipo de cálculo de las proyecciones del INE: los hogares de una persona que "
           "se disuelven por fallecimiento son las defunciones por sexo y edad por la proporción que vive sola. "
           "Los hogares de cada tamaño siguen el método del INE, con un factor por tamaño que los hace cuadrar "
           "con su proyección.",
           "La muerte de quien vive solo no es una venta: la vivienda puede alquilarse, usarse de segunda "
           "residencia o quedar vacía. La app no prevé el precio."),
)


def _span(periods: dict[str, list[str]]) -> str:
    """"anual 2011–2024; mensual …": el primer y el último periodo de cada frecuencia, en español."""
    names = {"A": "anual", "S": "semestral", "T": "trimestral", "M": "mensual"}
    parts = []
    for first, last in periods.values():
        kind = names.get(frequency(first), "")
        label = spanish_period(first) if first == last else f"{spanish_period(first)} – {spanish_period(last)}"
        parts.append(f"{kind} {label}".strip())
    return "; ".join(parts) or "—"


def _consulted(tables: list[dict]) -> str:
    days = sorted({t["fecha_consulta"] for t in tables if t.get("fecha_consulta")})
    return ", ".join(loaders.spanish_date(day) for day in days) or "—"


def _cell(text: str) -> str:
    """Texto para una celda de tabla Markdown: sin barras ni saltos de línea."""
    return " ".join(text.replace("|", "/").split())


def series_table(meta: dict[str, dict] | None = None) -> pd.DataFrame:
    """Una fila por serie de `data/processed/`: ID, título, organismo, tablas o ficheros (con enlace a lo que bajó el
    flujo), periodos, último dato, fecha de consulta y condiciones de uso del organismo."""
    found = meta if meta is not None else loaders.load_metadata()
    rows = []
    for series_id, entry in sorted(found.items()):
        tables = entry["tablas"]
        rows.append({
            "ID": series_id,
            "Serie": _cell(entry["titulo"]),
            "Organismo": entry["fuente"],
            "Tabla o fichero": _cell(loaders.tables_text(tables, links=True)),
            "Periodo": _span(entry["periodos"]),
            "Último dato": spanish_period(entry["ultimo_periodo"]) if entry["ultimo_periodo"] else "—",
            "Consulta": _consulted(tables),
            "Condiciones": "; ".join(filter(None, (LICENSES[entry["fuente"]], SERIES_LICENSES.get(series_id)))),
        })
    return pd.DataFrame(rows, columns=TABLE_COLUMNS)


def markdown_table(table: pd.DataFrame) -> str:
    """La tabla en Markdown (las celdas ya vienen sin barras): permite enlaces en la columna de tablas."""
    lines = ["| " + " | ".join(table.columns) + " |", "|" + "---|" * len(table.columns)]
    lines += ["| " + " | ".join(str(value) for value in row) + " |" for row in table.itertuples(index=False)]
    return "\n".join(lines)
