"""Series de Eurostat y de la OCDE (T05c y, para el apartado Consecuencias, T05f).

Eurostat: JSON-stat 2.0 de su API (`prc_hpi_q`, `irt_st_m`, `yth_demo_030`, `ilc_lvho02`, `ilc_lvho07a`,
`ilc_lvho07c`, `ilc_lvps08` e `ilc_lvho05a`). OCDE: SDMX-JSON del flujo de indicadores analíticos de precios de la
vivienda. Lector:
`src/data/internacional.py`. Los territorios usan el código de país de Eurostat (España `ES`) y un nombre en
español; `bandera` guarda el estado del dato en Eurostat (`p` provisional, `b` ruptura de serie).
Los controles salen del catálogo (`docs/DATASETS.md`) o del Boletín Oficial del Estado.
"""
from __future__ import annotations

from src.data.internacional import EU27, OECD_MEMBERS
from src.data.specs import Control, Series, Table

EUROSTAT = "Eurostat"
OECD = "OCDE"
EUROSTAT_CITATION = "Fuente: Eurostat"
OECD_CITATION = "Fuente: OCDE"
CATALOG = "DATASETS.md"
FLAG = ("bandera",)
ES = {"codigo": "ES"}
# Zona del euro de composición fija: EA21, los 21 países de hoy (Bulgaria entró en 2026). En la primera ejecución
# cubre de 2005T1 a 2026T2, igual que EA20; la "EA" de Eurostat cambia de países con el tiempo.
EURO_AREA = "EA21"
EU = "EU27_2020"
OTHER_EUROPE = ("IS", "NO", "CH", "UK", "TR")

TENURE = {
    "OWN": "Propietarios",
    "OWN_L": "Propietarios con hipoteca o préstamo",
    "OWN_NL": "Propietarios sin hipoteca ni préstamo",
    "RENT": "Inquilinos",
    "RENT_MKT": "Inquilinos a precio de mercado",
    "RENT_FR": "Inquilinos a precio reducido o gratis",
    "TOTAL": "Total",
}
OECD_MEASURES = {  # las cinco del catálogo; el precio nominal (HPI) y el alquiler (RPI) del flujo no se piden
    "RHP": "Precio real",
    "HPI_YDH": "Precio entre renta disponible",
    "HPI_RPI": "Precio entre alquiler",
    "HPI_YDH_AVG": "Precio entre renta disponible, % de la media de largo plazo",
    "HPI_RPI_AVG": "Precio entre alquiler, % de la media de largo plazo",
}
OECD_UNITS = {"IX": "Índice", "PT_AVG_L_TERM": "% de la media de largo plazo"}
# Grupos de edad de la encuesta de condiciones de vida (EU-SILC) en `ilc_lvps08` (D07) e `ilc_lvho05a` (R09).
AGES = {
    "TOTAL": "Total",
    "Y_LT6": "Menos de 6 años",
    "Y6-11": "De 6 a 11 años",
    "Y12-17": "De 12 a 17 años",
    "Y_LT18": "Menos de 18 años",
    "Y15-19": "De 15 a 19 años",
    "Y15-24": "De 15 a 24 años",
    "Y15-29": "De 15 a 29 años",
    "Y16-19": "De 16 a 19 años",
    "Y16-24": "De 16 a 24 años",
    "Y16-29": "De 16 a 29 años",
    "Y18-24": "De 18 a 24 años",
    "Y18-34": "De 18 a 34 años",
    "Y18-64": "De 18 a 64 años",
    "Y20-24": "De 20 a 24 años",
    "Y20-29": "De 20 a 29 años",
    "Y25-29": "De 25 a 29 años",
    "Y25-34": "De 25 a 34 años",
    "Y_GE65": "65 años o más",
}
POVERTY = {  # rskpovth: renta del hogar frente al umbral de riesgo de pobreza
    "TOTAL": "Total",
    "B_60": "Por debajo del 60 % de la renta mediana",
    "A_60": "Por encima del 60 % de la renta mediana",
}


