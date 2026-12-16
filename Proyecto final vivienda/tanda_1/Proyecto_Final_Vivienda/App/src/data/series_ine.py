"""Series del INE que trata T05b: una `Series` por ID del catálogo (`docs/DATASETS.md`, sección 3).

Los nombres de columna y las categorías son los de los ficheros, vistos en `data/raw/perfiles/` (descarga del
2026-10-12). Si el INE cambia una categoría, el lector falla en vez de guardar una tabla vacía.
Los valores de control son los del catálogo y los de `docs/HALLAZGOS-T05.md`; su fuente va en cada `Control`.
Las tablas del registro que no se tratan están en `UNTREATED_INE`, con el motivo.
"""
from __future__ import annotations

from collections.abc import Callable

import pandas as pd

from src.data.specs import Control, Series, Table

CATALOG = "DATASETS.md"
ES = {"codigo": "00"}
RATE = "%"


def _mortgage_mean(data: pd.DataFrame, period: str = "2026M07") -> float:
    """Importe medio de las hipotecas sobre viviendas (euros), si el importe viene en miles de euros."""
    rows = data[(data["codigo"] == "00") & (data["naturaleza"] == "Viviendas") & (data["periodo"] == period)]
    amount = rows.loc[rows["medida"] == "Importe de hipotecas", "valor"].item()
    count = rows.loc[rows["medida"] == "Número de hipotecas", "valor"].item()
    return amount * 1000 / count


IPVA_TABLES = (
    ("Tipo de edificación", "Tipo de edificación"),
    ("Tamaño de la vivienda", "Tamaño de la vivienda"),
    ("Antigüedad del contrato de arrendamiento", "Antigüedad del contrato"),
)


def _ipva(keys: tuple[str, str, str]) -> tuple[Table, ...]:
    return tuple(
        Table(key, rename={column: "categoria", "Tipo de dato": "medida"}, add={"desglose": label})
        for key, (column, label) in zip(keys, IPVA_TABLES)
    )


IPVA_UNIT = {"Índice": "Índice, base 2015 = 100", "Variación anual": RATE}
IPVA_NOTE = ("Estadística experimental del INE con datos tributarios (IRPF): los alquileres de vivienda habitual "
             "declarados.")
HOUSEHOLDS = {"Tamaño medio": "Personas por hogar", "*": "Hogares"}

# Apartado Consecuencias (T05f): Censo 2021, personas sin hogar (EPSH) y sus centros (ECAPSH).
CENSUS_NOTE = "INE, nota de prensa de los Censos de Población y Viviendas 2021, hogares y viviendas (30/06/2023)"
EPSH_NOTE = "INE, nota de prensa de la Encuesta a las personas sin hogar 2022 (19/10/2022)"
ECAPSH_NOTE = "INE, nota de prensa de la Encuesta de centros y servicios de atención a las personas sin hogar"
ALL_SIZES = "Total (tamaño de municipio)"
SHELTERS = "1.12 Alojamientos"
CONVENTIONAL = "1.11 Viviendas principales convencionales"
PLACES, OCCUPIED = "Número medio de plazas existentes", "Número medio de plazas ocupadas"
OCCUPANCY, WOMEN_SHARE = "Ratio de ocupación total %", "Plazas ocupadas por mujeres sobre total de ocupadas %"


def _cell(data: pd.DataFrame, **where: str) -> float:
    """La única fila de España con esos valores."""
    mask = data["codigo"].eq("00")
    for column, value in where.items():
        mask &= data[column].eq(value)
    return data.loc[mask, "valor"].item()


def _level_sum(level: str, **where: str) -> Callable[[pd.DataFrame], float]:
    """Suma de los territorios de un nivel (las 52 provincias, las 19 comunidades) en las filas con esos valores."""
    def compute(data: pd.DataFrame) -> float:
        mask = data["nivel"].eq(level)
        for column, value in where.items():
            mask &= data[column].eq(value)
        return float(data.loc[mask, "valor"].sum())
    return compute


# Relevo generacional (T05g): defunciones proyectadas, nacimientos y herencias.
PROP_NOTE = ("INE, nota de prensa de las Proyecciones de Población 2026-2076 (17/06/2026), gráfico de defunciones "
             "(en miles)")
MNP_NOTE = "INE, nota de prensa del Movimiento Natural de la Población 2024, datos definitivos (19/11/2025)"
ETDP_NOTE = "INE, nota de prensa de la ETDP de julio de 2026 (25/09/2026): compraventas de viviendas"
INE_API_6154 = "API del INE (DATOS_TABLA/6154, consultada el 16/10/2026): control del lector, no de otra fuente"
INE_API_6526 = "API del INE (DATOS_TABLA/6526, consultada el 16/10/2026): control del lector, no de otra fuente"
ALL_AGES, ALL_GENERATIONS = "Todas las edades", "Total generación"
Y06_TOTAL = {"sexo": "Total", "edad": ALL_AGES, "generacion": ALL_GENERATIONS}
OLDEST_AGE = "99 y más años"  # última edad de la 36647
Y06_TABLES = "Tablas 36646 y 36647 (descarga del 2026-10-16): control del lector, no de otra fuente"
BABY_BOOM, BOOM_BIRTHS = (1958, 1977), 650_000  # generaciones del baby boom de PRO-10 (T05g, `docs/DECISIONS.md`)
BOOM_DECISION = "Decisión de T05g (DECISIONS.md, 2026-10-16), calculada con D09: control del tramo, no de otra fuente"


def _deaths_in_thousands(year: str, by: str = "") -> Callable[[pd.DataFrame], float]:
    """Defunciones de España en un año, en miles: el total, o la suma de las edades (`by="edad"`) o de las
    generaciones (`by="generacion"`)."""
    def compute(data: pd.DataFrame) -> float:
        if not by:
            return _cell(data, **Y06_TOTAL, periodo=year) / 1000
        other = "generacion" if by == "edad" else "edad"
        rows = data[data["codigo"].eq("00") & data["sexo"].eq("Total") & data["periodo"].eq(year)
                    & data[other].eq(Y06_TOTAL[other]) & data[by].ne(Y06_TOTAL[by])]
        return float(rows["valor"].sum()) / 1000
    return compute


def _peak_year(data: pd.DataFrame) -> str:
    """Año con más defunciones de España."""
    rows = data[data["codigo"].eq("00") & data["sexo"].eq("Total") & data["edad"].eq(ALL_AGES)
                & data["generacion"].eq(ALL_GENERATIONS)]
    return str(rows.loc[rows["valor"].idxmax(), "periodo"])


def _oldest_generation_is_open(data: pd.DataFrame) -> float:
    """1 si la generación más antigua de cada año y sexo de la 36646 suma también las anteriores, aunque desde 2027 su
    etiqueta solo dé el año; si no, 0. Quien tiene 99 años o más ese año nació en esa generación o antes, o en la
    siguiente: sus defunciones (36647) quedan entre las de la más antigua y estas más las de la siguiente."""
    spain = data[data["codigo"].eq("00")]
    rows = spain[spain["edad"].eq(ALL_AGES) & spain["generacion"].ne(ALL_GENERATIONS)]
    oldest_age = spain[spain["edad"].eq(OLDEST_AGE) & spain["generacion"].eq(ALL_GENERATIONS)]
    ages = oldest_age.set_index(["sexo", "periodo"])["valor"]
    for (sex, year), group in rows.groupby(["sexo", "periodo"]):
        deaths = group.set_index(group["generacion"].str[:4].astype(int))["valor"]
        first = deaths.index.min()
        if not deaths[first] <= ages[(sex, year)] <= deaths[first] + deaths[first + 1]:
            return 0.0
    return 1.0


def _annual_births(data: pd.DataFrame) -> pd.Series:
    """Nacimientos de España por año, de los años con sus doce meses (6526 hasta 1974, 6524 desde 1975)."""
    months = data[data["codigo"].eq("00") & data["sexo"].eq("Total") & data["periodo"].str.fullmatch(r"\d{4}M\d\d")]
    totals = months.groupby(months["periodo"].str[:4].astype(int))["valor"].agg(["sum", "count"])
    return totals.loc[totals["count"].eq(12), "sum"]


