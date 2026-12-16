# Datos procesados

Salida de `python -m src.data.process` en el flujo `datos.yml`. No se editan a mano.
Una tabla por serie del catálogo (`docs/DATASETS.md`). Metadatos completos: `metadatos.json`.
Columnas comunes: `tabla` (tabla de origen), `periodo`, `nivel`, `codigo` (España: `00`), `territorio`; al final, `valor`. `codigo` es único dentro de cada `nivel`: la CCAA 01 es Andalucía y la provincia 01, Araba/Álava.
Eurostat y OCDE: `nivel` es `pais` o `agregado` y `codigo` es el código de país de Eurostat (España: `ES`; Grecia: `EL`). `bandera` es el estado del dato (Eurostat: `p` provisional, `b` ruptura de serie...; OCDE: OBS_STATUS en minúscula, `e` estimado; MIVAU: `p` provisional); vacía si el dato es normal.
Cifras transcritas de los informes de la ERI (P05 y la variante (a) de F03) y de notas de prensa del INE (D08, R11, R12 y R13): `data/transcritas/`, con su cita, su enlace y su página (en los PDF). G02 da los límites de los mapas en `g02_provincias.geojson` y `g02_ccaa.geojson`.

| Serie | Título | Fichero | Filas | Periodos | Consulta | Controles | Estado |
|---|---|---|---|---|---|---|---|
| A01 | Índice de Precios de Vivienda en Alquiler (IPVA), base 2015. Nacional y CCAA | [a01.csv](a01.csv) | 5292 | anual: 2011 … 2024 | 2026-12-14 | 3 de 3 | ok |
| A02 | IPVA por provincias, base 2015 | [a02.csv](a02.csv) | 14406 | anual: 2011 … 2024 | 2026-12-14 | 1 de 1 | ok |
| A03 | IPVA por municipios de más de 10.000 habitantes y por distritos, base 2015 | [a03.csv](a03.csv) | 14886 | anual: 2011 … 2024 | 2026-12-14 | 1 de 1 | ok |
| A04 | Alquiler de vivienda declarado en el IRPF (SERPAVI): viviendas, alquiler mensual por m² y por vivienda y superficie, por comunidad autónoma y provincia | [a04.csv](a04.csv) | 18506 | anual: 2011 … 2024 | 2026-12-14 | 9 de 9 | ok |
| A05 | IPC del alquiler de la vivienda principal (clase 04.1.1), base 2025 | [a05.csv](a05.csv) | 894 | mensual: 2002M01 … 2026M10 | 2026-12-14 | 1 de 1 | ok |
| A06 | Índice de Referencia de Arrendamientos de Vivienda (IRAV): variación anual | [a06.csv](a06.csv) | 24 | mensual: 2024M11 … 2026M10 | 2026-12-14 | 2 de 2 | ok |
| A08 | Rentabilidad bruta por alquiler | [a08.csv](a08.csv) | 156 | trimestral: 1987T4 … 2026T3 | 2026-12-14 | 2 de 2 | ok |
| D01 | Hogares por tamaño y tamaño medio del hogar (Estadística Continua de Población) | [d01.csv](d01.csv) | 10368 | fecha: 2021-01-01 … 2026-10-01 | 2026-12-14 | 5 de 5 | ok |
| D02 | Hogares por número de personas (Encuesta de Población Activa) | [d02.csv](d02.csv) | 1089 | trimestral: 2002T1 … 2026T3 | 2026-12-14 | 2 de 2 | ok |
| D03 | Población residente | [d03.csv](d03.csv) | 6664 | fecha: 1971-01-01 … 2026-10-01 | 2026-12-14 | 2 de 2 | ok |
| D04 | Población por nacionalidad y país de nacimiento | [d04.csv](d04.csv) | 1674 | fecha: 2002-01-01 … 2026-10-01 | 2026-12-14 | 2 de 2 | ok |
| D05 | Saldo migratorio por nacionalidad (Estadística de Migraciones y Cambios de Residencia) | [d05.csv](d05.csv) | 3105 | anual: 2021 … 2025 | 2026-12-14 | 5 de 5 | ok |
| D06 | Edad media de emancipación | [d06.csv](d06.csv) | 50 | anual: 2000 … 2025 | 2026-12-14 | 3 de 3 | ok |
| D07 | Jóvenes que viven con sus padres (% de cada grupo de edad) | [d07.csv](d07.csv) | 339 | anual: 2004 … 2025 | 2026-12-14 | 6 de 6 | ok |
| D08 | Población por sexo, edad y tamaño del hogar, en viviendas familiares y en establecimientos colectivos (Censo 2021) | [d08.csv](d08.csv) | 1227 | anual: 2021 … 2021 | 2026-10-16, 2026-12-14 | 23 de 23 | ok |
| D09 | Nacimientos desde 1941: mensuales y, desde 1975, anuales por sexo | [d09.csv](d09.csv) | 1173 | mensual: 1941M01 … 2025M12; anual: 1975 … 2025 | 2026-12-14 | 7 de 7 | ok |
| F01 | Compraventas de viviendas registradas, por régimen y estado | [f01.csv](f01.csv) | 30540 | anual: 2007 … 2025; mensual: 2007M01 … 2026M09 | 2026-12-14 | 4 de 4 | ok |
| F02 | Transacciones inmobiliarias de vivienda ante notario: número (total, nueva y segunda mano) y valor medio | [f02.csv](f02.csv) | 25920 | trimestral: 2004T1 … 2026T2 | 2026-11-16 | 7 de 7 | ok |
| F03 | Compras de vivienda por extranjeros: transacciones ante notario según residencia y nacionalidad del comprador (MIVAU) y % de compras inscritas en el registro (Registradores) | [f03.csv](f03.csv) | 56184 | trimestral: 2007T1 … 2026T2 | 2026-10-13, 2026-11-16 | 7 de 7 | ok |
| F04 | Hipotecas constituidas: número e importe. Total de fincas y viviendas | [f04.csv](f04.csv) | 22800 | mensual: 2003M01 … 2026M09 | 2026-12-14 | 3 de 3 | ok |
| F05 | Hipotecas: tipo de interés medio al inicio, reparto entre fijo y variable y plazo medio | [f05.csv](f05.csv) | 2982 | mensual: 2009M01 … 2026M09 | 2026-12-14 | 5 de 5 | ok |
| F06 | Euríbor a 12 meses | [f06.csv](f06.csv) | 395 | mensual: 1994M01 … 2026M11 | 2026-12-14 | 3 de 3 | ok |
| F07 | Tipo de interés de los préstamos libres a hogares para adquisición de vivienda | [f07.csv](f07.csv) | 454 | mensual: 1989M01 … 2026M10 | 2026-12-14 | 1 de 1 | ok |
| F08 | Crédito a hogares para vivienda, dudosidad y relación préstamo-valor | [f08.csv](f08.csv) | 829 | trimestral: 1988T4 … 2026T3; mensual: 1995M12 … 2026M10 | 2026-12-14 | 6 de 6 | ok |
| F09 | Lanzamientos practicados (total, por ejecución hipotecaria, por la LAU y otros) y ejecuciones hipotecarias presentadas, por comunidad autónoma y provincia | [f09.csv](f09.csv) | 19992 | trimestral: 2007T1 … 2026T2 | 2026-12-14 | 25 de 25 | ok |
| F10 | Viviendas transmitidas por título de adquisición: compraventa, donación, herencia, permuta y otros | [f10.csv](f10.csv) | 36648 | anual: 2007 … 2025; mensual: 2007M01 … 2026M09 | 2026-12-14 | 6 de 6 | ok |
| G01 | Códigos y nombres de las comunidades autónomas, las provincias y los municipios | [g01.csv](g01.csv) | 8204 |  | 2026-12-14 | 8 de 8 | ok |
| G02 | Límites de las provincias y las comunidades autónomas para los mapas | [g02.csv](g02.csv) | 71 |  | 2026-12-14 | 2 de 2 | ok |
| O01 | Viviendas libres iniciadas y terminadas | [o01.csv](o01.csv) | 37005 | anual: 1991 … 2025; mensual: 2008M01 … 2026M06 | 2026-11-16, 2026-12-14 | 7 de 7 | ok |
| O02 | Vivienda protegida: calificaciones provisionales y definitivas (planes estatales y autonómicos) | [o02.csv](o02.csv) | 36930 | anual: 1991 … 2025; mensual: 2008M01 … 2026M06 | 2026-11-16, 2026-12-14 | 7 de 7 | ok |
| O03 | Viviendas terminadas totales: libres terminadas más calificaciones definitivas de vivienda protegida | [o03.csv](o03.csv) | 18465 | anual: 1991 … 2025; mensual: 2008M01 … 2026M06 | 2026-11-16, 2026-12-14 | 6 de 6 | ok |
| O04 | Viviendas con certificado de fin de obra | [o04.csv](o04.csv) | 421 | mensual: 1991M11 … 2026M06; anual: 2021 … 2025 | 2026-11-16 | 3 de 3 | ok |
| O05 | Viviendas de obra nueva con visado de dirección de obra | [o05.csv](o05.csv) | 422 | mensual: 1991M11 … 2026M07; anual: 2021 … 2025 | 2026-11-16, 2026-12-14 | 3 de 3 | ok |
| O06 | Estimación del parque de viviendas: total, principales y no principales | [o06.csv](o06.csv) | 5100 | anual: 2001 … 2025 | 2026-11-16, 2026-12-14 | 4 de 4 | ok |
| O07 | Viviendas según intensidad de uso: totales, vacías y de uso esporádico (Censo 2021) | [o07.csv](o07.csv) | 216 | anual: 2021 … 2021 | 2026-12-14 | 3 de 3 | ok |
| O08 | Viviendas turísticas: número, plazas y porcentaje sobre las viviendas | [o08.csv](o08.csv) | 3744 | mensual: 2020M08 … 2026M05 | 2026-12-14 | 3 de 3 | ok |
| O09 | Precio medio del suelo urbano (€/m²), por tamaño de municipio | [o09.csv](o09.csv) | 28654 | trimestral: 2004T1 … 2026T2 | 2026-12-14 | 1 de 1 | ok |
| O10 | Índice de costes de la construcción de edificios, base 2021 | [o10.csv](o10.csv) | 261 | mensual: 2005M01 … 2026M09 | 2026-12-14 | 1 de 1 | ok |
| O11 | Vivienda social en alquiler (% del parque de viviendas) por país, 2022 o último año disponible | [o11.csv](o11.csv) | 33 | anual: 2013 … 2023 | 2026-12-14 | 2 de 2 | ok |
| P01 | Índice de Precios de Vivienda (IPV), base 2025 | [p01.csv](p01.csv) | 13272 | trimestral: 2007T1 … 2026T3 | 2026-12-14 | 3 de 3 | ok |
| P02 | IPV, medias anuales, base 2025 | [p02.csv](p02.csv) | 2128 | anual: 2007 … 2025 | 2026-12-14 | 3 de 3 | ok |
| P03 | Valor tasado medio de la vivienda (€/m²): libre y protegida; libre por antigüedad | [p03.csv](p03.csv) | 23318 | trimestral: 1995T1 … 2026T2 | 2026-11-16, 2026-12-14 | 9 de 9 | ok |
| P04 | Valor tasado de la vivienda libre en los municipios de más de 25.000 habitantes | [p04.csv](p04.csv) | 114104 | trimestral: 2005T1 … 2026T2 | 2026-11-16 | 3 de 3 | ok |
| P05 | Índice de precio de la vivienda de ventas repetidas (IPVVR) de Registradores: cuatro métodos y su media | [p05.csv](p05.csv) | 230 | trimestral: 2015T1 … 2026T2 | 2026-10-13 | 3 de 3 | ok |
| P06 | Índice de precios de la vivienda en la UE, 2015 = 100 | [p06.csv](p06.csv) | 2553 | trimestral: 2005T1 … 2026T2 | 2026-12-14 | 2 de 2 | ok |
| P07 | Indicadores analíticos de precios de la vivienda de la OCDE | [p07.csv](p07.csv) | 28336 | trimestral: 1960T1 … 2026T3 | 2026-12-14 | 4 de 4 | ok |
| P09 | IPC general, base 2025 | [p09.csv](p09.csv) | 19641 | mensual: 1961M01 … 2026M10 | 2026-12-14 | 4 de 4 | ok |
| R01 | Accesibilidad: precio de la vivienda entre renta por hogar y esfuerzo teórico anual | [r01.csv](r01.csv) | 316 | trimestral: 1987T1 … 2026T2 | 2026-12-14 | 5 de 5 | ok |
| R02 | Renta disponible bruta de los hogares e ISFLSH | [r02.csv](r02.csv) | 650 | trimestral: 1999T1 … 2026T2 | 2026-12-14 | 2 de 2 | ok |
| R03 | Renta neta media por hogar (Encuesta de Condiciones de Vida) | [r03.csv](r03.csv) | 720 | anual: 2008 … 2025 | 2026-12-14 | 2 de 2 | ok |
| R04 | Renta media por persona y por hogar (Atlas de Distribución de Renta de los Hogares) | [r04.csv](r04.csv) | 4146 | anual: 2015 … 2024 | 2026-12-14 | 1 de 1 | ok |
| R05 | Ganancia media anual por trabajador (Encuesta Anual de Estructura Salarial) | [r05.csv](r05.csv) | 3476 | anual: 2008 … 2024 | 2026-12-14 | 2 de 2 | ok |
| R06 | Régimen de tenencia de la vivienda principal (% de hogares) | [r06.csv](r06.csv) | 4079 | anual: 2004 … 2025 | 2026-12-14 | 2 de 2 | ok |
| R07 | Régimen de tenencia de la vivienda en la UE | [r07.csv](r07.csv) | 3408 | anual: 2003 … 2025 | 2026-12-14 | 4 de 4 | ok |
| R08 | Sobrecarga del coste de la vivienda | [r08.csv](r08.csv) | 178 | anual: 2004 … 2025 | 2026-12-14 | 3 de 3 | ok |
| R09 | Tasa de hacinamiento (% de la población), por edad y por umbral de pobreza | [r09.csv](r09.csv) | 1824 | anual: 2004 … 2025 | 2026-12-14 | 7 de 7 | ok |
| R10 | Viviendas principales por tamaño del hogar y superficie útil (Censo 2021) | [r10.csv](r10.csv) | 5184 | anual: 2021 … 2021 | 2026-12-14 | 5 de 5 | ok |
| R11 | Viviendas familiares por tipo, convencionales y alojamientos (chabolas, caravanas y similares), por tamaño del municipio, y personas que viven en ellas (Censo 2021) | [r11.csv](r11.csv) | 63 | anual: 2021 … 2021 | 2026-10-16, 2026-12-14 | 8 de 8 | ok |
| R12 | Personas sin hogar atendidas en centros, por sexo, comunidad y lugar de pernoctación | [r12.csv](r12.csv) | 85 | anual: 2012 … 2022 | 2026-10-14, 2026-12-14 | 9 de 9 | ok |
| R13 | Plazas de alojamiento para personas sin hogar: existentes y ocupadas (media diaria), por comunidad | [r13.csv](r13.csv) | 119 | anual: 2006 … 2024 | 2026-10-14, 2026-12-14 | 13 de 13 | ok |
| R14 | Titulares de viviendas y viviendas que tienen, por número de viviendas del titular y tipo de titular: España sin el País Vasco ni Navarra, comunidades autónomas y provincias | [r14.csv](r14.csv) | 9900 | anual: 2024 … 2026 | 2026-12-14 | 13 de 13 | ok |
| Y01 | Proyección de hogares por tamaño, 2026-2041 | [y01.csv](y01.csv) | 6912 | anual: 2026 … 2041 | 2026-12-14 | 2 de 2 | ok |
| Y02 | Proyección de población por sexo y edad, 2026-2076 (España), y por sexo, 2026-2041 (CCAA) | [y02.csv](y02.csv) | 16518 | anual: 2026 … 2076 | 2026-12-14 | 3 de 3 | ok |
| Y03 | Proyección de la migración exterior: inmigraciones y emigraciones, 2026-2075 | [y03.csv](y03.csv) | 300 | anual: 2026 … 2075 | 2026-12-14 | 3 de 3 | ok |
| Y06 | Proyección de defunciones por sexo, edad y generación, 2026-2075 | [y06.csv](y06.csv) | 30300 | anual: 2026 … 2075 | 2026-12-14 | 10 de 10 | ok |

