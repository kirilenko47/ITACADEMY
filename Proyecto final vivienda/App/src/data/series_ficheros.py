"""Series de ficheros grandes, mapas y cifras transcritas (T05e): A04, P05, F09 y O11. Desde T05i, R14.

A04 sale del libro de SERPAVI del MIVAU (`src/data/serpavi.py`); P05, de las cifras de la Estadística Registral
Inmobiliaria transcritas con su cita (`src/data/transcritas.py`); F09, de las series del CGPJ (`src/data/cgpj.py`);
O11, de la Affordable Housing Database de la OCDE (`internacional.read_ahd`); R14, de la estadística de titularidad
del Catastro (`src/data/catastro.py`). La variante (a) de F03 va en `src/data/series_mivau.py`, junto a la (b). G01
(municipios) y G02 (mapas) se tratan en `src/data/process.py`.
"""
from __future__ import annotations

from collections.abc import Callable

import pandas as pd

from src.data import catastro, cgpj, serpavi
from src.data.sources import CATASTRO_LEVELS, CATASTRO_YEARS
from src.data.specs import Control, Series, Table

MIVAU = "Ministerio de Vivienda y Agenda Urbana"
REGISTRADORES = "Colegio de Registradores"
ES = {"nivel": "nacional", "codigo": "00"}
SERPAVI_METHOD = "Metodología de SERPAVI (MIVAU, 18/03/2026)"
TOTAL = {"estadistico": "Total", "medida": serpavi.COUNT}
VC = {**TOTAL, "tipologia": serpavi.TYPES["VC"]}
VU = {**TOTAL, "tipologia": serpavi.TYPES["VU"]}


def ccaa(code: str) -> dict[str, str]:
    return {"nivel": "ccaa", "codigo": code}


A04 = Series(
    "A04",
    "Alquiler de vivienda declarado en el IRPF (SERPAVI): viviendas, alquiler mensual por m² y por vivienda y "
    "superficie, por comunidad autónoma y provincia",
    (Table("mivau_serpavi", name="base de datos del Sistema Estatal de Referencia del Precio del Alquiler de Vivienda "
                                 "(SERPAVI) del MIVAU, 2011–2024"),),
    columns=("medida", "tipologia", "estadistico"),
    unit=serpavi.UNITS,
    unit_column="medida",
    agency=MIVAU,
    citation="Fuente: Ministerio de Vivienda y Agenda Urbana, Sistema Estatal de Referencia del Precio del Alquiler de "
             "Vivienda (SERPAVI)",
    non_negative=True,
    notes=(
        "Viviendas alquiladas como vivienda habitual del inquilino según el IRPF y el Catastro (sin alquileres a "
        "parientes). Alquiler mensual: ingresos íntegros anualizados declarados entre 12; por m²: entre la superficie "
        "catastral.",
        "Vivienda colectiva: pisos; vivienda unifamiliar: casas y viviendas rurales (tipología catastral de más "
        "superficie). Estadísticos: mediana y percentiles 25 y 75; las viviendas alquiladas son un recuento (Total).",
        "Extracto: solo las hojas de comunidades y provincias. El libro trae también municipios, distritos y secciones "
        "censales.",
        "España solo tiene los recuentos (la fila del total de la hoja de comunidades), de 2012 a 2024: el libro no da "
        "medianas nacionales.",
        "Navarra y el País Vasco tienen régimen fiscal propio: Navarra entra desde 2021; Gipuzkoa desde 2022 y Araba/"
        "Álava y Bizkaia desde 2024. Un territorio con menos de 10 testigos no tiene dato.",
        "El total de España suma las comunidades. En 2022 y 2023 no incluye Gipuzkoa, que esos años solo tiene fila de "
        "provincia: en 2023 queda en 2.110.822 viviendas colectivas y la tabla A1 de la metodología da 2.147.789 (la "
        "diferencia, 36.967, es la cifra de Gipuzkoa).",
        "Dos cifras oficiales del MIVAU difieren de 2016 a 2021: la tabla A1 de la metodología (18/03/2026, p. 4) da "
        "menos viviendas colectivas que el libro (España, 2016: 1.292.617 frente a 1.461.337). En 2023 y 2024 coinciden "
        "Andalucía y Madrid. La nota no explica la diferencia (sin verificar). La app usa el libro.",
    ),
    controls=(
        Control({**ES, **VC, "periodo": "2024"}, "2.271.987", f"{SERPAVI_METHOD}, tabla A1 (p. 4)"),
        Control({**ccaa("01"), **VC, "periodo": "2023"}, "223.908", f"{SERPAVI_METHOD}, tabla A1 (p. 4)"),
        Control({**ES, **VU, "periodo": "2024"}, "284.591", f"{SERPAVI_METHOD}, tabla A2 (p. 5)"),
        Control({**ccaa("01"), **VC, "periodo": "2024"}, "234.967", f"{SERPAVI_METHOD}, tabla A1 (p. 4)"),
        Control({**ccaa("13"), **VC, "periodo": "2024"}, "474.935", f"{SERPAVI_METHOD}, tabla A1 (p. 4)"),
        Control({**ccaa("09"), **VU, "periodo": "2024"}, "57.803", f"{SERPAVI_METHOD}, tabla A2 (p. 5)"),
        Control({**ccaa("19"), **VU, "periodo": "2024"}, "540", f"{SERPAVI_METHOD}, tabla A2 (p. 5)"),
        Control({**ccaa("15"), **VC, "periodo": "2021"}, "20.367", f"{SERPAVI_METHOD}, Navarra"),
        Control({**ccaa("16"), **VC, "periodo": "2024"}, "86.759", f"{SERPAVI_METHOD}, País Vasco"),
    ),
)