def dataset(name: str) -> str:
    return f"dataset {name}"


F06 = Series(
    "F06",
    "Euríbor a 12 meses",
    (Table("eurostat_irt_st_m", keep={"int_rt": ("IRT_M12",)}, places=("EA",), name=dataset("irt_st_m")),),
    attributes=FLAG,
    unit="%",
    agency=EUROSTAT,
    citation=EUROSTAT_CITATION,
    notes=(
        "Media mensual del Euríbor a un año (int_rt = IRT_M12). El territorio es la zona del euro de cada momento: "
        "el tipo es el mismo para todos los países.",
        "Lo calcula el European Money Markets Institute (EMMI), entidad privada; Eurostat lo difunde (ficha de "
        "irt_st, secciones 3.2 y 18.1).",
        "El Banco de España lo publica cada mes en el BOE como tipo oficial de referencia del mercado hipotecario "
        "(definición en el anejo 8 de la Circular 5/2012). Septiembre de 2026: 3,247 % (BOE-A-2026-20519, "
        "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-20519, consultado el 2026-10-12).",
    ),
    controls=(
        Control({"periodo": "2026M09"}, "3,247", "BOE-A-2026-20519 (Banco de España, 1 de octubre de 2026)"),
        Control({"periodo": "2026M07"}, "2,855", CATALOG),
        Control({"periodo": "1994M01"}, "6,340", CATALOG),
    ),
)

P06 = Series(
    "P06",
    "Índice de precios de la vivienda en la UE, 2015 = 100",
    (Table("eurostat_prc_hpi_q", keep={"purchase": ("TOTAL",), "unit": ("I15_Q",)},
           places=(EU, EURO_AREA, *EU27, *OTHER_EUROPE), name=dataset("prc_hpi_q")),),
    attributes=FLAG,
    unit="Índice, 2015 = 100",
    agency=EUROSTAT,
    citation=EUROSTAT_CITATION,
    notes=(
        "Índice de precios de la vivienda (House price index) de Eurostat: compras de vivienda nueva y usada "
        "(purchase = TOTAL), índice trimestral con 2015 = 100 (unit = I15_Q). Que cada país lo elabore su instituto "
        "de estadística (en España, el INE): sin verificar en T05c.",
        "Zona del euro: composición fija de 21 países (EA21), la de 2026, en todo el periodo.",
    ),
    controls=(
        Control({**ES, "periodo": "2026T2"}, "200,60", CATALOG),
        Control({**ES, "periodo": "2005T4"}, "123,70", CATALOG),
    ),
)

D06 = Series(
    "D06",
    "Edad media de emancipación",
    (Table("eurostat_yth_demo_030", keep={"sex": ("T",)}, places=("ES", EU), name=dataset("yth_demo_030")),),
    attributes=FLAG,
    unit="Años",
    agency=EUROSTAT,
    citation=EUROSTAT_CITATION,
    notes=("Edad media estimada a la que los jóvenes dejan el hogar de sus padres (Eurostat, yth_demo_030), "
           "ambos sexos.",),
    controls=(
        Control({**ES, "periodo": "2025"}, "30,2", CATALOG),
        Control({**ES, "periodo": "2024"}, "30,0", CATALOG),
        Control({**ES, "periodo": "2000"}, "29,4", CATALOG),
    ),
)

