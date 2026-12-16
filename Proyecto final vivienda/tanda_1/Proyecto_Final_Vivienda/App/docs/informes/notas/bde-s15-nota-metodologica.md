# Nota: Banco de España — Nota metodológica de la tabla 1.5 de la Síntesis de indicadores

Archivo: no se guarda (se leyó en la web). Enlace: https://www.bde.es/webbe/es/estadisticas/compartido/docs/s15-nm.pdf
Organismo: Banco de España. 12 páginas, sin fecha ni versión en el documento. Leída en T05c (2026-10-12 y 2026-10-13), en T07c (2026-10-15: entradas de F07 y F08) y en T08 (2026-10-15: renta de R01, para PRO-08).

## Resumen
Explica cómo elabora el Banco de España las series de la tabla 1.5 (indicadores del mercado inmobiliario). T05c la usó
para R01 (accesibilidad), A08 (rentabilidad del alquiler) y F08 (relación préstamo-valor). El precio por m² de esos
indicadores es el de la riqueza inmobiliaria de los hogares, que enlaza fuentes distintas, dos de ellas privadas.

## Pasajes citados (texto literal)
| Tema | Pasaje | Pág. |
|---|---|---|
| Relación préstamo-valor (F08) | "se calcula como el cociente entre el principal del préstamo y el valor de tasación para subasta" (operaciones nuevas). Fuente que da la entrada: «Colegio de Registradores y Banco de España (BdE)» | 4; en T07c, 3 y luego 4 |
| Crédito a los hogares para vivienda (F08, saldo y tasa; CAU-16) | Entrada «Crédito a los hogares para la adquisición de viviendas»: "Crédito para adquisición y rehabilitación de viviendas." "Incluye créditos en balance y titulizados." | 7 (T07c) |
| Tipo de interés de los préstamos para vivienda (F07; CAU-16) | Entrada «Tipo de interés de los nuevos préstamos vivienda»: "Tipo Anual Equivalente (TAE) de los nuevos préstamos a hogares para adquisición de vivienda." No da el código de la serie | 3 y luego 4 (T07c) |
| Ratio de dudosidad (F08; CAU-16) | Entrada «Créditos dudosos a los hogares para la adquisición y rehabilitación de viviendas. Ratio de dudosidad»: "Sólo incluye créditos en balance." | 7 (T07c) |
| Superficie de la vivienda (R01) | "interpolación lineal desde los 93,75 m2" | 6 |
| Cociente precio / renta (R01; PRO-08) | Entrada «Precio de la vivienda/Renta Bruta por hogar»: "Precio medio de una vivienda libre con una superficie promedio" "dividido por la renta bruta estimada del hogar mediano." | 5 (T08, número impreso) |
| Renta del hogar mediano (R01; PRO-08) | Misma entrada: "La Renta Bruta del hogar mediano se calcula a partir de los resultados de las sucesivas rondas de la Encuesta Financiera de las Familias (EFF)", "interpolando y extrapolando los mismos en base a la evolución de la Renta Bruta media por hogar" "obtenida de la Contabilidad Nacional y del número de hogares de la Encuesta de Población Activa (EPA)." No dice qué rondas usa | 5 (T08, número impreso) |
| Esfuerzo teórico (R01, para comparar) | Su denominador es otro: "en porcentaje de la renta anual disponible del hogar mediano" | 5 (T08) |
| Plazo de la hipoteca (R01, esfuerzo) | "el plazo medio de las nuevas hipotecas es una media móvil de 12 trimestres del publicado por el Colegio de Registradores" | 6 |
| Precio por m² (R01) | "Precio medio del m2 construido: Ver Riqueza Inmobiliaria de los Hogares en esta misma Nota." | 6 |
| Precio por m², origen | "Parte de las estadísticas históricas de valor medio tasado publicadas por el Ministerio de Fomento desde 1987" | 7 |
| Precio por m², antes de 1987 | "extendidas hasta 1980 por el Banco de España (con información de Tecnigrama)." | 7 |
| Precio por m², 2005-2006 | "Para el periodo 2005-2006 se utilizan las correspondientes tasas del Índice General de Precios de la Vivienda de Tinsa (IMIE)." | 7 |
| Precio por m², desde 2007 | "A partir de 2007, la serie se actualiza con las tasas de variación del Índice de Precios de la Vivienda (IPV) del INE." | 7 |
| Cautela (riqueza inmobiliaria) | "Debido a los importantes supuestos implícitos y a que ha sido preciso enlazar series de precios conceptualmente distintas, se debe tener especial cautela al interpretar estos resultados." | 7 |
| Rentabilidad del alquiler (A08) | "el alquiler medio anual por m² dividido por el precio medio por m2 de 12 meses atrás" | 10 |
| Alquiler de partida (A08) | "Encuesta sobre la vivienda en alquiler de los hogares en España 2006" | 10 |
| Evolución del alquiler (A08) | "utilizando el índice de viviendas en alquiler proporcionado por el Índice de Precios de Consumo" | 10 |
| Precio por m² (A08) | "el precio medio del m2 construido, se calcula como se explica en las observaciones a la Riqueza Inmobiliaria de los Hogares" | 10 |