def mean_change(period: str, lag: int) -> Callable[[pd.DataFrame], float]:
    """Variación media (%) de los cuatro métodos del IPVVR entre `period` y `lag` trimestres antes, como la ERI."""
    def compute(data: pd.DataFrame) -> float:
        methods = data[data["metodo"] != "Media de los cuatro métodos"]
        wide = methods.pivot(index="periodo", columns="metodo", values="valor").sort_index()
        position = list(wide.index).index(period)
        now, before = wide.iloc[position], wide.iloc[position - lag]
        return float((100 * (now / before - 1)).mean())
    return compute


ERI_2T26 = "ERI 2T 2026 (Colegio de Registradores)"
P05 = Series(
    "P05",
    "Índice de precio de la vivienda de ventas repetidas (IPVVR) de Registradores: cuatro métodos y su media",
    (Table("eri_p05", name="tabla del IPVVR de la Estadística Registral Inmobiliaria del 2º trimestre de 2026 (p. 7), "
                           "cifras transcritas"),),
    columns=("metodo",),
    unit="Índice",
    agency=REGISTRADORES,
    citation="Fuente: Colegio de Registradores, Estadística Registral Inmobiliaria (ERI)",
    non_negative=True,
    stale_after=(300, "las cifras de la ERI se transcriben a mano: `data/transcritas/LEEME.md`"),
    notes=(
        "Ventas repetidas: compara el precio de la misma vivienda en dos compraventas inscritas en el registro. Cuatro "
        "métodos (aritmético y geométrico, con y sin suavizado) y su media, que es la que da el informe.",
        "Cifras transcritas a mano de la tabla del informe en PDF, con cita y enlace (`data/transcritas/`). El "
        "repositorio no guarda el PDF: Registradores no declara licencia abierta.",
        "Cada informe revisa la serie entera: se usa la tabla del último informe leído (2T 2026). El informe no dice la "
        "base del índice.",
        "El precio medio registrado en €/m² no se transcribe: ningún gráfico lo usa.",
    ),
    controls=(
        Control({**ES, "metodo": "Media de los cuatro métodos", "periodo": "2026T2"}, "184,5", f"{ERI_2T26}, p. 7"),
        Control({}, "3,1", f"{ERI_2T26}: incremento medio trimestral de los cuatro métodos, 3,14 %. Con los índices "
                           "de la tabla, redondeados a un decimal, sale 3,13: el control compara a un decimal",
                compute=mean_change("2026T2", 1), label="Variación trimestral media del IPVVR, 2T 2026 (%)"),
        Control({}, "16,7", f"{ERI_2T26}: incremento interanual medio de los cuatro métodos",
                compute=mean_change("2026T2", 4), label="Variación interanual media del IPVVR, 2T 2026 (%)"),
    ),
)