def _baby_boom(data: pd.DataFrame) -> tuple[int, int]:
    """Primer y último año del tramo de años seguidos con más de BOOM_BIRTHS nacimientos alrededor del máximo."""
    births = _annual_births(data)
    first = last = int(births.idxmax())
    while births.get(first - 1, 0) > BOOM_BIRTHS:
        first -= 1
    while births.get(last + 1, 0) > BOOM_BIRTHS:
        last += 1
    return first, last


def _months_sum(year: str) -> Callable[[pd.DataFrame], float]:
    """Suma de los doce meses de un año en España (D09). Falla si falta un mes."""
    def compute(data: pd.DataFrame) -> float:
        months = data["periodo"].str.fullmatch(rf"{year}M\d\d")
        rows = data[data["codigo"].eq("00") & data["sexo"].eq("Total") & months]
        if len(rows) != 12:
            raise ValueError(f"{year}: {len(rows)} meses, no 12")
        return float(rows["valor"].sum())
    return compute


def _ages_sum(year: str, **where: str) -> Callable[[pd.DataFrame], float]:
    """Suma de las edades (sin la fila de todas las edades) de España en un año."""
    def compute(data: pd.DataFrame) -> float:
        mask = data["codigo"].eq("00") & data["periodo"].eq(year) & data["edad"].ne(ALL_AGES)
        for column, value in where.items():
            mask &= data[column].eq(value)
        return float(data.loc[mask, "valor"].sum())
    return compute


# D08 (T05g): Censo 2021. Códigos de los microdatos del fichero de personas, con los nombres de las tablas 59552 y
# 59535 (diseño de registro, hojas Tablas1 y Tablas6: SEXO 1 y 6, VAREDAD de 0 a "100 o más", TAM_HOG de 1 a "5 ó más").
CENSUS_SEX = {"1": "Hombre", "6": "Mujer"}
CENSUS_AGES = {str(age): "1 año" if age == 1 else "100 y más años" if age == 100 else f"{age} años" for age in range(101)}
CENSUS_SIZES = {"1": "1 persona", "2": "2 personas", "3": "3 personas", "4": "4 personas", "5": "5 o más personas"}
COLLECTIVE = "Establecimiento colectivo"  # personas que no viven en un hogar (59552)
UNDER_65, OVER_65 = "Menos de 65 años", "65 años o más"
# Hogares de una persona de la 59535, por estructura del hogar: sexo y grupo de edad de quien vive sola.
LIVING_ALONE = {
    UNDER_65: {"Hogar con una mujer sola menor de 65 años": "Mujer", "Hogar con un hombre solo menor de 65 años": "Hombre"},
    OVER_65: {"Hogar con una mujer sola de 65 años o más": "Mujer", "Hogar con un hombre solo de 65 años o más": "Hombre"},
}
SAMPLE, NOTE_TABLE = "censo21_personas", "censo2021_miembros"  # `tabla` de los microdatos y de la nota de prensa
CENSUS_PROFILE = ("Perfil de los microdatos del Censo 2021 (ine_censo21_personas, descarga del 2026-10-16): control del "
                  "lector, no de otra fuente")
COLLECTIVE_PROFILE = "Perfil de la tabla 59552 (descarga del 2026-10-16): control del lector, no de otra fuente"


def _census_sum(data: pd.DataFrame, table: str, ages: range | None = None, **where: str) -> float:
    """Suma de las filas de D08 de una tabla (columna `tabla`) con esos valores; `ages`, solo esas edades simples."""
    mask = data["tabla"].eq(table)
    for column, value in where.items():
        mask &= data[column].eq(value)
    if ages is not None:
        mask &= data["edad"].isin([CENSUS_AGES[str(age)] for age in ages])
    return float(data.loc[mask, "valor"].sum())


def _sample_ratio(size: str = "") -> Callable[[pd.DataFrame], float]:
    """Personas de la muestra por 10 entre las del censo completo (nota de prensa), en un tamaño de hogar o en todos."""
    def compute(data: pd.DataFrame) -> float:
        sizes = [size] if size else list(CENSUS_SIZES.values())
        sample = sum(_census_sum(data, SAMPLE, tamano_hogar=name) for name in sizes)
        return sample / sum(_census_sum(data, NOTE_TABLE, tamano_hogar=name) for name in sizes)
    return compute


def _alone_ratio(sex: str, group: str) -> Callable[[pd.DataFrame], float]:
    """Personas solas de un sexo y grupo de edad: muestra por 10 entre los hogares de una persona de la 59535."""
    ages = range(65) if group == UNDER_65 else range(65, 101)
    return lambda d: (_census_sum(d, SAMPLE, ages, sexo=sex, tamano_hogar="1 persona")
                      / _census_sum(d, "59535", sexo=sex, edad=group))


def _occupancy(period: str) -> Callable[[pd.DataFrame], float]:
    """Plazas ocupadas entre plazas existentes en España (%)."""
    return lambda d: 100 * _cell(d, indicador=OCCUPIED, periodo=period) / _cell(d, indicador=PLACES, periodo=period)


def _change(period: str, before: str, **where: str) -> Callable[[pd.DataFrame], float]:
    """Variación (%) de una cifra de España entre dos periodos."""
    return lambda d: 100 * (_cell(d, **where, periodo=period) / _cell(d, **where, periodo=before) - 1)