## Lectura para la app
- R01 y A08 usan el precio de la riqueza inmobiliaria: Fomento de 1987 a 2004, Tinsa en 2005-2006 e IPV del INE desde
  2007. Tecnigrama extiende la serie hasta 1980; solo toca el primer dato de A08 (1987T4, que usa el precio de 1986T4;
  inferido, la nota no da los años del tramo).
- La advertencia de "especial cautela" está en la entrada de la riqueza inmobiliaria; R01 y A08 usan su precio.
- PRO-08 (T08): el cociente usa renta bruta, no disponible, del hogar mediano; el esfuerzo teórico usa renta disponible. De 2021 a 2025, la renta que implica el cociente (media anual del IPV entre la del cociente) crece un 6,41 % al año, y la renta disponible bruta por hogar (R02 entre D02), un 5,49 % (cálculo propio, `ratio_income_growth` e `income_growth`).
- Páginas (T08): las lecturas de T08 dieron la entrada del cociente en la p. 5 y la riqueza inmobiliaria en la p. 6, con el número impreso; T05c anotó 6 y 7. La app cita las entradas por su nombre.
- La relación préstamo-valor de más del 80 % (SI_1_5.39) no tiene definición propia en la nota.
- Páginas (T07c, 2026-10-15): una segunda lectura con otra herramienta dio la relación préstamo-valor en la p. 3, no en la 4, con el número impreso arriba de cada página. Por eso los avisos de CAU-16 citan las entradas por su nombre, no por su página. Una tercera lectura dio la relación préstamo-valor y el tipo de interés en la p. 4. Las páginas de esta tabla son las de cada lectura.

## Otras fuentes leídas en T05c (no son de este documento)
| Fuente | Qué dice | Enlace |
|---|---|---|
| BOE-A-2026-20519 (Resolución del Banco de España de 1 de octubre de 2026, BOE n.º 244 de 2 de octubre) | Euríbor a un año de septiembre de 2026: 3,247 %; definición en el anejo 8 de la Circular 5/2012 | https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-20519 |
| Ficha de metadatos de Eurostat `irt_st` (secciones 3.2 y 18.1) | "EONIA and Euribor follow a European methodology (see The European Money Markets Institute)": lo calcula el EMMI | https://ec.europa.eu/eurostat/cache/metadata/en/irt_st_esms.htm |
| Glosario de Eurostat, housing cost overburden rate (R08) | "The housing cost overburden rate is the percentage of the population living in households where the total housing costs ('net' of housing allowances) represent more than 40 % of disposable income ('net' of housing allowances)." | `docs/fuentes.md` |
| Banco de España, Documento Ocasional 2314, cuadro A.1 (p. 34) | Define una rentabilidad bruta del alquiler con precios de Idealista; no publica sus cifras (contraste 6) | `docs/fuentes.md` |
| Aviso legal del Banco de España (leído el 2026-10-13) | Uso privado libre, reproducción fiel citando al Banco de España, cálculos derivados si se cita la fuente; no concede licencia salvo acuerdo escrito | https://www.bde.es/wbe/es/pie/aviso-legal/ |