CGPJ = "Consejo General del Poder Judicial"
# Último trimestre de los libros de `CGPJ_FILES` (`src/data/sources.py`) y nota de prensa que da sus cifras: cambian
# cada trimestre, con las cifras de los controles de F09 (revisión independiente del 2026-11-02, H1).
CGPJ_PERIOD = "2026T2"
CGPJ_NOTE = "Nota de prensa del CGPJ del 16/10/2026 (2T 2026)"
# En el 2T 2026, la nota da otras cifras por la LAU y por otras causas que la serie (una nota de F09 lo cuenta): esos
# controles citan el informe trimestral, cuyas hojas por territorio cuadran con la serie.
CGPJ_REPORT = ("Informe trimestral del CGPJ «Datos sobre el efecto de la crisis en los órganos judiciales» del 2T 2026 "
               "(fichero del 30/10/2026), hoja «Provincias» y hojas de lanzamientos por TSJ")
CGPJ_BOOK = "series del CGPJ «Efecto de la crisis en los órganos judiciales»"


def cgpj_control(where: dict[str, str], measure: str, expected: str, period: str = CGPJ_PERIOD,
                 source: str = CGPJ_NOTE) -> Control:
    return Control({**where, "medida": measure, "periodo": period}, expected, source)


def yearly_change(measure: str, period: str) -> Callable[[pd.DataFrame], float]:
    """Variación interanual (%) de una medida de F09 en España."""
    def compute(data: pd.DataFrame) -> float:
        rows = data[(data["nivel"] == "nacional") & (data["medida"] == measure)].set_index("periodo")["valor"]
        year, quarter = period.split("T")
        return float(100 * (rows[period] / rows[f"{int(year) - 1}T{quarter}"] - 1))
    return compute