R07 = Series(
    "R07",
    "Régimen de tenencia de la vivienda en la UE",
    (Table("eurostat_ilc_lvho02",
           keep={"tenure": tuple(code for code in TENURE if code != "TOTAL")},
           labels={"tenure": TENURE}, rename={"tenure": "tenencia"},
           places=(EU, *EU27), name=dataset("ilc_lvho02")),),
    columns=("tenencia",),
    attributes=FLAG,
    unit="% de la población",
    agency=EUROSTAT,
    citation=EUROSTAT_CITATION,
    notes=(
        "Mide personas, no hogares: % de la población que vive en una vivienda en propiedad o en alquiler (encuesta "
        "de condiciones de vida, EU-SILC). Todos los hogares y todas las rentas (hhcomp y rskpovth = TOTAL).",
        "El catálogo anota una ruptura de serie en 2009; la columna `bandera` marca las rupturas que da Eurostat (b).",
    ),
    controls=(
        Control({**ES, "tenencia": "Propietarios", "periodo": "2025"}, "73,6", CATALOG),
        Control({**ES, "tenencia": "Inquilinos", "periodo": "2025"}, "26,4", CATALOG),
        Control({**ES, "tenencia": "Inquilinos a precio de mercado", "periodo": "2025"}, "17,4", CATALOG),
        Control({**ES, "tenencia": "Inquilinos", "periodo": "2007"}, "19,4", CATALOG),
    ),
)

R08 = Series(
    "R08",
    "Sobrecarga del coste de la vivienda",
    (
        Table("eurostat_ilc_lvho07a",
              keep={"unit": ("PC",), "rskpovth": ("TOTAL",), "age": ("TOTAL",), "sex": ("T",)},
              add={"tenencia": "Total"}, places=("ES", EU), name=dataset("ilc_lvho07a")),
        Table("eurostat_ilc_lvho07c",
              keep={"unit": ("PC",), "tenure": ("TOTAL", "OWN_L", "OWN_NL", "RENT_MKT", "RENT_FR")},
              labels={"tenure": TENURE}, rename={"tenure": "tenencia"}, places=("ES", EU),
              name=dataset("ilc_lvho07c")),
    ),
    columns=("tenencia",),
    attributes=FLAG,
    unit="% de la población",
    agency=EUROSTAT,
    citation=EUROSTAT_CITATION,
    notes=(
        "Porcentaje de la población que vive en hogares cuyo coste total de la vivienda supera el 40 % de su renta "
        "disponible, los dos netos de ayudas a la vivienda (glosario de Eurostat, \"Housing cost overburden rate\", "
        "https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Glossary:Housing_cost_overburden_rate, "
        "consultado el 2026-10-12).",
        "El total sale de ilc_lvho07a y el desglose por tenencia de ilc_lvho07c; el total de ilc_lvho07c se compara "
        "con el de ilc_lvho07a (comprobaciones).",
    ),
    controls=(
        Control({**ES, "tenencia": "Total", "periodo": "2025"}, "7,2", CATALOG),
        Control({**ES, "tenencia": "Inquilinos a precio de mercado", "periodo": "2025"}, "26,8", CATALOG),
        Control({**ES, "tenencia": "Inquilinos a precio de mercado", "periodo": "2007"}, "35,9", CATALOG),
    ),
)

P07 = Series(
    "P07",
    "Indicadores analíticos de precios de la vivienda de la OCDE",
    (Table("ocde_house_prices", keep={"MEASURE": tuple(OECD_MEASURES)},
           labels={"MEASURE": OECD_MEASURES, "UNIT_MEASURE": OECD_UNITS},
           rename={"MEASURE": "medida", "UNIT_MEASURE": "unidad"},
           places=(*OECD_MEMBERS, "OECD", "EA"), name="flujo DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES"),),
    columns=("medida",),
    attributes=("unidad", "bandera"),
    unit={"Precio entre renta disponible, % de la media de largo plazo": "% de la media de largo plazo",
          "Precio entre alquiler, % de la media de largo plazo": "% de la media de largo plazo",
          "*": "Índice, 2015 = 100 (atributo BASE_PER de la OCDE)"},
    unit_column="medida",
    agency=OECD,
    citation=OECD_CITATION,
    notes=(
        "Indicadores analíticos de precios de la vivienda de la OCDE (Analytical house prices indicators): precio "
        "real, precio entre renta disponible y precio entre alquiler, desestacionalizados (atributo ADJUSTMENT = S "
        "del fichero).",
        "Las medidas estandarizadas (_AVG) dan cada cociente en % de su media de largo plazo en cada país: comparan "
        "un país con su historia, no el nivel de precios entre países.",
        "Países de la OCDE, la OCDE en su conjunto y la zona del euro de la OCDE. `bandera` es el estado del dato "
        "(OBS_STATUS) en minúscula: `e` estimado; vacía si es normal.",
    ),
    controls=(
        Control({**ES, "medida": "Precio real", "periodo": "2026T2"}, "153,9", CATALOG),
        # La OCDE revisó los dos cocientes entre las descargas del 2026-10-18 y el 2026-10-26 (daban 134,6 y 128,8; A4),
        # y otra vez entre las del 2026-11-03 y el 2026-11-30 (daban 134,7 y 128,9; T14e).
        Control({**ES, "medida": "Precio entre renta disponible", "periodo": "2026T2"}, "134,8", CATALOG),
        Control({**ES, "medida": "Precio entre renta disponible, % de la media de largo plazo", "periodo": "2026T2"},
                "129,0", CATALOG),
        Control({**ES, "medida": "Precio real", "periodo": "1971T1"}, "36,7", CATALOG),
    ),
)

