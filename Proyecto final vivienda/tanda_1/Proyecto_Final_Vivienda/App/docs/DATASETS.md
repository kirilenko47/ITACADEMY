# Catálogo de datasets

Resultado de T02. Fecha de comprobación: 2026-10-11.
Actualización de T03 (2026-10-12): regla de fuentes oficiales; Registradores y Notariado cuentan como oficiales. Ver la sección 1.
Actualización de T05e (2026-10-13): A04, F09 y G02 pasan a verificadas con sus ficheros; P05, F03 (a), O11 y G01, al día con la salida del tratamiento.
Actualización de T03c (2026-10-13), apartado Consecuencias (pedido del usuario: chabolismo, hacinamiento y edad de emancipación): seis series nuevas, D07 y R09 a R13; D06 pasa a núcleo. Lo que no entra está en la sección 8.
Actualización de T05f (2026-10-14): D07 y R09 a R13, al día con la salida del tratamiento; contraste 11, con la nota de prensa de la ECH.
Actualización de T03d (2026-10-14), relevo generacional (pedido del usuario): cuatro series nuevas sin verificar, D08, D09, F10 e Y06, con sus tablas candidatas, y la clave "Por decidir" en la sección 2. Las verifica y las trata T05g.
Actualización de T05g (2026-10-16): D08, D09, F10 e Y06 entran en el registro con sus tablas (sección 3), verificadas con la descarga y tratadas; la clave "Por decidir" queda sin series. D08 sale de los microdatos del Censo 2021 (sección 9), con las tablas 59552 y 59535 y la nota de prensa del censo.
Actualización de T03e (2026-10-26), propietarios por número de viviendas (pedido del usuario): una serie nueva, R14 (Catastro), parcial y con la clave "Por decidir" en la sección 2; la descarga T05h y la trata T05i. Los fondos de inversión, la otra parte del pedido, quedan aparcados por decisión del usuario: lo encontrado está en la sección 8.
Actualización de T05h (2026-10-26): R14 entra en el registro con una clave nueva, CATASTRO-CSV (sección 2): los ficheros de España, comunidades y provincias de 2024, 2025 y 2026, los únicos años con fichero. La clave "Por decidir" vuelve a quedar sin series. R14 sigue parcial hasta que T05i la trate con el fichero que baja el flujo y anote un valor de control.
Actualización de T05i (2026-10-26): R14 pasa a verificada. El tratamiento la lee con su lector (`src/data/catastro.py`), y sus 13 valores de control cuadran con los ficheros que bajó `datos.yml`. Las dudas de `PLAN-APP.md`, 10.2, quedan resueltas (fila de R14 y notas del bloque R).

Este catálogo lista las series que la app puede usar. Cada serie tiene un ID estable.
`docs/PLAN-APP.md` (T03) y la capa de datos (T05) deben citar estos ID.

Total: 69 series. 68 verificadas y 1 parcial. 44 de prioridad núcleo, 21 de prioridad opcional y 4 excluidas (fuente no oficial). Las cuatro de T03d (D08, D09, F10 e Y06) las verificó T05g, y R14 (T03e), T05i. La parcial es P08 (excluida).
El subagente `reviewer` revisó el catálogo el 2026-10-11. Sus correcciones están aplicadas.

## Índice

1. Cómo leer el catálogo
2. Cómo obtener los datos
3. Series (bloques P, A, F, O, D, R, Y, G)
4. Contrastes entre fuentes y fuente elegida
5. Comprobaciones cruzadas con los informes
6. Licencias y condiciones de uso
7. Límites de acceso desde el entorno de Claude
8. Huecos y series candidatas
9. Enlaces

Lee solo la sección que necesites. La sección 3 es la más larga.

## 1. Cómo leer el catálogo

Cada fila de la sección 3 es una serie. Las columnas son:

- **ID**: una letra de bloque y dos cifras. No cambies un ID ya publicado. Ninguna serie empieza por T: en este documento, T02, T03, T05 y T10 son tareas del ROADMAP.
- **Serie**: qué mide y con qué desglose.
- **Fuente y tabla**: organismo y número de tabla, código de fichero o alias de serie.
- **Frecuencia y periodo**: periodo disponible en la fecha de comprobación.
- **Obtención**: clave del método de descarga. La sección 2 define cada clave.
- **Informes**: informe del proyecto que cita la serie o usa el mismo dato, con tabla o página. "Ninguno" si ningún informe la usa.
- **Uso**: página de la app (`Sit` Situación, `Cau` Causas, `Pro` Proyecciones, `Todas`) y prioridad (`núcleo`, `opcional` o `excluida`). Una serie `excluida` no viene de una fuente oficial: la app no la usa. La fila queda como registro. Desde T03, la página y la prioridad siguen `docs/PLAN-APP.md`: `núcleo` si un gráfico MVP usa la serie, `opcional` si solo la usan gráficos extra. `tests/test_plan_app.py` lo comprueba.
- **Comprobación**: estado y valor de control.

Claves de informes (las notas de los informes oficiales están en `docs/informes/notas/`; las de los privados, NB, DEF y OC, fuera del repositorio desde el 2026-10-21, `docs/informes/INDEX.md`):

| Clave | Informe |
|---|---|
| BOL57 | MIVAU, Boletín 57 del Observatorio de Vivienda y Suelo (1T 2026) |
| NB | CaixaBank Research, Nota Breve "Precio de la vivienda" (17/09/2026). Privado: no aporta cifras a la app |
| DEF | CaixaBank Research, "Déficit de vivienda" (Informe Sectorial 1S 2026). Privado: no aporta cifras a la app |
| PROH | INE, Proyección de hogares 2026-2041 (nota de prensa, 17/06/2026) |
| IA | Banco de España, Informe Anual 2025, capítulo 2 |
| IIPP | Banco de España, presentación del Informe Anual 2025 (18/06/2026) |
| OC | Observatorio del Ciclo, "Ciclo económico y precio de la vivienda" (abril 2026). Aviso legal de BBVA Research. Privado: no aporta cifras a la app |

Los informes privados sirvieron en T01 y T02 para localizar series y comprobar cifras. La app no muestra sus cifras.

Estados de comprobación:

- **Verificada**: leí el fichero o la tabla de la serie el 2026-10-11, vi la categoría que usa la app y anoté un valor de control. El valor puede ser de otra categoría de la misma tabla: la celda lo dice.
- **Parcial**: identifiqué la fuente (página oficial, listado o cabecera), pero no leí el fichero, o no vi en él la categoría que usa la app. Si la celda da un valor de control, viene de otro documento: una nota de prensa, el Boletín 57 o la nota de un informe.
- **Sin verificar**: no pude abrir la fuente. Hoy ninguna fila tiene este estado: esas series están en la sección 8.

En las cifras de informes (obtención `Manual`), "Verificada" significa que la cifra coincide con la nota del informe. No releí el PDF.

Las series sin fuente identificada no están en las tablas. Están en la sección 8.

### Regla de fuentes oficiales (pedido del usuario, 2026-10-12)

Todos los datos que la app muestra, y todos los datos que Claude obtiene para el proyecto, vienen de fuentes oficiales.

- **Fuente oficial**: un organismo público que produce y publica la estadística bajo su responsabilidad.
  - Sistema estadístico español: INE, Banco de España, ministerios (MIVAU, MITMS y otros) y sus observatorios, CGPJ e institutos de estadística de las comunidades autónomas. La Dirección General del Catastro es un órgano del Ministerio de Hacienda, y su estadística de titularidad es la operación 9578 del Plan Estadístico Nacional 2025–2028 (R14, T03e).
  - Organismos públicos internacionales: Eurostat, BCE y OCDE.
- **Cuenta como oficial** una estadística que usa registros de terceros como insumo, si el organismo oficial la produce y la publica. Ejemplos: escrituras del MIVAU con datos notariales (F02), valor tasado del MIVAU con datos de tasadoras (P03), certificados de fin de obra del MITMS (O04).
- **También cuentan como oficiales** (decisión del usuario, 2026-10-12): el Colegio de Registradores y el Consejo General del Notariado. Son corporaciones de derecho público. El INE y el Banco de España usan sus registros mediante convenios publicados en el BOE.
- **No cuenta como oficial**:
  - Empresas privadas: portales inmobiliarios, bancos y sus servicios de estudios, tasadoras y consultoras.
  - Series de terceros que un organismo oficial solo redistribuye. Ejemplo: precios de oferta de portales en la tabla del Banco de España (P08).