F09 = Series(
    "F09",
    "Lanzamientos practicados (total, por ejecución hipotecaria, por la LAU y otros) y ejecuciones hipotecarias "
    "presentadas, por comunidad autónoma y provincia",
    (Table("cgpj_provincias", name=f"{CGPJ_BOOK} por provincias"),
     Table("cgpj_tsj", name=f"{CGPJ_BOOK} por TSJ")),
    columns=("medida",),
    unit={"*": "Lanzamientos", cgpj.FORECLOSURES: "Procedimientos presentados"},
    unit_column="medida",
    agency=CGPJ,
    citation=f"Fuente: {CGPJ}, Estadística judicial, «Efecto de la crisis en los órganos judiciales»",
    non_negative=True,
    stale_after=(300, "el nombre del fichero del CGPJ lleva el trimestre: cambia `CGPJ_FILES` en `src/data/sources.py` "
                      "y `CGPJ_PERIOD`, `CGPJ_NOTE`, `CGPJ_REPORT` y los controles de F09; los libros nuevos bajan con "
                      "la siguiente descarga completa de `datos.yml` (cada lunes y los días 3 y 18), o al lanzarlo a "
                      "mano con las claves `cgpj_provincias cgpj_tsj`"),
    notes=(
        "Lanzamiento: el acto material de ejecución forzosa de la sentencia o resolución que dictamina el desahucio o "
        "la entrega de la posesión de un inmueble (definición del CGPJ). Se cuentan los practicados, por su causa: "
        "ejecución hipotecaria, Ley de Arrendamientos Urbanos (LAU; el CGPJ los llama de impago del alquiler) y otros.",
        "Ejecuciones hipotecarias presentadas: procedimientos para cobrar deudas con garantía hipotecaria inscrita, de "
        "cualquier inmueble, no solo de viviendas. No son lanzamientos: muchas no acaban en uno.",
        "Provincias del libro por provincias; comunidades del libro por TSJ (uno por comunidad); España, de la fila "
        "TOTAL. Lanzamientos desde el 1T 2013 y ejecuciones hipotecarias desde el 1T 2007.",
        "Ceuta y Melilla no tienen fila: sus juzgados dependen del TSJ de Andalucía. España es la suma de las 50 "
        "provincias y Andalucía, la de sus ocho provincias: Ceuta y Melilla no suman aparte. El libro no dice si "
        "cuentan en Cádiz y Málaga (sin verificar).",
        "Los dos libros cuadran salvo en unas pocas cifras, con 1 de diferencia: la fila de España de otros "
        "lanzamientos del 1T 2019 es 888 en el libro de provincias y 889 en el de TSJ (vale la de provincias), y en "
        "seis filas los tres tipos de lanzamiento no suman el total.",
        "El CGPJ revisa la serie cada trimestre y el nombre del fichero lleva el último trimestre "
        "(`src/data/sources.py`).",
        "2T 2026: las notas de prensa del CGPJ del 16/10/2026 (la nacional y la del TSJ de Madrid) dan 2.244 "
        "lanzamientos por la LAU y 1.121 por otras causas en España, y 116 y 540 en la Comunidad de Madrid; la serie y "
        "las hojas por territorio del informe trimestral, con fecha del 30/10/2026, dan 2.774 y 591, y 646 y 10. El "
        "total es el mismo y toda la diferencia está en Madrid. Vale la serie: los controles de la LAU y de otras "
        "causas citan el informe, y SIT-18 muestra las dos versiones. La hoja «Resumen» del mismo informe da las "
        "cifras de las notas en el 2T 2026 y 2.249 por la LAU en el 1T 2026 (la serie, 2.615; la nota del 22/06/2026, "
        "2.600). El CGPJ no explica estas diferencias (sin verificar).",
    ),
    controls=(
        cgpj_control(ES, cgpj.TOTAL, "4.474"),
        cgpj_control(ES, cgpj.LEASE, "2.774", source=CGPJ_REPORT),  # la nota, 2.244
        cgpj_control(ES, cgpj.MORTGAGE, "1.109"),
        cgpj_control(ES, cgpj.OTHER, "591", source=CGPJ_REPORT),  # la nota, 1.121
        cgpj_control(ES, cgpj.OTHER, "444", period="2025T2"),  # la nota da el dato de un año antes
        cgpj_control(ES, cgpj.FORECLOSURES, "6.886"),
        Control({}, "-35,7", CGPJ_NOTE, label="Variación interanual de los lanzamientos practicados, 2T 2026 (%)",
                compute=yearly_change(cgpj.TOTAL, CGPJ_PERIOD)),
        Control({}, "-8,9", CGPJ_NOTE, label="Variación interanual de los lanzamientos por ejecución hipotecaria, "
                                              "2T 2026 (%)",
                compute=yearly_change(cgpj.MORTGAGE, CGPJ_PERIOD)),
        Control({}, "-28,6", CGPJ_NOTE, label="Variación interanual de las ejecuciones hipotecarias, 2T 2026 (%)",
                compute=yearly_change(cgpj.FORECLOSURES, CGPJ_PERIOD)),
        cgpj_control(ccaa("09"), cgpj.TOTAL, "983"),
        cgpj_control(ccaa("09"), cgpj.LEASE, "456"),
        cgpj_control(ccaa("09"), cgpj.MORTGAGE, "209"),
        cgpj_control(ccaa("09"), cgpj.FORECLOSURES, "2.270"),
        cgpj_control(ccaa("13"), cgpj.TOTAL, "778"),
        cgpj_control(ccaa("13"), cgpj.LEASE, "646", source=CGPJ_REPORT),  # la nota del TSJ de Madrid, 116
        cgpj_control(ccaa("13"), cgpj.OTHER, "10", source=CGPJ_REPORT),  # la nota del TSJ de Madrid, 540
        cgpj_control(ccaa("13"), cgpj.FORECLOSURES, "563"),
        cgpj_control(ccaa("01"), cgpj.TOTAL, "737"),
        cgpj_control(ccaa("01"), cgpj.LEASE, "397"),
        cgpj_control(ccaa("01"), cgpj.MORTGAGE, "247"),
        cgpj_control(ccaa("01"), cgpj.FORECLOSURES, "1.319"),
        cgpj_control(ccaa("10"), cgpj.TOTAL, "629"),
        cgpj_control(ccaa("10"), cgpj.LEASE, "361"),
        cgpj_control(ccaa("10"), cgpj.MORTGAGE, "184"),
        cgpj_control(ccaa("10"), cgpj.FORECLOSURES, "807"),
    ),
)