YOUNG_ARTICLE = ("artículo \"Young people - housing conditions\" de Statistics Explained, https://ec.europa.eu/"
                 "eurostat/statistics-explained/index.php?title=Young_people_-_housing_conditions, datos extraídos en "
                 "septiembre de 2026, consultado el 2026-10-14")
D07 = Series(
    "D07",
    "Jóvenes que viven con sus padres (% de cada grupo de edad)",
    (Table("eurostat_ilc_lvps08", labels={"age": AGES}, rename={"age": "edad"}, places=("ES", EU),
           name=dataset("ilc_lvps08")),),
    columns=("edad",),
    attributes=FLAG,
    unit="% de las personas de cada edad",
    agency=EUROSTAT,
    citation=EUROSTAT_CITATION,
    notes=(
        "Porcentaje de las personas de cada grupo de edad que viven en el hogar de sus padres, según la encuesta de "
        "condiciones de vida (EU-SILC); ambos sexos. Título del dataset: \"Persons living with their parents or "
        "contributing/benefiting from the household income (population aged 18 to 34 years)\"; trae grupos de 16 a "
        "34 años.",
        f"Definición de Eurostat ({YOUNG_ARTICLE}), traducida: la encuesta cuenta a una persona en el hogar de sus "
        "padres si vive con ellos; si trabaja fuera de casa entre semana y normalmente vuelve el fin de semana; si "
        "estudia primaria o secundaria fuera de casa durante el curso; si vive fuera mucho tiempo por trabajo, pero "
        "aporta una parte importante de la renta del hogar y no vive habitualmente en otro hogar; o si estudia en la "
        "universidad fuera de casa, pero se beneficia de la renta del hogar y no vive habitualmente en otro hogar.",
        "Texto de Eurostat: \"In the survey, a person is counted as part of the parental household if they are: living "
        "with their parents; working away from the family home during the week but usually returning at weekends; a "
        "primary or secondary school pupil living away from the family home during the school term; living away from "
        "the family home for an extended period for work reasons, but significantly contributing to the household "
        "income and not usually residents in another private household; a higher education student living away from "
        "the family home while at college or university, but benefiting from the household income and not usually "
        "resident in another private household.\"",
        "Contraste 11 (DATASETS.md): la Encuesta Continua de Hogares del INE daba el 55,0 % de 25 a 29 años en 2020 "
        "(nota de prensa \"Encuesta Continua de Hogares (ECH) - Año 2020\", 07/04/2021, p. 1 y 6, "
        "https://ine.es/prensa/ech_2020.pdf, consultada el 2026-10-14); D07 da el 66,1 % ese año. Son encuestas "
        "distintas, y la de Eurostat cuenta además a quien estudia o trabaja fuera de casa en los casos de arriba. La "
        "tabla de la ECH en INEbase con esa cifra: sin verificar.",
    ),
    controls=(
        Control({**ES, "edad": "De 18 a 34 años", "periodo": "2025"}, "68,7", CATALOG),
        Control({**ES, "edad": "De 18 a 34 años", "periodo": "2008"}, "53,0", CATALOG),
        Control({**ES, "edad": "De 25 a 34 años", "periodo": "2025"}, "50,2", CATALOG),
        Control({**ES, "edad": "De 25 a 29 años", "periodo": "2025"}, "69,8", CATALOG),
        Control({**ES, "edad": "De 25 a 29 años", "periodo": "2020"}, "66,1", f"{CATALOG}, contraste 11"),
        Control({"codigo": EU, "edad": "De 18 a 34 años", "periodo": "2025"}, "49,8", CATALOG),
    ),
)