INE_SERIES: tuple[Series, ...] = (
    Series(
        "P01",
        "Índice de Precios de Vivienda (IPV), base 2025",
        (Table(
            "ine_79563",
            keep={"Índices y tasas": ("Índice", "Variación anual", "Variación trimestral")},
            rename={"General, vivienda nueva y de segunda mano": "tipo_vivienda", "Índices y tasas": "medida"},
        ),),
        columns=("tipo_vivienda", "medida"),
        unit={"Índice": "Índice, base 2025 = 100", "*": RATE},
        unit_column="medida",
        notes=("Mide precios de compraventa. Sin la 'variación en lo que va de año' de la tabla.",),
        controls=tuple(
            Control({**ES, "tipo_vivienda": "General", "medida": "Índice", "periodo": period}, value, CATALOG)
            for period, value in (("2026T2", "111,095"), ("2026T1", "107,458"), ("2025T2", "99,043"))
        ),
    ),
    Series(
        "P02",
        "IPV, medias anuales, base 2025",
        (Table(
            "ine_79540",
            rename={"General, vivienda nueva y de segunda mano": "tipo_vivienda", "Índices y tasas": "medida"},
        ),),
        columns=("tipo_vivienda", "medida"),
        unit={"Media anual": "Índice, base 2025 = 100", "*": RATE},
        unit_column="medida",
        controls=tuple(
            Control({**ES, "tipo_vivienda": "General", "medida": "Media anual", "periodo": period}, value, CATALOG)
            for period, value in (("2025", "100"), ("2024", "88,749"), ("2007", "83,155"))
        ),
    ),
    Series(
        "P09",
        "IPC general, base 2025",
        (
            *(
                Table(
                    key,
                    keep={"Grupos ECOICOP ver.2": ("Índice general",),
                          "Tipo de dato": ("Índice", "Variación anual", "Variación mensual")},
                    rename={"Tipo de dato": "medida"},
                )
                for key in ("ine_76125", "ine_76136")
            ),
            Table(
                "ine_76134",
                keep={"General y Grupos ECOICOP ver.2": ("Índice general",),
                      "Tipo de dato": ("Variación anual", "Variación mensual")},
                rename={"Tipo de dato": "medida"},
            ),
        ),
        columns=("medida",),
        unit={"Índice": "Índice, base 2025 = 100",
              "Índice enlazado": "Índice, base 2025 = 100 (antes de 2002, elaboración propia con las tasas anuales "
                                 "de la tabla 76134)",
              "*": RATE},
        unit_column="medida",
        notes=("Deflactor de los precios reales (`PLAN-APP.md`, regla 5). Nacional (76125) y por comunidad "
               "autónoma (76136); las filas nacionales de la 76136 repiten las de la 76125.",
               "La tabla puede traer las tasas del mes siguiente al último índice (el dato adelantado del IPC, sin "
               "verificar): la serie acaba en el último índice y esas filas quedan fuera.",
               "La tabla 76134 da las tasas nacionales desde 1961: alarga las tasas antes de 2002 y repite las "
               "posteriores, que se comparan con la 76125.",
               "\"Índice enlazado\" (nacional): desde 2002M01, el índice oficial; antes, elaboración propia con las "
               "tasas anuales de la 76134, I(t − 12) = I(t) / (1 + tasa anual(t) / 100). Sirve para el valor tasado "
               "real de 1995 a 2001 (SIT-04). Las comprobaciones dan el error del método: el índice oficial rehecho "
               "igual desde sus últimos doce meses."),
        align_to="Índice",
        controls=(
            *(Control({**ES, "medida": "Índice", "periodo": period}, value, CATALOG)
              for period, value in (("2026M08", "104,638"), ("2002M01", "58,717"))),
            Control({**ES, "medida": "Índice enlazado", "periodo": "2002M01"}, "58,717", CATALOG),
            Control({**ES, "medida": "Variación mensual", "periodo": "2026M08"}, "0,7",
                    "Perfil ine_76134 (descarga del 2026-10-12). Queda la fila de la 76125, que coincide en todas "
                    "las filas repetidas: control del lector, no de otra fuente"),
        ),
    ),
    Series(
        "A01",
        "Índice de Precios de Vivienda en Alquiler (IPVA), base 2015. Nacional y CCAA",
        _ipva(("ine_59056", "ine_59057", "ine_59004")),
        columns=("desglose", "categoria", "medida"),
        unit=IPVA_UNIT,
        unit_column="medida",
        experimental=True,
        notes=(IPVA_NOTE, "Navarra y País Vasco no tienen dato (régimen foral)."),
        controls=tuple(
            Control({**ES, "desglose": "Tipo de edificación", "categoria": "Total", "medida": "Índice",
                     "periodo": period}, value, CATALOG)
            for period, value in (("2024", "122,92"), ("2015", "100"), ("2011", "104,761"))
        ),
    ),
    Series(
        "A02",
        "IPVA por provincias, base 2015",
        _ipva(("ine_59058", "ine_59059", "ine_59005")),
        columns=("desglose", "categoria", "medida"),
        unit=IPVA_UNIT,
        unit_column="medida",
        experimental=True,
        notes=(IPVA_NOTE, "Sin las provincias de Navarra y País Vasco (régimen foral)."),
        controls=(Control({**ES, "desglose": "Tipo de edificación", "categoria": "Total", "medida": "Índice",
                           "periodo": "2024"}, "122,92", CATALOG),),
    ),
    Series(
        "A03",
        "IPVA por municipios de más de 10.000 habitantes y por distritos, base 2015",
        (
            Table("ine_59060", keep={"Tipo de dato": ("Índice",)}, drop_uncoded=True),
            Table("ine_59061", keep={"Tipo de dato": ("Índice",)}, drop_uncoded=True),
        ),
        unit="Índice, base 2015 = 100",
        experimental=True,
        notes=(IPVA_NOTE, "Solo el índice: la variación se calcula desde él.",
               "Sin las filas de territorios sin código de municipio (por ejemplo, 'Resto Cantabria'): la lista va "
               "en las comprobaciones."),
        controls=(Control({**ES, "periodo": "2024"}, "122,92", CATALOG),),
    ),
    Series(
        "A05",
        "IPC del alquiler de la vivienda principal (clase 04.1.1), base 2025",
        (Table(
            "ine_76127",
            keep={"Clases ECOICOP ver.2": ("04.1.1 Alquiler de vivienda principal",),
                  "Tipo de dato": ("Índice", "Variación anual", "Variación mensual")},
            rename={"Tipo de dato": "medida"},
        ),),
        columns=("medida",),
        unit={"Índice": "Índice, base 2025 = 100", "*": RATE},
        unit_column="medida",
        notes=("Mide el alquiler que pagan todos los inquilinos, no solo los contratos nuevos.",),
        controls=(Control({**ES, "medida": "Variación anual", "periodo": "2026M08"}, "2,60",
                          "Banco de España, tabla 1.5, SI_1_5.13 (dato del INE): 2.60 en AGO 2026"),),
    ),
    Series(
        "A06",
        "Índice de Referencia de Arrendamientos de Vivienda (IRAV): variación anual",
        (Table("ine_72975"),),
        unit=RATE,
        notes=("Índice de actualización de contratos, no un precio de mercado.",),
        controls=tuple(
            Control({**ES, "periodo": period}, value, CATALOG)
            for period, value in (("2026M08", "2,47"), ("2024M11", "2,20"))
        ),
    ),
    Series(
        "F01",
        "Compraventas de viviendas registradas, por régimen y estado",
        (
            Table("ine_6150", levels=("nacional", "ccaa"), rename={"Régimen y estado": "regimen_estado"}),
            Table("ine_6155", rename={"Régimen y estado": "regimen_estado"}),
        ),
        columns=("regimen_estado",),
        unit="Compraventas de viviendas",
        non_negative=True,
        notes=("Mensual (6150) para España y las CCAA; anual (6155) también por provincias.",),
        controls=(
            Control({**ES, "regimen_estado": "Viviendas: Total", "periodo": "2026M07"}, "61.417", CATALOG),
            *(Control({**ES, "regimen_estado": "Viviendas: Total", "periodo": period}, value, CATALOG)
              for period, value in (("2025", "711.543"), ("2024", "640.401"), ("2007", "775.300"))),
        ),
    ),
    Series(
        "F04",
        "Hipotecas constituidas: número e importe. Total de fincas y viviendas",
        (Table(
            "ine_13896",
            keep={"Naturaleza de la finca": ("Total fincas", "Viviendas")},
            rename={"Naturaleza de la finca": "naturaleza", "Número e importe": "medida"},
        ),),
        columns=("naturaleza", "medida"),
        unit={"Número de hipotecas": "Hipotecas", "Importe de hipotecas": "Miles de euros"},
        non_negative=True,
        unit_column="medida",
        notes=("Nacional y CCAA (13896). La tabla provincial 3200 no se trata: ningún gráfico la usa.",),
        controls=(
            Control({**ES, "naturaleza": "Total fincas", "medida": "Número de hipotecas", "periodo": "2026M07"},
                    "56.595", CATALOG),
            Control({**ES, "naturaleza": "Viviendas", "medida": "Número de hipotecas", "periodo": "2026M07"},
                    "43.372", "Nota de prensa del INE, hipotecas de julio de 2026"),
            Control({}, "180.785", "Nota de prensa del INE, hipotecas de julio de 2026 (importe medio)",
                    compute=_mortgage_mean,
                    label="Importe medio de las hipotecas sobre viviendas, 2026M07 (importe en miles de euros)"),
        ),
    ),
    Series(
        "F05",
        "Hipotecas: tipo de interés medio al inicio, reparto entre fijo y variable y plazo medio",
        (
            Table("ine_24457", rename={"Tipo de interés": "tipo_interes", "Naturaleza de la finca": "naturaleza"},
                  add={"medida": "Tipo de interés medio al inicio"}),
            Table("ine_24456", rename={"Tipo de interés": "tipo_interes", "Naturaleza de la finca": "naturaleza"},
                  add={"medida": "Porcentaje de hipotecas"}),
            Table("ine_24458", rename={"Naturaleza de la finca": "naturaleza"},
                  add={"medida": "Plazo medio", "tipo_interes": "Total"}),
        ),
        columns=("medida", "tipo_interes", "naturaleza"),
        unit={"Tipo de interés medio al inicio": RATE, "Porcentaje de hipotecas": "% del número de hipotecas",
              "Plazo medio": "Años"},
        unit_column="medida",
        controls=(
            *(Control({**ES, "medida": "Tipo de interés medio al inicio", "tipo_interes": "Total",
                       "naturaleza": "Total fincas", "periodo": period}, value, CATALOG)
              for period, value in (("2026M07", "3,31"), ("2009M01", "5,36"))),
            Control({**ES, "medida": "Tipo de interés medio al inicio", "tipo_interes": "Total",
                     "naturaleza": "Viviendas", "periodo": "2026M07"}, "3,01",
                    "Nota de prensa del INE, hipotecas de julio de 2026"),
            Control({**ES, "medida": "Porcentaje de hipotecas", "tipo_interes": "Fijo",
                     "naturaleza": "Viviendas", "periodo": "2026M07"}, "62,3",
                    "Nota de prensa del INE, hipotecas de julio de 2026"),
            Control({**ES, "medida": "Plazo medio", "naturaleza": "Viviendas", "periodo": "2026M07"}, "26",
                    "Nota de prensa del INE, hipotecas de julio de 2026"),
        ),
    ),
    Series(
        "F10",
        "Viviendas transmitidas por título de adquisición: compraventa, donación, herencia, permuta y otros",
        (
            Table("ine_6149", levels=("nacional", "ccaa"), rename={"Título de adquisición": "titulo"}),
            Table("ine_6154", rename={"Título de adquisición": "titulo"}),
        ),
        columns=("titulo",),
        unit="Viviendas transmitidas",
        non_negative=True,
        notes=("Mensual (6149) para España y las CCAA; anual (6154) también por provincias.",
               "Transmisiones inscritas en los registros de la propiedad en el periodo, por el título por el que se "
               "adquiere la vivienda. \"Compraventa\" es la serie F01.",
               "Una herencia inscrita no es un hogar que se disuelve: incluye la vivienda que hereda el cónyuge que "
               "sigue viviendo en ella, las segundas residencias y las herencias que se inscriben años después. "
               "PRO-10 la usa como referencia, no como medida."),
        controls=(
            Control({**ES, "titulo": "Compraventa", "periodo": "2026M07"}, "61.417", ETDP_NOTE),
            Control({**ES, "titulo": "Compraventa", "periodo": "2025"}, "711.543", f"{CATALOG} (F01, tabla 6155)"),
            *(Control({**ES, "titulo": title, "periodo": period}, value, INE_API_6154)
              for title, period, value in (("Viviendas: Total", "2025", "1.129.253"), ("Herencia", "2025", "208.455"),
                                           ("Herencia", "2024", "201.612"), ("Donación", "2025", "24.500"))),
        ),
    ),
    Series(
        "O07",
        "Viviendas según intensidad de uso: totales, vacías y de uso esporádico (Censo 2021)",
        (Table(
            "ine_59531",
            keep={"Consumo eléctrico": ("Viviendas totales", "Viviendas vacías", "Viviendas de uso esporádico")},
            levels=("nacional", "ccaa", "provincia"),
            rename={"Consumo eléctrico": "categoria"},
            period="2021",
        ),),
        columns=("categoria",),
        unit="Viviendas",
        non_negative=True,
        notes=("Censo de 2021. La tabla no trae columna de periodo. Sin los municipios.",
               "Vacía no significa disponible."),
        controls=tuple(
            Control({**ES, "categoria": category}, value, CATALOG)
            for category, value in (("Viviendas totales", "26.623.708"), ("Viviendas vacías", "3.828.307"),
                                    ("Viviendas de uso esporádico", "2.517.628"))
        ),
    ),
    Series(
        "O08",
        "Viviendas turísticas: número, plazas y porcentaje sobre las viviendas",
        (
            Table("ine_39364", rename={"Viviendas y plazas": "medida"}),
            Table("ine_39365", add={"medida": "Porcentaje de viviendas turísticas"}),
        ),
        columns=("medida",),
        unit={"Viviendas turísticas": "Viviendas", "Plazas": "Plazas",
              "Plazas por vivienda turística": "Plazas por vivienda", "Porcentaje de viviendas turísticas": RATE},
        non_negative=True,
        unit_column="medida",
        experimental=True,
        notes=("Dos datos al año. En 2024 la referencia pasó de febrero y agosto a mayo y noviembre.",
               "Cuenta viviendas anunciadas. Sin los municipios (tablas 39363 y 39366)."),
        controls=tuple(
            Control({**ES, "medida": "Viviendas turísticas", "periodo": period}, value, CATALOG)
            for period, value in (("2026M05", "341.001"), ("2024M08", "403.267"), ("2020M08", "321.496"))
        ),
    ),
    Series(
        "D01",
        "Hogares por tamaño y tamaño medio del hogar (Estadística Continua de Población)",
        (
            Table("ine_60135", rename={"Tamaño del hogar": "tamano_hogar"}),
            Table("ine_60131", rename={"Tamaño del hogar": "tamano_hogar"}),
            Table("ine_60133", rename={"Tamaño del hogar": "tamano_hogar"}),
            Table("ine_60136", add={"tamano_hogar": "Tamaño medio"}),
            Table("ine_60132", add={"tamano_hogar": "Tamaño medio"}),
            Table("ine_60134", add={"tamano_hogar": "Tamaño medio"}),
        ),
        columns=("tamano_hogar",),
        unit=HOUSEHOLDS,
        non_negative=True,
        unit_column="tamano_hogar",
        notes=("Hogares el día 1 de cada trimestre.",),
        # El INE revisó las cuatro últimas entre las descargas del 2026-11-03 y el 2026-11-30, al publicar el 1 de
        # octubre de 2026: daban 19.521.046, 19.636.275, 19.762.059 y 19.874.860 (T14c).
        controls=tuple(
            Control({**ES, "tamano_hogar": "Total", "periodo": period}, value, CATALOG)
            for period, value in (("2021-01-01", "18.539.223"), ("2025-01-01", "19.520.751"),
                                  ("2025-07-01", "19.639.045"), ("2026-01-01", "19.761.683"),
                                  ("2026-07-01", "19.884.367"))
        ),
    ),
    Series(
        "D02",
        "Hogares por número de personas (Encuesta de Población Activa)",
        (Table("ine_65269", keep={"Número de activos en el hogar": ("Total",)},
               rename={"Número de personas en el hogar": "personas_hogar"}),),
        columns=("personas_hogar",),
        unit="Miles de hogares",
        non_negative=True,
        notes=("Media del trimestre. No se une con D01 sin un enlace explícito.",),
        controls=tuple(
            Control({**ES, "personas_hogar": "Total", "periodo": period}, value, CATALOG)
            for period, value in (("2026T2", "19.998,0"), ("2002T1", "14.333,6"))
        ),
    ),
    Series(
        "D03",
        "Población residente",
        (
            Table("ine_56934", keep={"Edad simple": ("Todas las edades",)}, rename={"Sexo": "sexo"}),
            Table("ine_59583", keep={"Edad simple": ("Todas las edades",)}, rename={"Sexo": "sexo"}),
            Table("ine_56945", keep={"Edad simple": ("Todas las edades",), "Sexo": ("Total",)},
                  levels=("provincia",), rename={"Sexo": "sexo"}),
        ),
        columns=("sexo",),
        unit="Personas",
        non_negative=True,
        notes=("56934 y 56945: cifras definitivas; 59583: provisionales (columna `tabla`).",
               "Trimestral desde 2021 y semestral antes. Provincias: solo el total de los dos sexos."),
        controls=(
            Control({**ES, "sexo": "Total", "periodo": "2025-01-01"}, "49.128.297", CATALOG),
            # Provisional: el INE la revisó entre las descargas del 2026-11-03 y el 2026-11-30; daba 49.801.559 (T14c).
            Control({**ES, "sexo": "Total", "periodo": "2026-07-01"}, "49.805.419", CATALOG),
        ),
    ),
    Series(
        "D04",
        "Población por nacionalidad y país de nacimiento",
        tuple(Table(key, rename={"Sexo": "sexo", "Nacionalidad": "nacionalidad", "País de nacimiento": "pais_nacimiento"})
              for key in ("ine_79276", "ine_79273")),
        columns=("sexo", "nacionalidad", "pais_nacimiento"),
        unit="Personas",
        non_negative=True,
        notes=("79276: cifras definitivas; 79273: provisionales (columna `tabla`).",),
        controls=tuple(
            Control({**ES, "sexo": "Total", "nacionalidad": "Total", "pais_nacimiento": "Total", "periodo": period},
                    value, CATALOG)
            for period, value in (("2025-01-01", "49.128.297"), ("2002-01-01", "41.035.271"))
        ),
    ),
    Series(
        "D05",
        "Saldo migratorio por nacionalidad (Estadística de Migraciones y Cambios de Residencia)",
        (Table("ine_69758", rename={"Nacionalidad": "nacionalidad", "Sexo": "sexo", "Tipo de saldo": "tipo_saldo"}),),
        columns=("nacionalidad", "sexo", "tipo_saldo"),
        unit="Personas",
        notes=("Para España, el saldo interior es cero: el saldo total es el saldo exterior.",),
        controls=(
            *(Control({**ES, "nacionalidad": "Total", "sexo": "Ambos sexos", "tipo_saldo": "Saldo total",
                       "periodo": period}, value, CATALOG)
              for period, value in (("2021", "191.094"), ("2022", "727.005"), ("2023", "642.296"),
                                    ("2024", "626.268"))),
            Control({**ES, "nacionalidad": "Total", "sexo": "Ambos sexos", "tipo_saldo": "Saldo exterior",
                     "periodo": "2024"}, "626.268", f"{CATALOG}: saldo total de 2024, igual al exterior en España"),
        ),
    ),
    Series(
        "D09",
        "Nacimientos desde 1941: mensuales y, desde 1975, anuales por sexo",
        (
            Table("ine_6526", levels=("nacional",), add={"sexo": "Total"}),
            Table("ine_6524", levels=("nacional",), add={"sexo": "Total"}),
            Table("ine_6506", levels=("nacional",), rename={"Sexo": "sexo"}),
        ),
        columns=("sexo",),
        unit="Nacimientos",
        non_negative=True,
        notes=("Solo España. 1941-1974: nacimientos por lugar de inscripción, solo mensuales (tabla 6526): el año es "
               "la suma de sus doce meses. Desde 1975: por residencia de la madre, mensuales (6524) y anuales por "
               "sexo (6506).",
               "En 1975 cambia el criterio (inscripción hasta 1974, residencia de la madre desde 1975): en España casi "
               "no cambia el total, que solo pierde los nacimientos de madres residentes en el extranjero inscritos "
               "aquí (inferido de las definiciones de las tablas).",
               "Marca las generaciones del baby boom en PRO-10: el INE habla de \"un aumento sustancial de los "
               "nacimientos\" \"entre mediados de los años 50 y 1975\" (exposición \"Los años del baby boom "
               "español\", https://www.ine.es/expo_anuarios/1945-1975.html)."),
        controls=(
            *(Control({**ES, "sexo": "Total", "periodo": year}, value, MNP_NOTE)
              for year, value in (("2024", "318.005"), ("2020", "341.315"), ("2014", "427.595"))),
            Control({**ES, "sexo": "Total", "periodo": "1964M07"}, "61.720", INE_API_6526),
            Control({}, "694.625", INE_API_6526, label="Nacimientos de 1964: suma de los doce meses (6526)",
                    compute=_months_sum("1964")),
            Control({}, "318.005", MNP_NOTE, label="Nacimientos de 2024: suma de los doce meses (6524)",
                    compute=_months_sum("2024")),
            Control({}, "1", BOOM_DECISION,
                    label="Generaciones del baby boom de PRO-10: 1958-1977, los años seguidos con más de 650.000 "
                          "nacimientos alrededor del máximo (1 sí, 0 no)",
                    compute=lambda d: float(_baby_boom(d) == BABY_BOOM)),
        ),
    ),
    Series(
        "R02",
        "Renta disponible bruta de los hogares e ISFLSH",
        (Table("ine_62275", keep={"Saldos contables": ("Renta disponible bruta / Renta disponible nacional bruta",)},
               rename={"Tipo de dato": "ajuste", "Niveles y tasas": "medida"}),),
        columns=("ajuste", "medida"),
        unit={"Dato base": "Millones de euros", "*": RATE},
        unit_column="medida",
        notes=("Incluye las instituciones sin fines de lucro al servicio de los hogares (ISFLSH).",
               "El INE revisó 2026T1 al publicar 2026T2 (30-09-2026): de 254.710 (catálogo y BOL57 p. 51) a 253.293 "
               "millones de euros."),
        controls=(
            Control({**ES, "ajuste": "Datos no ajustados de estacionalidad y calendario", "medida": "Dato base",
                     "periodo": "2026T1"}, "253.293",
                    "INE, tabla 62275 del 30-09-2026: control del lector, de la misma tabla. Antes de la revisión, "
                    "254.710 (DATASETS.md, BOL57 p. 51)"),
            Control({**ES, "ajuste": "Datos no ajustados de estacionalidad y calendario", "medida": "Dato base",
                     "periodo": "1999T1"}, "89.188", CATALOG),
        ),
    ),
    Series(
        "R03",
        "Renta neta media por hogar (Encuesta de Condiciones de Vida)",
        (Table("ine_9949", rename={"Renta anual neta media por hogar": "indicador"}),),
        columns=("indicador",),
        unit="Euros",
        non_negative=True,
        notes=("El año es el de la encuesta: la renta es la del año anterior.",),
        controls=tuple(
            Control({**ES, "indicador": "Renta neta media por hogar", "periodo": period}, value, CATALOG)
            for period, value in (("2025", "38.994"), ("2008", "28.787"))
        ),
    ),
    Series(
        "R04",
        "Renta media por persona y por hogar (Atlas de Distribución de Renta de los Hogares)",
        (Table("ine_53689", levels=("nacional", "ccaa", "provincia"),
               rename={"Indicadores de renta media": "indicador"}),),
        columns=("indicador",),
        unit="Euros",
        experimental=True,
        notes=("Sin las islas. El dato nacional de 2015 a 2020 está vacío en la tabla.",),
        controls=(Control({**ES, "indicador": "Renta neta media por persona", "periodo": "2023"}, "15.036", CATALOG),),
    ),
    Series(
        "R05",
        "Ganancia media anual por trabajador (Encuesta Anual de Estructura Salarial)",
        (Table("ine_28192", rename={"Sectores de actividad": "sector", "Sexo": "sexo"}),),
        columns=("sector", "sexo"),
        unit="Euros por trabajador",
        non_negative=True,
        notes=("Sin Ceuta ni Melilla.",
               "La tabla 28192 trae valores negativos en celdas pequeñas (por ejemplo, Andalucía, Construcción, "
               "Mujeres). Un salario no puede ser negativo: sin verificar qué marca el signo. La app no los usa "
               "hasta aclararlo."),
        controls=tuple(
            Control({**ES, "sector": "Todos los sectores", "sexo": "Ambos sexos", "periodo": period}, value, CATALOG)
            for period, value in (("2024", "29.540,26"), ("2008", "21.883,42"))
        ),
    ),
    Series(
        "R06",
        "Régimen de tenencia de la vivienda principal (% de hogares)",
        (
            Table("ine_9994", rename={"Sexo de la persona de referencia": "sexo",
                                      "Edad de la persona de referencia": "edad",
                                      "Régimen de tenencia de la vivienda principal": "regimen"}),
            Table("ine_9997", rename={"Régimen de tenencia de la vivienda principal": "regimen"},
                  add={"sexo": "Ambos sexos", "edad": "Total"}),
        ),
        columns=("sexo", "edad", "regimen"),
        unit="% de hogares",
        notes=("Mide hogares: las tablas se titulan 'Hogares por régimen de tenencia de la vivienda y edad y sexo "
               "de la persona de referencia' (9994) y '... y comunidades autónomas' (9997). Título consultado en "
               "https://www.ine.es/jaxiT3/Tabla.htm?t=9994 el 2026-10-12.",
               "Sexo y edad son los de la persona de referencia del hogar."),
        controls=tuple(
            Control({**ES, "sexo": "Ambos sexos", "edad": "Total", "regimen": "Propiedad", "periodo": period},
                    value, CATALOG)
            for period, value in (("2025", "73,3"), ("2004", "79,5"))
        ),
    ),
    Series(
        "R10",
        "Viviendas principales por tamaño del hogar y superficie útil (Censo 2021)",
        tuple(Table(key, rename={"Tamaño del hogar": "tamano_hogar", "Superficia de la vivienda": "superficie"},
                    period="2021") for key in ("ine_59519", "ine_59524")),
        columns=("tamano_hogar", "superficie"),
        unit="Viviendas principales",
        non_negative=True,
        notes=("Censo de 2021 (1 de enero de 2021). La tabla no trae columna de periodo.",
               "Viviendas principales convencionales, una por hogar: no cuenta los 2.607 alojamientos (R11).",
               "Superficie útil en tramos (\"Superficia de la vivienda\" en el fichero del INE). \"No consta\": "
               "viviendas sin la superficie en el censo.",
               "España sale de la tabla 59519; las comunidades y las provincias, de la 59524, que trae unas y otras en "
               "una misma columna. Su total de España se compara con el de la 59519 (comprobaciones)."),
        controls=(
            *(Control({**ES, "tamano_hogar": "Total (tamaño del hogar)", "superficie": surface}, value,
                      f"{CATALOG} (tabla 59519)")
              for surface, value in (("Total (superficie útil)", "18.536.616"), ("Menos de 30m2", "167.134"),
                                     ("No consta", "188.139"))),
            *(Control({}, "18.536.616", f"{CATALOG}: total de España", label=label,
                      compute=_level_sum(level, tamano_hogar="Total (tamaño del hogar)",
                                         superficie="Total (superficie útil)"))
              for level, label in (("provincia", "Viviendas principales: suma de las provincias (tabla 59524)"),
                                   ("ccaa", "Viviendas principales: suma de las comunidades (tabla 59524)"))),
        ),
    ),
    Series(
        "R11",
        "Viviendas familiares por tipo, convencionales y alojamientos (chabolas, caravanas y similares), por tamaño "
        "del municipio, y personas que viven en ellas (Censo 2021)",
        (
            Table("ine_59515", rename={"Tipo de vivienda": "tipo_vivienda", "Tamaño del municipio": "tamano_municipio"},
                  add={"medida": "Viviendas"}, period="2021"),
            Table("notaine_censo2021", add={"tamano_municipio": ALL_SIZES, "medida": "Personas residentes"},
                  name="nota de prensa del Censo 2021 (p. 2), cifras transcritas"),
        ),
        columns=("tipo_vivienda", "tamano_municipio", "medida"),
        unit={"Viviendas": "Viviendas", "Personas residentes": "Personas"},
        unit_column="medida",
        non_negative=True,
        notes=("Censo de 2021 (1 de enero de 2021). La tabla 59515 no trae columna de periodo.",
               "Alojamientos: \"chabolas, caravanas…\" (nota de prensa, p. 1). Cada uno con población es un hogar: "
               "cuentan entre las viviendas principales (1.1 = 1.11 + 1.12).",
               "Personas residentes: transcritas de la tabla de la p. 2 de la nota de prensa del Censo 2021 "
               "(30/06/2023, https://www.ine.es/prensa/censo_2021_jun.pdf), solo para España y sin tamaño del "
               "municipio.",
               "No hay una estadística oficial periódica del chabolismo: el censo cuenta los alojamientos donde vive "
               "alguien (DECISIONS.md, T03c)."),
        controls=(
            Control({**ES, "tipo_vivienda": SHELTERS, "tamano_municipio": ALL_SIZES, "medida": "Viviendas"}, "2.607",
                    f"{CATALOG}; {CENSUS_NOTE}, p. 1 y 2"),
            Control({**ES, "tipo_vivienda": CONVENTIONAL, "tamano_municipio": ALL_SIZES, "medida": "Viviendas"},
                    "18.536.616", f"{CENSUS_NOTE}, p. 2"),
            Control({**ES, "tipo_vivienda": "1.1 Total viviendas principales (1.11+1.12)",
                     "tamano_municipio": ALL_SIZES, "medida": "Viviendas"}, "18.539.223",
                    f"{CENSUS_NOTE}, p. 2: hogares familiares"),
            *(Control({**ES, "tipo_vivienda": SHELTERS, "tamano_municipio": size, "medida": "Viviendas"}, value,
                      CATALOG)
              for size, value in (("De 50.001 a 100.000", "768"), ("Más de 500.000", "115"))),
            Control({}, "2.607", f"{CENSUS_NOTE}, p. 1", label="Alojamientos: suma de los tamaños de municipio",
                    compute=lambda d: float(d.loc[d["tipo_vivienda"].eq(SHELTERS) & d["medida"].eq("Viviendas")
                                                  & d["tamano_municipio"].ne(ALL_SIZES), "valor"].sum())),
            Control({**ES, "tipo_vivienda": SHELTERS, "tamano_municipio": ALL_SIZES, "medida": "Personas residentes"},
                    "7.199", f"{CATALOG}; {CENSUS_NOTE}, p. 2"),
            Control({}, "47.066.972", f"{CENSUS_NOTE}, p. 2: personas residentes en hogares familiares",
                    label="Personas en viviendas principales convencionales y en alojamientos",
                    compute=lambda d: sum(_cell(d, tipo_vivienda=kind, medida="Personas residentes")
                                          for kind in (CONVENTIONAL, SHELTERS))),
        ),
    ),
    Series(
        "R12",
        "Personas sin hogar atendidas en centros, por sexo, comunidad y lugar de pernoctación",
        (
            Table("ine_54070", rename={"Sexo": "sexo", "Lugar de pernoctación": "lugar_pernoctacion"}, period="2022"),
            Table("ine_54265", rename={"Sexo": "sexo"}, add={"lugar_pernoctacion": "Total"}, period="2022"),
            Table("notaine_epsh2022", add={"sexo": "Ambos sexos", "lugar_pernoctacion": "Total"},
                  name="nota de prensa de la Encuesta a las personas sin hogar 2022 (p. 12), cifra de 2012 transcrita"),
        ),
        columns=("sexo", "lugar_pernoctacion"),
        unit="Personas",
        non_negative=True,
        notes=("Encuesta a las personas sin hogar (EPSH) de 2022. Las tablas no traen columna de periodo.",
               "Ámbito (nota de prensa, p. 1): \"personas sin hogar de 18 o más años que han sido usuarias de los "
               "centros asistenciales de alojamiento y/o restauración ubicados en municipios de más de 20.000 "
               "habitantes\". No cuenta a quien no usa esos centros (inferido del ámbito).",
               "2012: total de la edición anterior, transcrito de la tabla de la p. 12 de la nota de prensa de 2022 "
               "(19/10/2022, https://www.ine.es/prensa/epsh_2022.pdf), que compara las dos ediciones. Solo el total.",
               "El total de España de la 54265 se compara con el de la 54070 (comprobaciones)."),
        controls=(
            *(Control({**ES, "sexo": sex, "lugar_pernoctacion": "Total", "periodo": "2022"}, value, source)
              for sex, value, source in (("Ambos sexos", "28.552", f"{CATALOG}; {EPSH_NOTE}, p. 1"),
                                         ("Hombres", "21.900", CATALOG), ("Mujeres", "6.652", CATALOG))),
            Control({"nivel": "ccaa", "codigo": "01", "sexo": "Ambos sexos", "lugar_pernoctacion": "Total",
                     "periodo": "2022"}, "5.539", CATALOG),
            *(Control({**ES, "sexo": "Ambos sexos", "lugar_pernoctacion": place, "periodo": "2022"}, value, CATALOG)
              for place, value in (("En espacio público", "4.508"), ("Alojamientos de fortuna", "2.769"))),
            Control({}, "7.277", f"{EPSH_NOTE}, p. 1", label="Personas que durmieron en el espacio público o en "
                    "alojamientos de fortuna", compute=lambda d: sum(
                        _cell(d, sexo="Ambos sexos", lugar_pernoctacion=place, periodo="2022")
                        for place in ("En espacio público", "Alojamientos de fortuna"))),
            Control({**ES, "sexo": "Ambos sexos", "lugar_pernoctacion": "Total", "periodo": "2012"}, "22.938",
                    f"{EPSH_NOTE}, p. 12"),
            Control({}, "24,5", f"{EPSH_NOTE}, p. 1", label="Variación de 2012 a 2022 (%)",
                    compute=_change("2022", "2012", sexo="Ambos sexos", lugar_pernoctacion="Total")),
        ),
    ),
    Series(
        "R13",
        "Plazas de alojamiento para personas sin hogar: existentes y ocupadas (media diaria), por comunidad",
        (
            Table("ine_75682", rename={"Tipo de indicador": "indicador"}, period="2024"),
            Table("notaine_ecapsh", name="notas de prensa de la ECAPSH de 2020, 2022 y 2024, cifras transcritas"),
        ),
        columns=("indicador",),
        unit={OCCUPANCY: RATE, WOMEN_SHARE: "% de las plazas ocupadas", "*": "Plazas (media diaria)"},
        unit_column="indicador",
        non_negative=True,
        stale_after=(1400, "la ECAPSH es bienal y cada edición tiene su tabla: busca la de 2026 en INEbase y pon al "
                           "día el registro y `data/transcritas/r13.csv`"),
        notes=(
            "Encuesta de centros y servicios de atención a las personas sin hogar (ECAPSH), bienal. 2024 por "
            "comunidad: tabla 75682, sin columna de periodo. España de 2006 a 2022: gráfico \"Evolución de la "
            "capacidad y ocupación de la red de alojamiento\" de la nota de prensa de 2024 (26/09/2025, nota web, "
            "https://www.ine.es/dyngs/Prensa/ECAPSH2024.htm), contrastado con las notas de 2020 (p. 5) y 2022 (p. 3).",
            "Desde 2022, las plazas ocupadas son las de mayores de 18 años; la capacidad cuenta todas las plazas del "
            "centro (nota de prensa de 2022, p. 3, https://www.ine.es/prensa/ecapsh_2022.pdf).",
            "Cuenta plazas, no personas. Las plazas en centros específicos para inmigrantes fueron 21.298 de media en "
            "2024, un 100,9 % más que en 2022, y el 26,2 % de los centros atendió solo a personas inmigrantes en "
            "situación de sinhogarismo, frente al 20,0 % de 2022 (nota de prensa de 2024).",
        ),
        controls=(
            *(Control({**ES, "indicador": indicator, "periodo": "2024"}, value, f"{CATALOG}; {ECAPSH_NOTE} 2024")
              for indicator, value in ((PLACES, "39.888"), (OCCUPIED, "34.145"), (OCCUPANCY, "85,6"))),
            Control({**ES, "indicador": WOMEN_SHARE, "periodo": "2024"}, "25", f"{CATALOG} (tabla 75682)"),
            *(Control({**ES, "indicador": indicator, "periodo": "2006"}, value, f"{CATALOG}; {ECAPSH_NOTE} 2024")
              for indicator, value in ((PLACES, "13.033"), (OCCUPIED, "10.829"))),
            *(Control({**ES, "indicador": indicator, "periodo": "2022"}, value, f"{ECAPSH_NOTE} 2022, p. 3")
              for indicator, value in ((PLACES, "26.690"), (OCCUPIED, "21.684"))),
            *(Control({}, value, source, label=f"Ocupación media de {period} (%)", compute=_occupancy(period))
              for period, value, source in (("2022", "81,2", f"{ECAPSH_NOTE} 2022, p. 3"),
                                            ("2020", "86,2", f"{ECAPSH_NOTE} 2020, p. 5"),
                                            ("2018", "89,0", f"{ECAPSH_NOTE} 2020, p. 1"))),
            Control({}, "49,4", f"{ECAPSH_NOTE} 2024", label="Variación de las plazas existentes de 2022 a 2024 (%)",
                    compute=_change("2024", "2022", indicador=PLACES)),
            Control({}, "-1,3", f"{ECAPSH_NOTE} 2020, p. 1",
                    label="Variación de las plazas ocupadas de 2018 a 2020 (%)",
                    compute=_change("2020", "2018", indicador=OCCUPIED)),
        ),
    ),
    Series(
        "Y01",
        "Proyección de hogares por tamaño, 2026-2041",
        (Table("ine_54562", rename={"Tamaño del hogar": "tamano_hogar"}),),
        columns=("tamano_hogar",),
        unit=HOUSEHOLDS,
        projection=True,
        non_negative=True,
        unit_column="tamano_hogar",
        notes=("Hogares a 1 de enero de cada año.",
               "Proyección del INE: continuidad de tendencias, no es una previsión."),
        controls=tuple(
            Control({**ES, "tamano_hogar": "Total", "periodo": period}, value, CATALOG)
            for period, value in (("2041", "21.943.397"), ("2040", "21.867.217"))
        ),
    ),
    Series(
        "Y02",
        "Proyección de población por sexo y edad, 2026-2076 (España), y por sexo, 2026-2041 (CCAA)",
        (
            Table("ine_36643", rename={"Sexo": "sexo", "Edad": "edad"}),
            Table("ine_36680", keep={"Edad": (ALL_AGES,)}, rename={"Sexo": "sexo", "Edad": "edad"}),
        ),
        columns=("sexo", "edad"),
        unit="Personas",
        projection=True,
        non_negative=True,
        notes=("Población a 1 de enero de cada año. España, por edad simple (tabla 36643: de 0 a \"100 y más años\", "
               "y \"Todas las edades\"); las CCAA, solo el total de edades (36680).",
               "Proyección del INE: continuidad de tendencias, no es una previsión."),
        controls=(
            *(Control({**ES, "sexo": "Total", "edad": ALL_AGES, "periodo": period}, value, CATALOG)
              for period, value in (("2026", "49.590.099"), ("2076", "52.972.994"))),
            Control({}, "52.972.994", CATALOG, label="Población de 2076: suma de las edades",
                    compute=_ages_sum("2076", sexo="Total")),
        ),
    ),
    Series(
        "Y03",
        "Proyección de la migración exterior: inmigraciones y emigraciones, 2026-2075",
        (
            Table("ine_36649", keep={"Edad": ("Todas las edades",)}, rename={"Sexo": "sexo"},
                  add={"flujo": "Inmigraciones del extranjero"}),
            Table("ine_36651", keep={"Edad": ("Todas las edades",)}, rename={"Sexo": "sexo"},
                  add={"flujo": "Emigraciones al extranjero"}),
        ),
        columns=("flujo", "sexo"),
        unit="Personas",
        projection=True,
        non_negative=True,
        notes=("Proyección del INE: depende de sus supuestos de migración.",),
        controls=(
            *(Control({**ES, "flujo": "Inmigraciones del extranjero", "sexo": "Total", "periodo": period},
                      value, CATALOG)
              for period, value in (("2026", "1.349.419"), ("2075", "797.400"))),
            Control({**ES, "flujo": "Emigraciones al extranjero", "sexo": "Total", "periodo": "2075"}, "557.609",
                    "Perfil ine_36651 (descarga del 2026-10-12): control del lector, no de otra fuente"),
        ),
    ),
    Series(
        "Y06",
        "Proyección de defunciones por sexo, edad y generación, 2026-2075",
        (
            Table("ine_36647", rename={"Sexo": "sexo", "Edad": "edad"}, add={"generacion": ALL_GENERATIONS}),
            Table("ine_36646", rename={"Sexo": "sexo", "Generación": "generacion"}, add={"edad": ALL_AGES}),
        ),
        columns=("sexo", "edad", "generacion"),
        unit="Defunciones",
        projection=True,
        non_negative=True,
        notes=("Defunciones de residentes en España a lo largo de cada año, por edad (tabla 36647) o por generación, "
               "el año de nacimiento (36646). Una fila da la edad o la generación; la otra columna dice el total "
               "(\"Todas las edades\" o \"Total generación\").",
               "Proyección del INE: continuidad de tendencias, no es una previsión. Según su nota de prensa, las "
               "defunciones crecerían \"hasta alcanzar su valor máximo en 2064\".",
               "La generación más antigua de cada año (36646) suma también las anteriores: en 2026 se llama \"1926 y "
               "anteriores\", pero desde 2027 la etiqueta solo da el año, el del año de las defunciones menos 100 (en "
               "2058, \"1958\" da unas 50.400 defunciones y \"1959\", unas 15.600). Al sumar generaciones, como el "
               "baby boom de PRO-10, la más antigua de cada año cuenta como \"y anteriores\"."),
        controls=(
            *(Control({}, value, PROP_NOTE, label=f"Defunciones de {year}, en miles",
                      compute=_deaths_in_thousands(year))
              for year, value in (("2026", "450,8"), ("2040", "540,3"), ("2041", "547,8"), ("2063", "682,6"),
                                  ("2064", "683,3"), ("2075", "650,6"))),
            Control({}, "1", PROP_NOTE, label="2064 es el año con más defunciones (1 sí, 0 no)",
                    compute=lambda d: float(_peak_year(d) == "2064")),
            Control({}, "450,8", PROP_NOTE, label="Defunciones de 2026: suma de las edades, en miles",
                    compute=_deaths_in_thousands("2026", by="edad")),
            Control({}, "450,8", PROP_NOTE, label="Defunciones de 2026: suma de las generaciones, en miles",
                    compute=_deaths_in_thousands("2026", by="generacion")),
            Control({}, "1", Y06_TABLES,
                    label="La generación más antigua de cada año y sexo (36646) suma también las anteriores: sus "
                          "defunciones cuadran con las de 99 y más años (36647) (1 sí, 0 no)",
                    compute=_oldest_generation_is_open),
        ),
    ),
    Series(
        "D08",
        "Población por sexo, edad y tamaño del hogar, en viviendas familiares y en establecimientos colectivos (Censo "
        "2021)",
        (
            Table("ine_censo21_personas", rename={"SEXO": "sexo", "VAREDAD": "edad", "TAM_HOG": "tamano_hogar"},
                  add={"medida": "Personas"}, labels={"SEXO": CENSUS_SEX, "VAREDAD": CENSUS_AGES, "TAM_HOG": CENSUS_SIZES},
                  period="2021", name="microdatos del Censo 2021 (fichero de personas, muestra del 10 % de los hogares)"),
            Table("ine_59552", keep={"Sexo": tuple(CENSUS_SEX.values()), "Edad": tuple(CENSUS_AGES.values())},
                  rename={"Sexo": "sexo", "Edad": "edad"}, add={"medida": "Personas", "tamano_hogar": COLLECTIVE},
                  period="2021"),
            Table("ine_59535", keep={"Estructura del hogar": ("Total (estructura del hogar)",),
                                     "Tamaño del hogar": tuple(CENSUS_SIZES.values())},
                  rename={"Tamaño del hogar": "tamano_hogar"},
                  add={"medida": "Hogares", "sexo": "Ambos sexos", "edad": ALL_AGES}, period="2021"),
            *(Table("ine_59535", keep={"Estructura del hogar": tuple(structures), "Tamaño del hogar": ("1 persona",)},
                    rename={"Estructura del hogar": "sexo", "Tamaño del hogar": "tamano_hogar"},
                    labels={"Estructura del hogar": structures}, add={"medida": "Hogares", "edad": group}, period="2021")
              for group, structures in LIVING_ALONE.items()),
            Table("notaine_censo2021_miembros", add={"medida": "Personas", "sexo": "Ambos sexos", "edad": ALL_AGES},
                  name="nota de prensa del Censo 2021 (p. 2), cifras transcritas"),
        ),
        columns=("medida", "sexo", "edad", "tamano_hogar"),
        unit={"Personas": "Personas", "Hogares": "Hogares"},
        unit_column="medida",
        non_negative=True,
        notes=(
            "Censo de 2021 (1 de enero de 2021), solo España. Ninguna tabla trae columna de periodo.",
            "Personas por sexo, edad simple y tamaño del hogar (tabla censo21_personas): estimación con los microdatos "
            "del fichero de personas, que trae a todas las personas de una muestra del 10 % de los hogares y no lleva "
            "factor de elevación (diseño de registro: \"Un registro para cada una de las personas contenidas en el "
            "10% de hogares seleccionados\"). Cada persona cuenta por 10. Edades de 0 a \"100 y más años\"; "
            "tamaños de 1 a \"5 o más personas\". Una celda sin nadie en la muestra vale 0.",
            "La muestra por 10 se aparta del censo completo menos de un 0,5 % por tamaño del hogar y en las personas "
            "solas por sexo y grupo de edad (controles). Una celda de una sola edad y un solo sexo tiene más error de "
            "muestreo, sobre todo en las edades más altas.",
            "Personas en establecimientos colectivos por sexo y edad (59552, tamaño del hogar \"Establecimiento "
            "colectivo\"): todas las que viven fuera de un hogar, sin muestra.",
            "Hogares por tamaño y hogares de una persona por sexo y grupo de edad (menos de 65 años y 65 o más): "
            "tabla 59535, sin muestra.",
            "Personas por tamaño del hogar y en establecimientos colectivos de toda la población (\"Ambos sexos\", "
            "\"Todas las edades\"): transcritas de la tabla de la p. 2 de la nota de prensa del Censo 2021 "
            "(30/06/2023, https://www.ine.es/prensa/censo_2021_jun.pdf). Dan el tamaño medio de los hogares de 5 o "
            "más personas: 7.651.498 personas en 1.373.110 hogares, 5,57.",
            "Las filas por edad simple no traen totales: se suman. Sirve a PRO-10 (proporción de cada sexo y edad que "
            "vive sola, con las personas de establecimientos colectivos en el denominador) y a PRO-11 (propensión a "
            "vivir en un hogar de cada tamaño, sin ellas).",
        ),
        controls=(
            Control({}, "1,00", f"{CENSUS_NOTE}, p. 2: 47.066.972 personas en hogares familiares",
                    label="Personas en viviendas familiares: muestra por 10 entre el censo completo",
                    compute=_sample_ratio()),
            *(Control({}, "1,00", f"{CENSUS_NOTE}, p. 2", compute=_sample_ratio(size),
                      label=f"Personas en hogares de {size}: muestra por 10 entre el censo completo")
              for size in CENSUS_SIZES.values()),
            *(Control({}, "1,00", "Tabla 59535 (todos los hogares)", compute=_alone_ratio(sex, group),
                      label=f"Personas solas, {sex.lower()}, {group.lower()}: muestra por 10 entre la tabla 59535")
              for group, structures in LIVING_ALONE.items() for sex in structures.values()),
            Control({}, "23.986.720", f"{CENSUS_PROFILE}: 2.398.672 mujeres en la muestra",
                    label="Mujeres en viviendas familiares: muestra por 10",
                    compute=lambda d: _census_sum(d, SAMPLE, sexo="Mujer")),
            Control({}, "333.826", f"{CENSUS_NOTE}, p. 1 y 2",
                    label="Personas en establecimientos colectivos: suma de sexos y edades (tabla 59552)",
                    compute=lambda d: _census_sum(d, "59552")),
            *(Control({}, value, COLLECTIVE_PROFILE, compute=lambda d, sex=sex: _census_sum(d, "59552", sexo=sex),
                      label=f"{sex}: personas en establecimientos colectivos, suma de las edades (tabla 59552)")
              for sex, value in (("Hombre", "158.279"), ("Mujer", "175.547"))),
            Control({}, "18.539.223", f"{CENSUS_NOTE}, p. 2: hogares familiares",
                    label="Hogares: suma de los tamaños (tabla 59535)",
                    compute=lambda d: _census_sum(d, "59535", sexo="Ambos sexos")),
            *(Control({}, value, f"{CENSUS_NOTE}, p. 2", label=f"Hogares de {size}: personas de la nota entre {number}",
                      compute=lambda d, size=size, number=number: _census_sum(d, NOTE_TABLE, tamano_hogar=size) / number)
              for size, number, value in (("2 personas", 2, "5.203.749"), ("3 personas", 3, "3.837.982"),
                                          ("4 personas", 4, "3.123.216"))),
            Control({}, "5.001.166", f"{CENSUS_NOTE}, p. 2: hogares unipersonales",
                    label="Hogares de una persona: suma de sexos y grupos de edad (tabla 59535)",
                    compute=lambda d: _census_sum(d, "59535", tamano_hogar="1 persona") - _census_sum(
                        d, "59535", sexo="Ambos sexos", tamano_hogar="1 persona")),
            Control({}, "2.089.175", f"{CENSUS_NOTE}, p. 2", label="Hogares de una persona de 65 años o más (tabla 59535)",
                    compute=lambda d: _census_sum(d, "59535", edad=OVER_65)),
            Control({}, "70,8", f"{CENSUS_NOTE}, p. 2", label="% de mujeres en los hogares de una persona de 65 años o "
                    "más (tabla 59535)",
                    compute=lambda d: 100 * _census_sum(d, "59535", sexo="Mujer", edad=OVER_65)
                    / _census_sum(d, "59535", edad=OVER_65)),
            Control({}, "2,54", f"{CENSUS_NOTE}, p. 2: número medio de miembros por hogar",
                    label="Tamaño medio del hogar: personas de la nota de prensa entre hogares de la tabla 59535",
                    compute=lambda d: sum(_census_sum(d, NOTE_TABLE, tamano_hogar=size) for size in CENSUS_SIZES.values())
                    / _census_sum(d, "59535", sexo="Ambos sexos")),
            Control({}, "47.400.798", f"{CENSUS_NOTE}, p. 1: población",
                    label="Personas en hogares y en establecimientos colectivos (nota de prensa)",
                    compute=lambda d: _census_sum(d, NOTE_TABLE)),
        ),
    ),
)

# Tablas del registro que T05b no trata, con el motivo.
UNTREATED_INE = {
    "ine_3200": "F04 por provincias: ningún gráfico del plan la usa (la serie sale de la 13896).",
    "ine_39363": "O08 por municipios: ningún gráfico del plan la usa.",
    "ine_39366": "O08, porcentaje por municipios: ningún gráfico del plan la usa.",
    "ine_censo21_personas_diseno": "D08: diseño de registro y valores válidos de los microdatos del Censo 2021, que "
                                   "dan los nombres de sus códigos (perfil entero en data/raw/perfiles/).",
}