OECD_PH42 = "OCDE, indicador PH4.2 (PDF del indicador, actualizado el 24/11/2025)"
O11 = Series(
    "O11",
    "Vivienda social en alquiler (% del parque de viviendas) por país, 2022 o último año disponible",
    (Table("ocde_ph4_2", name="Affordable Housing Database de la OCDE, indicador PH4.2 (gráfico PH4.2.1)"),),
    unit="% del parque de viviendas",
    agency="OCDE",
    citation="Fuente: OCDE, Affordable Housing Database, indicador PH4.2",
    non_negative=True,
    notes=(
        "Viviendas sociales en alquiler sobre el total de viviendas. Cada país da el año de su último dato (de 2013 a "
        "2023; España, 2019), que va en `periodo`: los países no son del mismo año, y un gráfico debe dar el de cada "
        "país, no el último periodo de la serie.",
        "La definición de vivienda social cambia de un país a otro (cuestionario QuASH de la OCDE y fuentes "
        "nacionales).",
        "Medias de la OCDE y de la UE: las del gráfico, de los países con dato. No traen año y van con 2022, el del "
        "título del gráfico.",
    ),
    controls=(
        Control({"nivel": "agregado", "codigo": "OECD"}, "7", f"{OECD_PH42}: media de la OCDE, 7 %"),
        Control({}, "1", f"{OECD_PH42}: España, menos del 2 %", label="España por debajo del 2 % (1 = sí)",
                compute=lambda d: float(d.loc[(d["nivel"] == "pais") & (d["codigo"] == "ES"), "valor"].item() < 2)),
    ),
)

CATASTRO = "Dirección General del Catastro"
LARGE = ("11 a 25", "26 a 100", "Más de 100")  # más de 10 viviendas: gran tenedor de la Ley 12/2023, artículo 3 k


def catastro_control(where: dict[str, str], measure: str, kind: str, bracket: str, period: str, expected: str,
                     source: str) -> Control:
    return Control({**where, "medida": measure, "tipo_titular": kind, "tramo": bracket, "periodo": period}, expected,
                   source)


def spain_sum(period: str, measure: str, kind: str, brackets: tuple[str, ...]) -> Callable[[pd.DataFrame], float]:
    """Suma de unos tramos de un tipo de titular en España."""
    def compute(data: pd.DataFrame) -> float:
        rows = data[(data["nivel"] == "nacional") & (data["periodo"] == period) & (data["medida"] == measure)
                    & (data["tipo_titular"] == kind) & data["tramo"].isin(brackets)]
        if rows["tramo"].nunique() != len(brackets):
            raise ValueError(f"faltan tramos de {kind} en {period}")
        return float(rows["valor"].sum())
    return compute


def one_home_share(period: str) -> Callable[[pd.DataFrame], float]:
    """% de las personas físicas titulares de España con una sola vivienda."""
    def compute(data: pd.DataFrame) -> float:
        brackets = tuple(label for label, _, _ in catastro.BRACKETS.values())
        holders = spain_sum(period, catastro.HOLDERS, catastro.TYPES["PF"], brackets)(data)
        return 100 * spain_sum(period, catastro.HOLDERS, catastro.TYPES["PF"], ("1",))(data) / holders
    return compute


