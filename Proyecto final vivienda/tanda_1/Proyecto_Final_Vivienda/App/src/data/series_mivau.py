"""Series del MIVAU y del MITMS (T05d): valor tasado, transacciones ante notario, construcción y parque de viviendas.

Cada serie junta el CSV de datos abiertos del MIVAU (`src/data/mivau.py`), que va primero porque su licencia es
abierta (CC BY 4.0), y las tablas del Boletín online (`src/data/boletin.py`), que añaden lo que el CSV no trae (total
nacional, comunidades, series anuales) y se comparan con él en las filas repetidas. P03 y O05 añaden la columna del
Banco de España que reproduce el dato del ministerio, como comprobación.
O03 (viviendas terminadas totales) es un cálculo propio: viviendas libres terminadas más calificaciones definitivas
de vivienda protegida (`process.build_o03`). F03 añade en T05e su variante (a), del registro: las cifras de los
informes de la ERI de Registradores transcritas con su cita (`src/data/transcritas.py`).
Los controles salen del catálogo (`docs/DATASETS.md`), del Boletín 57 del Observatorio de Vivienda y Suelo (BOL57) o
del perfil de la descarga (`data/raw/perfiles/`). Los del perfil comprueban el lector, no la cifra.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping

import pandas as pd

from src.data.specs import Control, Series, Table

MIVAU = "Ministerio de Vivienda y Agenda Urbana"
MITMS = "Ministerio de Transportes y Movilidad Sostenible"
MIVAU_CITATION = "Fuente: Ministerio de Vivienda y Agenda Urbana, Observatorio de Vivienda y Suelo"
MITMS_CITATION = "Fuente: Ministerio de Transportes y Movilidad Sostenible, Boletín estadístico online"
CATALOG = "DATASETS.md"
BOL57 = "BOL57"
BDE_NAME = "tabla 1.5 de la Síntesis de indicadores del Banco de España"
ES = {"nivel": "nacional", "codigo": "00"}
DWELLINGS = "Viviendas"
COMBINED_NOTE = ("Ceuta y Melilla juntas (\"Ceuta y Melilla\") no tienen código del INE: esas filas se quitan. Las dos "
                 "ciudades salen por separado cuando el fichero las separa.")
SINGLE_PLACES = ("Asturias", "Baleares", "Cantabria", "Madrid", "Murcia", "Navarra", "La Rioja", "Ceuta", "Melilla")


def single_note(*absent: str) -> str:
    """Nota de las comunidades de una sola provincia, sin las que la serie no trae."""
    places = [place for place in SINGLE_PLACES if place not in absent]
    return (f"Las comunidades de una sola provincia ({', '.join(places[:-1])} y {places[-1]}) salen como comunidad y "
            "como provincia, con el mismo valor.")


SINGLE_NOTE = single_note()


def profile(key: str) -> str:
    return f"perfil de la descarga (data/raw/perfiles/{key}.md)"


def csv(code: str, **options: object) -> Table:
    return Table(f"mivau_{code.lower()}", name=f"fichero {code} de datos abiertos del MIVAU", **options)


def bol(code: str, **options: object) -> Table:
    return Table(f"bol_{code.lower()}", name=f"tabla {code} del Boletín online del MIVAU", **options)


def bolc(code: str, **options: object) -> Table:
    return Table(f"bolc_{code.lower()}", name=f"tabla {code} del Boletín estadístico online del MITMS", **options)


def total(where: Mapping[str, str], periods: list[str]) -> Callable[[pd.DataFrame], float]:
    """Suma de varios periodos de una fila de la salida: un año desde sus trimestres o sus meses."""
    def compute(data: pd.DataFrame) -> float:
        mask = data["periodo"].isin(periods)
        for column, wanted in where.items():
            mask &= data[column] == wanted
        found = data.loc[mask]
        if sorted(found["periodo"]) != sorted(periods):
            raise ValueError(f"{len(found)} de {len(periods)} periodos")
        return float(found["valor"].sum())
    return compute


def quarters(year: int) -> list[str]:
    return [f"{year}T{q}" for q in range(1, 5)]


def months(year: int, last: int = 12) -> list[str]:
    return [f"{year}M{m:02d}" for m in range(1, last + 1)]


def province_sum(where: Mapping[str, str], periods: list[str]) -> Callable[[pd.DataFrame], float]:
    """Suma de las 52 provincias en varios periodos: el total nacional rehecho desde el CSV del MIVAU."""
    def compute(data: pd.DataFrame) -> float:
        mask = (data["nivel"] == "provincia") & data["periodo"].isin(periods)
        for column, wanted in where.items():
            mask &= data[column] == wanted
        found = data.loc[mask]
        if found["codigo"].nunique() != 52 or found["periodo"].nunique() != len(periods):
            raise ValueError(f"{found['codigo'].nunique()} provincias y {found['periodo'].nunique()} periodos")
        return float(found["valor"].sum())
    return compute


def foreign_share(periods: list[str]) -> Callable[[pd.DataFrame], float]:
    """% de compras de vivienda por extranjeros (residentes y no residentes) sobre el total: contraste 5."""
    def compute(data: pd.DataFrame) -> float:
        rows = data[(data["nivel"] == "nacional") & data["periodo"].isin(periods) & (data["medida"] == NOTARY)]
        foreign = rows[(rows["nacionalidad"] == "Extranjeros") & (rows["residencia"] != "Total")]
        everyone = rows[(rows["residencia"] == "Total") & (rows["nacionalidad"] == "Total")]
        if foreign["periodo"].nunique() != len(periods) or len(everyone) != len(periods):
            raise ValueError("faltan trimestres")
        return 100 * float(foreign["valor"].sum()) / float(everyone["valor"].sum())
    return compute


# --- P03: valor tasado --------------------------------------------------------------------------

P03 = Series(
    "P03",
    "Valor tasado medio de la vivienda (€/m²): libre y protegida; libre por antigüedad",
    (
        csv("VDP006_01", rename={"Régimen": "regimen"}, add={"antiguedad": "Total"}, drop_uncoded=True),
        bol("35101000", add={"regimen": "Libre", "antiguedad": "Total"}),
        bol("35102500", add={"regimen": "Protegida", "antiguedad": "Total"}),
        bol("35101500", add={"regimen": "Libre", "antiguedad": "Hasta 5 años"}),
        bol("35102000", add={"regimen": "Libre", "antiguedad": "Más de 5 años"}),
        Table("bde_si_1_5", keep={"alias": ("SI_1_5.4",)}, add={"regimen": "Libre", "antiguedad": "Total"},
              name=BDE_NAME),
    ),
    columns=("regimen", "antiguedad"),
    unit="€/m²",
    agency=MIVAU,
    citation=MIVAU_CITATION,
    non_negative=True,
    minimum=100,
    notes=(
        "Valor medio de las tasaciones de vivienda, en euros por metro cuadrado (Estadística de Valor Tasado de "
        "la Vivienda del MIVAU). Mide tasaciones, no precios de compraventa: no es comparable en nivel con el IPV (P01).",
        "El total nacional y el de cada comunidad son los del MIVAU: no se rehacen desde las provincias (PLAN-APP.md, 10.2).",
        "La vivienda protegida empieza en 2005 y la libre por antigüedad (hasta 5 años y más de 5 años), en 2010.",
        "La columna SI_1_5.4 del Banco de España reproduce el total nacional de la vivienda libre: se compara con el MIVAU.",
        "Un valor por debajo de 100 €/m² no es dato: el CSV VDP006_01 da 0 en 18 filas de 2011 a 2013 (siete provincias "
        "y Melilla) donde el Boletín no da dato. Se quitan y se cuentan en las comprobaciones.",
        "Las tablas de P03 no marcan ningún dato como provisional: la serie no tiene `bandera`.",
        COMBINED_NOTE,
        SINGLE_NOTE,
    ),
    controls=(
        Control({**ES, "regimen": "Libre", "antiguedad": "Total", "periodo": "2026T2"}, "2.355,0",
                "BOL-XLS 35101000 y SI_1_5.4 del Banco de España (perfiles de la descarga)"),
        Control({**ES, "regimen": "Protegida", "antiguedad": "Total", "periodo": "2026T2"}, "1.247,0",
                profile("bol_35102500")),
        Control({**ES, "regimen": "Libre", "antiguedad": "Hasta 5 años", "periodo": "2026T2"}, "2.736,6",
                profile("bol_35101500")),
        Control({**ES, "regimen": "Libre", "antiguedad": "Más de 5 años", "periodo": "2026T2"}, "2.342,5",
                profile("bol_35102000")),
        Control({"nivel": "ccaa", "codigo": "01", "regimen": "Libre", "antiguedad": "Total", "periodo": "2026T2"},
                "1.981,6", profile("bol_35101000")),
        Control({"nivel": "provincia", "codigo": "39", "regimen": "Protegida", "antiguedad": "Total",
                 "periodo": "2019T2"}, "1.049,1", CATALOG),
        Control({**ES, "regimen": "Libre", "antiguedad": "Total", "periodo": "1995T1"}, "670,8", profile("bol_35101000")),
        Control({**ES, "regimen": "Libre", "antiguedad": "Total", "periodo": "2026T1"}, "2.316", "BOL57 (p. 4 y 15)"),
        Control({**ES, "regimen": "Protegida", "antiguedad": "Total", "periodo": "2026T1"}, "1.222", "BOL57 (p. 15)"),
    ),
)

P04_VALUE = "Valor tasado"
P04_COUNT = "Número de tasaciones"
P04 = Series(
    "P04",
    "Valor tasado de la vivienda libre en los municipios de más de 25.000 habitantes",
    (bol("35103500", drop_uncoded=True),),
    columns=("medida", "antiguedad"),
    unit={P04_VALUE: "€/m²", P04_COUNT: "Tasaciones"},
    unit_column="medida",
    agency=MIVAU,
    citation=MIVAU_CITATION,
    non_negative=True,
    minimum={P04_VALUE: 100},
    notes=(
        "Valor tasado medio de la vivienda libre y número de tasaciones en los municipios de más de 25.000 "
        "habitantes, trimestral desde 2005. Por antigüedad (hasta 5 años y más de 5 años) desde 2010.",
        "El fichero no trae códigos: cada municipio se busca por su nombre, dentro de su provincia, en las listas de "
        "municipios de las tablas 59531 (Censo 2021) y 59060 (IPVA) del INE. Los que no se encuentran salen en las "
        "comprobaciones.",
        "\"n.r\" (dato no representativo) no es dato: esas celdas no salen.",
        "Un valor tasado por debajo de 100 €/m² no es dato: el 2T 2013 trae 15 €/m² en siete celdas de seis municipios, "
        "con \"n.r\" en los trimestres de al lado. Se quitan y se cuentan en las comprobaciones.",
    ),
    controls=(
        Control({"nivel": "municipio", "codigo": "04902", "medida": P04_VALUE, "antiguedad": "Total",
                 "periodo": "2005T1"}, "1.145,8", profile("bol_35103500")),
        Control({"nivel": "municipio", "codigo": "52001", "medida": P04_VALUE, "antiguedad": "Total",
                 "periodo": "2026T2"}, "2.164,5", profile("bol_35103500")),
        Control({"nivel": "municipio", "codigo": "11027", "medida": P04_COUNT, "antiguedad": "Total",
                 "periodo": "2026T2"}, "336", profile("bol_35103500")),
    ),
)

# --- F02 y F03: transacciones ante notario ------------------------------------------------------

F02_COUNT = "Número de transacciones"
F02_MEAN = "Valor medio"
F02 = Series(
    "F02",
    "Transacciones inmobiliarias de vivienda ante notario: número (total, nueva y segunda mano) y valor medio",
    (
        bol("34010110", add={"medida": F02_COUNT, "tipo_vivienda": "Total"}),
        bol("34010180", add={"medida": F02_COUNT, "tipo_vivienda": "Nueva"}),
        bol("34010190", add={"medida": F02_COUNT, "tipo_vivienda": "Segunda mano"}),
        bol("34020150", add={"medida": F02_MEAN, "tipo_vivienda": "Libre"}),
    ),
    columns=("medida", "tipo_vivienda"),
    attributes=("bandera",),
    unit={F02_COUNT: "Transacciones", F02_MEAN: "Euros por transacción"},
    unit_column="medida",
    agency=MIVAU,
    citation=MIVAU_CITATION,
    non_negative=True,
    notes=(
        "Transacciones de vivienda escrituradas ante notario (Estadística de Transacciones Inmobiliarias del MIVAU, "
        "con datos del Consejo General del Notariado). No son las compraventas inscritas en el registro (F01): ver el "
        "contraste 7.",
        "El valor medio es el de las transacciones de vivienda libre, en euros.",
        "`bandera` = p: dato provisional según el fichero (\"2º (**)\"). El MIVAU revisa el último trimestre: el 1T 2026 "
        "pasó de 163.322 (BOL57, provisional) a 170.920.",
        "No se usa el CSV VDP003_01: trae ceros en filas que el Boletín da con dato (docs/HALLAZGOS-T05.md).",
        COMBINED_NOTE,
        SINGLE_NOTE,
    ),
    controls=(
        Control({**ES, "medida": F02_COUNT, "tipo_vivienda": "Total", "periodo": "2026T2"}, "182.637",
                profile("bol_34010110")),
        Control({**ES, "medida": F02_COUNT, "tipo_vivienda": "Nueva", "periodo": "2026T2"}, "19.440",
                profile("bol_34010180")),
        Control({**ES, "medida": F02_COUNT, "tipo_vivienda": "Segunda mano", "periodo": "2026T2"}, "163.197",
                profile("bol_34010190")),
        Control({**ES, "medida": F02_COUNT, "tipo_vivienda": "Total", "periodo": "2026T1"}, "170.920",
                "HALLAZGOS-T05.md (dato revisado; BOL57 T2.7 daba 163.322 provisional)"),
        Control({}, "715.678", "BOL57 T2.7 (p. 24)", label="Transacciones de vivienda en 2024 (suma de trimestres)",
                compute=total({**ES, "medida": F02_COUNT, "tipo_vivienda": "Total"}, quarters(2024))),
        Control({}, "751.907", "BOL57 T2.7 (p. 24)", label="Transacciones de vivienda en 2025 (suma de trimestres)",
                compute=total({**ES, "medida": F02_COUNT, "tipo_vivienda": "Total"}, quarters(2025))),
        Control({**ES, "medida": F02_MEAN, "tipo_vivienda": "Libre", "periodo": "2026T2"}, "228.036,1",
                profile("bol_34020150")),
    ),
)

NOTARY = "Transacciones ante notario"
REGISTRY_SHARE = "Compras inscritas en el registro (% del total)"
ERI = "informes de la Estadística Registral Inmobiliaria (ERI) del Colegio de Registradores, cifras transcritas"
F03 = Series(
    "F03",
    "Compras de vivienda por extranjeros: transacciones ante notario según residencia y nacionalidad del comprador "
    "(MIVAU) y % de compras inscritas en el registro (Registradores)",
    (bol("340101d0", add={"medida": NOTARY}),
     Table("eri_f03a", name=ERI, add={"medida": REGISTRY_SHARE, "residencia": "Total", "nacionalidad": "Extranjeros",
                                      "bandera": ""})),
    columns=("medida", "residencia", "nacionalidad"),
    attributes=("bandera",),
    unit={NOTARY: "Transacciones", REGISTRY_SHARE: "% de las compras de vivienda"},
    unit_column="medida",
    agency=f"{MIVAU} y Colegio de Registradores",
    citation=f"{MIVAU_CITATION}; Colegio de Registradores, Estadística Registral Inmobiliaria",
    non_negative=True,
    stale_after=(300, "la variante (a) se transcribe a mano de la ERI: `data/transcritas/LEEME.md`"),
    notes=(
        f"Variante (b), medida \"{NOTARY}\": escrituras ante notario del MIVAU (Estadística de Transacciones "
        "Inmobiliarias), desde el 1T 2007.",
        "`residencia`: Total, Residentes en España, No residentes en España o No consta. `nacionalidad`: Total, "
        "Españoles, Extranjeros o No consta. Compras por extranjeros = extranjeros residentes + no residentes.",
        f"Variante (a), medida \"{REGISTRY_SHARE}\": % de las compras de vivienda inscritas en el registro que hacen "
        "extranjeros (por nacionalidad), del 2T 2020 al último trimestre. Cifras transcritas de los informes de la ERI, "
        "cada una con su informe, su página (en los PDF) y la frase que la da (`data/transcritas/`): vale la del informe "
        "más reciente. Falta el 1T 2022, que ningún informe leído da.",
        "Las dos variantes no coinciden: escritura y registro son momentos distintos de la compra, y la (b) cuenta "
        "transacciones y la (a) da un porcentaje de compras. Del 2T 2020 al 2T 2026, la (b) da más compras de "
        "extranjeros que la (a) en todos los trimestres comparados; la causa de esa diferencia no está verificada.",
        "`bandera` = p: trimestre provisional según el fichero (\"(**) Segundo trimestre de 2026\").",
        COMBINED_NOTE,
        SINGLE_NOTE,
    ),
    controls=(
        Control({**ES, "medida": NOTARY, "residencia": "Total", "nacionalidad": "Total", "periodo": "2026T2"},
                "182.637", profile("bol_340101d0")),
        Control({**ES, "medida": NOTARY, "residencia": "Residentes en España", "nacionalidad": "Extranjeros",
                 "periodo": "2026T2"}, "18.142", profile("bol_340101d0")),
        Control({**ES, "medida": NOTARY, "residencia": "No residentes en España", "nacionalidad": "Extranjeros",
                 "periodo": "2026T2"}, "11.510", profile("bol_340101d0")),
        Control({}, "16,1", "BOL57 T2.11 (p. 31)", label="% de compras por extranjeros, 4T 2025",
                compute=foreign_share(["2025T4"])),
        Control({}, "16,9", "BOL57 T2.11 (p. 31)", label="% de compras por extranjeros, 2025",
                compute=foreign_share(quarters(2025))),
        Control({**ES, "medida": REGISTRY_SHARE, "periodo": "2026T1"}, "13,92", f"{CATALOG}: ERI 2T 2026, p. 34"),
        Control({**ES, "medida": REGISTRY_SHARE, "periodo": "2026T2"}, "15,98", f"{CATALOG}: ERI 2T 2026, p. 34"),
    ),
)

# --- O01, O02 y O03: viviendas iniciadas, terminadas y calificadas -------------------------------

# Desde el 2026-10-22 el CSV solo trae vivienda libre y la escribe "Libres" en las iniciadas y "Libre" en las
# terminadas: las dos son la misma vivienda libre. Desde noviembre de 2026 (Last-Modified del 11/11) las columnas se
# llaman REGIMEN_VIVIENDA y ESTADO_CONSTRUCCION, y el estado va en singular ("Iniciada"), con las mismas cifras.
FREE = {"REGIMEN_VIVIENDA": ("Libre", "Libres")}
FREE_LABELS = {"REGIMEN_VIVIENDA": {"Libre": "Libre", "Libres": "Libre"}}
STATE_LABELS = {"ESTADO_CONSTRUCCION": {"Iniciada": "Iniciadas", "Terminada": "Terminadas"}}  # los del Boletín
O01 = Series(
    "O01",
    "Viviendas libres iniciadas y terminadas",
    (
        csv("VDP005_01", keep=FREE, labels={**FREE_LABELS, **STATE_LABELS}, rename={"ESTADO_CONSTRUCCION": "estado"}),
        bol("32100500", add={"estado": "Iniciadas"}),
        bol("32101000", add={"estado": "Terminadas"}),
        bol("32200500", add={"estado": "Iniciadas"}),
        bol("32201000", add={"estado": "Terminadas"}),
    ),
    columns=("estado",),
    unit=DWELLINGS,
    agency=MIVAU,
    citation=MIVAU_CITATION,
    non_negative=True,
    notes=(
        "Viviendas libres iniciadas y terminadas (Estadística de Construcción de Edificios del MIVAU). Mensual desde "
        "enero de 2008 y anual desde 1991. El MIVAU estima las terminadas (nota de las tablas 32101000 y 32201000).",
        "El CSV VDP005_01 da los meses por provincia; el Boletín añade el total nacional, las comunidades y los años.",
        "Hasta octubre de 2026 el CSV traía también vivienda protegida iniciada y terminada, que no se usaba (las "
        "calificaciones están en O02); desde el 2026-10-22 solo trae vivienda libre (\"Libre\" y \"Libres\"). En "
        "noviembre de 2026 cambió el nombre de sus columnas, con las mismas cifras.",
        SINGLE_NOTE,
    ),
    controls=(
        Control({**ES, "estado": "Terminadas", "periodo": "2025"}, "80.792", "BOL57 T1.2 (p. 7)"),
        Control({**ES, "estado": "Terminadas", "periodo": "2024"}, "86.609", profile("bol_32201000")),
        Control({**ES, "estado": "Iniciadas", "periodo": "2025"}, "121.827", profile("bol_32200500")),
        Control({**ES, "estado": "Terminadas", "periodo": "2008M01"}, "50.337", profile("bol_32101000")),
        Control({**ES, "estado": "Terminadas", "periodo": "2026M06"}, "7.552", profile("bol_32101000")),
        Control({"nivel": "provincia", "codigo": "51", "estado": "Terminadas", "periodo": "2008M04"}, "1", CATALOG),
        Control({}, "80.792", "BOL57 T1.2 (p. 7)", label="Terminadas en 2025: suma de provincias y meses",
                compute=province_sum({"estado": "Terminadas"}, months(2025))),
    ),
)

# Desde el 2026-10-22, VDP007_01 llama "Protegida / Calificación / Provisional" también a las solicitudes de
# calificación provisional (antes "Solicitudes certificación viviendas", tabla 1.1 del Boletín): cada mes y provincia
# tiene dos filas que no se distinguen. Del CSV solo se toma la definitiva; la provisional viene del Boletín.
# La definitiva de cada mes sale de la tabla 31205000, que va antes que el CSV en las filas repetidas: es la que da
# España, y así España, las comunidades y las provincias suman lo mismo (auditoría del 2026-10-28, A3).
Q1_2026_SOURCE = ("Tabla 31205000, actualizada el 8 de octubre de 2026 (HALLAZGOS-T05.md); el BOL57 T1.2 daba 5.215. "
                  "Cuál de las dos cifras es la revisada está sin verificar")
# Desde noviembre de 2026 (Last-Modified del 11/11), la columna del estado del trámite se llama ESTADO_TRAMITACION
# (antes, ESTADO), con las mismas cifras.
FINAL_QUALIFICATION = {"TIPO_VIVIENDA": ("Protegida",), "TIPO_TRAMITE": ("Calificación",),
                       "ESTADO_TRAMITACION": ("Definitiva",)}
O02 = Series(
    "O02",
    "Vivienda protegida: calificaciones provisionales y definitivas (planes estatales y autonómicos)",
    (
        bol("31205000", add={"calificacion": "Definitiva"}),
        csv("VDP007_01", keep=FINAL_QUALIFICATION, rename={"ESTADO_TRAMITACION": "calificacion"}),
        bol("31202000", add={"calificacion": "Provisional"}),
        bol("31303000", add={"calificacion": "Provisional"}),
        bol("31306000", add={"calificacion": "Definitiva"}),
    ),
    columns=("calificacion",),
    unit=DWELLINGS,
    agency=MIVAU,
    citation=MIVAU_CITATION,
    non_negative=True,
    annual_gaps=True,
    notes=(
        "Número de viviendas con calificación provisional (proyecto aprobado) y definitiva (obra terminada que cumple "
        "los requisitos) de vivienda protegida, planes estatales y autonómicos (notas de las tablas 1.3 y 1.6 del "
        "Boletín). Mensual desde enero de 2008 y anual desde 1991.",
        "El MIVAU revisa los últimos meses (HALLAZGOS-T05.md). En el 1T 2026, el BOL57 (julio de 2026) daba 5.215 y la "
        "tabla 31205000 (8 de octubre), 5.141; cuál es la revisada está sin verificar (nota del CSV, más abajo).",
        "Canarias, Las Palmas y Santa Cruz de Tenerife, 2024: las tablas anuales dicen \"ND\" (no proporciona datos) y "
        "la mensual y el CSV ponen 0 en cada mes. Esos meses se quitan: son sin dato, no cero.",
        "La tabla anual de calificaciones definitivas (31306000) avisa: \"2003-2005: datos estimados\".",
        "El CSV VDP007_01 da las calificaciones definitivas por provincia y mes. Desde el 2026-10-22 junta en "
        "\"Calificación Provisional\" las calificaciones provisionales y las solicitudes de los planes estatales (dos "
        "filas por mes y provincia, sin nada que las distinga): las provisionales salen solo del Boletín (31202000 por "
        "mes y 31303000 por año, las dos con España, comunidades y provincias). El CSV trae también rehabilitación: "
        "no se usa. En noviembre de 2026 cambió el nombre de sus columnas, con las mismas cifras.",
        "El CSV del 2026-10-22 acaba en marzo de 2026 y sus provincias suman 5.215 en el 1T 2026, la cifra del "
        "BOL57; la tabla 31205000 (la misma desde el 8 de octubre en las descargas del 12 y el 26) da 5.141 en España, "
        "en la suma de comunidades y en la de provincias. Cuál de las dos versiones es la buena está sin verificar. "
        "Los meses salen de la tabla 31205000, la que da España, para que los tres niveles cuadren; el CSV queda de "
        "contraste: si una fila repetida trae otro valor, sale un aviso.",
        SINGLE_NOTE,
    ),
    controls=(
        Control({**ES, "calificacion": "Definitiva", "periodo": "2025"}, "12.858", "BOL57 T1.2 (p. 7)"),
        Control({**ES, "calificacion": "Definitiva", "periodo": "2024"}, "14.371", profile("bol_31306000")),
        Control({**ES, "calificacion": "Provisional", "periodo": "2025"}, "15.503", profile("bol_31303000")),
        Control({}, "5.141", Q1_2026_SOURCE,
                label="Calificaciones definitivas en el 1T 2026 (suma de meses)",
                compute=total({**ES, "calificacion": "Definitiva"}, months(2026, 3))),
        Control({}, "2.982", "BOL57 T1.2 (p. 7): 5.215 es un 74,9 % más que el 1T 2025, que da 2.981 o 2.982 (inferido)",
                label="Calificaciones definitivas en el 1T 2025 (suma de meses)",
                compute=total({**ES, "calificacion": "Definitiva"}, months(2025, 3))),
        Control({}, "12.858", "BOL57 T1.2 (p. 7)",
                label="Calificaciones definitivas en 2025: suma de provincias y meses",
                compute=province_sum({"calificacion": "Definitiva"}, months(2025))),
        Control({}, "5.141", Q1_2026_SOURCE,
                label="Calificaciones definitivas en el 1T 2026: suma de provincias y meses",
                compute=province_sum({"calificacion": "Definitiva"}, months(2026, 3))),
    ),
)

# O03 suma dos partes: cada una es una serie sin columnas propias que `process.build_o03` trata por separado.
O03_PARTS: dict[str, tuple[Table, ...]] = {
    "Viviendas libres terminadas": (
        csv("VDP005_01", keep={**FREE, "ESTADO_CONSTRUCCION": ("Terminada",)}, labels=FREE_LABELS),
        bol("32101000"),
        bol("32201000"),
    ),
    "Calificaciones definitivas de vivienda protegida": (
        bol("31205000"),  # antes que el CSV, como en O02
        csv("VDP007_01", keep=FINAL_QUALIFICATION),
        bol("31306000"),
    ),
}


def o03_total(first: int, last: int) -> Callable[[pd.DataFrame], float]:
    years = [str(year) for year in range(first, last + 1)]
    return total(ES, years)


O03 = Series(
    "O03",
    "Viviendas terminadas totales: libres terminadas más calificaciones definitivas de vivienda protegida",
    tuple(table for tables in O03_PARTS.values() for table in tables),
    unit=DWELLINGS,
    agency=MIVAU,
    citation=f"Elaboración propia a partir de: {MIVAU}, Observatorio de Vivienda y Suelo",
    non_negative=True,
    annual_gaps=True,
    notes=(
        "Cálculo propio, como en el Boletín 57 del MIVAU (T1.4): viviendas libres terminadas (O01) más calificaciones "
        "definitivas de vivienda protegida (O02). Mensual desde enero de 2008 y anual desde 1991, por provincia, "
        "comunidad y total nacional. Solo se suman los periodos y territorios con las dos partes.",
        "Es la serie de viviendas terminadas que elige el proyecto (contraste 2): el Banco de España da otra cifra "
        "para 2025.",
        "Canarias, Las Palmas y Santa Cruz de Tenerife no tienen 2024: el MIVAU no da sus calificaciones de ese año "
        "(\"ND\"; ver O02).",
    ),
    controls=(
        *(Control({**ES, "periodo": year}, value, "BOL57 T1.4 (p. 10)") for year, value in (
            ("2021", "94.728"), ("2022", "89.545"), ("2023", "89.320"), ("2024", "100.980"), ("2025", "93.650"))),
        Control({}, "468.223", "BOL57 T1.4 (p. 10)", label="Viviendas terminadas en 2021–2025",
                compute=o03_total(2021, 2025)),
    ),
)

# --- O04 y O05: certificados de fin de obra y visados (MITMS) ------------------------------------

O04 = Series(
    "O04",
    "Viviendas con certificado de fin de obra",
    (bolc("09011600", keep={"columna": ("E",)}),),
    unit=DWELLINGS,
    agency=MITMS,
    citation=MITMS_CITATION,
    non_negative=True,
    notes=(
        "Número de viviendas con certificado de fin de obra de los colegios de aparejadores (tabla 15 del MITMS). "
        "Total nacional, anual y mensual desde noviembre de 1991.",
        "La hoja no da nombres de columna: la columna E es el total de viviendas (cuadra con BOL57 T1.4). Las demás "
        "(promotor y valor de liquidación) no se usan.",
    ),
    controls=(
        Control({**ES, "periodo": "2025"}, "88.254", "BOL57 T1.4 (p. 10)"),
        Control({**ES, "periodo": "2024"}, "97.837", "BOL57 T1.4 (p. 10)"),
        Control({**ES, "periodo": "2026M04"}, "7.243", profile("bolc_09011600")),
    ),
)

O05 = Series(
    "O05",
    "Viviendas de obra nueva con visado de dirección de obra",
    (
        bolc("09010600", keep={"columna": ("E",)}),
        Table("bde_si_1_5", keep={"alias": ("SI_1_5.16",)}, name=BDE_NAME),
    ),
    unit=DWELLINGS,
    agency=MITMS,
    citation=MITMS_CITATION,
    non_negative=True,
    notes=(
        "Número de viviendas de obra nueva en los visados de dirección de obra de los colegios de aparejadores (tabla 6 "
        "del MITMS). Total nacional, anual y mensual desde noviembre de 1991.",
        "La hoja no da nombres de columna: la columna E es la obra nueva porque coincide con la serie SI_1_5.16 del "
        "Banco de España (visados de obra nueva), que se compara con ella mes a mes. Ampliación y reforma no se usan.",
        "El MITMS pospuso publicaciones por una incidencia técnica: el último mes es el de `ultimo_periodo`.",
    ),
    controls=(
        Control({**ES, "periodo": "2026M04"}, "10.901", "SI_1_5.16 del Banco de España (perfil de la descarga)"),
        Control({**ES, "periodo": "2025"}, "139.016", profile("bolc_09010600")),
        Control({}, "139.016", profile("bolc_09010600"), label="Obra nueva en 2025: suma de meses",
                compute=total(ES, months(2025))),
    ),
)

# --- O06 y O09: parque de viviendas y suelo -------------------------------------------------------

# Desde noviembre de 2026 (Last-Modified del 19/11), VDP002_01 llama CATEGORIA_PARQUE al tipo ("Totales", "Principal",
# "No_Principal"); hasta entonces, Tipo_Vivienda ("Viviendas_Totales"...).
STOCK = {"Totales": "Total", "Principal": "Principales", "No_Principal": "No principales"}
O06 = Series(
    "O06",
    "Estimación del parque de viviendas: total, principales y no principales",
    (
        csv("VDP002_01", labels={"CATEGORIA_PARQUE": STOCK}, rename={"CATEGORIA_PARQUE": "tipo"}),
        bol("33102000", rename={"categoria": "tipo"}),
        bol("33100500", add={"tipo": "Total"}),
    ),
    columns=("tipo",),
    unit=DWELLINGS,
    agency=MIVAU,
    citation=MIVAU_CITATION,
    non_negative=True,
    notes=(
        "Estimación del parque de viviendas del MIVAU, anual desde 2001. Las viviendas principales equivalen a los "
        "hogares; las no principales incluyen las secundarias y las vacías.",
        "La tabla 33102000 trae la nota \"(*) Datos provisionales\", pero el perfil de la descarga no muestra a qué "
        "años se refiere (sin verificar).",
        COMBINED_NOTE,
        single_note("Ceuta", "Melilla"),
    ),
    controls=(
        Control({**ES, "tipo": "Total", "periodo": "2025"}, "27.099.556", profile("bol_33100500")),
        Control({**ES, "tipo": "Principales", "periodo": "2025"}, "19.571.428", profile("bol_33102000")),
        Control({**ES, "tipo": "No principales", "periodo": "2025"}, "7.528.128", profile("bol_33102000")),
        Control({"nivel": "provincia", "codigo": "28", "tipo": "Total", "periodo": "2025"}, "3.054.762",
                profile("bol_33100500")),
    ),
)

# Desde noviembre de 2026 (Last-Modified del 13/11), VDP004_01 llama TRAMO_POBLACION al tamaño del municipio (antes,
# Tipo) y ya no repite "hab" en el tramo de 5.000 a 10.000 habitantes.
LAND = {
    "PMS General": "Todos",
    "PMS Menor 1000 hab": "Menos de 1.000 habitantes",
    "PMS Entre 1000 y 5000 hab": "De 1.000 a 5.000 habitantes",
    "PMS Entre 5000 y 10000 hab": "De 5.000 a 10.000 habitantes",
    "PMS Entre 5000 y 10000 hab hab": "De 5.000 a 10.000 habitantes",  # hasta octubre de 2026
    "PMS Entre 10000 y 50000 hab": "De 10.000 a 50.000 habitantes",
    "PMS Mayor 50000 hab": "Más de 50.000 habitantes",
}
O09 = Series(
    "O09",
    "Precio medio del suelo urbano (€/m²), por tamaño de municipio",
    (csv("VDP004_01", labels={"TRAMO_POBLACION": LAND}, rename={"TRAMO_POBLACION": "tamano_municipio"},
         drop_uncoded=True),),
    columns=("tamano_municipio",),
    unit="€/m²",
    agency=MIVAU,
    citation=MIVAU_CITATION,
    non_negative=True,
    notes=(
        "Precio medio del metro cuadrado de suelo urbano en las transacciones (Estadística de Precios de Suelo del "
        "MIVAU), trimestral desde 2004, por tamaño del municipio.",
        "Desde noviembre de 2026 el CSV marca el trimestre sin dato con «n.s.» o «.» (no son cero: se quitan), repite "
        "filas iguales (se quitan) y trae Araba/Álava y Asturias, que antes faltaban. En 2.105 de las 27.569 cifras que "
        "ya traía, difiere del fichero de octubre en 0,1 €/m² como mucho.",
        "Hasta octubre de 2026 traía 745 filas con valor y sin ningún territorio, que se quitaban: son tantas como las de "
        "Araba/Álava, Asturias y Ceuta y Melilla en el fichero de noviembre (273, 406 y 66), así que serían esas (sin "
        "verificar).",
        COMBINED_NOTE,
        single_note("Ceuta", "Melilla"),
    ),
    controls=(
        Control({"nivel": "provincia", "codigo": "21", "tamano_municipio": "Menos de 1.000 habitantes",
                 "periodo": "2004T4"}, "45,54", CATALOG),
    ),
)

MIVAU_SERIES: tuple[Series, ...] = (P03, P04, F02, F03, O01, O02, O03, O04, O05, O06, O09)

# Ficheros del MIVAU y del MITMS que T05d no trata, con el motivo.
UNTREATED_MIVAU = {
    "mivau_vdp003_01": "F02 en CSV: el número de transacciones vale 0 en 8.613 filas y su importe en 17.429 "
                       "(NUM_TRANSACCIONES e IMPORTE_TRANSACCIONES_EUR desde noviembre de 2026; antes, "
                       "Numero_Transacciones y Valor_Transacciones); F02 sale de las tablas del Boletín (34010110 y "
                       "siguientes).",
}