## Controles que no coinciden, avisos y errores

- F09: 1 filas repetidas con valores distintos. Ejemplo: ('2019T1', 'nacional', '00', 'Otros lanzamientos'): 888.0 y 889.0.
- O02: 18 filas repetidas con valores distintos. Ejemplo: ('2026M03', 'provincia', '09', 'Definitiva'): 0.0 y 1.0.
- O03: Calificaciones definitivas de vivienda protegida: 18 filas repetidas con valores distintos. Ejemplo: ('2026M03', 'provincia', '09'): 0.0 y 1.0.
- R05: 310 valores negativos en una serie que no debería tenerlos. Ejemplo: Andalucía, Construcción, Mujeres, 2024 = -23497.11.

## Tablas del registro sin tratar

- `ine_3200`: F04 por provincias: ningún gráfico del plan la usa (la serie sale de la 13896).
- `ine_39363`: O08 por municipios: ningún gráfico del plan la usa.
- `ine_39366`: O08, porcentaje por municipios: ningún gráfico del plan la usa.
- `ine_censo21_personas_diseno`: D08: diseño de registro y valores válidos de los microdatos del Censo 2021, que dan los nombres de sus códigos (perfil entero en data/raw/perfiles/).
- `mivau_vdp003_01`: F02 en CSV: el número de transacciones vale 0 en 8.613 filas y su importe en 17.429 (NUM_TRANSACCIONES e IMPORTE_TRANSACCIONES_EUR desde noviembre de 2026; antes, Numero_Transacciones y Valor_Transacciones); F02 sale de las tablas del Boletín (34010110 y siguientes).