T05H_FILE = "fichero del Catastro leído en T05h desde GitHub Actions (`docs/HALLAZGOS-T05.md`)"
PROFILE = "perfil del fichero que bajó `datos.yml` (`data/raw/perfiles/`)"
R14 = Series(
    "R14",
    "Titulares de viviendas y viviendas que tienen, por número de viviendas del titular y tipo de titular: España sin "
    "el País Vasco ni Navarra, comunidades autónomas y provincias",
    tuple(Table(f"catastro_p_spi_{level}_v_{year}", period=str(year),
                name=f"estadística de titularidad catastral, uso residencial, {label}, {year}")
          for year in CATASTRO_YEARS for level, label in CATASTRO_LEVELS.items()),
    columns=("medida", "tipo_titular", "tramo"),
    unit={catastro.HOLDERS: "Titulares", catastro.HOMES: "Viviendas"},
    unit_column="medida",
    agency=CATASTRO,
    citation=f"Fuente: {CATASTRO} (Ministerio de Hacienda), estadística de titularidad catastral, padrón urbano de uso "
             "residencial",
    non_negative=True,
    stale_after=(700, "el Catastro publica el año nuevo en octubre o noviembre: añádelo a `CATASTRO_YEARS` en "
                      "`src/data/sources.py` y revisa los controles"),
    notes=(
        "Titular: el sujeto pasivo del IBI, quien figura como contribuyente por la propiedad u otro derecho sobre el "
        "inmueble, sin distinguir el derecho ni el porcentaje de participación (metodología de sujetos pasivos e "
        "inmuebles del Catastro, p. 1 y 2). No es el número de personas propietarias. Viviendas: inmuebles urbanos de "
        "uso residencial, sean o no vivienda principal (la metodología no las separa).",
        "Tipos de titular, por su NIF: persona física, persona jurídica privada, persona jurídica pública y otros. La "
        "estadística no separa los fondos de inversión ni las SOCIMI.",
        "Tramos por el número de viviendas del titular en el territorio: 1, 2 a 5, 6 a 10, 11 a 25, 26 a 100 y más de "
        "100. No son acumulados: en cada fila suman el total, y las viviendas por titular de cada tramo caen dentro de "
        "él (el tratamiento lo comprueba). Tipo y tramo \"Total\": los totales del fichero.",
        "Cada ámbito cuenta a un titular una vez dentro de su territorio, con las viviendas que tiene allí: quien "
        "tiene una vivienda en Madrid y otra en Toledo está en el tramo 1 en cada provincia y en el de 2 a 5 en "
        "España. Por eso las comunidades suman más titulares que España (1.002.775 más en 2026), y España y cada "
        "comunidad salen de su fichero, no de sumar provincias. Las viviendas sí suman.",
        "España es el territorio de régimen común, sin el País Vasco ni Navarra, que tienen catastro propio: lleva el "
        "código 00 de G01, pero no es toda España. Tampoco hay filas de Araba/Álava, Bizkaia, Gipuzkoa ni Navarra.",
        "Foto anual de la base de datos de primeros de octubre (metodología, p. 2 y 5). La metodología fecha la "
        "publicación a primeros de noviembre, pero el fichero de 2026 lleva en el servidor la fecha del 13/10/2026. "
        "Hay ficheros de 2024, 2025 y 2026; cada año nuevo se añade a mano a `CATASTRO_YEARS` "
        "(`src/data/sources.py`).",
    ),
    controls=(
        catastro_control(ES, catastro.HOLDERS, catastro.TOTAL, catastro.TOTAL, "2026", "17.137.186", T05H_FILE),
        catastro_control(ES, catastro.HOMES, catastro.TOTAL, catastro.TOTAL, "2026", "24.332.088", T05H_FILE),
        catastro_control(ES, catastro.HOLDERS, catastro.TYPES["PF"], "1", "2026", "12.672.788", T05H_FILE),
        catastro_control(ES, catastro.HOLDERS, catastro.TYPES["PJ"], "Más de 100", "2026", "625", T05H_FILE),
        catastro_control(ES, catastro.HOMES, catastro.TYPES["PJ"], "Más de 100", "2026", "260.983", T05H_FILE),
        Control({}, "76,1", T05H_FILE, label="Personas físicas titulares con una sola vivienda, España 2026 (%)",
                compute=one_home_share("2026")),
        Control({}, "11.679", T05H_FILE, label="Personas físicas con más de 10 viviendas, España 2026",
                compute=spain_sum("2026", catastro.HOLDERS, catastro.TYPES["PF"], LARGE)),
        Control({}, "566.383", T05H_FILE, label="Viviendas de personas jurídicas privadas con más de 10, España 2026",
                compute=spain_sum("2026", catastro.HOMES, catastro.TYPES["PJ"], LARGE)),
        catastro_control(ES, catastro.HOLDERS, catastro.TOTAL, catastro.TOTAL, "2024", "16.945.289", T05H_FILE),
        catastro_control(ES, catastro.HOMES, catastro.TOTAL, catastro.TOTAL, "2024", "24.134.136", T05H_FILE),
        catastro_control(ccaa("01"), catastro.HOLDERS, catastro.TOTAL, catastro.TOTAL, "2026", "3.390.241", PROFILE),
        catastro_control(ccaa("13"), catastro.HOLDERS, catastro.TOTAL, catastro.TOTAL, "2026", "2.297.760",
                         T05H_FILE),  # el perfil da la cifra sin el nombre de Madrid
        catastro_control({"nivel": "provincia", "codigo": "04"}, catastro.HOLDERS, catastro.TOTAL, catastro.TOTAL,
                         "2026", "311.128", PROFILE),
    ),
)

FILE_SERIES: tuple[Series, ...] = (A04, P05, F09, O11, R14)