OVERCROWDING_GLOSSARY = ("glosario de Eurostat, \"Glossary:Overcrowding rate\", "
                         "https://ec.europa.eu/eurostat/statistics-explained/SEPDF/cache/2137.pdf, versión del "
                         "06/07/2021, consultado el 2026-10-14")
R09 = Series(
    "R09",
    "Tasa de hacinamiento (% de la población), por edad y por umbral de pobreza",
    (Table("eurostat_ilc_lvho05a", labels={"age": AGES, "rskpovth": POVERTY},
           rename={"age": "edad", "rskpovth": "umbral_pobreza"}, places=("ES", EU), name=dataset("ilc_lvho05a")),),
    columns=("edad", "umbral_pobreza"),
    attributes=FLAG,
    unit="% de la población",
    agency=EUROSTAT,
    citation=EUROSTAT_CITATION,
    notes=(
        "Porcentaje de la población que vive en un hogar hacinado, según la encuesta de condiciones de vida (EU-SILC); "
        "ambos sexos. Por edad y por la renta del hogar frente al umbral de riesgo de pobreza, el 60 % de la renta "
        "mediana equivalente (rskpovth).",
        f"Definición de Eurostat ({OVERCROWDING_GLOSSARY}), traducida: una persona vive en un hogar hacinado si el "
        "hogar no tiene un número mínimo de habitaciones: una para el hogar; una por pareja; una por cada persona sola "
        "de 18 años o más; una por cada dos personas solas del mismo sexo de 12 a 17 años; una por cada persona sola "
        "de 12 a 17 años que no entre en el caso anterior; y una por cada dos menores de 12 años.",
        "Texto de Eurostat: \"The overcrowding rate is defined as the percentage of the population living in an "
        "overcrowded household. A person is considered as living in an overcrowded household if the household does not "
        "have at its disposal a minimum number of rooms equal to: one room for the household; one room per couple in "
        "the household; one room for each single person aged 18 or more; one room per pair of single people of the "
        "same gender between 12 and 17 years of age; one room for each single person between 12 and 17 years of age "
        "and not included in the previous category; one room per pair of children under 12 years of age.\"",
        "Cuenta habitaciones según quién vive en el hogar, no metros: no se compara con R10 (m² del Censo 2021).",
    ),
    controls=(
        *(Control({**ES, "edad": "Total", "umbral_pobreza": "Total", "periodo": period}, value, CATALOG)
          for period, value in (("2025", "9,5"), ("2018", "4,7"), ("2004", "13,6"))),
        *(Control({**ES, "edad": "De 15 a 29 años", "umbral_pobreza": "Total", "periodo": period}, value, CATALOG)
          for period, value in (("2025", "16,2"), ("2018", "8,4"))),
        Control({"codigo": EU, "edad": "Total", "umbral_pobreza": "Total", "periodo": "2025"}, "16,8", CATALOG),
        Control({"codigo": EU, "edad": "De 15 a 29 años", "umbral_pobreza": "Total", "periodo": "2025"}, "26,9",
                f"Noticia de Eurostat del 29/09/2026 ({CATALOG})"),
    ),
)

INTERNATIONAL_SERIES: tuple[Series, ...] = (F06, P06, D06, R07, R08, P07, D07, R09)
# Ficheros del registro que ninguna serie trata todavía, con el motivo (salen en INDEX.md). T05f trató los dos últimos.
UNTREATED_INTERNACIONAL: dict[str, str] = {}