- **Elaboración propia**: se permite si todos los insumos son oficiales. La app la etiqueta "Elaboración propia a partir de" y nombra las fuentes.
- **Informes**: solo los informes de organismos oficiales (Banco de España, MIVAU, INE) aportan cifras, y solo si la fuente original de la cifra es oficial. Ejemplo: una cifra de un portal inmobiliario citada en un informe oficial no vale. Los informes de CaixaBank Research y el Observatorio del Ciclo no aportan cifras.
- **Series excluidas**: P08, A07, Y04 e Y05. P05 y la variante (a) de F03 (Registradores) volvieron el 2026-10-12 por decisión del usuario.
- **Series elaboradas por el Banco de España** (A08, R01): T05c leyó su nota metodológica (https://www.bde.es/webbe/es/estadisticas/compartido/docs/s15-nm.pdf, p. 6, 7 y 10). El precio por m² enlaza el valor tasado del Ministerio de Fomento de 1987 a 2004 (extendido hasta 1980 con información de Tecnigrama, empresa privada), el índice IMIE de Tinsa (tasadora privada) en 2005 y 2006 y el IPV del INE desde 2007; Tecnigrama solo toca el primer dato de A08 (1987T4, que usa el precio de doce meses antes; inferido); el resto de insumos es del INE, del MIVAU, del Banco de España y de Registradores. El usuario decidió mantener las dos series (2026-10-12): cuentan por su productor y la app explica el insumo de Tinsa en el pie y en "Fuentes y método".
- **Euríbor (F06)**: lo calcula el European Money Markets Institute (EMMI), entidad privada, y Eurostat lo difunde (ficha de `irt_st`, secciones 3.2 y 18.1). Cuenta como oficial por decisión del usuario (2026-10-13): el Banco de España lo publica cada mes en el BOE como tipo oficial de referencia del mercado hipotecario (anejo 8 de la Circular 5/2012). El aviso de CAU-14 dice quién lo calcula y quién lo publica.
- **Etiqueta "experimental"**: A01, A02, A03, O08 y R04 son estadísticas experimentales del INE. Cuentan como oficiales por su productor. La app indica "estadística experimental del INE".

Aviso sobre los valores de control: leí las fuentes con un lector automático que devuelve solo unos 60.000 caracteres de cada fichero.
T05 debe confirmar cada valor de control en la primera descarga.
Si un valor no coincide, la causa puede ser una revisión de la fuente o un error de lectura.

## 2. Cómo obtener los datos

| Clave | Patrón de URL | Formato | Prueba del 2026-10-11 |
|---|---|---|---|
| INE-CSV | `https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{tabla}.csv` | CSV, separador `;` | Funciona. Leí 29 tablas con este patrón: lista bajo esta tabla. |
| INE-PX | `https://www.ine.es/jaxi/files/tpx/es/csv_bdsc/{tabla}.csv` | CSV, separador `;` | Funciona. Leí la tabla 59531. |
| INE-API | `https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{tabla}?nult={n}`; lista de tablas de una operación: `https://servicios.ine.es/wstempus/js/ES/TABLAS_OPERACION/{operación}` | JSON | El lector automático no puede abrirla (sección 7). Desde GitHub Actions funciona (T05a, 2026-10-12): `TABLAS_OPERACION/IPC` da la lista de 59 tablas del IPC. `DATOS_TABLA` sigue sin probar. |
| INE-CENSO | `https://www.ine.es/Censo2021/api`, por POST con un cuerpo JSON: `{"idioma": "ES", "metrica": [medida], "tabla": tabla, "variables": [de una a cuatro]}` (https://www.ine.es/dyngs/DAB/index.htm?cid=1769) | JSON (`metadata` y `data`: una fila por cruce de categorías) | No se usa. T05g (2026-10-16): desde GitHub Actions, la API respondió con la página 404 del INE a todas las consultas, también a la de su ejemplo (`ejemplo_api_censo.R`), con la ruta con y sin barra final (ejecuciones 38937262941 y 38939290071). D08 sale de los microdatos del censo (ZIP). |
| MIVAU-CSV | `https://cdn.mivau.gob.es/portal-web-mivau/Datos_MIVAU/CSV/{código}.csv` | CSV, separador `;` (coma en `VDP004_01`) | Funciona. Leí 6 ficheros. |
| BOL-XLS | `https://apps.fomento.gob.es/BoletinOnline2/sedal/{código}.XLS` | XLS (vivienda) | Leí los listados. El lector automático no puede abrir ficheros XLS. |
| BOLC-XLS | `https://apps.fomento.gob.es/BoletinOnline/sedal/{código}.XLS` | XLS (construcción) | Leí el listado. El lector automático no puede abrir ficheros XLS. |
| BDE-CSV | `https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/si_1_5.csv` | CSV ancho: 92 series en columnas | Funciona. Leí la cabecera completa. |
| EUROSTAT | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}?format=JSON&geo=ES` | JSON-stat | Funciona. Leí los 6 datasets del catálogo. T03c leyó `ilc_lvps08` e `ilc_lvho05a` (2026-10-13). |
| OCDE | `https://sdmx.oecd.org/public/rest/data/OECD.ECO.MPD,DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES,1.0/ESP.Q..?format=jsondata&dimensionAtObservation=AllDimensions` | SDMX-JSON | Funciona. Con `format=csvfilewithlabels` recibí un fichero binario. |
| CATASTRO-CSV | `https://www.catastro.hacienda.gob.es/documentos/estadisticas/propietarios/{año}/{fichero}.csv`. R14 usa `P_SPI_{ámbito}_V` (padrón urbano de uso residencial), con ámbito `total` (España sin el País Vasco ni Navarra), `aut` (comunidades) o `prov` (provincias); hay también `mun` (municipios, unos 1,2 MB) y el desglose por tipo de persona fiscal, `P_SPI_{ámbito}_V_TPF`. La página ofrece además los padrones urbano (`_U`), rústico (`_R`) y de bienes de características especiales (`_B`), sin probar. La página de titularidad arma la URL con JavaScript (`abrecsv`) | CSV, separador `;`, enteros sin separador de miles. Windows-1252 (el de España no lleva acentos). Comunidades y provincias por su nombre, sin código; la primera columna es el año (`AREF`; `EJERCICIO` en el de España de 2024) | T05h (2026-10-26), desde GitHub Actions: hay ficheros de 2024, 2025 y 2026, los años para los que la página ofrece la descarga. Con otro año, el servidor responde HTTP 200 con su página de error en HTML (16.110 bytes): la descarga lo marca como error porque espera un CSV. El lector automático no da las URL: la página las genera al pulsar "Descargar". T05i (2026-10-26): los lee `src/data/catastro.py`, que falla si cambian la cabecera, el año o la forma de los tramos, o si un fichero no es del ámbito de su clave |
| XLSX, ZIP | URL directa (sección 9) | XLSX o ZIP | Leí la página que lista el fichero. Desde GitHub Actions funciona (T05e, 2026-10-13): libros de SERPAVI, del CGPJ y de la OCDE, relación de municipios del INE y capas de G02 (shapefile en ZIP). T05g (2026-10-16): microdatos del Censo 2021 (D08), 1,3 GB en 29 minutos (ejecución 38940872916); el flujo no los vuelve a bajar si el INE da por HEAD la misma fecha y el mismo tamaño. |
| PDF | Informe en PDF (sección 9) | PDF | Lectura manual. No es automatizable. T05e transcribe las cifras de la ERI a `data/transcritas/`, con informe y página (y, en F03 (a), la frase que da la cifra); un test las comprueba. |
| Manual | Cifra tomada a mano de una página web o de una nota de `docs/informes/notas/` | Texto | No es automatizable. |
| Página web | Página de la fuente (sección 9) | HTML | Leí la página. |
| Cálculo | Serie derivada de otras series del catálogo | No aplica | T05 hace el cálculo. |
| Por decidir | — | — | Serie que el plan necesita y que nadie ha verificado todavía. La tarea de datos que la verifica elige el método, la añade al registro (`src/data/sources.py`) y cambia esta clave. Hoy: ninguna. T05g dio método a D08, D09, F10 e Y06 (2026-10-16) y T05h a R14 (CATASTRO-CSV, 2026-10-26). |

Tablas del INE leídas con INE-CSV (29): 3200, 6150, 6155, 9949, 9994, 9997, 24457, 28192, 36643, 36649, 39364, 53689, 54562, 56934, 59056, 59058, 59060, 59583, 60133, 60135, 62275, 65269, 69758, 72975, 76125, 76127, 79276, 79540 y 79563.

Formato de los ficheros (visto al leerlos):

- **INE-CSV e INE-PX**: primera línea de cabecera, con marca BOM. Miles con punto y decimales con coma (`19.874.860`, `111,095`). Los valores vacíos son `""`. Los periodos van del más reciente al más antiguo. Formatos de periodo: `2026T2`, `2026M07`, `2025`, `1 de julio de 2026`. Las provincias y las CCAA llevan código y nombre (`08 Barcelona`).
- **MIVAU-CSV**: marca BOM. Decimales con punto. Las filas no están ordenadas por fecha. El código de provincia no tiene siempre el mismo formato (`4` en un fichero, `04` en otro). Algunos ficheros no tienen fila de total nacional: suma las provincias.
- **BDE-CSV**: las primeras filas son metadatos (código de serie, número secuencial, alias, descripción, unidades, frecuencia). Las fechas son del tipo `ENE 1970`. El valor que falta es `_`. Los acentos salen rotos si lees el fichero como UTF-8: prueba otra codificación.
- **EUROSTAT**: añade filtros como `&lastTimePeriod=4` o `&unit=I15_Q`. Un filtro con un código que no existe devuelve error.

## 3. Series

### Bloque P — Precios de compra

| ID | Serie | Fuente y tabla | Frecuencia y periodo | Obtención | Informes | Uso | Comprobación |
|---|---|---|---|---|---|---|---|
| P01 | Índice de Precios de Vivienda (IPV), base 2025. Índice y tasas. General, vivienda nueva y de segunda mano. Nacional y CCAA | INE, tabla 79563 | Trimestral. 2007T1–2026T2 | INE-CSV | BOL57 T2.4 (p. 19); NB p. 1; IIPP diap. 30 | Sit/Pro · núcleo | **Verificada.** Nacional, general: 2026T2 = 111,095; 2026T1 = 107,458; 2025T2 = 99,043. |
| P02 | IPV, medias anuales, base 2025. CCAA | INE, tabla 79540 | Anual. 2007–2025 | INE-CSV | Ninguno | Sit/Cau · núcleo | **Verificada.** Nacional, general: 2025 = 100; 2024 = 88,749; 2007 = 83,155. |
| P03 | Valor tasado medio de la vivienda (€/m²). Libre y protegida. Provincias | MIVAU, fichero `VDP006_01` | Trimestral. 1995T1–2026T2 | MIVAU-CSV. Alternativa: BOL-XLS 35101000 (libre), 35102500 (protegida), 35101500 y 35102000 (por antigüedad) | BOL57 T2.1–T2.3 (p. 15–19); NB p. 1–4 | Sit/Cau · núcleo | **Verificada.** Cabecera: `Año;Trimestre;Valor;Régimen;CPRO;Provincia;Comunidad_Autónoma;CODAUTO`. Fila de control: Cantabria, protegida, 2019T2 = 1.049,1 €/m². T05d (`p03.csv`, con los XLS del Boletín): total nacional de la libre 2026T2 = 2.355,0 €/m² (igual que SI_1_5.4 del Banco de España) y 1995T1 = 670,8; protegida 2026T2 = 1.247,0; libre hasta 5 años 2.736,6 y más de 5 años 2.342,5. El CSV llama "Total nacional" y "Total CCAA" a los totales. El CSV da 0 €/m² en 18 filas de 2011–2013 (siete provincias y Melilla) sin dato en el Boletín: el tratamiento quita todo valor por debajo de 100 €/m². Ninguna tabla de P03 marca el dato provisional. 1T 2026: libre 2.316 y protegida 1.222 €/m², como la nota de BOL57 (p. 4 y 15). |
| P04 | Valor tasado de la vivienda libre en municipios de más de 25.000 habitantes | MIVAU, fichero 35103500 | Trimestral. 2005T1–2026T2 | BOL-XLS | NB p. 1 y 4 | Sit · opcional | **Verificada.** T05d (`p04.csv`): 306 municipios con código del INE, buscados por su nombre en las tablas 59531 y 59060. Filas de control (perfil de la descarga): El Ejido, 1T 2005 = 1.145,8 €/m²; Melilla, 2T 2026 = 2.164,5 €/m²; El Puerto de Santa María, 2T 2026 = 336 tasaciones. Por antigüedad desde 2010. El 2T 2013 trae 15 €/m² en siete celdas de seis municipios, con "n.r" en los trimestres de al lado: el tratamiento quita todo valor tasado por debajo de 100 €/m². |
| P05 | Índice de precio de la vivienda de ventas repetidas (IPVVR) y precio medio registrado (€/m²) | Colegio de Registradores, Estadística Registral Inmobiliaria (ERI) | Trimestral. Gráficos desde 2005; la tabla del IPVVR del informe, desde 2015T1 | PDF | NB p. 1 | Sit · núcleo | **Verificada.** ERI 2T 2026: IPVVR +3,14 % trimestral y +16,7 % interanual; precio medio 2.487 €/m². T05e (`p05.csv`) transcribe la tabla del IPVVR (p. 7: cuatro métodos y su media, 2015T1–2026T2): 2T 2026 = 184,5; con la tabla, +3,13 % trimestral (redondeo) y +16,7 % interanual. El precio medio en €/m² no está transcrito. |
| P06 | Índice de precios de vivienda de la UE (2015 = 100) | Eurostat, dataset `prc_hpi_q` | Trimestral. 2005-Q4–2026-Q2 | EUROSTAT | Ninguno. OC p. 15–16 compara países con datos de la OCDE | Sit · opcional | **Verificada.** España, total: 2026-Q2 = 200,60; 2005-Q4 = 123,70. Actualizado el 01/10/2026. T05c (`p06.csv`, descarga del 2026-10-12): índice 2015 = 100 del total de compras; UE de 27, zona del euro de 21 países (EA21) y 30 países, de 2005T1 a 2026T2. Grecia y Suiza no tienen dato; Reino Unido acaba en 2020T3 y Turquía en 2024T4. Los dos controles cuadran. |
| P07 | Indicadores analíticos de precios de vivienda: precio real (`RHP`), precio/renta (`HPI_YDH`), precio/alquiler (`HPI_RPI`) y sus versiones estandarizadas | OCDE, flujo `DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES` | Trimestral (la consulta pide `Q`). 1971-Q1–2026-Q2. El índice de alquileres (`RPI`) empieza en 1961-Q1 | OCDE | IIPP diap. 42; OC p. 15–16 | Cau · opcional | **Verificada.** España 2026-Q2: `RHP` = 153,9; `HPI_YDH` = 134,8; `HPI_YDH_AVG` = 129,0 % de la media de largo plazo, en la descarga del 2026-12-07 (134,778543 y 128,975636; el CSV de la API de la OCDE da las mismas cifras ese día). La OCDE revisó los dos cocientes dos veces: daban 134,6 y 128,8 en las descargas del 2026-10-12 y el 2026-10-18, y 134,7 y 128,9 desde la del 2026-10-26 hasta la del 2026-11-03; los controles se pusieron al día en la auditoría del 2026-10-28 (A4) y en T14e. Primer dato de `RHP`: 1971-Q1 = 36,7. T05c (`p07.csv`, ejecución 38337402714): las cinco medidas; 37 de los 38 países de la OCDE tienen el precio real (Costa Rica no tiene dato), pero solo 24 tienen los dos cocientes frente a su media de largo plazo (`HPI_YDH_AVG` y `HPI_RPI_AVG`; Chile, Chequia, Estonia, Hungría, Islandia, Letonia, Lituania, Luxemburgo, Polonia, Eslovaquia y Eslovenia no, comprobado en T07c), la OCDE y su zona del euro, de 1960T1 a 2026T2 (precio entre alquiler desde 1968T2). Índices 2015 = 100 (atributo BASE_PER) y desestacionalizados (ADJUSTMENT = S). OBS_STATUS es `A` (dato normal) en todos los valores. Los cuatro controles cuadran. La ficha HM1.2 de la OCDE define el precio frente a renta (p. 2 del PDF), pero no el precio frente a alquiler ni de qué años es la media de largo plazo (T07c). En la descarga del 2026-10-26, 18 países tienen el 2T 2026 del precio frente a renta y 15 el del precio frente a alquiler, en % de su media de largo plazo (en la del 2026-10-12 eran 17 y 14; Corea del Sur ya lo tiene en la del 2026-10-18), y Canadá llega al 3T 2026; CAU-18 lista los demás con su último trimestre. |
| P08 | Precio de oferta por m² de vivienda de segunda mano: Idealista y Fotocasa | Banco de España, alias SI_1_5.12 y SI_1_5.11 | Mensual. Periodo sin leer | BDE-CSV | Ninguno | Sit · excluida | **Parcial.** Leí la cabecera. No leí valores. Son datos de terceros: ver la sección 6. **Excluida** (2026-10-12): fuente no oficial (datos de Idealista y Fotocasa que el Banco de España solo redistribuye). |
| P09 | IPC general, base 2025. Nacional y CCAA. Sirve de deflactor para calcular precios reales | INE, tablas 76125 (nacional), 76136 (por comunidad autónoma) y 76134 (tasas de variación nacionales desde los años sesenta, para P03) | Mensual. 2002M01–2026M08 (76125 y 76136); índice enlazado desde 1961M01 | INE-CSV | Ninguno | Sit/Cau · núcleo | **Verificada.** Tabla 76125, índice general: 2026M08 = 104,638; 2002M01 = 58,717. Las filas nacionales de la 76136 coinciden con la 76125 (T05b). T05d trata la 76134: medida "Índice enlazado" desde 1961M01 (antes de 2002, con las tasas anuales; rehecho igual, el índice oficial de 2002–2025 sale con un error máximo del 0,27 %). |

Notas del bloque P:

- El IPV cambió a base 2025 y tiene tablas nuevas. La página del INE ofrece las tablas antiguas como "series con bases anteriores". Usa la tabla 79563.
- El IPV no tiene desglose por provincia. Para provincias y municipios, usa el valor tasado (P03 y P04).
- El Banco de España publica el total nacional del valor tasado (alias SI_1_5.4). La otra opción es el fichero 35101000: no lo abrí.
- P03 mide el valor de tasación. P01 mide precios de compraventa. P05 mide ventas repetidas de la misma vivienda. No son comparables en nivel.

### Bloque A — Alquiler

| ID | Serie | Fuente y tabla | Frecuencia y periodo | Obtención | Informes | Uso | Comprobación |
|---|---|---|---|---|---|---|---|
| A01 | Índice de Precios de Vivienda en Alquiler (IPVA), base 2015. Nacional y CCAA | INE (estadística experimental), tablas 59056 (por tipo de edificación), 59057 (por tamaño) y 59004 (por antigüedad del contrato) | Anual. 2011–2024 | INE-CSV | Ninguno | Sit · núcleo | **Verificada.** Tabla 59056, nacional, total: 2024 = 122,92; 2015 = 100; 2011 = 104,761. |
| A02 | IPVA por provincias | INE, tablas 59058, 59059 y 59005 | Anual. 2011–2024 | INE-CSV | Ninguno | Sit · opcional | **Verificada.** Tabla 59058: la fila nacional da 2024 = 122,92. La tabla lista las provincias (ejemplo: `02 Albacete`). No leí un valor provincial. |
| A03 | IPVA por municipios de más de 10.000 habitantes y por distritos de capitales de provincia | INE, tablas 59060 y 59061 | Anual. 2011–2024 | INE-CSV | Ninguno | Sit · opcional | **Verificada.** Tabla 59060: la fila nacional da 2024 = 122,92. La tabla lista los municipios (ejemplo: `02003 Albacete`). No leí un valor municipal ni la tabla 59061. |
| A04 | Alquiler por sección censal, distrito, municipio, provincia y CCAA (SERPAVI) | MIVAU, base de datos SERPAVI 2011–2024 | Anual. 2011–2024 | XLSX | BOL57 cap. 5 | Sit · núcleo | **Verificada** en T05e (`a04.csv`, extracto de comunidades y provincias, 2011–2024): 2024 = 2.271.987 viviendas colectivas y 284.591 unifamiliares alquiladas en España, como las tablas A1 y A2 de la metodología del MIVAU (18/03/2026, p. 4 y 5). Da el alquiler mensual mediano por m² y por vivienda. De 2016 a 2021 la tabla A1 da menos viviendas que el libro (contraste 10). |
| A05 | IPC del alquiler de la residencia principal (clase 04.1.1), base 2025 | INE, tabla 76127 (clases ECOICOP ver. 2). Alternativa: Banco de España, alias SI_1_5.13 (tasa interanual) | Mensual. 2002M01–2026M08 (tabla 76127) | INE-CSV o BDE-CSV | Ninguno | Sit · núcleo | **Verificada.** T05b leyó la clase "04.1.1 Alquiler de vivienda principal" en la tabla 76127 (888 filas, descarga del 2026-10-12). Variación anual: 2026M08 = 2,6 %, igual que el alias SI_1_5.13 del Banco de España. |
| A06 | Índice de Referencia de Arrendamientos de Vivienda (IRAV). Variación anual | INE, tabla 72975 | Mensual. 2024M11–2026M08 | INE-CSV | Ninguno | Sit · opcional | **Verificada.** 2026M08 = 2,47 %; 2024M11 = 2,20 %. No leí la definición del índice. |
| A07 | Precio de oferta del alquiler (€/m² al mes) | Idealista, informe de precios de alquiler | Mensual. Inicio sin leer | Manual | Ninguno | Sit · excluida | **Verificada.** Septiembre de 2026: 15,1 €/m² (+5,6 % interanual). Máximo: 15,3 €/m² (julio de 2026). **Excluida** (2026-10-12): fuente no oficial (portal privado). |
| A08 | Rentabilidad bruta por alquiler (%) | Banco de España, alias SI_1_5.63 (`D_TKR60REA_VIV_IPV`) | Trimestral. 1987T4–2026T2 | BDE-CSV | BOL57 T5.2 (p. 44) | Sit · opcional | **Verificada** en la tabla 1.5 en PDF (08/10/2026): 2023 = 3,4; 2024 = 3,3; 2025 = 3,1; IV-25 = 3,1; II-26 = 2,9. No coincide con BOL57: ver el contraste 6. T05c (`a08.csv`): 2025T4 = 3,05 y 2026T2 = 2,90; la cifra anual del PDF parece la del 4T, porque la serie ya acumula doce meses (con reserva: solo 2025 lo distingue). Insumos: nota metodológica, p. 10 (sección 1). |

Notas del bloque A:

- A01 usa datos tributarios (modelo 100 del IRPF). Mide los alquileres de vivienda habitual declarados, no solo los contratos nuevos. Llega a 2024.
- A05 mide el alquiler que pagan todos los inquilinos, no el precio de los contratos nuevos. Es mensual. Nombre de la clase: "Pagos reales de alquiler efectuados por los inquilinos por la residencia principal".
- A06 también es mensual. Su tabla da solo la variación anual y empieza en noviembre de 2024. Su definición está en la resolución del INE de 18 de diciembre de 2024 (BOE-A-2024-26685, leída en T06b): el menor de tres tasas (IPC, IPC subyacente y una tasa media ajustada), con dos decimales.
- A08: en la tabla 1.5 del Banco de España, el dato anual es la media de los trimestres.
- IA recuadro 2.2 (p. 194) estudia el alquiler con datos tributarios propios. La nota no dice que use el IPVA.
- A04 da niveles en euros. A01 da un índice. Para mapas de alquiler por municipio, usa A04.
- A04 pesa 67,8 MB. T05 debe guardar un extracto pequeño en `data/processed/`, no el fichero entero.
- A07 queda excluida (fuente no oficial). La app no la cita.
- No hay una serie oficial mensual del precio de los contratos nuevos de alquiler para toda España. Las series oficiales son anuales (A01, A04, hasta 2024) o miden todos los contratos en vigor (A05). La app lo dice.
- BOL57 T5.1 usa el IPCA del alquiler, no el IPC. El dataset nuevo de Eurostat (`prc_hicp_minr`) no devolvió datos de alquiler para España.

### Bloque F — Financiación y transacciones

| ID | Serie | Fuente y tabla | Frecuencia y periodo | Obtención | Informes | Uso | Comprobación |
|---|---|---|---|---|---|---|---|
| F01 | Compraventas de vivienda registradas, por régimen y estado. Nacional, CCAA y provincias | INE, tablas 6150 (mensual) y 6155 (anual) | Mensual: 2007M01–2026M07. Anual: 2007–2025 | INE-CSV | NB p. 1 | Sit/Cau · núcleo | **Verificada.** Tabla 6150, nacional, total: 2026M07 = 61.417. Tabla 6155: 2025 = 711.543; 2024 = 640.401; 2007 = 775.300. |
| F02 | Transacciones de vivienda escrituradas ante notario: número y valor. Provincias | MIVAU, ficheros 34010110 (total), 34010180 y 34010190 (nueva y segunda mano), 34020150 (valor medio). También `VDP003_01` | Trimestral. 2004T1–2026T2 | BOL-XLS. MIVAU-CSV con aviso | BOL57 T2.7 (p. 24); IA p. 131 | Sit · núcleo | **Verificada.** T05d lee los cuatro XLS (`f02.csv`): 2T 2026 = 182.637 transacciones (19.440 de vivienda nueva y 163.197 de segunda mano); valor medio 228.036,1 €. Control con BOL57 T2.7: 2025 = 751.907; 2024 = 715.678 (suma de trimestres). El 1T 2026 está revisado: 170.920 (BOL57 daba 163.322, provisional). `VDP003_01` no se usa: `Numero_Transacciones` vale 0 en 8.613 filas. |
| F03 | Compras de vivienda por extranjeros | (a) Colegio de Registradores, ERI. (b) MIVAU, fichero 340101d0 (según residencia del comprador) | Trimestral. (a) Serie desde 2006 según NB p. 3; los gráficos de la ERI empiezan en 2013; transcrita en T05e: 2020T2–2026T2, sin el 1T 2022. (b) 2007T1–2026T2 | (a) PDF. (b) BOL-XLS | BOL57 p. 4, T2.11 (p. 31) y T2.12 (p. 32); NB p. 2 | Cau · núcleo | **Verificada** (a) en T05e (`f03.csv`, medida "Compras inscritas en el registro (% del total)", de 17 informes de la ERI, cada cifra con su página, salvo dos notas web, y la frase que la da): 1T 2026 = 13,92 %; 2T 2026 = 15,98 %. **Verificada** (b) en T05d (`f03.csv`, 2007T1–2026T2): 2T 2026 = 18.142 compras de extranjeros residentes y 11.510 de no residentes, sobre 182.637. Control con BOL57 T2.11 (extranjeros residentes y no residentes sobre el total): 16,1 % en 4T 2025 y 16,9 % en 2025. 1T 2026: 16,35 % con el dato revisado (BOL57 daba 16,5 %, provisional). |
| F04 | Hipotecas constituidas: número e importe, por naturaleza de la finca | INE, tablas 13896 (nacional y CCAA) y 3200 (nacional y provincias) | Mensual. 2003M01–2026M07 | INE-CSV | BOL57 T6.2 (p. 48); NB p. 2; IA p. 132 | Cau · núcleo | **Verificada.** T05b leyó la categoría "Viviendas" en la tabla 13896 (descarga del 2026-10-12): 2026M07 = 43.372 hipotecas sobre viviendas, como la nota de prensa del INE; total de fincas = 56.595. El importe viene en miles de euros: importe medio = 180.785 €, como la nota. |
| F05 | Hipotecas: tipo de interés medio al inicio, reparto entre tipo fijo y variable, plazo medio | INE, tablas 24457, 24456 y 24458 | Mensual. 2009M01–2026M07 | INE-CSV | IA p. 132 | Cau · núcleo | **Verificada.** Tabla 24457, total de fincas: 2026M07 = 3,31 %; 2009M01 = 5,36 %. La tabla tiene la categoría "Viviendas". Nota de prensa del INE, viviendas: 3,01 %; 62,3 % a tipo fijo; plazo medio de 26 años. |
| F06 | Euríbor a 12 meses | Eurostat, dataset `irt_st_m` (`int_rt=IRT_M12`, `geo=EA`) | Mensual. 1994-01–2026-09 | EUROSTAT | Ninguno | Cau · núcleo | **Verificada.** 2026-09 = 3,247 %; 2026-07 = 2,855 %; 1994-01 = 6,340 %. Actualizado el 06/10/2026. T05c (`f06.csv`): 1994M01–2026M09; control extra del BOE (BOE-A-2026-20519: 3,247 % en septiembre de 2026). Los tres controles cuadran. Lo calcula el EMMI, entidad privada (ficha de Eurostat de `irt_st`, secciones 3.2 y 18.1); el Banco de España lo publica en el BOE como tipo oficial de referencia. Cuenta como oficial por decisión del usuario (2026-10-13; sección 1). |
| F07 | Tipo de interés de los préstamos libres a hogares para adquisición de vivienda | Banco de España, alias SI_1_5.40 (`D_IMVTIPLV`) | Mensual. 1989M01–2026M08 | BDE-CSV | IA p. 132 | Cau · opcional | **Verificada.** T05c leyó la columna SI_1_5.40 (`f07.csv`): 2026M08 = 3,10 %. No hay otra cifra oficial para contrastarla. Si es TAE o TEDR, y si mide operaciones nuevas: sin verificar. La nota metodológica de la tabla 1.5 define el «Tipo de interés de los nuevos préstamos vivienda» como la TAE de los nuevos préstamos a hogares para adquisición de vivienda, pero no da el código de la serie: que sea SI_1_5.40, sin verificar (T07c). |
| F08 | Crédito a hogares para vivienda (% del PIB y tasa interanual), ratio de dudosidad y relación préstamo-valor | Banco de España, alias SI_1_5.56, SI_1_5.55, SI_1_5.59, SI_1_5.38 y SI_1_5.39 | Trimestral y mensual. 1988T4–2026T2 (trimestral) y 1995M12–2026M08 (tasa interanual) | BDE-CSV | IA p. 132; BOL57 T6.1, T6.3 y T7.1 | Cau · opcional | **Verificada.** T05c leyó las cinco columnas (`f08.csv`): 2026T2 = 30,24 % del PIB, 1,45 % de dudosidad, relación préstamo-valor 63,7 % y 9,6 % de préstamos con más del 80 %; tasa interanual de 2026M08 = 3,73 % en la descarga del 2026-12-07 (3,72 % hasta la del 2026-11-30: el Banco de España la revisó; el control se puso al día en T14e). Relación préstamo-valor, media de 2025 = 64,8 %, como la tabla 1.5 en PDF. |
| F09 | Lanzamientos practicados y ejecuciones hipotecarias. TSJ y provincias | CGPJ, "Efecto de la crisis en los órganos judiciales" | Trimestral. Lanzamientos desde 1T 2013; ejecuciones hipotecarias presentadas desde 1T 2007. Última edición: 2T 2026 | XLSX | BOL57 T7.2 (p. 57) | Sit · opcional | **Verificada** en T05e (`f09.csv`, libros por provincias y por TSJ) y otra vez en T12a, al pasar al 2T 2026 (revisión independiente del 2026-11-02, H1): 2T 2026 = 4.474 lanzamientos practicados (−35,7 % interanual; 1.109 por ejecución hipotecaria, −8,9 %) y 6.886 ejecuciones hipotecarias presentadas (−28,6 %), como la nota de prensa del CGPJ del 16/10/2026. Por la LAU y por otras causas, la nota da 2.244 y 1.121, y la del TSJ de Madrid, 116 y 540 en la Comunidad de Madrid; la serie y las hojas por territorio del informe trimestral del CGPJ, con fecha del 30/10/2026, dan 2.774 y 591, y 646 y 10, con el mismo total. Vale la serie: los controles de la LAU y de otras causas citan el informe, y SIT-18 avisa con las dos versiones. La hoja «Resumen» del informe da las cifras de la nota en el 2T 2026 y 2.249 por la LAU en el 1T 2026 (la serie, 2.615; la nota del 22/06/2026, 2.600). El CGPJ no explica estas diferencias (sin verificar). |
| F10 | Viviendas transmitidas por título de adquisición: compraventa, donación, herencia, permuta y otros. Nacional, CCAA y provincias | INE, Estadística de Transmisiones de Derechos de la Propiedad, tablas 6149 (mensual) y 6154 (anual) | Mensual (2007M01–2026M07) y anual (2007–2025) | INE-CSV | Ninguno | Pro · opcional | **Verificada.** T05g (descarga del 2026-10-16): tablas 6149 (mensual, España y CCAA) y 6154 (anual, también provincias), "Viviendas transmitidas según título de adquisición" en la página de resultados de la estadística. 2025: 1.129.253 viviendas transmitidas, 208.455 por herencia (201.612 en 2024) y 24.500 por donación (API del INE, DATOS_TABLA/6154, consultada el 2026-10-16); compraventas: 711.543 en 2025 (lo mismo que F01, tabla 6155) y 61.417 en julio de 2026 (nota de prensa del 25/09/2026). La nota de prensa de diciembre de 2025 (p. 1, lector automático) da 43.386 fincas transmitidas por herencia en diciembre de 2025, de todo tipo, no solo viviendas. Una herencia inscrita no es un hogar que se disuelve: incluye la vivienda que hereda el cónyuge que sigue en ella, las segundas residencias y los retrasos de inscripción. PRO-10 la usa como referencia, no como medida. |

Notas del bloque F:

- F01 cuenta compraventas inscritas en el registro. F02 cuenta escrituras ante notario. Las cifras no coinciden: ver el contraste 7.
- El Informe Anual da "más de 750.000" compraventas en 2025 y +5,1 %. La serie F02 da 751.907 y +5,1 %. Esto indica que el Banco de España usa las transacciones ante notario.
- IA p. 132 da una relación préstamo-valor de 66,4 % al hablar de 2024 y 2025, sin decir el año de la cifra ni su estadística. La tabla 1.5 da 64,8 %, igual que la media de BOL57 T6.3. No verifiqué la causa de la diferencia con el Informe Anual.
- BOL57 T2.6 (p. 23) usa la ERI de Registradores, no la serie F01 del INE. La ERI da 167.934 compraventas en el 2T 2026 y 698.684 en doce meses.
- F02 no tiene una vía automática comprobada. T05 debe probar los ficheros XLS.
- F06: las notas no citan el Euríbor. IA p. 132 trata los tipos de las hipotecas nuevas. IIPP diap. 12 trata la subida de tipos del BCE.
- BOL57 no tiene datos de tipos de interés ni de plazos de las hipotecas.
- BOL57 T7.3 y T7.4 (p. 58–59) usan las ejecuciones hipotecarias del INE, no los datos del CGPJ de F09: ver la sección 8.

### Bloque O — Oferta

| ID | Serie | Fuente y tabla | Frecuencia y periodo | Obtención | Informes | Uso | Comprobación |
|---|---|---|---|---|---|---|---|
| O01 | Viviendas libres iniciadas y terminadas. Provincias | MIVAU, ficheros 32100500 y 32101000 (mensual), 32200500 y 32201000 (anual). También `VDP005_01` | Mensual. 2008M01–2026M06. Anual: 1991–2025 | MIVAU-CSV o BOL-XLS | BOL57 T1.2 (p. 7); DEF p. 1; IA p. 133 | Cau · núcleo | **Verificada.** Cabecera desde el 2026-10-22: `CODAUTO;COMUNIDAD_AUTONOMA;CPRO;PROVINCIA;AÑO;MES;TIPO_VIVIENDA;ESTADO;VALOR` (hasta entonces, `Año;Mes_Numero;Valor;Tipo_de_Vivienda;Estado;CODAUTO;Comunidad_Autónoma;CPRO;Provincia`). Fila de control: Ceuta, libres terminadas, abril de 2008 = 1. El CSV no trae total nacional; el Boletín sí. T05d (`o01.csv`, mensual 2008M01–2026M06 y anual 1991–2025): control con BOL57 T1.2: 80.792 libres terminadas en 2025, igual que la suma de las 52 provincias y los 12 meses del CSV. 2024 = 86.609; iniciadas en 2025 = 121.827. |
| O02 | Vivienda protegida: calificaciones provisionales y definitivas (planes estatales y autonómicos). Provincias | MIVAU, ficheros 31202000 y 31205000 (mensual), 31303000 y 31306000 (anual). También `VDP007_01` | Mensual. 2008M01–2026M06. Anual: 1991–2025 | MIVAU-CSV o BOL-XLS | BOL57 T1.3 (p. 9) | Cau · núcleo | **Verificada.** T05d (`o02.csv`, mensual 2008M01–2026M06 y anual 1991–2025): hasta el 2026-10-22, el CSV llamaba "Certificación Provisional" y "Certificación Definitiva" a las calificaciones; desde entonces las da con `TIPO_TRAMITE` = "Calificación" y `ESTADO` = "Provisional" o "Definitiva" (cabecera `CODAUTO;COMUNIDAD_AUTONOMA;CPRO;PROVINCIA;TIPO_VIVIENDA;TIPO_TRAMITE;ESTADO;MES;AÑO;NUM_VIVIENDAS`), llega a marzo de 2026 y junta en la provisional las solicitudes, así que el proyecto solo toma de él la definitiva. Las definitivas de cada mes salen de la tabla 31205000, que va antes que el CSV: desde el 2026-10-22, las provincias del CSV suman 5.215 en el 1T 2026 y la tabla da 5.141 en España, en las comunidades y en las provincias (cuál es la buena, sin verificar; auditoría del 2026-10-28, A3). Dos controles comprueban que las provincias suman lo mismo que España en 2025 y en el 1T 2026. Control con BOL57 T1.2: 12.858 calificaciones definitivas en 2025. 2024 = 14.371; provisionales en 2025 = 15.503. 1T 2026 = 5.141 en la tabla 31205000 (BOL57 daba 5.215; el 1T 2025, 2.982, no cambia); que sea una revisión del MIVAU está sin verificar, porque el CSV del 22 de octubre vuelve a sumar 5.215 en sus provincias (auditoría del 2026-10-28). Canarias y sus dos provincias, 2024: las tablas anuales dicen "ND" y la mensual y el CSV ponen 0 en cada mes; esos meses se quitan. 31306000 avisa: "2003-2005: datos estimados". |
| O03 | Viviendas terminadas totales. Serie derivada: libres terminadas (O01) más calificaciones definitivas (O02) | Cálculo propio en T05d con los ficheros de O01 y O02 | Mensual. 2008M01–2026M06. Anual: 1991–2025 | Cálculo | BOL57 T1.2 y T1.4 (p. 7 y 10); DEF p. 1; IA p. 133 y 157; IIPP diap. 29 | Cau/Pro · núcleo | **Verificada.** T05d la calcula en el flujo (`o03.csv`): libres terminadas más calificaciones definitivas, por provincia, comunidad y total nacional. Control con BOL57 T1.4: 2021 = 94.728; 2022 = 89.545; 2023 = 89.320; 2024 = 100.980; 2025 = 93.650; 2021–2025 = 468.223. Cada año es la suma de sus doce meses (2008–2025). Sin Canarias ni sus dos provincias en 2024 (O02: "ND"). |
| O04 | Certificados de fin de obra: número de viviendas | MITMS, fichero 09011600 | Mensual. 1991M11–2026M06. Anual: 2021–2025 | BOLC-XLS | BOL57 T1.4 (p. 10) | Cau · opcional | **Verificada.** T05d (`o04.csv`): columna E de la hoja, que no nombra sus columnas. Control con BOL57 T1.4: 2025 = 88.254; 2024 = 97.837. Abril de 2026 = 7.243. Junio de 2026 = 11.969 (ejecución 41638942752 de `datos.yml`, 2026-11-03). |
| O05 | Visados de dirección de obra: número de viviendas | MITMS, fichero 09010600 (nacional) y tabla 21 de cada provincia (ejemplo: Barcelona, 09030810). Alternativa: Banco de España, alias SI_1_5.16 (`D_1KB52212`) | Mensual. 1991M11–2026M06. Anual: 2021–2025 | BOLC-XLS o BDE-CSV | NB p. 2; DEF p. 4; BOL57 T4.2 (p. 39); OC p. 11 | Cau/Pro · núcleo | **Verificada.** T05d (`o05.csv`): columna E de la hoja, que no nombra sus columnas; es la obra nueva porque coincide con SI_1_5.16 del Banco de España en los 414 meses comunes. 2025 = 139.016 (igual a la suma de sus meses); abril de 2026 = 10.901. Junio de 2026 = 14.603 (ejecución 41638942752 de `datos.yml`, 2026-11-03; el Banco de España llega a mayo, con el mismo valor que el MITMS: 14.289). El aviso del MITMS de publicaciones pospuestas, leído el 2026-10-14 y el 2026-10-20, ya no está el 2026-11-03. |
| O06 | Estimación del parque de viviendas: total, principales y no principales. Provincias | MIVAU, fichero `VDP002_01`. También 33100500 y 33102000 | Anual. 2001–2025 | MIVAU-CSV | Ninguno | Cau/Pro · núcleo | **Verificada.** Cabecera: `CODAUTO;Comunidad_Autónoma;CPRO;Provincia;Año;Tipo_Vivienda;Valor`. Fila de control: Ceuta y Melilla, 2001 = 45.381 viviendas (37.280 principales y 8.101 no principales). T05d (`o06.csv`, con 33102000 y 33100500 para el total nacional): 2025 = 27.099.556 (19.571.428 principales y 7.528.128 no principales); Madrid, 3.054.762. "Ceuta y Melilla" juntas no tienen código y quedan fuera. Las cifras son a 31 de diciembre de cada año (metodología de febrero de 2025, p. 3; T07b). |
| O07 | Viviendas según intensidad de uso: vacías y de uso esporádico (Censo 2021). Hasta municipio | INE, tabla 59531 | Dato único: 2021 | INE-PX | IA (nota 36) | Cau · núcleo | **Verificada.** Nacional: 26.623.708 viviendas; 3.828.307 vacías; 2.517.628 de uso esporádico. |
| O08 | Viviendas turísticas: número, plazas y porcentaje sobre las viviendas censadas | INE (estadística experimental), tablas 39364 (nacional, CCAA y provincias), 39363 (municipios), 39365 y 39366 (porcentaje) | Dos datos al año. Agosto de 2020–mayo de 2026 (13 periodos) | INE-CSV | Ninguno | Cau · núcleo | **Verificada.** Tabla 39364, nacional: mayo de 2026 = 341.001; agosto de 2024 = 403.267; agosto de 2020 = 321.496. Desde agosto de 2023, el porcentaje es sobre las viviendas del Censo 2021 (página de la estadística; T07b). |
| O09 | Precio medio del suelo urbano (€/m²), por tamaño de municipio | MIVAU, fichero `VDP004_01` | Trimestral. 2004T1–2026T2 | MIVAU-CSV | BOL57 T3.3–T3.4 (p. 36–37) | Cau · opcional | **Verificada.** Cabecera desde noviembre de 2026 (Last-Modified del 13/11; T14a): `COD_CCAA;NOM_CCAA;COD_PROV;NOM_PROV;ANIO;TRIMESTRE;TRAMO_POBLACION;PRECIO_MEDIO_SUELO_EUR_M2;NIVEL_TERRITORIAL`, con coma decimal, «n.s.» y «.» en los trimestres sin dato y filas repetidas; hasta octubre, `CODAUTO,Comunidad_Autónoma,CPRO,Provincia,Año,Trimestre,Tipo,Valor`. Fila de control: Huelva, 4T 2004, municipios de menos de 1.000 habitantes = 45,54 €/m² (la da también el fichero de noviembre). Tiene filas "TOTAL NACIONAL". Con el fichero de noviembre, `o09.csv` gana Araba/Álava (273 filas) y Asturias (406), quita 66 de "Ceuta y Melilla" juntas (sin código propio) y cambia 2.105 de sus 27.569 cifras en 0,1 €/m² como mucho. Hasta octubre (T05d) traía 745 filas con dato y sin territorio, que se quitaban: son tantas como esas 273 + 406 + 66, así que serían esas (sin verificar). No trae Ceuta ni Melilla por separado. |
| O10 | Índice de costes del sector de la construcción | MITMS, series mensuales. Alternativa: Banco de España, alias SI_1_5.14 (base 2021, construcción de edificios) | Mensual. 2005M01–2026M08 (Banco de España) | BDE-CSV | DEF (series que menciona) | Cau · opcional | **Verificada.** T05c leyó la columna SI_1_5.14 del Banco de España (`o10.csv`, índice del MITMS, construcción de edificios, base 2021): 2026M08 = 126,56. El MITMS cambia la base de 2015 a 2021. Publica la base 2015 desde mayo de 2018 y la base 2021 desde febrero de 2024 (sus metodologías); cómo enlaza la serie las bases anteriores (desde 2005M01) está sin verificar (T07b). |
| O11 | Parque de vivienda social en alquiler (% del parque total) | OCDE, Affordable Housing Database, indicador PH4.2 (gráfico PH4.2.1) | Dato puntual: 2022 o último año disponible (de 2013 a 2023 según el país) | XLSX | IIPP diap. 48 | Cau · opcional | **Verificada** en T05e (`o11.csv`, libro XLSX actualizado el 24/11/2025): España, 1,13 % (dato de 2019); media de la OCDE, 7,07 %, y de la UE, 7,99 % (países con dato). 31 países. El PDF da "menos del 2 %" para España. |

Notas del bloque O:

- Las estadísticas de vivienda son del MIVAU. Las de construcción (visados, certificados, costes) son del MITMS. Las dos usan el Boletín online, con rutas distintas.
- O03 es la serie de viviendas terminadas que elige el proyecto: ver el contraste 2.
- O05: el MITMS avisaba de publicaciones pospuestas por una incidencia técnica al leer su página el 2026-10-14 y el 2026-10-20. El 2026-11-02 y el 2026-11-03 ya no hay aviso, y junio de 2026 salió el 30/10/2026 (`docs/fuentes.md`). CAU-08 y PRO-09 citan el aviso solo mientras los visados acaben en mayo de 2026; si el MITMS vuelve a avisar, hay que poner al día las constantes `PERMITS_*` de `src/charts/oferta.py`. Comprueba el último mes disponible en el MITMS antes de usar la serie.
- O08: las fechas de referencia cambiaron en 2024, de febrero y agosto a mayo y noviembre. No compares un dato de agosto con uno de mayo sin avisarlo.
- O08 mide viviendas turísticas anunciadas. IIPP diap. 40 mide su peso en el alquiler (10,8 %). Son medidas distintas.
- O06: IA p. 153 trata el uso residencial del parque. La nota no dice qué fuente usa.

### Bloque D — Demografía y demanda

| ID | Serie | Fuente y tabla | Frecuencia y periodo | Obtención | Informes | Uso | Comprobación |
|---|---|---|---|---|---|---|---|
| D01 | Hogares por tamaño | INE, Estadística Continua de Población, tablas 60135 (nacional), 60131 (CCAA) y 60133 (provincias). Tamaño medio: 60136, 60132 y 60134 | Trimestral. 1 de enero de 2021–1 de octubre de 2026 | INE-CSV | DEF p. 1–2; IA p. 157; NB p. 2; PROH | Cau/Pro · núcleo | **Verificada.** Tabla 60135, total: 1 ene 2021 = 18.539.223; 1 ene 2025 = 19.520.751; 1 jul 2025 = 19.639.045; 1 ene 2026 = 19.761.683; 1 jul 2026 = 19.884.367; 1 oct 2026 = 19.953.529. El INE revisó las cuatro de 2025 y 2026 al publicar el 1 de octubre de 2026 (entre las descargas del 2026-11-03 y el 2026-11-30): daban 19.521.046, 19.636.275, 19.762.059 y 19.874.860. Las nuevas, comprobadas el 2026-12-07 en la descarga y en la API JSON del INE (`DATOS_TABLA/60135`); los controles se pusieron al día en T14c. |
| D02 | Hogares, serie larga de la EPA | INE, tabla 65269 | Trimestral. 2002T1–2026T2 | INE-CSV | Ninguno | Cau/Pro · núcleo | **Verificada.** Total, en miles: 2026T2 = 19.998,0; 2002T1 = 14.333,6. No es una serie continua: la EPA usa la población del Censo 2021 desde el 1T 2021 sin rehacer los trimestres anteriores (nota de prensa del INE del 19/04/2024), y del 4T 2020 al 1T 2021 los hogares bajan en 207.800 (un 1,1 %). CAU-09 y CAU-17 lo avisan (T07b y T07c). |
| D03 | Población residente | INE, tablas 56934 (definitiva, nacional), 56945 (definitiva, provincias) y 59583 (provisional, nacional) | Trimestral desde 2021; semestral antes. 56934: 1 de enero de 1971–1 de enero de 2026. 59583: 1 de abril de 2026–1 de octubre de 2026 (descarga del 2026-12-07; donde las dos tablas dan el mismo trimestre, con la misma cifra, D03 se queda con la definitiva) | INE-CSV | OC p. 16 | Cau/Pro · núcleo | **Verificada.** 1 ene 2025 = 49.128.297 (definitiva). 1 jul 2026 = 49.805.419 (provisional; daba 49.801.559 hasta la descarga del 2026-11-03, y el INE la revisó al publicar el 1 de octubre de 2026). La nueva, comprobada el 2026-12-07 en la descarga y en la API JSON del INE (`DATOS_TABLA/59583`); el control se puso al día en T14c. |
| D04 | Población por país de nacimiento (España o extranjero) | INE, tablas 79276 (definitiva) y 79273 (provisional) | Trimestral desde 2021; semestral antes. 79276: 1 de enero de 2002–1 de enero de 2025 | INE-CSV | Ninguno | Cau · núcleo | **Verificada.** Tabla 79276, total: 1 ene 2025 = 49.128.297; 1 ene 2002 = 41.035.271. La tabla separa nacidos en España y en el extranjero. No leí esos valores ni la tabla 79273. |
| D05 | Saldo migratorio exterior | INE, tabla 69758 (Estadística de Migraciones y Cambios de Residencia) | Anual. 2021–2024 | INE-CSV | Ninguno | Cau/Pro · núcleo | **Verificada.** 2021 = 191.094; 2022 = 727.005; 2023 = 642.296; 2024 = 626.268. |
| D06 | Edad media de emancipación | Eurostat, dataset `yth_demo_030` | Anual. 2000–2025 | EUROSTAT | Ninguno | Sit · núcleo | **Verificada.** España: 2025 = 30,2 años; 2024 = 30,0 años; 2000 = 29,4 años. T05c (`d06.csv`): España 2000–2025 y UE 2002–2025. Los tres controles cuadran. |
| D07 | Jóvenes que viven con sus padres (% de cada grupo de edad, de 16 a 34 años) | Eurostat, dataset `ilc_lvps08` | Anual. España 2004–2025; UE 2010–2025 | EUROSTAT | Ninguno | Sit · núcleo | **Verificada** el 2026-10-13 con el lector (API de Eurostat, España y UE, ambos sexos): España, de 18 a 34 años: 2025 = 68,7 %; 2008 = 53,0 %. De 25 a 34 años: 2025 = 50,2 %. De 25 a 29 años: 2025 = 69,8 %. UE, de 18 a 34 años: 2025 = 49,8 % (estimación de Eurostat hasta 2018). Grupos del dataset: 16–19, 16–24, 16–29, 18–24, 18–34, 20–24, 20–29, 25–29 y 25–34 años. Título del dataset (06/05/2026): "Persons living with their parents or contributing/benefiting from the household income (population aged 18 to 34 years)", aunque trae grupos de 16 a 34 años. T05f (`d07.csv`, 339 valores): los seis controles cuadran, también el 66,1 % de 25 a 29 años de 2020 (contraste 11). Eurostat no da los grupos de 16 a 19, de 16 a 24 y de 16 a 29 años de España en 2013; los de SIT-19 están completos. Definición de Eurostat (Statistics Explained, "Young people - housing conditions", 2026-10-14), traducida y en inglés en `metadatos.json`: cuenta también a quien trabaja o estudia fuera de casa en ciertos casos (contraste 11). |
| D08 | Población por sexo, edad y tamaño del hogar, en viviendas familiares y en establecimientos colectivos (Censo 2021) | INE, Censo de Población y Viviendas: microdatos del fichero de personas (muestra del 10 % de los hogares), con su diseño de registro, para las personas por sexo, edad y tamaño del hogar; tablas 59552 (población en establecimientos colectivos por edad y sexo) y 59535 (hogares según su tamaño por estructura del hogar), y la nota de prensa de resultados sobre hogares y viviendas (personas según el número de miembros del hogar, p. 2) | Dato único: 1 de enero de 2021 | INE-PX, ZIP, Manual | Ninguno | Pro · opcional | **Verificada.** Microdatos del fichero de personas del Censo 2021 (descarga del 2026-10-16, ejecución 38940872916; tratados en la 38967215635): 4.707.186 personas de 1.853.662 hogares de la muestra, sin factor de elevación; por 10, 47.071.860 personas en viviendas familiares, frente a 47.066.972 del censo completo (nota de prensa del 30/06/2023, p. 2). Por tamaño del hogar, la muestra se aparta del censo completo entre un −0,2 % y un +0,4 %; en las personas solas por sexo y grupo de edad (tabla 59535), entre un −0,5 % y un +0,3 %. Tabla 59552: 333.826 personas en establecimientos colectivos (158.279 hombres y 175.547 mujeres). Tabla 59535: 18.539.223 hogares; 5.001.166 de una persona, 2.089.175 de ellos de 65 años o más (el 70,8 %, mujeres). Nota de prensa (p. 1 y 2): 7.651.498 personas en 1.373.110 hogares de 5 o más personas (5,57 de media) y 47.400.798 habitantes. Es el insumo de la Proyección de hogares del INE (metodología de junio de 2026, sección 3: el Censo 2021 da "la población en viviendas familiares por tamaño del hogar, sexo, edad y provincia"; lector automático, 2026-10-14). Ninguna tabla predefinida del Censo 2021 ni de la ECP cruza tamaño del hogar, sexo y edad (listas de tablas de personas, hogares y establecimientos colectivos del censo y de resultados de la ECP, leídas el 2026-10-16), y la API del Censo 2021 dio 404 desde GitHub Actions (sección 2, INE-CENSO). El INE usa 10 grupos, dos sexos por cinco edades (menos de 20, 20–39, 40–59, 60–79 y 80 o más): D08 da la edad simple y T08b agrupa. |
| D09 | Nacimientos por año | INE, Movimiento Natural de la Población: tablas 6526 (mensual, por lugar de inscripción, serie histórica), 6524 (mensual, por residencia de la madre) y 6506 (anual, por residencia de la madre y sexo). Nacional y provincias | Anual. 1941–1974 por lugar de inscripción (6526); desde 1975, por residencia de la madre (6524 y 6506) | INE-CSV | Ninguno | Pro · opcional | **Verificada.** T05g (descarga del 2026-10-16): 318.005 nacimientos en 2024, 341.315 en 2020 y 427.595 en 2014 (tabla 6506; nota de prensa del MNP 2024, datos definitivos, 19/11/2025); los doce meses de 2024 de la 6524 suman lo mismo. 1964 es el año con más nacimientos desde 1941: 694.625, la suma de sus doce meses en la 6526 (API del INE, DATOS_TABLA/6526, consultada el 2026-10-16). Generaciones del baby boom en PRO-10: 1958–1977, los años seguidos con más de 650.000 nacimientos (1957: 643.317; 1958: 650.039; 1977: 656.357; 1978: 636.892), decisión de T05g (`DECISIONS.md`); un control de D09 falla si una revisión del INE mueve el tramo. El INE no define el término: su exposición "Los años del baby boom español" (https://www.ine.es/expo_anuarios/1945-1975.html, leída el 2026-10-16) habla de "un aumento sustancial de los nacimientos" "entre mediados de los años 50 y 1975", y la nota de prensa de las proyecciones 2026–2076 no lo usa. Hasta 1974, por lugar de inscripción (6526); desde 1975, por residencia de la madre (6524 y 6506). Tablas de la página de nacimientos del MNP (INEbase, leída el 2026-10-16): 6526 y 6527 (1941–1974), 6524 y 6525 (desde 1975) y 6506 y 6507 (anuales). |

Notas del bloque D:

- D01 empieza en 2021. D02 da la historia desde 2002. Son operaciones distintas y no coinciden en nivel. No las unas sin un enlace explícito.
- D03: la tabla 56934 es trimestral desde 2021 y semestral antes. Para los últimos trimestres, añade la tabla provisional 59583.
- D05 empieza en 2021. No verifiqué la serie de migraciones anterior a 2021.
- D06 y D07 miden la emancipación de dos formas: la edad media a la que los jóvenes dejan el hogar de sus padres (D06) y el % que sigue en él a cada edad (D07). La Encuesta Continua de Hogares del INE daba otro nivel hasta 2020: contraste 11.

### Bloque R — Renta, tenencia y acceso

| ID | Serie | Fuente y tabla | Frecuencia y periodo | Obtención | Informes | Uso | Comprobación |
|---|---|---|---|---|---|---|---|
| R01 | Accesibilidad: precio de la vivienda entre renta bruta por hogar (años) y esfuerzo teórico anual sin deducciones (%) | Banco de España, alias SI_1_5.43 (`D_TKB57110_IPV`) y SI_1_5.44 (`D_TKB57210_IPV`) | Trimestral. 1987T1–2026T2 | BDE-CSV | BOL57 T6.6 (p. 53) | Sit/Pro · núcleo | **Verificada** en la tabla 1.5 en PDF (08/10/2026): 2025 = 7,6 años y 34,3 %; II-26 = 8,4 años y 38,0 %. T05c (`r01.csv`): 2026T2 = 8,36 años y 38,01 %; las cifras anuales del PDF son la media de los cuatro trimestres (2025: 7,60 y 34,31). Insumos: nota metodológica, p. 6 y 7 (sección 1); con el número impreso de cada página, T08 leyó p. 5 y 6. La app cita las entradas por su nombre. |
| R02 | Renta disponible bruta de los hogares | INE, tabla 62275 (hogares e ISFLSH, saldos contables) | Trimestral. 1999T1–2026T2 (descarga del 2026-10-12) | INE-CSV | BOL57 T6.5 (p. 51) | Cau/Pro · núcleo | **Verificada.** 1999T1 = 89.188 millones de euros. 2026T1 = 254.710 en BOL57 y en la primera lectura; el INE lo revisó a 253.293 al publicar 2026T2 (30-09-2026). |
| R03 | Renta neta media por hogar. Nacional y CCAA | INE, tabla 9949 (Encuesta de Condiciones de Vida) | Anual. 2008–2025 (año de la encuesta) | INE-CSV | Ninguno | Cau · núcleo | **Verificada.** Nacional: 2025 = 38.994 €; 2008 = 28.787 €. |
| R04 | Renta media por persona y por hogar. Provincias e islas | INE (estadística experimental), tabla 53689 (Atlas de Distribución de Renta de los Hogares) | Anual. 2015–2023 | INE-CSV | Ninguno | Sit · núcleo | **Verificada.** Nacional, renta neta media por persona: 2023 = 15.036 €. En esta tabla, el dato nacional de 2015 a 2020 está vacío. |
| R05 | Ganancia media anual por trabajador. Nacional y CCAA | INE, tabla 28192 (Encuesta Anual de Estructura Salarial) | Anual. 2008–2024 | INE-CSV | Ninguno | Cau · núcleo | **Verificada.** Nacional: 2024 = 29.540,26 €; 2008 = 21.883,42 €. |
| R06 | Régimen de tenencia de la vivienda principal (% de hogares) | INE, tablas 9994 (por edad y sexo) y 9997 (por CCAA) | Anual. 2004–2025 | INE-CSV | IA p. 141–153 (sección sin leer al detalle) | Sit · núcleo | **Verificada.** Propiedad: 2025 = 73,3 %; 2004 = 79,5 %. |
| R07 | Régimen de tenencia en la UE (% de población) | Eurostat, dataset `ilc_lvho02` | Anual. 2007–2025, con ruptura de serie en 2009 | EUROSTAT | Ninguno | Sit · opcional | **Verificada.** España 2025: propietarios, 73,6 %; inquilinos, 26,4 % (17,4 % a precio de mercado). Inquilinos en 2007: 19,4 %. T05c (`r07.csv`): 6 regímenes, UE de 27 y sus 27 países, 2003–2025. Los cuatro controles cuadran. Eurostat marca 148 valores con ruptura de serie (columna `bandera`). |
| R08 | Sobrecarga del coste de la vivienda (% de población) | Eurostat, datasets `ilc_lvho07a` (total) y `ilc_lvho07c` (por tenencia) | Anual. `ilc_lvho07c`: 2007–2025. `ilc_lvho07a`: 2004–2025 | EUROSTAT | Ninguno | Sit · núcleo | **Verificada.** España 2025: total, 7,2 %; inquilinos a precio de mercado, 26,8 % (35,9 % en 2007). T05c (`r08.csv`): total desde 2004 e inquilinos a precio de mercado desde 2007 en España; UE desde 2010. Los tres controles cuadran y los 35 totales que dan los dos datasets coinciden. Definición del glosario de Eurostat en `metadatos.json`. |
| R09 | Tasa de hacinamiento (% de población): total, por edad y por umbral de pobreza | Eurostat, dataset `ilc_lvho05a` | Anual. España 2004–2025; UE 2010–2025 | EUROSTAT | Ninguno | Sit · núcleo | **Verificada** el 2026-10-13 con el lector (API de Eurostat, ambos sexos, total de renta): España, total: 2025 = 9,5 %; 2018 = 4,7 %; 2004 = 13,6 %. De 15 a 29 años: 2025 = 16,2 %; 2018 = 8,4 %. UE, total: 2025 = 16,8 % (estimación de Eurostat hasta 2018). Noticia de Eurostat del 29/09/2026: jóvenes de 15 a 29 años de la UE, 26,9 % en 2025. Definición (nota de la noticia): el hogar no tiene una habitación para el hogar, una por pareja, una por persona sola de 18 años o más y una por cada dos personas del mismo sexo de 12 a 17 años, entre otras reglas. T05f (`r09.csv`): 16 grupos de edad por tres umbrales de pobreza (total, por debajo y por encima del 60 % de la renta mediana), sin huecos. Los siete controles cuadran. Definición del glosario de Eurostat ("Overcrowding rate", versión del 06/07/2021), traducida y en inglés en `metadatos.json`. |
| R10 | Viviendas principales por tamaño del hogar y superficie útil (Censo 2021) | INE, tablas 59519 (nacional) y 59524 (CCAA y provincias) | Dato único: 1 de enero de 2021 | INE-PX | Ninguno | Sit · opcional | **Verificada.** Tabla 59519, total: 18.536.616 viviendas principales convencionales; 167.134 de menos de 30 m² y 188.139 sin superficie ("No consta"). Tramos de superficie: menos de 30 m², 30–45, 46–60, 61–75, 76–90, 91–105, 106–120, 121–150, 151–180 y más de 180 m². Tamaño del hogar: de 1 a "5 o más" personas. T05f (`r10.csv`, 5.184 filas): la 59524 da España, las 19 comunidades y las 52 provincias en una sola columna ("Comunidad Autónoma y Provincia"), y el nivel de cada fila sale de G01 por código y nombre. Sus 72 cifras de España coinciden con la 59519; las provincias suman 18.536.616, y las comunidades también. |
| R11 | Viviendas familiares por tipo: convencionales y alojamientos (chabolas, caravanas y similares), por tamaño del municipio (Censo 2021) | INE, tabla 59515 y nota de prensa del Censo de Población y Viviendas (personas en alojamientos, p. 2) | Dato único: 1 de enero de 2021 | INE-PX, Manual | Ninguno | Sit · núcleo | **Verificada.** Tabla 59515: 2.607 alojamientos (categoría 1.12, dentro de las viviendas principales), frente a 18.536.616 viviendas principales convencionales; 768 en municipios de 50.001 a 100.000 habitantes y 115 en los de más de 500.000. Nota de prensa del 30/06/2023 (p. 1 y 2): 2.607 hogares y 7.199 personas residen en alojamientos ("chabolas, caravanas…"). T05f (`r11.csv`): 5 tipos de vivienda por 12 tamaños de municipio, con el total; las personas residentes (columna `medida`) están transcritas de la nota (p. 2): 7.199 en alojamientos, 47.059.773 en viviendas convencionales y 47.066.972 en total. Los ocho controles cuadran. 2.019 de los 2.607 alojamientos (77,4 %) están en municipios de más de 20.000 habitantes. |
| R12 | Personas sin hogar atendidas en centros: por sexo, comunidad y lugar de pernoctación | INE, Encuesta sobre las personas sin hogar (EPSH), tablas 54265 (sexo por comunidad) y 54070 (lugar de pernoctación por sexo), y nota de prensa (comparación con la edición anterior, p. 12) | Dato de 2022 (febrero y marzo). Ediciones anteriores: 2005 y 2012 (de 2012, solo el total, de la nota de 2022) | INE-PX, Manual | Ninguno | Sit · núcleo | **Verificada.** Tabla 54265: 28.552 personas (21.900 hombres y 6.652 mujeres); Andalucía, 5.539. Tabla 54070: 4.508 duermen en el espacio público y 2.769 en alojamientos de fortuna. Nota de prensa del 19/10/2022 (p. 1, 2 y 12): un 24,5 % más que en 2012 (22.938) y 86,6 por cada 100.000 habitantes. Ámbito (p. 13): personas de 18 años o más usuarias de centros de alojamiento o de restauración de los municipios de más de 20.000 habitantes. T05f (`r12.csv`): la 54070 da España (tres sexos por nueve lugares, con el total) y la 54265, las 19 comunidades por sexo; el total de 2012 (22.938) está transcrito de la nota (p. 12). Los nueve controles cuadran, también el +24,5 % desde 2012 y las 7.277 personas que durmieron en el espacio público o en alojamientos de fortuna (p. 1). |
| R13 | Plazas de alojamiento para personas sin hogar: existentes y ocupadas (media diaria), por comunidad | INE, Encuesta de centros y servicios de atención a las personas sin hogar (ECAPSH), tabla 75682 y nota de prensa (serie bienal de plazas) | Bienal. 2006–2024 | INE-PX, Manual | Ninguno | Sit · opcional | **Verificada.** Tabla 75682, total nacional de 2024: 39.888 plazas existentes y 34.145 ocupadas (85,6 %); el 25 % de las ocupadas, por mujeres. Nota de prensa del 26/09/2025: 2006 = 13.033 existentes y 10.829 ocupadas; 2022 = 26.690 y 21.684. Desde 2022, las plazas ocupadas son las de personas de 18 años o más (la capacidad cuenta todas las plazas), y en 2024 el 26,2 % de los centros atendía solo a inmigrantes. T05f (`r13.csv`): 2024 por comunidad, de la 75682 (cinco indicadores); 2006–2022, solo España, transcritas del gráfico de la nota de 2024 (página web: el PDF no se pudo abrir), y 2020 y 2022 cotejadas con sus notas (p. 5 y p. 3). Los 13 controles cuadran, también la ocupación de 2018, 2020 y 2022 y las variaciones que dan las notas. La nota de 2024 da 21.298 plazas en centros para inmigrantes, un 100,9 % más que en 2022. |
| R14 | Titulares de viviendas y viviendas que tienen, por número de viviendas del titular (1; 2 a 5; 6 a 10; 11 a 25; 26 a 100; más de 100) y por tipo de titular (persona física, persona jurídica privada, persona jurídica pública y otros). España sin el País Vasco ni Navarra, comunidades y provincias (el Catastro da también municipios, que no entran) | Dirección General del Catastro (Ministerio de Hacienda), estadística de titularidad, "Padrón urbano - Uso residencial": sujetos pasivos del IBI e inmuebles urbanos de uso residencial | Anual: foto de primeros de octubre, publicada en noviembre (metodología). Hay ficheros de 2024, 2025 y 2026 (T05h); el de 2026 lleva fecha del 13/10/2026 | CATASTRO-CSV: `P_SPI_total_V` (España), `P_SPI_aut_V` (comunidades) y `P_SPI_prov_V` (provincias) de 2024, 2025 y 2026 | Ninguno | Sit · núcleo | **Verificada** en T05i (`r14.csv`, nueve ficheros, 2026-10-26): España 2026 = 17.137.186 titulares y 24.332.088 viviendas; 12.672.788 personas físicas con una sola vivienda (el 76,1 % de las personas físicas titulares) y 625 personas jurídicas privadas con más de 100 viviendas, que tienen 260.983. Son cifras del propio fichero: el Catastro no las publica en otro sitio («El Catastro en cifras» da todos los titulares y los inmuebles urbanos, no los de uso residencial). Las leyó T05h con un flujo aparte, y el tratamiento las obtiene de los ficheros que bajó `datos.yml`, idénticos (el sha256 del manifiesto). Confirmado en los nueve ficheros, y el tratamiento lo comprueba en cada ejecución (`docs/HALLAZGOS-T05.md`): los tramos no son acumulados (en cada fila suman el total, y las viviendas por titular de cada tramo caen dentro de él); cada ámbito cuenta a un titular una vez dentro de su territorio (las viviendas de comunidades y provincias suman las de España; los titulares, no: las comunidades suman 1.002.775 más en 2026); y hay ficheros de 2024, 2025 y 2026. La metodología de sujetos pasivos e inmuebles (sección 9) define al titular como el sujeto pasivo del IBI (p. 1 y 2) y no separa la vivienda principal. Antes, en T03e y T05h, parcial: se leyeron la página, las metodologías y copias de los ficheros. |

Notas del bloque R:

- R01 es la fuente original de BOL57 T6.6. Usa la serie del Banco de España, no la tabla del boletín.
- En la tabla 1.5 del Banco de España, el dato anual es la media de los cuatro trimestres. Lo comprobé con BOL57 T6.6 y T6.3.
- R03 es el año de la encuesta. La renta es la del año anterior.
- R04 tiene tablas por municipio, distrito y sección censal. No listé sus números de tabla.
- R05 cubre el hueco de "salarios por comunidad" del INDEX. R04 cubre la renta por provincia.
- R06 mide hogares. R07 mide población. No son la misma cifra.
- R06: la tabla 9994 mide hogares, no personas (T05b, títulos de las tablas 9994 y 9997 en ine.es, 2026-10-12).
- R07 y R08 permiten comparar España con otros países: cambia el filtro `geo`.
- R09 y R10 miden el espacio de dos formas: habitaciones según quién vive en el hogar (Eurostat, cada año) y m² útiles por persona (Censo 2021, por provincia). No dan la misma cifra.
- R11 es la única cifra oficial nacional de chabolas que encontré (T03c): el Censo 2021 cuenta los alojamientos con población. No hay una estadística periódica del chabolismo (sección 8).
- R12 cuenta a las personas sin hogar que usan los centros, no a todas. R13 cuenta plazas, no personas: más plazas no es más personas sin hogar.
- R14 cuenta titulares fiscales: los sujetos pasivos del IBI, quienes figuran como contribuyentes, sin distinguir el derecho ni el porcentaje de participación (metodología, p. 1 y 2), así que R14 no es el número de personas propietarias. La metodología no dice cuántos titulares cuenta una vivienda con varios dueños (revisión de T05i). Los tramos son los del Catastro: no separa 2 viviendas de 3 a 5 ni da 6 a 20, que eran los tramos del pedido del usuario (1, 2, 3 a 5, 6 a 20 y más de 20).
- R14 no cubre el País Vasco ni Navarra, que tienen catastro propio; R06 sí los cubre. Tampoco miden lo mismo: R06 cuenta hogares por la tenencia de su vivienda principal, y R14, titulares de inmuebles de uso residencial, sean o no vivienda principal: la metodología de sujetos pasivos e inmuebles no define el uso residencial ni separa la vivienda principal (T05i).
- Con R14 se cuentan los grandes tenedores de la Ley 12/2023 por número de viviendas (artículo 3 k: más de diez inmuebles urbanos de uso residencial), pero no por superficie (más de 1.500 m²) ni con el umbral de cinco que una comunidad puede fijar en una zona tensionada.
- Otra medida oficial, que no es R14: con datos de la AEAT de 2024, el 76,1 % de los arrendadores tiene una vivienda (IIPP diap. 39). Cuenta a quien alquila, no a todos los propietarios.

### Bloque Y — Proyecciones

| ID | Serie | Fuente y tabla | Frecuencia y periodo | Obtención | Informes | Uso | Comprobación |
|---|---|---|---|---|---|---|---|
| Y01 | Proyección de hogares por tamaño. Nacional, CCAA y provincias | INE, tabla 54562 | Anual (1 de enero). 2026–2041 | INE-CSV | PROH p. 1–4 | Pro · núcleo | **Verificada.** Nacional, total: 2041 = 21.943.397; 2040 = 21.867.217. |
| Y02 | Proyecciones de población por sexo y edad | INE, tablas 36643 (nacional, 2026–2076) y 36680 (CCAA, 2026–2041) | Anual (1 de enero) | INE-CSV | PROH (series que menciona) | Pro · núcleo | **Verificada.** Tabla 36643, total: 2026 = 49.590.099; 2076 = 52.972.994. T05g: la 36643 se trata por edad simple, de 0 a "100 y más años"; las edades de 2076 suman el total. |
| Y03 | Migración exterior proyectada: inmigraciones y emigraciones por sexo, edad y año | INE, tablas 36649 (inmigraciones) y 36651 (emigraciones) | Anual. 2026–2075 | INE-CSV | PROH (limitaciones) | Pro · núcleo | **Verificada.** Tabla 36649, inmigraciones del extranjero: 2026 = 1.349.419; 2075 = 797.400. Tabla 36651, emigraciones al extranjero (leída en T08, 2026-10-15, en el CSV del INE): 2026 = 734.043; 2040 = 543.249; 2075 = 557.609. PRO-07 calcula el saldo (2026 = 615.376). |
| Y04 | Escenarios de déficit de vivienda 2026–2037 | CaixaBank Research, informe DEF | No es una serie | Manual | DEF p. 7–9 del PDF | Pro · excluida | **Verificada** con la nota: máximos de unas 922.000 (2029), 900.000 (2028) y 931.000 (2029) viviendas. **Excluida** (2026-10-12): fuente no oficial (CaixaBank Research). `docs/PLAN-APP.md` la sustituye por escenarios propios con datos oficiales. |
| Y05 | Previsión del precio de la vivienda para 2026 | CaixaBank Research, informe NB | No es una serie | Manual | NB p. 1 | Pro · excluida | **Verificada** con la nota: 13,5 %, con sesgo bajista. La nota no dice qué indicador mide: probablemente el valor de tasación. **Excluida** (2026-10-12): fuente no oficial (CaixaBank Research). La app no publica previsiones de precio. |
| Y06 | Defunciones proyectadas por sexo, edad y generación | INE, Proyecciones de Población, resultados nacionales: tablas 36647 (por sexo, edad y año) y 36646 (por sexo, generación y año) | Anual. 2026–2075 | INE-CSV | Ninguno | Pro · opcional | **Verificada.** T05g (descarga del 2026-10-16): las tablas 36647 (por edad) y 36646 (por generación) son de la proyección 2026–2076 (Last-Modified del 17/06/2026, años 2026–2075) y dan los mismos totales. Defunciones, en miles: 450,8 (2026), 540,3 (2040), 547,8 (2041), 682,6 (2063), 683,3 (2064, el máximo) y 650,6 (2075), las del gráfico de la nota de prensa del 17/06/2026 (https://www.ine.es/dyngs/Prensa/PROP20262076.htm, leída el 2026-10-16), que dice que crecerían "hasta alcanzar su valor máximo en 2064". En 2026, las edades y las generaciones suman el total. Edades de 0 a "99 y más años" (Y02 llega a "100 y más años"); generaciones de "1926 y anteriores" a 2075. La generación más antigua de cada año de la 36646 suma también las anteriores, aunque desde 2027 su etiqueta solo da el año: en 2058, "1958" da unas 50.400 defunciones y "1959", unas 15.600. Un control lo comprueba con las defunciones de 99 y más años de la 36647 (revisión de T05g). Por provincias, 2026–2041: tablas 36729 y 36730 (sin descargar). |

Notas del bloque Y:

- Y01 es la tabla de INEbase que pedía T02. Una sola tabla contiene el dato nacional, las CCAA y las provincias.
- Y01 es una proyección de continuidad de tendencias. No es una previsión. La app debe decirlo.
- Y02: las proyecciones por provincia están en INEbase. T03d vio el 2026-10-14 la lista de la proyección 2026–2041 por provincias, sin abrir las tablas: 36725 a 36738 (población por sexo y edad en la 36726; defunciones en la 36729 y la 36730).
- Y02 por edad: hoy `y02.csv` solo da totales por sexo. PRO-11 necesita la población por sexo y edad hasta 2076 (tabla 36643): T05g amplía el tratamiento.
- Y04 e Y05 son estimaciones de un banco: excluidas (fuente no oficial, 2026-10-12). La app no las muestra.
- Los gráficos de DEF no traen datos. De Y04 solo hay las cifras del texto.

### Bloque G — Geografía

| ID | Serie | Fuente y tabla | Frecuencia y periodo | Obtención | Informes | Uso | Comprobación |
|---|---|---|---|---|---|---|---|
| G01 | Códigos de provincias, CCAA y municipios | INE, relación de códigos de CCAA y provincias y relación de municipios (fichero `diccionario26.xlsx`, a 1 de enero) | Sin periodo | Página web y XLSX | Ninguno | Todas · núcleo | **Verificada.** 52 provincias. Ceuta es 51 y Melilla es 52. T05e (`g01.csv`): 19 comunidades, 52 provincias y 8.132 municipios, como la página de cifras del INE (Andalucía, 785; Castilla y León, 2.248; Burgos, 371). |
| G02 | Límites de provincias y CCAA para mapas | IGN, Líneas límite (SIGLIM) del centro de descargas del CNIG a 21-10-2020, en Web Mercator en la página de SERPAVI (MIVAU) | Sin periodo | ZIP | Ninguno | Todas · núcleo | **Verificada** en T05e (`g02.csv`, `g02_provincias.geojson` y `g02_ccaa.geojson`): 52 provincias y 19 comunidades, con el código del INE en el campo `CodINE`. Licencia CC BY 4.0 del IGN (sección 6). |

## 4. Contrastes entre fuentes y fuente elegida

Regla del proyecto (ver `docs/DECISIONS.md`): si dos fuentes difieren, la app muestra las dos y explica la diferencia.
Esta sección fija la fuente principal de cada tema.

### Contraste 1. Precio de compra: tres indicadores

- **Fuente elegida para la evolución**: P01 (IPV del INE). Es la estadística oficial de precios de compraventa y tiene desglose por CCAA.
- **Fuente elegida para el nivel en €/m² y el territorio**: P03 (valor tasado del MIVAU). Empieza en 1995 y llega a provincia y municipio.
- **Fuente de contraste**: P05 (ventas repetidas, Registradores). Registradores es fuente oficial (decisión del usuario, 2026-10-12).
- Datos del 2T 2026, variación interanual: INE, 12,2 % (calculado: 111,095 / 99,043); MIVAU, 12,5 % (calculado en T05d desde P03: 2.355,0 / 2.093,5 €/m², +12,49 %); Registradores, 16,7 % (ERI).
- La app muestra los tres indicadores y explica qué mide cada uno.

### Contraste 2. Viviendas terminadas en 2025

- **Fuente elegida**: O03 (libres terminadas más calificaciones definitivas, MIVAU).
- Dato de BOL57 (T1.2 y T1.4, p. 7 y 10): 93.650 viviendas en 2025 (80.792 libres y 12.858 protegidas). En 2024: 100.980. Variación: −7,3 %.
- Banco de España (IA p. 133): 92.000 y −9 %. El Informe cerró datos el 1 de junio de 2026. No verifiqué la causa de la diferencia: puede ser una revisión posterior.
- CaixaBank (DEF) da otra cifra, con una estimación propia del 4T 2025. Fuente no oficial: la app no la muestra (regla del 2026-10-12).
- Certificados de fin de obra (O04): 88.254 en 2025 (−9,8 %). Es otra estadística del MITMS, con datos de los Colegios de Arquitectos Técnicos.
- La app muestra O03 y la cifra del Banco de España, y dice que la causa de la diferencia no está verificada. O04 es un dato de apoyo.
- Las sumas anuales son elaboración propia a partir de los trimestres de BOL57.

### Contraste 3. Déficit de vivienda acumulado 2021–2025

- **Fuente elegida**: cálculo propio. Déficit = aumento de hogares (D01) − viviendas terminadas (O03).
- Control: hogares del 1 de enero de 2021 al 1 de enero de 2026, +1.222.836. Viviendas terminadas de 2021 a 2025, 468.223. Déficit: 754.613.
- Banco de España (IA p. 157; IIPP diap. 29): unas 750.000. El cálculo propio reproduce esta cifra.
- CaixaBank (DEF) da otra cifra, con el 4T 2025 estimado. Fuente no oficial: la app no la muestra (regla del 2026-10-12).
- La app muestra el cálculo propio y la cifra del Banco de España.
- Límites que la app debe decir: el cálculo no descuenta segundas residencias, viviendas turísticas ni compras de no residentes. Un déficit nacional no mide la tensión de cada ciudad.

### Contraste 4. Creación de hogares

- **Fuente elegida**: D01 (Estadística Continua de Población). Es la base de las cifras de los informes.
- Control: 2025, +241.013 (IA: 240.000). Media de 2021 a 2024, 245.456 al año (IA: 245.000). Doce meses hasta el 1 de julio de 2026, +238.585 (NB: 239.000).
- Para años anteriores a 2021, usa D02 (EPA) y avisa del cambio de fuente.

### Contraste 5. Compras de extranjeros

- **Fuente elegida para el porcentaje**: F03 (a), Registradores. Es la decisión de T02, recuperada el 2026-10-12: Registradores es fuente oficial (decisión del usuario). Datos: 13,92 % en el 1T 2026 (BOL57 p. 4 y T2.12, p. 32) y 15,98 % en el 2T 2026 (ERI).
- **Fuente de contraste**: F03 (b), escrituras ante notario del MIVAU. BOL57 T2.11 (p. 31) da 16,5 % en el 1T 2026 (dato provisional), 16,1 % en el 4T 2025 y 16,9 % en el conjunto de 2025 (elaboración propia).
- En el mismo trimestre (1T 2026): 16,5 % en las escrituras y 13,92 % en el registro. La fuente notarial da un porcentaje más alto. La app muestra las dos y nombra la fuente de cada una.
- El fichero 340101d0 da residentes y no residentes, cada uno en españoles y extranjeros, de 2007T1 a 2026T2 (T05d). BOL57 T2.11 es extranjeros residentes más no residentes sobre el total: con `f03.csv` sale 16,1 % en el 4T 2025 y 16,9 % en 2025, como en BOL57.
- Corrección al INDEX (2026-10-11): la cifra de 13,9 % que el INDEX atribuye al MIVAU es de Registradores. BOL57 la cita.
- Salida de T05e (`f03.csv`, 24 trimestres de 2020T2 a 2026T2, sin el 1T 2022): el porcentaje de las escrituras es mayor que el del registro en los 24, de 0,26 a 5,73 puntos (media: 3,49). La diferencia más pequeña es la del 2T 2026 (16,24 % y 15,98 %), con el dato provisional del MIVAU. Elaboración propia a partir de las dos fuentes. Un desfase entre la escritura y la inscripción no explica una diferencia de nivel que dura los 24 trimestres: la causa no está verificada.

### Contraste 6. Rentabilidad bruta del alquiler (explicado en parte en T05c)

- BOL57 T5.2 (p. 44) da 5,49 % en el 4T 2025 y 7,44 % en el 1T 2018. Cita como fuente al Banco de España.
- La tabla 1.5 del Banco de España (08/10/2026) da 3,1 % en el IV-25, 3,1 % en 2025 (cifra anual) y 2,9 % en el II-26.
- La media de 2025 de BOL57 T5.2 es 5,68 % (elaboración propia). La diferencia se mantiene con el trimestre y con la media anual.
- Salida de T05c (`data/processed/a08.csv`): A08 da 4,09 % en el 1T 2018, 3,05 % en el 4T 2025 y 3,16 % de media en 2025. La cifra anual de la tabla 1.5 en PDF (3,1 %) parece la del 4T, porque la serie ya acumula doce meses; con reserva: solo 2025 distingue las dos lecturas, y 3,05 queda en el límite del redondeo.
- La razón entre BOL57 y A08 es casi constante en los tres puntos comparados: 1,82 en el 1T 2018, 1,80 en el 4T 2025 y 1,80 con las medias de 2025 (elaboración propia). No se compararon más trimestres: en esos puntos las dos series difieren en el nivel, no en la evolución.
- Método de A08 (nota metodológica, p. 10): alquiler medio anual por m² entre el precio por m² de doce meses antes. El alquiler parte de la Encuesta sobre la vivienda en alquiler de los hogares de 2006 (Ministerio de Fomento) y se mueve con el IPC del alquiler, que sigue los contratos en vigor.
- BOL57 no dice qué serie del Banco de España usa. El Banco de España define otra rentabilidad bruta con precios de Idealista (Documento Ocasional 2314, cuadro A.1, p. 34) y no publica sus cifras. La causa de la diferencia sigue sin verificar; la razón constante apunta al mismo cálculo con otro nivel de partida del alquiler o del precio (hipótesis).
- **Fuente elegida**: A08 (serie del Banco de España, fuente original). La cifra de BOL57 no se usa: su fuente original no está identificada (sección 1, informes).
- Si la app muestra A08, dice que el alquiler sigue los contratos en vigor y que el MIVAU publica una rentabilidad de nivel más alto (BOL57 T5.2).
- Insumos de A08: oficiales salvo el índice de Tinsa en el precio de 2005 y 2006 y, en el primer dato (1987T4), la extensión del precio con información de Tecnigrama (inferido); se mantiene por decisión del usuario (sección 1).

### Contraste 7. Compraventas: registradas y escrituradas

- **Fuente elegida para la evolución mensual**: F01 (INE, compraventas registradas).
- **Fuente elegida para el valor de las transacciones**: F02 (MIVAU, escrituras ante notario). Para los compradores extranjeros, ver el contraste 5.
- Dato de 2025: 751.907 escrituradas (BOL57 T2.7); 711.543 registradas según el INE (tabla 6155); 705.357 registradas según Registradores (BOL57 T2.6). Las sumas de BOL57 son elaboración propia.
- Variación de 2025: +5,1 % en las escrituras y +11,1 % en el registro del INE. Las dos series dan una imagen distinta del mismo año: la app debe mostrar las dos.
- Las dos fuentes miden momentos distintos: la escritura ante notario y la inscripción en el registro. BOL57 (T2.8, p. 26) compara las fuentes y avisa de que las diferencias pueden ser importantes.
- Vivienda nueva y de segunda mano (auditoría del 2026-10-28, A1): de 2010 a 2025, el registro del INE da cada año más compraventas de vivienda nueva que los notarios (en 2025, 154.332 frente a 68.036, 2,27 veces), y de 2009 a 2025 los notarios dan cada año más de segunda mano (683.871 frente a 557.211). Con la suma de los notarios retrasada de 0 a 8 trimestres, el registro sigue dando entre 2,23 y 2,57 veces más vivienda nueva: el desfase entre escritura e inscripción no lo explica. Las definiciones no coinciden: el INE llama nueva a la "objeto de la primera transmisión" y usada a la que tiene más de un año desde el final de la obra (informe metodológico estandarizado de la ETDP, 18/02/2025, 3.4); el MIVAU, nueva a la de nueva construcción o en construcción, y de segunda mano a la que no es nueva (metodología, 4.4.A). Ninguna fuente oficial explica la diferencia: causa sin verificar. SIT-07 lo dice en un aviso de esas dos vistas, con los años calculados con los datos (`docs/fuentes.md`).

### Contraste 8. Accesibilidad

- BOL57 T6.6 y el Banco de España coinciden. Media de 2025 en BOL57: 7,6 años y 34,3 %. Tabla 1.5: 7,6 y 34,3.
- **Fuente elegida**: R01 (Banco de España). Tiene un trimestre más: II-26 = 8,4 años y 38,0 %.
- T05c (`data/processed/r01.csv`): 1T 2018 = 6,84 años (BOL57: 6,84); 1T 2026 = 8,05 años y 36,13 % (BOL57: 8,03 y 36,1 %). La diferencia de 0,02 años sería una revisión del Banco de España (sin verificar). BOL57 reproduce R01 y no reproduce A08 (contraste 6).

### Contraste 9. Hogares al 1 de enero de 2026

- PROH p. 1 da 19.759.349 hogares. La tabla 60135 da 19.762.059. Diferencia: 2.710.
- La página de resultados del INE da el 06/08/2026 como fecha de publicación de la tabla 60135. Es posterior a la proyección (17/06/2026). No verifiqué la causa: puede ser una revisión.
- La app usa D01 para el dato observado e Y01 para la proyección, y marca el punto de unión.
- T08 (PRO-01): el aviso da las dos cifras y las fechas de los ficheros (cabecera `Last-Modified` de cada descarga: 60135, 6 de agosto de 2026; 54562, 17 de junio de 2026), calculadas con los metadatos. La causa sigue sin verificar.

### Contraste 10. Viviendas alquiladas en SERPAVI: libro y metodología (T05e)

- El libro de SERPAVI (A04, 2011–2024) y la tabla A1 de su metodología (MIVAU, 18/03/2026, p. 4) cuentan las viviendas colectivas alquiladas como vivienda habitual. Las dos cifras son del MIVAU.
- 2024 coincide: 2.271.987 en España, 234.967 en Andalucía y 474.935 en Madrid. 2023 coincide en Andalucía (223.908) y Madrid (460.317).
- De 2016 a 2021 la tabla A1 da menos viviendas que el libro: España, 1.292.617 frente a 1.461.337 en 2016 (un 11,5 % menos) y 1.920.453 frente a 1.940.563 en 2021. La nota no explica la diferencia (sin verificar): puede ser una revisión del libro.
- En 2022 y 2023 el total de España del libro (la suma de las comunidades) no tiene Gipuzkoa, que esos años solo tiene fila de provincia. En 2023: 2.110.822 en el libro y 2.147.789 en la tabla A1; la diferencia, 36.967, es la cifra de Gipuzkoa en el libro.
- **Fuente elegida**: el libro (A04), que tiene todos los años y territorios. Si la app muestra el total de España de 2022 o 2023, dice que falta Gipuzkoa.

### Contraste 11. Jóvenes que viven con sus padres: Eurostat y la Encuesta Continua de Hogares (T03c)

- D07 (Eurostat, Encuesta de Condiciones de Vida) da un 66,1 % de jóvenes de 25 a 29 años con sus padres en 2020. La Encuesta Continua de Hogares del INE daba un 55,0 % ese año (página de la operación, 2026-10-13, y nota de prensa "Encuesta Continua de Hogares (ECH) - Año 2020" del 07/04/2021, p. 1 y 6, consultada el 2026-10-14).
- Son encuestas distintas. La definición de Eurostat (T05f, Statistics Explained) cuenta en el hogar de los padres a quien vive con ellos, y también a quien trabaja fuera entre semana y normalmente vuelve el fin de semana, a quien estudia primaria o secundaria fuera durante el curso, y a quien vive fuera por trabajo o por la universidad, pero aporta a la renta del hogar o se beneficia de ella y no vive habitualmente en otro hogar. La ECH no publica datos después de 2020: el INE remite a la Estadística Continua de Población, que no da esta cifra (sin verificar en sus tablas).
- **Fuente elegida**: D07, que sigue cada año y se compara con la UE. El pie de SIT-19 da la cifra de la ECH de 2020 y explica la diferencia. La cifra sale de la nota de prensa; la tabla de la ECH que la da: sin verificar (en T05f, 2026-10-14, las carpetas de tablas de población residente de la ECH en INEbase dieron un error del servidor, y la de hogares no la tiene).

### Contraste 12. Población al 1 de enero de 2026 (T08)

- La proyección del INE (Y02, tabla 36643) parte de 49.590.099 habitantes. La Estadística Continua de Población da 49.596.376 (D03, tabla 59583, cifra provisional; leída en el CSV del INE el 2026-10-15). Diferencia: 6.277 (un 0,013 %).
- El fichero de la 59583 cambió el 6 de agosto de 2026 y el de la 36643 el 17 de junio de 2026 (cabecera `Last-Modified` de las descargas): la cifra de la ECP es posterior a la proyección. No verifiqué la causa: puede ser una revisión, como en el contraste 9.
- La app usa D03 para el dato observado e Y02 para la proyección (PRO-07), y el aviso da las dos cifras y las dos fechas.

### Contraste 13. Personas por tamaño del hogar en el Censo 2021: muestra de microdatos y censo completo (T05g)

- D08 da las personas por sexo, edad y tamaño del hogar con los microdatos del fichero de personas, una muestra del 10 % de los hogares en la que cada persona cuenta por 10: 47.071.860 personas en viviendas familiares. El censo completo da 47.066.972 (nota de prensa del 30/06/2023, p. 2). Diferencia: 4.888 (un 0,01 %).
- Por tamaño del hogar, la muestra por 10 se aparta del censo completo entre un −0,18 % (3 personas) y un +0,36 % (5 o más: 7.679.340 personas frente a 7.651.498); en las personas solas, un −0,12 % (4.994.970 frente a 5.001.166). En los hogares de una persona por sexo y grupo de edad (tabla 59535), la diferencia más grande es la de los hombres de 65 años o más: −0,50 %. Casi toda es el error de muestreo esperable con unos 60.000 hombres de la muestra en esa celda (desviación típica cercana al 0,4 %, cálculo propio con un muestreo aleatorio simple de hogares: el INE no publica el error de este fichero, sin verificar). Unos 0,06 puntos no son muestreo: la 59535 clasifica a quien vive solo por la estructura del hogar (`ESTRUC_HOG`) y D08, por la edad (`VAREDAD`), y 34 hombres y 25 mujeres solos de la muestra tienen menos de 65 años por la edad y 65 o más por la estructura (perfil de los microdatos: `ESTRUC_HOG` 04 = 60.705 hombres, frente a 60.671 por la edad; revisión de T05g).
- **Fuente elegida**: las dos, para cosas distintas. Las cifras por edad simple solo existen en la muestra (ninguna tabla del censo cruza tamaño del hogar, sexo y edad); los totales por tamaño, en el censo completo (59535 y la nota de prensa). T08b toma de la muestra las proporciones (quién vive solo, la propensión a cada tamaño) y no los niveles, y ajusta las propensiones a Y01 en 2041 (`PLAN-APP.md`, 7.5).

## 5. Comprobaciones cruzadas con los informes

Cada fila compara un valor leído en la fuente con la cifra de un informe.

| Comprobación | Valor en la fuente | Cifra del informe | Resultado |
|---|---|---|---|
| IPV, variación interanual, 2T 2026 | 12,17 % (tabla 79563) | 12,2 % (NB p. 1) | Coincide |
| IPV, índice general, 1T 2026 | 107,458 (tabla 79563) | 107,5 (BOL57 p. 19) | Coincide |
| Aumento de hogares en 2025 | 241.013 (tabla 60135) | 240.000 (IA p. 157) | Coincide |
| Aumento medio de hogares, 2021–2024 | 245.456 al año (tabla 60135) | 245.000 (IA p. 157) | Coincide |
| Aumento de hogares, doce meses hasta 2T 2026 | 238.585 (tabla 60135) | 239.000 (NB p. 2) | Coincide |
| Hogares proyectados en 2041 | 21.943.397 (tabla 54562) | 21.943.397 (PROH p. 1) | Coincide |
| Renta disponible bruta de los hogares, 1T 2026 | 254.710 M€ (tabla 62275) | 254.710 M€ (BOL57 p. 51) | Coincide |
| Accesibilidad, media de 2025 | 7,6 años y 34,3 % (tabla 1.5 del Banco de España) | 7,60 y 34,3 (media de BOL57 T6.6) | Coincide |
| Déficit acumulado 2021–2025 | 754.613 (cálculo propio) | Unas 750.000 (IA p. 157) | Coincide |
| Compraventas escrituradas en 2025 | 751.907 y +5,1 % (BOL57 T2.7) | Más de 750.000 y +5,1 % (IA p. 131) | Coincide |
| Viviendas vacías | 3.828.307 (tabla 59531) | Más de 3,8 millones (IA, nota 36) | Coincide |
| Compras de extranjeros, 1T 2026 | 13,92 % (ERI) | 13,9 % (BOL57 p. 4) | Coincide |
| Relación préstamo-valor, media de 2025 | 64,8 % (tabla 1.5 del Banco de España) | 64,8 % (media de BOL57 T6.3) | Coincide |
| Saldo del crédito a los hogares para vivienda, 4T 2025 | 30,46 % del PIB (F08) | 30 % (IA p. 132) | Coincide |
| Relación préstamo-valor de 2025 | 64,8 % (media de los cuatro trimestres de F08) | 66,4 % (IA p. 132, sin año) | No coincide; el informe no dice de qué estadística sale. Aviso de CAU-16 (T07c) |
| Tipo medio de las hipotecas, 2024 y 2025 | 3,27 % y 2,93 % (F05, viviendas, media de los 12 meses) | 3,3 % y 2,75 % (TEDR de las nuevas operaciones hipotecarias, IA p. 132, según la Memoria de la Central de Información de Riesgos 2025) | Fuentes distintas: hipotecas inscritas, con su tipo al inicio, frente a préstamos nuevos. Aviso de CAU-14 (T07c) |
| Hipotecas a tipo fijo, 2025 | 65,2 % del número de hipotecas sobre viviendas (F05, media de los 12 meses) | 80 % de las nuevas operaciones (IA p. 132) | Fuentes distintas: aviso de CAU-14 (T07c) |
| Hipotecas e importe, 2025 frente a 2024 | +17,1 % y +32,3 % (F04, hipotecas sobre viviendas, sumas de 12 meses de diciembre) | +14 % en número y +27,5 % en el flujo de nuevo crédito hipotecario a los hogares para comprar vivienda (IA p. 132) | Fuentes distintas: el INE cuenta las hipotecas inscritas, sea cual sea su fin. Aviso de CAU-15 (T07c) |
| Compras con hipoteca, 2007, 2013 y 2025 | 159,8, 63,9 y 70,0 hipotecas por cada 100 compraventas registradas (cálculo propio con F04 y F01, sumas de 12 meses de diciembre) | 70 %, alrededor del 45 % y en torno al 52 % de las compras (IA p. 132) | No es la misma medida: el INE no publica para qué se pide cada hipoteca. Aviso de CAU-15 (T07c) |
| Compraventas registradas en 2025 | 711.543 (tabla 6155 del INE) | 705.357 (BOL57 T2.6, Registradores) | Fuentes distintas: contraste 7 |
| Viviendas terminadas en 2025 | 93.650 (BOL57 T1.2) | 92.000 (IA p. 133); 99,2 mil (DEF) | No coincide: contraste 2. La cifra de DEF no entra en la app |
| Rentabilidad bruta del alquiler, 4T 2025 y media de 2025 | 3,05 % y 3,16 % (A08, salida de T05c; la tabla 1.5 en PDF da 3,1 % para 2025, que parece la cifra del 4T) | 5,49 % y 5,68 % (BOL57 T5.2) | No coincide: razón de 1,8 en los tres puntos comparados (contraste 6) |

## 6. Licencias y condiciones de uso

La app será pública en T10. Antes de publicar, confirma cada fila "sin leer".

| Fuente | Condiciones | Estado |
|---|---|---|
| INE | Licencia CC BY 4.0. Hay que citar la fuente y la fecha de última actualización. No se puede sugerir que el INE apoya la app. | Leído en el aviso legal del INE |
| MIVAU (datos abiertos) | Licencia CC BY 4.0 en las fichas de datos.gob.es. | Leído en 3 de 6 fichas: valor tasado, viviendas iniciadas y terminadas, transacciones. El resto de lo que publica el ministerio, bajo el aviso legal del sitio (fila siguiente y fila del Boletín) |
| Eurostat | Reutilización permitida, también comercial, si se cita la fuente y se indican los cambios. Solo para uso no comercial: los datos que Eurostat identifica como de otras fuentes (F06, ver EMMI) y los de países de fuera de la UE, la AELC y los candidatos (en P06, el Reino Unido) (https://ec.europa.eu/eurostat/help/copyright-notice). | Leído en el aviso de copyright; excepciones añadidas el 2026-10-21 (revisión independiente). La app cita así F06, P06, D06, D07, R07, R08 y R09 |
| EMMI (F06, Euríbor) | FAQ del Euríbor (https://www.emmi-benchmarks.eu/faq/euribor/): los datos con un día de retraso se consultan gratis y "may solely be used for non-commercial purposes"; el uso comercial pide un acuerdo de licencia con EMMI. "Euribor® is a registered trademark": todo uso del nombre debe indicar que es marca registrada. | Leído el 2026-10-21 (revisión independiente). La app pone ® en la leyenda y el pie de CAU-14 y estas condiciones en Fuentes y método. Publicar la serie en un repositorio público: sin confirmar con EMMI |
| Banco de España | Aviso legal del sitio, "Propiedad intelectual de los contenidos" (https://www.bde.es/wbe/es/pie/aviso-legal/): uso privado libre, reproducción fiel y cita del Banco de España como fuente; los cálculos derivados se pueden difundir si dicen que la fuente es el Banco de España. No concede licencia salvo acuerdo escrito. | Leído el 2026-10-13 y de nuevo el 2026-10-21 (T10b). Una app pública y un repositorio público caben: las otras formas de uso exigen reproducción fiel y citar al Banco de España, y los cálculos derivados se pueden publicar si lo identifican como fuente. La app y el repositorio lo cumplen (pie de cada gráfico, tabla de Fuentes y método, columna `fuente` de los metadatos). El enlace de otras webs hacia el Banco de España no aplica |
| OCDE | Términos y condiciones de la OCDE (https://www.oecd.org/termsandconditions/, "Last updated on 15 March 2024"): se puede extraer, descargar, copiar, adaptar, imprimir, distribuir, compartir e incrustar los datos "para cualquier propósito", también comercial, citando a la OCDE ("give appropriate credit to the OECD by using the citation associated with the relevant Data"). Los datos pueden tener restricciones de terceros. El libro de O11 pide citar "OECD (2024), OECD Affordable Housing Database - indicator PH4.2. Social rental housing stock, https://oe.cd/ahd". | Leído el 2026-10-21 (T10b). La app cita así P07 y O11 |
| MITMS y MIVAU (Boletín online) | Avisos legales de ambos ministerios (https://www.transportes.gob.es/ministerio/aviso-legal y https://www.mivau.gob.es/ministerio/aviso-legal), condiciones generales de reutilización de datos.gob.es: reutilización "para fines comerciales y no comerciales"; hay que citar la fuente ("Origen de los datos: Ministerio de ..."), mencionar la fecha de la última actualización, no desnaturalizar la información y no sugerir que el ministerio apoya la reutilización. Ninguno nombra el Boletín online: se le aplica el aviso general del sitio. | Leído el 2026-10-21 (T10b). La app pone fuente, fecha de consulta y fecha de última actualización de cada fichero (cabecera `Last-Modified`) en cada pie (desde el 2026-10-21) y fuente y consulta en la tabla de Fuentes y método |
| CGPJ | El aviso legal de poderjudicial.es no tiene texto: "No hay información disponible" (https://www.poderjudicial.es/cgpj/es/Poder-Judicial/Aviso-Legal/, 2026-10-13). | Sin licencia declarada: la app cita la fuente con su enlace. T10b (2026-10-21) no encontró otra página de condiciones (la página de reutilización no abrió y la búsqueda no dio nada). Son estadísticas públicas de un organismo público: rige el régimen general de reutilización de la Ley 37/2007 (citar la fuente). Sin confirmación expresa del CGPJ; queda anotado como riesgo bajo |
| IGN (G02) | Licencia CC BY 4.0 (https://www.ign.es/resources/licencia/Condiciones_licenciaUso_IGN.pdf; Orden FOM/2807/2015): uso libre y gratuito si se menciona el origen. La atribución va visible junto a los datos (al pie del mapa). Obra derivada: "Obra derivada de <producto> <fecha> CC-BY 4.0 ign.es". Un fichero modificado repite la atribución en sus metadatos. | Leído el 2026-10-13 (T05e). Los GeoJSON de G02 llevan la atribución (`atribucion`) y la app la pone al pie de cada mapa |
| MIVAU (sitio web: SERPAVI) | Aviso legal (https://www.mivau.gob.es/ministerio/aviso-legal): la información del sitio es reutilizable salvo indicación en contrario (Ley 37/2007). Hay que citar la fuente y no desnaturalizar la información. Remite a las condiciones de datos.gob.es. | Leído el 2026-10-13 (T05e) |
| Registradores | La página no declara condiciones de reutilización. | Fuente oficial (decisión del usuario, 2026-10-12). Sin licencia abierta declarada: la app cita la cifra con su enlace |
| Catastro (R14) | Aviso legal del Portal del Catastro (https://www.catastro.hacienda.gob.es/es-ES/avisolegal.html): "Se autoriza la reproducción total o parcial de los contenidos del Portal, siempre que se cite expresamente su origen." No nombra una licencia ni el uso comercial. | Leído el 2026-10-26 (T03e). Sin licencia abierta declarada: la app cita la fuente con su enlace, como con Registradores |
| Idealista y Fotocasa | La página no declara condiciones para los datos. | Excluida: fuente no oficial (2026-10-12) |
| CaixaBank Research, Observatorio del Ciclo | Informes de terceros. | Excluida: fuente no oficial (2026-10-12) |

Fórmulas de cita del INE:

- Sin tratar los datos: "Fuente: Sitio web del INE: www.ine.es".
- Con datos tratados: "Elaboración propia con datos extraídos del sitio web del INE: www.ine.es".

Regla del 2026-10-12: la app solo usa fuentes oficiales (sección 1). Las fuentes "Excluida" no aportan cifras ni citas a la app. Una fuente oficial sin licencia abierta (Registradores) aporta cifras citadas con su fuente y su enlace. El repositorio no guarda sus PDF, pero sí las cifras transcritas (`data/transcritas/p05.csv` y `f03a.csv`) y las tablas tratadas: el usuario decidió el 2026-10-21, en la revisión independiente de ese día, que se quedan (`docs/HISTORIAL.md`).

## 7. Límites de acceso desde el entorno de Claude

- La terminal del entorno no llega a las fuentes. El proxy devuelve HTTP 403 para `ine.es`, `bde.es`, Eurostat y los ministerios.
- El lector automático abre las URL de la sección 2, pero solo lee unos 60.000 caracteres de cada fichero. No sirve para descargar datos.
- El lector automático no puede abrir la API JSON del INE, las páginas `jaxiT3/Tabla.htm` ni los ficheros XLS del Boletín online.
- Consecuencia para T05: la descarga corre en GitHub Actions (`.github/workflows/datos.yml`, T05a; `docs/DECISIONS.md`). Claude lee con `git pull` el manifiesto, los perfiles y el registro de cada ejecución. Los registros y los artefactos de Actions también dan HTTP 403 desde este entorno.
- Los tests de T05 deben usar ficheros de ejemplo pequeños. No deben depender de la red.
- Catastro (T03e, 2026-10-26): el proxy también rechaza `www.catastro.hacienda.gob.es` desde la terminal. El lector automático abre sus páginas y los PDF de metodología, pero la página de titularidad genera los CSV con JavaScript y no da sus URL. T05h las busca desde GitHub Actions o pide al usuario el enlace que le da su navegador. T05h (2026-10-26) dio con ellas desde GitHub Actions, con un flujo de prueba en una rama aparte que bajó la página, sus scripts y los ficheros y subió el resultado a esa rama: la URL la arma la función `abrecsv` de la página (sección 2). Desde Actions, el Catastro responde.

## 8. Huecos y series candidatas

Estas series no están en el catálogo porque no pude verificar su fuente:

- **Stock de vivienda nueva sin vender** (MIVAU). Solo encontré noticias de prensa. No localicé la página oficial.
- **Licencias municipales de obra** (MITMS, "Construcción de edificios"). Localicé la página. No localicé los ficheros. BOL57 T1.1 la usa.
- **Datos de los gráficos del Informe Anual del Banco de España**. La nota dice que la versión web permite descargarlos. No pude abrir esa página.
- **Índice de ventas repetidas del Notariado** e **indicadores por área urbana** (IIPP diap. 34–35). El portal del Notariado pide registro y no declara licencia. Es fuente oficial desde el 2026-10-12 (decisión del usuario): se puede catalogar si el acceso y la licencia lo permiten.
- **Migraciones exteriores antes de 2021**. La tabla 69758 empieza en 2021.
- **Ejecuciones hipotecarias iniciadas** (INE, Estadística sobre Ejecuciones Hipotecarias). BOL57 T7.3 y T7.4 (p. 58–59) la usan. La operación está en INEbase. No anoté números de tabla.
- **Compraventas registradas de la ERI de Registradores** (BOL57 T2.6). Solo hay informes en PDF. El contraste 7 usa su total de 2025.
- **IPC por comunidad autónoma** (INE). Sirve para deflactar el IPV de cada comunidad (SIT-01 en `docs/PLAN-APP.md`). T05b eligió la tabla 76136 (índices por comunidades autónomas, general y grupos ECOICOP ver.2, de la misma familia que la 76125 de P09) y la registró en P09. Motivo y descarte de 79182 y 24078: `docs/DECISIONS.md`.
- **IPC anterior a 2002** (INE). Sirve para pasar a precios reales el valor tasado de 1995 a 2001 (P03). La tabla 24077 (índice general nacional, "desde enero de 1961" según la API) solo trae datos desde 2002M01 en el fichero del 2026-10-12. T05b registró en P09 la 76134 (tasas de variación del índice general nacional desde enero de 1961); T05d la lee y encadena el índice.
- **Límites administrativos del IGN/CNIG**: resuelto en T05e. Las capas de G02 son las Líneas límite del IGN (CNIG, 21-10-2020) que el MIVAU pasó a Web Mercator, con licencia CC BY 4.0 (sección 6).
- **Módulo 2025 de la Encuesta de Condiciones de Vida, "Dificultades de acceso a la vivienda"**. La página existe. No vi tablas en ella.
- **Tipos de interés del BCE**. El lector automático no puede abrir la API del BCE. Las series F05, F06 y F07 cubren el tema.
- **Empleo y valor añadido de la construcción** (BOL57 cap. 8; IIPP diap. 47). No busqué sus tablas.
- **Tablas municipales del Atlas de Distribución de Renta** (R04) y **proyecciones de población por provincia** (Y02). Están en INEbase. Faltan los números de tabla. Las de la proyección por provincias, vistas en T03d: ver las notas del bloque Y.

Apartado Consecuencias (T03c, 2026-10-13). Lo que se buscó y no entra en el catálogo:

- **Chabolismo**: no hay una estadística oficial periódica. Lo más cercano son R11 (Censo 2021) y R12 (EPSH 2022).
- **Estudio-Mapa sobre Vivienda y Población Gitana, 2015**: un 2,17 % de chabolas entre las viviendas de la población gitana (3,9 % en 2007) y un 8,6 % de infravivienda (12 % en 2007), en algo más de 100.000 viviendas. Lo presentó el Ministerio de Sanidad, Servicios Sociales e Igualdad "de la mano de la Fundación Secretariado Gitano" (nota de prensa del 07/09/2016). La Estrategia Nacional para la Igualdad, Inclusión y Participación del Pueblo Gitano 2021–2030 lo usa como base: meta intermedia del 1 % en 2025 y erradicación en 2030 (Informe de progresos 2023, p. 33 y 37). No entra: el usuario decidió el 2026-10-14 que no cuenta como oficial (lo hizo una fundación privada por encargo del ministerio).
- **Hacinamiento grave e infravivienda de la Fundación FOESSA (Cáritas)**: la Estrategia Nacional para la lucha contra el Sinhogarismo 2023–2030 cita sus cifras de 2021 (8,7 % de la población con menos de 15 m² por persona; 0,1 % en infravivienda, unas 40.000 personas; p. 35 y 36). Fuente privada: no entra (sección 1).
- **Observatorio de Emancipación del Consejo de la Juventud de España**: tasa de emancipación con microdatos de la EPA. El CJE es "una entidad corporativa de base privada" (Real Decreto 999/2018, art. 1.1): no entra, salvo decisión del usuario. D06 y D07 cubren el tema.
- **Privación severa de vivienda** (Eurostat, `ilc_mdho06a`): España, 2,9 % en 2023. El dataset salta de 2020 a 2023 (inferido: desde 2021 las carencias de la vivienda se preguntan cada tres años). Ningún gráfico la usa.
- **Plan Estatal de Vivienda 2026–2030** (Real Decreto 326/2026, BOE del 23/04/2026, p. 57056–57057): cita la edad media de emancipación (30 años; 30,5 los hombres y 29,4 las mujeres; UE, 26,2), que solo el 12,7 % de los hombres y el 17,7 % de las mujeres jóvenes están emancipados, y que la compra de primera vivienda por jóvenes bajó del 24,5 % en 2007 al 10,4 % en 2024. No da la fuente de las dos últimas cifras: no entran.

Relevo generacional (T03d, 2026-10-14). Lo que se buscó y no entra en el catálogo:

- **Hogares por edad de la persona de referencia**: la Proyección de hogares no los publica (metodología de junio de 2026, sección 6) y su método no los usa: trabaja con la propensión de cada sexo y edad a vivir en un hogar de cada tamaño (D08).
- **Venta o alquiler de la vivienda heredada**: ninguna estadística oficial encontrada sigue qué pasa con la vivienda después de la herencia. PRO-10 lo trata como un escenario (`docs/PLAN-APP.md`, 7.5).

Propietarios por número de viviendas (T03e, 2026-10-26). Lo que se buscó y no entra en el catálogo:

- **Los tramos del pedido del usuario** (1, 2, 3 a 5, 6 a 20 y más de 20 inmuebles): ninguna fuente oficial los da. R14 (Catastro) da 1, 2 a 5, 6 a 10, 11 a 25, 26 a 100 y más de 100. La estadística de titulares del Catastro (misma página; tablas PC-Axis de su servidor JAXI, de 2014 a 2026) da 1, 2, 3, 4, 5, 6 a 10, 11 a 25, 26 a 50 y más de 50 bienes, con cada titular contado una vez en España, pero de cualquier derecho sobre cualquier inmueble urbano o rústico (también garajes, trasteros y locales), no solo de viviendas (metodología de titulares, p. 1 y 2; T05h): no entra.
- **Arrendadores por número de viviendas alquiladas** (AEAT): la Estadística de viviendas declaradas en el IRPF (ediciones 2023 y 2024; la de 2025 sale en julio de 2027) no clasifica a los propietarios por número de viviendas (página de la estadística, 2026-10-26). Los tramos de los estudios salen de los microdatos del Panel de Hogares IEF-AEAT, que se piden con una solicitud. El Banco de España da dos cifras con datos de la AEAT: el 76,1 % de los arrendadores tiene una vivienda (2024, IIPP diap. 39), y las personas físicas tienen "más de un 90 %" de las viviendas habituales en alquiler a precio de mercado (2021, Documento Ocasional 2432, p. 30 y 31).
- **Fondos de inversión** (aparcado por decisión del usuario, 2026-10-26; retomado en parte en T17a, 2026-12-15, a petición suya): ninguna estadística oficial separa a los fondos. Desde T17a, la pestaña «Propiedad» da las viviendas de las personas jurídicas privadas por tramo (SIT-26) y por provincia (SIT-27), con R14. El texto «¿Y los fondos de inversión?», que citaba el 11,33 % de las compras de la ERI y las cifras del alquiler del Documento Ocasional 2432 (releídas el 2026-12-15; `docs/fuentes.md`), salió el mismo día a petición del usuario (T17c). La nota del Notariado no entra: su web no deja leer el PDF desde aquí. Lo que hay:
  - Compras de vivienda por personas jurídicas, es decir, por todas las empresas. Registradores, ERI, Anuario 2025, p. 5: el 11,33 % de las compraventas de vivienda en 2025, cuarto año seguido de subida (Canarias, 15,05 %; Illes Balears, 14,62 %; Comunidad de Madrid, 14,36 %; Andalucía, 12,66 %). Notariado, nota del 04/12/2025 sobre su estudio de compraventas por tipo de comprador (enero de 2007 a agosto de 2025): 76.745 compras de personas jurídicas en 2024, el máximo desde 2007, y en torno al 10 % del mercado salvo en 2011–2013 (del 17 al 20 %). El lector no pudo abrir el PDF del estudio, y el portal del Notariado pide registro (`docs/fuentes.md`).
  - Viviendas de personas jurídicas: el Catastro publica el fichero de R14 también por tipo de persona fiscal (sociedades, entidades extranjeras, administraciones públicas, "entidad no definida" y otras), con los mismos tramos y años (`P_SPI_{ámbito}_V_TPF`, sección 2; T05h no lo registra). La entidad no definida es la letra V del NIF, que usan, entre otras, los fondos de inversión (dato no verificado en una fuente oficial). Las SOCIMI son sociedades anónimas: van con las sociedades y no se separan.
  - Fondos regulados: la CNMV cuenta 2 o 3 instituciones de inversión colectiva inmobiliaria en 2023 y 2024, con unos 1.300 millones de euros de patrimonio (estadística trimestral de IIC del 1T 2024, cuadros 1.1 y 1.3), sin desglose de viviendas.
  - Banco de España, Documento Ocasional 2432, cuadro 1 (p. 31): las sociedades tenían el 8,1 % del alquiler de vivienda habitual en 2021, con datos de la AEAT y del Catastro. En las p. 30 y 31, las personas físicas tienen más del 90 % de las viviendas habituales alquiladas a precio de mercado, y las que tienen más de diez viviendas, como mucho el 7 % del alquiler de mercado del territorio fiscal común. Lo citó el texto de los fondos de T17a, que salió en T17c.
  - Las cifras de fondos y SOCIMI de prensa, portales y consultoras son privadas: no entran (sección 1).

Dudas abiertas de series que sí están en el catálogo:

- A08: la rentabilidad del alquiler de BOL57 es 1,8 veces la del Banco de España en los tres puntos comparados (1T 2018, 4T 2025 y media de 2025); la causa sigue sin verificar (contraste 6, T05c).
- F02: resuelta en T05d. El flujo lee los XLS del Boletín online; el fichero `VDP003_01` sigue dando `Numero_Transacciones` = 0.
- Los ficheros XLS del Boletín online: resuelto en T05d (P04, F02, F03 (b), O04 y O05 salen del flujo).
- P03 y O01: no vi fila de total nacional en los ficheros CSV. O01 es un número de viviendas: suma las provincias. P03 es una media en €/m²: no sumes ni hagas la media simple; usa el fichero nacional 35101000 o el alias SI_1_5.4 del Banco de España (dato del MIVAU).
- F04 y A05: resueltas en T05b (categoría "Viviendas" en la 13896 y clase 04.1.1 en la 76127).

## 9. Enlaces

Páginas de resultados del INE (INEbase):

- Patrón: `https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid={cid}&menu=resultados&idp={idp}`. Los valores de `cid` e `idp` de cada operación están en `docs/fuentes.md`.
- IPVA: https://www.ine.es/experimental/ipva/experimental_precios_vivienda_alquiler.htm
- Viviendas turísticas: https://www.ine.es/experimental/viv_turistica/exp_viv_turistica_tablas.htm
- Referencia de la API del INE: https://www.ine.es/dyngs/DAB/index.htm?cid=1100
- Aviso legal del INE: https://www.ine.es/dyngs/AYU/index.htm?cid=125
- Códigos de provincias (G01): https://www.ine.es/daco/daco42/codmun/cod_provincia.htm
- Códigos de CCAA (G01): https://www.ine.es/daco/daco42/codmun/cod_ccaa.htm
- Relación de municipios a 1 de enero de 2026 (G01): https://www.ine.es/daco/daco42/codmun/diccionario26.xlsx. Cambia cada año (`diccionario27.xlsx` en 2027)
- Número de municipios por provincia y comunidad (control de G01): https://ine.es/daco/daco42/codmun/cod_num_muni_provincia_ccaa.htm
- Nota de prensa de hipotecas, julio de 2026 (F04, F05): https://www.ine.es/dyngs/Prensa/H0726.htm
- Censo 2021, viviendas, resultados nacionales (R10, R11): https://www.ine.es/dynt3/inebase/es/index.htm?padre=8952&capsel=9807; por comunidad y provincia: https://www.ine.es/dynt3/inebase/es/index.htm?padre=8952&capsel=9808
- Censo 2021, nota de prensa del 30/06/2023 (R11, personas en alojamientos): https://www.ine.es/prensa/censo_2021_jun.pdf
- Microdatos del Censo 2021, fichero de personas (D08): https://www.ine.es/ftp/microdatos/censopv/cen21/CensoPersonas_2021.zip; diseño de registro y valores válidos: https://www.ine.es/ftp/microdatos/censopv/cen21/dr_CensoPersonas_2021.zip. Los enlaza la página de resultados de los Censos de Población y Viviendas: https://www.ine.es/dyngs/INEbase/operacion.htm?c=Estadistica_C&cid=1254736177108&menu=resultados&idp=1254735572981. API del Censo 2021, probada en T05g sin respuesta desde GitHub Actions: https://www.ine.es/dyngs/DAB/index.htm?cid=1769
- Proyecciones de Población 2026–2076, nota de prensa del 17/06/2026 (Y06): https://www.ine.es/dyngs/Prensa/PROP20262076.htm
- Movimiento Natural de la Población 2024, nota de prensa del 19/11/2025 (D09): https://www.ine.es/dyngs/Prensa/MNP2024.htm. Exposición del INE "Los años del baby boom español": https://www.ine.es/expo_anuarios/1945-1975.html
- Estadística de Transmisiones de Derechos de la Propiedad, nota de prensa de julio de 2026 (F10): https://www.ine.es/dyngs/Prensa/ETDP0726.htm
- Encuesta sobre las personas sin hogar 2022 (R12): https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736176817&menu=ultiDatos&idp=1254735976608; nota de prensa del 19/10/2022: https://www.ine.es/prensa/epsh_2022.pdf
- Encuesta de centros y servicios de atención a las personas sin hogar 2024 (R13): https://www.ine.es/dyngs/Prensa/ECAPSH2024.htm; notas de 2022 y 2020: https://www.ine.es/prensa/ecapsh_2022.pdf y https://www.ine.es/prensa/ecapsh_2020.pdf; tablas: https://www.ine.es/dyngs/INEbase/operacion.htm?c=Estadistica_C&cid=1254736176925&menu=ultiDatos&idp=1254735976608
- Encuesta Continua de Hogares, 2020 (contraste 11): https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736176952&menu=ultiDatos&idp=1254735572981; nota de prensa del 07/04/2021: https://ine.es/prensa/ech_2020.pdf

MIVAU y MITMS:

- Catálogo de datos abiertos del MIVAU: https://datos.gob.es/apidata/catalog/dataset/publisher/E05233601.json
- Boletín online, valor tasado (P03, P04): https://apps.fomento.gob.es/BoletinOnline2/?nivel=2&orden=35000000
- Boletín online, transacciones (F02, F03): https://apps.fomento.gob.es/BoletinOnline2/?nivel=2&orden=34000000
- Boletín online, vivienda libre (O01): https://apps.fomento.gob.es/BoletinOnline2/?nivel=2&orden=32000000
- Boletín online, vivienda protegida (O02): https://apps.fomento.gob.es/BoletinOnline2/?nivel=2&orden=31000000
- Boletín online, parque de viviendas (O06): https://apps.fomento.gob.es/BoletinOnline2/?nivel=2&orden=33000000
- Boletín online, visados y certificados (O04, O05): https://apps.fomento.gob.es/BoletinOnline/?nivel=2&orden=09000000
- Página del MITMS sobre visados, con el aviso de retraso: https://www.transportes.gob.es/MFOM/LANG_CASTELLANO/ATENCION_CIUDADANO/INFORMACION_ESTADISTICA/Construccion/ObrasEdificacion
- Página del MITMS sobre costes de construcción (O10): https://www.transportes.gob.es/MFOM/LANG_CASTELLANO/ATENCION_CIUDADANO/INFORMACION_ESTADISTICA/Construccion/IndiceCostes
- SERPAVI, página con datos y capas (A04, G02): https://www.mivau.gob.es/vivienda/alquila-bien-es-tu-derecho/serpavi
- SERPAVI, base de datos 2011–2024 (A04): https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/2026-03_09_bd_SERPAVI_2011-2024%20-%20DEFINITIVO%20WEB_v2.xlsx
- Capa de provincias (G02): https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/EGRN_Provincias_WM_20201021.zip
- Capa de CCAA (G02): https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/EGRN_CCAA_WM_20201021.zip
- Metodología de SERPAVI, 18/03/2026 (A04, tablas A1 y A2): https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/2026-03-18_Metodologia_SERPAVI.pdf
- Aviso legal del MIVAU: https://www.mivau.gob.es/ministerio/aviso-legal

Catastro (R14):

- Estadísticas catastrales, titularidad: https://www.catastro.hacienda.gob.es/es-ES/estadisticas_3_1.html
- Ficheros de R14 (T05h): `https://www.catastro.hacienda.gob.es/documentos/estadisticas/propietarios/{año}/P_SPI_{ámbito}_V.csv`, con ámbito `total`, `aut` o `prov` y año 2024, 2025 o 2026. Por ejemplo, España en 2026: https://www.catastro.hacienda.gob.es/documentos/estadisticas/propietarios/2026/P_SPI_total_V.csv
- Metodología de la estadística de titulares (sección 8): https://www.catastro.hacienda.gob.es/documentos/estadisticas/metodologia_titulares.pdf
- Metodología de sujetos pasivos e inmuebles, la de R14 ("Estadística de padrón del IBI": titular, p. 1 y 2; tramos, p. 2 y 3; fechas, p. 2 y 5): https://www.catastro.hacienda.gob.es/documentos/estadisticas/metodologia_SujetosPasivos.pdf; metodología de la propiedad (tramos de número de inmuebles y tipos de persona): https://www.catastro.hacienda.gob.es/documentos/estadisticas/metodologia_propiedad.pdf
- Aviso legal del Portal del Catastro: https://www.catastro.hacienda.gob.es/es-ES/avisolegal.html
- Ley 12/2023, por el derecho a la vivienda, texto consolidado (artículo 3 k, gran tenedor; SIT-25 hasta T16d y, desde entonces, SIT-24): https://www.boe.es/buscar/act.php?id=BOE-A-2023-12203

Banco de España:

- Tabla 1.5 en PDF, "Indicadores del mercado inmobiliario" (A08, R01, F08): https://www.bde.es/webbe/es/estadisticas/compartido/datos/pdf/si_1_5.pdf

Otras fuentes:

- Registradores, ERI 2T 2026 (P05, F03): https://www.registradores.org/documents/d/guest/eri_2t_2026
- Registradores, portal de estadísticas: https://www.registradores.org/actualidad/portal-estadistico-registral/estadisticas-de-propiedad
- Registradores, informes de la ERI transcritos en T05e (P05, F03 (a)): uno por fila en `data/transcritas/fuentes.csv`, con su URL
- CGPJ, "Efecto de la crisis en los órganos judiciales" (F09): https://www.poderjudicial.es/cgpj/es/Temas/Estadistica-Judicial/Estudios-e-Informes/Efecto-de-la-Crisis-en-los-organos-judiciales/
- CGPJ, libros de F09 del 2T 2026 (el nombre cambia cada trimestre): https://www.poderjudicial.es/stfls/ESTADISTICA/FICHEROS/Crisis/Series%20-%20Efecto%20de%20la%20crisis%20en%20los%20organos%20judiciales%20por%20provincias%202T-2026.xlsx y https://www.poderjudicial.es/stfls/ESTADISTICA/FICHEROS/Crisis/Series%20-%20Efecto%20de%20la%20crisis%20en%20los%20organos%20judiciales%20por%20TSJ%202T-2026.xlsx
- CGPJ, nota de prensa del 16/10/2026 (controles de F09 y aviso de SIT-18): https://www.poderjudicial.es/cgpj/es/Poder-Judicial/En-Portada/Los-organos-judiciales-practicaron-4-474-lanzamientos-en-el-segundo-trimestre--un-35-7---menos-que-en-el-mismo-periodo-del-ano-pasado
- CGPJ, nota de prensa del TSJ de Madrid del 16/10/2026 (aviso de SIT-18): https://www.poderjudicial.es/cgpj/es/Poder-Judicial/Tribunales-Superiores-de-Justicia/TSJ-Madrid/Oficina-de-Comunicacion/Archivo-de-notas-de-prensa/Los-organos-judiciales-de-Madrid-practicaron-778-lanzamientos-en-el-segundo-trimestre--un-10---mas-que-en-el-mismo-periodo-del-ano-pasado
- CGPJ, informe trimestral del 2T 2026, fichero del 30/10/2026 (controles de F09 por la LAU y por otras causas): https://www.poderjudicial.es/stfls/ESTADISTICA/FICHEROS/Crisis/Datos%20sobre%20el%20efecto%20de%20la%20crisis%20en%20los%20organos%20judiciales%202T-2026-%20con%20Microempresas.xlsx
- CGPJ, nota de prensa del 22/06/2026 (controles de F09 del 1T 2026, hasta T12a): https://www.poderjudicial.es/cgpj/es/Poder-Judicial/Sala-de-Prensa/Archivo-de-notas-de-prensa/Todos-los-tipos-de-lanzamientos--tanto-los-derivados-del-impago-del-alquiler-como-de-la-hipoteca--disminuyeron-en-el-primer-trimestre-de-2026
- OCDE, indicador PH4.2 (O11): https://webfs.oecd.org/Els-com/Affordable_Housing_Database/PH4-2-Social-rental-housing-stock.pdf
- OCDE, libro XLSX del indicador PH4.2 (O11, T05e): https://webfs.oecd.org/els-com/Affordable_Housing_Database/PH4-2-Social-rental-housing-stock.xlsx
- IGN, licencia de los datos geográficos (G02): https://www.ign.es/resources/licencia/Condiciones_licenciaUso_IGN.pdf
- Idealista, informe de precios de alquiler (A07, excluida: fuente no oficial): https://www.idealista.com/sala-de-prensa/informes-precio-vivienda/alquiler/
- Eurostat, aviso de copyright: https://ec.europa.eu/eurostat/web/main/help/copyright-notice
- Eurostat, "Young people - housing conditions" (D06, D07, R09; datos de septiembre de 2026): https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Young_people_-_housing_conditions
- Eurostat, noticia del 29/09/2026 sobre el hacinamiento de los jóvenes (R09): https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20260929-2
- Ministerio de Sanidad, Servicios Sociales e Igualdad, nota de prensa del Estudio-Mapa sobre Vivienda y Población Gitana 2015 (sección 8, fuera por decisión del usuario, 2026-10-14): https://www.sanidad.gob.es/gabinete/notasPrensa.do?id=4008
- Ministerio de Derechos Sociales, Informe de progresos 2023 de la Estrategia Nacional del Pueblo Gitano (sección 8): https://www.dsca.gob.es/sites/default/files/derechos-sociales/poblacion-gitana/docs/Informe_progresos_2023_VF.pdf
- Estrategia Nacional para la lucha contra el Sinhogarismo 2023–2030 (cifras de FOESSA, sección 8): https://www.dsca.gob.es/sites/default/files/derechos-sociales/servicios-sociales/docs/Estrategia.2_PSH20232030.pdf
- Plan Estatal de Vivienda 2026–2030, Real Decreto 326/2026 (sección 8): https://www.boe.es/boe/dias/2026/04/23/pdfs/BOE-A-2026-8872.pdf
- Real Decreto 999/2018, Consejo de la Juventud de España (sección 8): https://www.boe.es/buscar/doc.php?id=BOE-A-2018-11141
