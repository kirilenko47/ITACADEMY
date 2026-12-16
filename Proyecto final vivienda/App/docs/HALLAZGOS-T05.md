# Hallazgos de la descarga para T05b–T05f

Leídos en los perfiles de `data/raw/perfiles/` (descargas de T05a, 2026-10-12) y en la revisión independiente de T05a.
Nadie ha tratado aún los datos: cada lector debe confirmarlos. Las cifras son de fuentes oficiales; los perfiles
no guardan cifras de fuentes no oficiales ni de fuentes sin licencia abierta.

## Para todas las subtareas
- El tratamiento corre dentro de `.github/workflows/datos.yml` y sube `data/processed/` a `main`: el entorno de Claude
  no puede bajar los originales ni los artefactos (`docs/DECISIONS.md`).
- Un push solo repite la descarga si cambian `sources.py`, `fetch.py`, `profile.py` o el flujo. Para probar un lector
  sin repetir la descarga, T05b debe guardar `data/raw/` en la caché de Actions con una clave por mes (por ejemplo,
  `raw-2026-10`) y restaurarla en los push de los lectores. Antes, comprobar en la documentación de GitHub la cuota de la caché.
- Si falta el fichero de una serie (descarga fallida), el lector conserva la salida anterior. El manifiesto dice de qué
  descarga es el último fichero bueno (`sha256_ok`, `fecha_ok`).
- `docs/fuentes.md` sigue con la fecha de consulta 2026-10-11. Cada lector pone la de su fichero, que está en el manifiesto.
- El sha256 de la OCDE cambia con los mismos bytes: comparar solo los datos.
- Cabeceras HTTP (tercera descarga): 82 de 89 ficheros traen `Last-Modified`; faltan Eurostat y la API del INE.
  La OCDE manda `Last-Modified: 2023-11-14`, que no es una fecha HTTP: no fiarse de ella. El INE declara
  `text/plain;charset=ISO-8859-15`, pero sus CSV se leen como UTF-8 sin error: leerlos como `utf-8-sig`.
- Duración: la descarga entera tardó 3 min en las dos primeras ejecuciones y 8 min 23 s en la tercera (SERPAVI,
  71 MB, tardó 202 s). El perfilado tarda unos 40 s.
- El bot hace un commit unos 5 minutos después de cada push que dispara el flujo. Antes de cada push: `git pull --rebase`.
- La etiqueta nacional cambia de una tabla a otra: "Nacional" (79563, VDP003_01), "Total Nacional" (13896, 6150, 60131),
  "TOTAL NACIONAL" (VDP004_01, Boletín) y "Total nacional" (VDP006_01).

## T05b (INE)
- Números: punto de miles y coma decimal. Las proyecciones traen 6 decimales (36643: "52.972.994,190025").
- El INE publica el periodo siguiente vacío (`""`): 2026M09 está vacío en 76125 y 76127, y el último dato es 2026M08.
- R06: la tabla 9994 usa "Sexo de la persona de referencia" y "Edad de la persona de referencia". Apunta a hogares:
  confirmarlo con el título de la tabla.
- A05: la clase "04.1.1 Alquiler de vivienda principal" está en la tabla 76127 (1188 filas).
- F04: la categoría "Viviendas" está en las tablas 13896 (11.320 filas) y 3200 (29.998).
- D03: la tabla 56945 pesa 191 MB (3,55 millones de filas: edad simple, provincia y sexo). Leerla por trozos y filtrar
  en el flujo. 56945, 39363 (31 MB) y 3200 (11 MB) suman 233 MB de 406: valorar filtrarlas o sacarlas del registro.
- IPC por comunidad (SIT-01): no está en el catálogo. La lista de tablas del IPC (`ine_api_tablas_ipc`, 59 tablas) da
  candidatas: 76136 (índices por comunidades autónomas, general y grupos ECOICOP ver.2: la pareja de 76125, que usa P09)
  y 24078 (índice general por comunidades autónomas, desde enero de 1978; modificada el 2026-09-15). 76136 y 79182 tienen
  el mismo nombre y código y las dos se modificaron el 2026-09-29, como la pareja nacional 76125 y 79181. 76150 (código
  terminado en `_M`) no cambia desde el 2026-02-13. Resuelto en T05b: 76136 (ver `docs/DECISIONS.md`).
- IPC anterior a 2002 (para P03 en precios reales desde 1995): 24077 (índice general nacional, desde enero de 1961).
- Valores de control confirmados en los perfiles: P01 2026T2 = 111,095 y 2026T1 = 107,458; P09 2026M08 = 104,638;
  A06 2026M08 = 2,47 y 2024M11 = 2,20; D01 1-1-2026 = 19.762.059 y 1-7-2026 = 19.874.860; F01 2026M07 = 61.417;
  O08 mayo de 2026 = 341.001; R03 2025 = 38.994; Y01 2041 = 21.943.397 y 2040 = 21.867.217; Y02 2076 = 52.972.994.
- Resultado de T05b (descarga y tratamiento del 2026-10-12, ejecución 38296972565):
  - R06 mide hogares: lo dicen los títulos de las tablas 9994 y 9997 en ine.es.
  - IPC por comunidad: tabla 76136 en P09. Sus filas nacionales ("Nacional") repiten la 76125.
  - La 24077 solo trae datos desde 2002M01 (492 meses vacíos de 1961 a 2001, más 2026M09): no sirve para P03 antes de 2002. Sale del
    registro; entra la 76134 (tasas de variación del índice general nacional desde 1961), para T05d.
  - 76125 y 76136 traen las tasas de 2026M09 (dato adelantado, sin verificar) con el índice de 2026M09 vacío: el último
    periodo cambia según la medida (`ultimos_periodos` en `metadatos.json`).
  - R02: el INE revisó 2026T1 al publicar 2026T2 (30-09-2026): 253.293 millones de euros; el catálogo y BOL57 dan 254.710.
  - R05 (28192): 310 de 3476 valores son negativos, en celdas pequeñas (mujeres en construcción o industria de algunas
    comunidades). Sin verificar qué marca el signo; la serie lleva un aviso y la app no debe usarlos sin aclararlo.
  - A05 (76127): la columna se llama "Clases  ECOICOP ver.2", con dos espacios. El lector deja un espacio en nombres y etiquetas.
  - A03 (59060): la columna Municipio trae 46 filas sin código ("Resto Cantabria"...). Se quitan; la lista va en `metadatos.json`.
  - Tamaño del hogar: D01 usa "1", "2"... "4 y más" (ECP) e Y01 "1 persona"... "4 personas o más" (proyección). PRO-01
    une las dos series: T08 necesita una tabla de equivalencias. T08 (2026-10-15): no hizo falta; PRO-01 une los totales y
    PRO-05 solo usa Y01.
  - R05: los negativos están en Construcción e Industria-Mujeres de 17 CCAA, nunca en filas nacionales (CAU-17 usa el
    nacional). Leer las notas de la tabla 28192 antes de usar las CCAA.

## T05c (Banco de España, Eurostat y OCDE)
- Tabla 1.5 del Banco de España: cp1252, separador `,`, decimales con punto, 8 filas de metadatos arriba (con FUENTE y
  NOTAS abajo) y 681 filas de datos, de ENE 1970 a SEP 2026. `Last-Modified`: 9 de octubre de 2026.
- El perfil omite las cifras de 10 columnas: Sociedad de Tasación, Fotocasa e Idealista (P08), BME (2) y BIS (3), que no
  son oficiales, y Registradores y el Notariado (CIEN), que no declaran licencia abierta.
- SI_1_5.38 y SI_1_5.39: "Elaborado por el Banco de España a partir de datos del Colegio de Registradores" (FUENTE: Banco de España).
  SI_1_5.31 a SI_1_5.33: Registradores hasta diciembre de 2006 y el INE después. T05c decide si se usan.
- R01 en JUN 2026: 8.36 años y 38.01 % (el catálogo da 8,4 y 38,0). A08 (SI_1_5.63): 2.90 (catálogo: 2,9).
- Otras columnas de la tabla 1.5 que repiten series oficiales: SI_1_5.13 (IPC del alquiler, INE) 2.60 en AGO 2026;
  SI_1_5.16 (visados de obra nueva, MITMS) 10901 en ABR 2026, la columna E de 09010600; SI_1_5.4 (valor tasado, MIVAU)
  2355.0 en JUN 2026, el mismo dato que 35101000.
- Nota de A08: "Elaborado por el Banco de España a partir de datos del INE y del Ministerio de Vivienda y Agenda Urbana"
  (insumos oficiales). Falta aclarar el contraste 6. Nota de R01: precio medio de una vivienda libre de 93,75 m²
  entre la renta bruta estimada del hogar mediano.
- SI_1_5.82 trae la descripción mal codificada ("EstadÃ­sticas"): corregirla al leerla.
- Eurostat P06 (prc_hpi_q): 38 territorios, con EA, EA20 y EA21 (desde 2026): elegir una composición fija para
  "zona del euro". Unidades I15_Q, I25_Q, RCH_Q y RCH_A, y la dimensión `purchase` (TOTAL, DW_NEW y DW_EXST).
- F06 (irt_st_m): 5 tipos; el que hace falta es IRT_M12.
- R08 (ilc_lvho07c): RENT_MKT para "inquilinos a precio de mercado".
- R07 (ilc_lvho02) y la OCDE (P07) se piden con todos los países desde la tercera descarga (SIT-16 y CAU-18):
  R07 trae 46 territorios de 2003 a 2025; la OCDE, 51 territorios, 7 medidas y 47.442 observaciones de 1956-Q1 a 2026-Q3.

### Resultado de T05c (2026-10-13)
- 11 series nuevas en `data/processed/`: R01, A08, F07, F08 y O10 (tabla 1.5 del Banco de España), F06, P06, D06, R07 y R08
  (Eurostat) y P07 (OCDE). 38 de 38 series tratadas; los 34 controles de las series nuevas cuadran.
- Las cifras anuales de la tabla 1.5 en PDF son la media de los trimestres (R01, relación préstamo-valor) o, con reserva, el 4T (A08).
- P06: Grecia no publica en `prc_hpi_q` y Suiza no tiene dato del total en base 2015; EA21 y EA20 cubren 2005T1–2026T2.
  Eurostat marca 80 valores de Noruega y Turquía con `d` (definición distinta).
- P07: 37 de los 38 países de la OCDE tienen dato de las cinco medidas (Costa Rica no). Corrección de T07c: eso vale para el precio real; los dos cocientes frente a la media de largo plazo solo los tienen 24 países (`DATASETS.md`, P07). Todas llegan a 2026T2;
  OBS_STATUS es `A` (dato normal) en todos los valores.
- R07 trae 148 valores con ruptura de serie (`b`). R08: el total de la UE empieza en 2010.
- Contraste 6: BOL57 T5.2 es 1,8 veces A08 en los tres puntos comparados (1T 2018, 4T 2025 y media de 2025; causa
  sin verificar). BOL57 T6.6 sí reproduce R01.
- Para T05d: la tabla 1.5 sirve de contraste de P03 (SI_1_5.4 = 2.355,0 en el 2T 2026), O01 (SI_1_5.17 a SI_1_5.19,
  iniciadas), F02 (SI_1_5.25 a SI_1_5.27, transacciones ante notario) y O05 (SI_1_5.16). `bde.read_table` las lee por
  alias: todas tienen una fuente de la lista `BDE_OFFICIAL` (MIVAU y MITMS). Ojo: el lector pone toda fila como
  España (`00`); las columnas regionales (SI_1_5.7 a SI_1_5.9, SI_1_5.21 a SI_1_5.23, SI_1_5.28 a SI_1_5.30) necesitan
  su territorio antes de usarse.

## T05d (MIVAU y MITMS)
- P03 en precios reales antes de 2002: la 24077 no tiene datos antes de 2002M01. Encadenar el índice de P09 hacia atrás con las
  tasas de la 76134 (registrada en T05b; mirar su perfil).
- O03: 32201000 + 31306000 reproducen el control de BOL57 T1.4. 2021: 84.091 + 10.637 = 94.728. 2022: 89.545.
  2023: 89.320. 2024: 100.980. 2025: 80.792 + 12.858 = 93.650. Total: 468.223.
- F02 (34010110, hoja "2024, 2025, 2026"): 2024 = 715.678 y 2025 = 751.907 (suma de los 4 trimestres), como el control.
  1T 2026 = 170.920; el catálogo da 163.322 (provisional): el dato está revisado y hay que poner al día el control.
  2T 2026 = 182.637 = 19.440 (nueva) + 163.197 (segunda mano). La última hoja de 340101d0 da el mismo total.
- P03: 35101000 da 2.355,0 €/m² en el 2T 2026, +1,7 % trimestral y +12,5 % anual.
- O04 (09011600): 2025 = 88.254 y 2024 = 97.837, como el control. Último mes: abril de 2026.
- O05 (09010600): último mes, abril de 2026. Una sola hoja con años y meses; la fila más reciente es la primera (fila 14).
- Las hojas de los dos BOLC no traen nombres de columna en las celdas. Sacarlos de la nota metodológica o deducirlos:
  la columna E es obra nueva, porque coincide con SI_1_5.16.
- xlrd avisa "file size not 512 + multiple of sector size" en los dos BOLC. Se leen igual.
- F03 (b) (340101d0): una hoja por trimestre desde el 1T 2007 (78 hojas). "3t 2007" y "4t 2018" tienen 78 filas, no 86.
  Desglose: residentes en España y no residentes, cada uno en españoles y extranjeros; total nacional, CCAA y provincias.
- 35103500: 86 hojas con dos formas: 6 columnas con datos desde la fila 20 (hasta T4A2009) y 10 columnas con datos desde
  la fila 18 (desde T1A2010). Nombres de hoja con espacios al final ("T2A2005 ");
  valores "n.r"; una provincia escrita "Córdaba".
- El Boletín usa nombres de territorio sin códigos ("TOTAL NACIONAL", "Andalucía"…). Hace falta una tabla de
  equivalencias con los códigos del INE (G01).
- O01 y O02 mensuales: mejor VDP005_01 y VDP007_01 (CSV largos) que los XLS anchos. No traen total nacional: sumar
  provincias y comparar con el total del Boletín.
- Los XLS mensuales anchos (32100500, 32101000, 31202000 y 31205000): título en B7 y B8, unidad en B10, años en la fila 11
  ("2026 por meses" en HK), meses en la fila 12 y datos desde la fila 13 (TOTAL NACIONAL), un mes por columna de C
  (enero de 2008) a HP (junio de 2026). Notas al pie desde la fila 76.
- VDP003_01: "Segunda" y "Segunda Mano" son la misma categoría; CODCOMUNIDAD trae "01" y "1"; el total se llama "Nacional".
- VDP007_01: "Certificación Definitiva" y "Certificación Provisional". La columna `Descripción` da la tabla de origen.
  Corrección de la auditoría del 2026-10-28 (A5): así era hasta el formato del 2026-10-22; desde entonces,
  `TIPO_TRAMITE` y `ESTADO`, sin `Descripción` (apartado «Formato nuevo de VDP005_01 y VDP007_01»).
- VDP006_01: la cadena "null" sale en CPRO en las filas de Ceuta y Melilla. Tiene filas "Total nacional".
- VDP004_01: errata en la categoría "PMS Entre 5000 y 10000 hab hab".
- 33100500 y 33102000 son XLSX con extensión `.xls`.

### Resultado de T05d (2026-10-13)
- 11 series nuevas en `data/processed/`: P03, P04, F02, F03 (b), O01, O02, O03, O04, O05, O06 y O09. P09 gana la medida
  "Índice enlazado". Lectores: `src/data/mivau.py` (CSV) y `src/data/boletin.py` (XLS del Boletín online y del MITMS);
  cálculos: `src/data/calculos.py`. 49 de 49 series tratadas y todos los controles ok (ejecución 38376029993).
- P04: los 306 municipios del Boletín tienen código del INE (2005T1–2026T2; de 283 a 306 por trimestre). Hace falta
  juntar los nombres de las tablas 59531 y 59060 (la 59531 escribe "Castelló de la Plana"), quitar los "Resto de
  <provincia>" (código 999) y seis alias ("Vitoria", "Mahón", "Palma de Mallorca"...). Siete municipios nuevos salen
  bajo la provincia de otro (Almuñécar bajo Córdoba, Illescas bajo Guadalajara...): se buscan en toda España. Tres
  celdas traen "." o "º" sueltos: se leen como vacías y se dicen.
- Territorios: los 72 nombres del Boletín y los de los CSV se resuelven en G01 salvo "Ceuta y Melilla" juntas, que se
  quitan siempre. `VDP006_01` llama "Total nacional" (columna de comunidad) y "Total CCAA" (columna de provincia) a
  los totales; Murcia no trae `CODAUTO`. `VDP004_01` trae 745 filas con dato y sin territorio.
- El CSV del MIVAU y el Boletín coinciden en todas las filas repetidas (O01: 27.081; O02: 27.084; O06: 4.550). En P03,
  33 de 14.234 solo difieren en el redondeo (el CSV da dos decimales). SI_1_5.4 y SI_1_5.16 del Banco de España
  reproducen P03 y O05 (O05: 414 meses). Corrección de la auditoría del 2026-10-28 (A5): con el CSV del 2026-10-22, O02
  tiene 13.359 filas repetidas y 18 no coinciden, todas de enero a marzo de 2026 (apartado «Formato nuevo de VDP005_01 y
  VDP007_01»); O01, O06 y P03 dan las mismas cifras de arriba.
- El MIVAU revisa el último trimestre: F02 1T 2026 = 170.920 (BOL57: 163.322); O02 1T 2026 = 5.141 calificaciones
  definitivas (BOL57: 5.215; el 1T 2025, 2.982, no cambia); F03 (b) 1T 2026 = 16,35 % de compras por extranjeros
  (BOL57: 16,5 %). Los controles usan el dato revisado y citan el de BOL57. Corrección de la auditoría del 2026-10-28
  (A3): en O02 está sin verificar cuál de las dos cifras es la revisada. La tabla 31205000 (8 de octubre) da 5.141,
  pero las provincias del CSV del 2026-10-22 vuelven a sumar 5.215 (apartado «Formato nuevo de VDP005_01 y
  VDP007_01»).
- O03 cuadra con BOL57 T1.4 en 2021–2025 (total 468.223) y cada año es la suma de sus doce meses (2008–2025). El año
  2024 no tiene Canarias ni sus dos provincias: las tablas anuales de calificaciones (31303000 y 31306000) dicen "ND"
  (no proporciona datos), y la mensual y el CSV ponen 0 en cada mes. O02 quita esos 72 meses (`annual_gaps`): son
  sin dato, no cero. Afecta a CAU-03 por provincia.
- Valores que no son dato: el CSV de P03 da 0 €/m² en 18 filas de 2011–2013 (Cuenca, Huesca, Ourense, Palencia,
  Segovia, Soria, Teruel y Melilla, sin dato en el Boletín), y P04 trae 15 €/m² en siete celdas del 2T 2013 (seis
  municipios, con "n.r" en los trimestres de al lado). El tratamiento quita todo valor tasado por debajo de
  100 €/m² (`minimum`) y lo cuenta en las comprobaciones. El valor real más bajo es 375,8 (Jaén, 1995T1).
- P09: el índice enlazado llega a 1961M01 (492 meses antes de 2002M01). Rehecho igual desde 2025M09–2026M08, el
  índice oficial de 2002–2025 se aparta como mucho un 0,27 %. Con él, el valor tasado de 1995T1 (670,8 €/m²) son
  1.426 €/m² del 2T 2026 (IPC × 2,13), frente a 2.355,0 nominales (SIT-04).
- `bandera` = p: solo F02 y F03 marcan un dato como provisional (el 2T 2026: "2º (**)" en 34010110 y siguientes,
  "(**) Segundo trimestre de 2026" en 340101d0). Las tablas de P03, O01 y O02 no traen marcas: el "(*)" de 35101500 y
  35102000 es una nota del título. 33102000 (O06) trae "(*) Datos provisionales" sin que el perfil diga de qué años.
- Para T05e:
  - F03 (a), de la ERI de Registradores, es otra medida (porcentaje de compras de extranjeros en el registro) que
    F03 (b) (escrituras ante notario, por residencia y nacionalidad). `f03.csv` y `load_f03()` dan hoy solo (b): (a)
    necesita una tabla aparte o una columna que diga la fuente.
  - Para G01 por municipio: la tabla 59531 del INE (Censo 2021) trae 3.185 entradas: 3.139 municipios y 46 "Resto de <provincia>";
    P04 ya la usa para poner código a los municipios del Boletín (`boletin.MunicipalityIndex`).

## T05e (ficheros grandes, mapas y cifras transcritas)
- SERPAVI (A04): 6 hojas. Metadatos tiene 3 columnas y define cada campo; las 5 hojas de datos (CCAA, Provincias,
  Municipios, Distritos y Secciones censales) tienen de 282 a 285 columnas.
  - Traen ALQTBID12_M_VC_aa y ALQTBID12_M_VU_aa (alquiler mensual mediano por vivienda): la vista b de SIT-10 es posible.
  - Navarra (200 celdas vacías) y País Vasco (260) tienen huecos: régimen foral.
  - Los nombres de Metadatos no coinciden con los de las hojas ("ALQM2mes_LV_M_VC_AA" frente a "ALQM2_LV_M_VC_11").
  - Metadatos tiene erratas: campos VU descritos como "VC" (filas 26–27 y 32–33).
  - La fila 21 de la hoja CCAA es un total sin etiqueta.
- G02: los ZIP traen el `.shp`. Faltan el `.prj`, los campos del `.dbf` y la licencia.
- G01: se puede derivar de los códigos de CCAA y provincias de las tablas del INE.
- F09 no está en el registro, y poderjudicial.es no está en `OFFICIAL_DOMAINS` (`src/data/sources.py`).

### Resultado de T05e (2026-10-13)
- 5 series nuevas en `data/processed/`: A04, P05, F09, O11 y G02 (los mapas, `g02_provincias.geojson` y
  `g02_ccaa.geojson`, de 1 MB cada uno). F03 gana la variante (a) (columna `medida`) y G01 los municipios. Lectores:
  `src/data/serpavi.py`, `cgpj.py`, `mapas.py`, `transcritas.py` e `internacional.read_ahd`. 54 de 54 series tratadas
  y todos los controles ok (ejecuciones 38415277717 y 38416546543; tras la revisión, 38450761895).
- Cifras transcritas (`data/transcritas/`): P05 es la tabla del IPVVR de la ERI 2T 2026 (p. 7, 46 trimestres), sin
  frase que citar: su control es la media de los cuatro métodos (±0,1). F03 (a) sale de 17 informes (2T 2020 a 2T 2026,
  sin el 1T 2022): cada cifra lleva su informe, su página (las dos notas web de 2020 no tienen) y la frase que la da, y
  el lector busca la cifra en esa frase. Los 9 trimestres que salen en más de un informe coinciden y 10 variaciones del
  texto cuadran. La ERI da +3,14 % trimestral; con los índices de la tabla, redondeados, sale 3,13: el control compara a
  un decimal. Segunda lectura (2026-10-13, lector automático): la tabla de la p. 7 (4T 2025 a 2T 2026) y las dos cifras
  de la p. 34 de la ERI 2T 2026, y las del 2T 2022 (14,66 % y +1,49 pp), coinciden con la transcripción.
- Errata de la ERI 2T 2026, según la segunda lectura: el resumen (p. 3) escribe "(13,92% 4T25)" y la p. 34 "(13,92%
  1T26)". La cifra es del 1T 2026: la ERI 4T 2025 da 13,52 % para el 4T 2025 y BOL57 (p. 4) da 13,9 % en el 1T 2026.
- A04: el libro y la metodología del MIVAU coinciden en 2024 (2.271.987 viviendas colectivas en España), pero la tabla
  A1 da menos viviendas de 2016 a 2021 (2016: 1.292.617 frente a 1.461.337) y el total de España del libro no tiene
  Gipuzkoa en 2022 y 2023 (contraste 10 del catálogo). El total de España es la fila sin etiqueta de la hoja CCAA y
  cuadra con la suma de las comunidades (26 de 26). En 2024 las 52 provincias tienen mediana: la más alta, Madrid
  (12,12 €/m² al mes en vivienda colectiva); la más baja, Lugo (4,27). En 2023 faltan Álava y Bizkaia.
- F09: España es la suma de las 50 provincias en las 289 cifras, y las provincias cuadran con su TSJ en 4.912 de 4.913
  (Madrid, 1T 2019, por 1). El libro por TSJ escribe "CASTILLA - LEÓN" y abrevia cuatro comunidades ("MADRID,
  COMUNIDAD"): el lector empareja por alias y por palabras y lo dice en las comprobaciones. Ceuta y Melilla no tienen
  fila. 1T 2026: 4.005 lanzamientos practicados (−45,4 % interanual) y 7.194 ejecuciones hipotecarias presentadas.
- G01: 8.132 municipios del fichero del INE, cada uno en la comunidad de su provincia. G02: los ZIP traen `.prj` (Web
  Mercator) y `.dbf` (código del INE en `CodINE`). Las capas son las Líneas límite del IGN (CNIG, 21-10-2020) pasadas a
  Web Mercator por el MIVAU, con licencia CC BY 4.0: la atribución va en cada GeoJSON y en `metadatos.json`. Cada capa
  trae recintos sin territorio ("Territorio no asociado", código 54 o 20), que quedan fuera. La simplificación (500 m)
  deja 58.463 de 1.029.469 vértices en la capa de provincias. El redondeo a 4 decimales deja 329 anillos por capa sin
  área o del revés (islotes de pocos metros, sobre todo en Girona y Santa Cruz de Tenerife): salen del mapa y las
  comprobaciones los cuentan. El área se calcula en enteros: en coma flotante, una raya daba -6e-14 o 0 según la máquina.
- O11: el libro XLSX da la cifra exacta de España, 1,13 % (dato de 2019); el PDF solo decía "menos del 2 %". Media de
  la OCDE, 7,07 %. Cada país tiene su año (2013 a 2023); las medias no traen año y van con el del título, 2022.
- F03: el % de compras de extranjeros es mayor en las escrituras (b) que en el registro (a) en los 24 trimestres
  comparados, de 0,26 a 5,73 puntos (contraste 5). La causa no está verificada.
- Para T06:
  - Los mapas se leen con `load_map("provincia")` y `load_map("ccaa")`. El pie de cada mapa repite la atribución del
    IGN: `source_note("G02")` ya la añade.
  - P04 escribe 9 municipios con su nombre antiguo ("Alicante/Alacant", "Maó-Mahón"; G01 dice "Alacant/Alicante",
    "Maó"): el gráfico toma el nombre de G01 por el código.
  - SIT-10 (A04): 2024 tiene las 52 provincias; 2023, 50 (sin Álava ni Bizkaia).
  - O11: cada país tiene su año (España, 2019); el pie del gráfico lo da, no el último periodo de la serie.
  - P05 y F03 (a) se ponen al día a mano cada trimestre (`data/transcritas/LEEME.md`). El CGPJ y el INE cambian el
    nombre de su fichero (cada trimestre y cada año): `src/data/sources.py`. F09, P05 y F03 dan un aviso en
    `INDEX.md` cuando su último periodo empezó hace más de 300 días.

## T05f (apartado Consecuencias)
- Seis series que T03c añadió al registro: D07 y R09 (Eurostat), R10 y R11 (Censo 2021), R12 (EPSH 2022) y R13
  (ECAPSH). Tres cifras que faltan en las tablas salen de notas de prensa del INE.

### Resultado de T05f (2026-10-14)
- 6 series nuevas en `data/processed/`: D07, R09, R10, R11, R12 y R13. 60 de 60 series tratadas y los 48 controles ok
  (ejecución 38550342847). Lectores: `ine.py` (columna mixta de comunidades y provincias) y `transcritas.read_notes`
  (notas de prensa del INE).
- R10: la 59524 da España, las 19 comunidades y las 52 provincias en la columna "Comunidad Autónoma y Provincia", con
  códigos que se repiten ("04 Almería" es provincia y "04 Balears, Illes", comunidad). El nivel sale de G01 por código
  y nombre (sin espacios ni signos: "Castilla-La Mancha" es "Castilla - La Mancha"); un nombre que G01 no tiene falla
  en vez de adivinar. Las 72 etiquetas se resuelven. Las 72 cifras de España coinciden con la 59519, y las provincias
  y las comunidades suman 18.536.616 cada una. La columna de la superficie se llama "Superficia de la vivienda"
  (errata del INE): pasa a `superficie`.
- Cifras transcritas de notas de prensa del INE (`data/transcritas/r11.csv`, `r12.csv` y `r13.csv`): cada fila lleva
  la cita literal de la nota (frase, fila de tabla o serie del gráfico) y el lector busca la cifra en ella, con o sin
  punto de miles ("7.199" en una frase, "13033" en los datos de un gráfico). En un gráfico, los años deben salir en la
  cita en su orden. Las filas de una nota en PDF llevan su página; las de una nota web, no.
  - R11: personas residentes (p. 2 de la nota del Censo): 7.199 en alojamientos, 47.059.773 en viviendas
    convencionales y 47.066.972 en total, en la columna `medida` junto a las viviendas de la 59515.
  - R12: el total de 2012, 22.938 personas (p. 12 de la nota de 2022): +24,5 % hasta 2022, como dice la nota.
  - R13: plazas existentes y ocupadas de 2006 a 2024, del gráfico de la nota de 2024. El PDF de esa nota no se pudo
    abrir (error del cliente, dos veces): la fuente es la nota web, sin páginas. 2020 y 2022 cuadran con sus notas
    (p. 5 y p. 3) y 2024, con la 75682. La ocupación de 2018 (89,0 %), 2020 (86,2 %) y 2022 (81,2 %) y las variaciones
    (+49,4 % de plazas de 2022 a 2024; −1,3 % de ocupadas de 2018 a 2020) cuadran con las notas.
- D07: 339 valores. Eurostat no da los grupos de 16 a 19, de 16 a 24 y de 16 a 29 años de España en 2013 (el perfil
  cuenta 339 valores con dato). La UE empieza en 2010. Eurostat marca 81 valores como estimados.
- R09: 16 grupos de edad por tres umbrales (total, por debajo y por encima del 60 % de la renta mediana), sin huecos.
  España 2025: 9,5 % en total; 17,9 % por debajo del umbral y 7,4 % por encima.
- Definiciones de Eurostat en `metadatos.json` (traducción y texto en inglés): D07, de Statistics Explained ("Young
  people - housing conditions"); R09, del glosario ("Overcrowding rate", versión del 06/07/2021).
- Contraste 11: la cifra de la ECH (55,0 % de 25 a 29 años en 2020) está en su nota de prensa (07/04/2021, p. 1 y 6).
  La tabla de la ECH que la da: sin verificar (las carpetas de tablas de población residente dieron un error
  del servidor, y la de hogares no la tiene).
- Para T06c:
  - SIT-19 (D07): las edades del gráfico (18–24, 25–29 y 25–34) están completas: España 2004–2025 y UE 2010–2025. El
    pie del contraste 11 está en las notas de D07.
  - SIT-20 (R09): columnas `edad` y `umbral_pobreza`; el total es "Total" en las dos.
  - Banderas de Eurostat (columna `bandera`; nombres en `EUROSTAT_FLAGS`, `src/charts/acceso.py`): R09 marca ruptura
    de serie (`b`) en 33 valores de España, en 2005 (total, menores de 18, de 18 a 64 y 65 o más) y en 2011 (total
    y seis grupos más, no el de 15 a 29). De 2010 a 2011, la serie de 15 a 29 años pasa de 7,7 % a 10,8 % y el
    total, de 5,0 % a 6,6 %: puede ser la ruptura (inferido). La UE de 2010 a 2018 es estimada (`e`): 432 valores en
    R09 y 81 en D07.
  - SIT-21 (R10): columnas `tamano_hogar` y `superficie`. "No consta" (188.139 viviendas en España) no da superficie:
    el gráfico debe decir si la deja fuera del % o la cuenta aparte.
  - SIT-22 (R11 y R12): en R11, filtra `medida` ("Viviendas" o "Personas residentes"); las personas solo están para
    España y el total de municipios. En R12, el total de 2012 solo está para España, ambos sexos y lugar "Total".
  - Redondeo: las partes no suman el total. R12: los lugares suman 28.553 (total, 28.552) y los hombres por
    comunidad, 21.898 (total, 21.900). R13 en 2024: las comunidades suman 39.893, 34.150 y 8.527 plazas existentes,
    ocupadas y ocupadas por mujeres (España: 39.888, 34.145 y 8.523). El gráfico usa el total de la tabla.
  - SIT-23 (R13): 2006–2022 solo España; 2024 por comunidad. La unidad cambia con el indicador (plazas o %). La
    ocupación (%) solo está en 2024: para 2006–2022 se calcula con las plazas ocupadas y existentes, como hacen los
    controles. Las plazas en centros para inmigrantes solo están para España en 2024.
  - SIT-23, cambio de método: desde 2022, las plazas ocupadas son las de personas de 18 años o más, y la capacidad
    cuenta todas las plazas del centro (notas de 2022, p. 3, y de 2024). La ocupación de 2022 y 2024 no se compara
    del todo con la de 2006–2020: la bajada de 86,2 % a 81,2 % puede deberse en parte al cambio (inferido). El
    gráfico marca el cambio.
  - SIT-23, textos: la nota de 2020 (p. 1) dice que los centros "acogieron a una media de 17.772 personas
    diariamente": son personas en un día medio, no personas distintas. Las plazas en centros específicos para
    inmigrantes fueron 21.298 en 2024, un 100,9 % más que en 2022 (nota de 2024): con esa variación, unas 10.700 de
    las 13.198 plazas nuevas desde 2022 están en esos centros (cálculo propio; la nota no da la cifra de 2022).
  - R11, R12 y R13 tienen tablas con nombre: el pie dice "nota de prensa ..., cifras transcritas" (`source_note`).

## T08 (página Proyecciones, 2026-10-15): lo que sirve a T05g y T08b
- Uniones el 1 de enero de 2026 (avisos de PRO-01 y PRO-07; causa sin verificar): hogares, la ECP (D01) da 19.762.059 y
  Y01 parte de 19.759.349 (2.710 menos); población, D03 (provisional) da 49.596.376 e Y02 parte de 49.590.099 (6.277
  menos). La vista España de PRO-11 une D01 e Y01 como PRO-01 (`hogares_brecha._households`).
- Y03: T08 leyó la tabla 36651 (emigraciones) en el CSV del INE: 2026 = 734.043 y 2075 = 557.609, iguales que
  `y03.csv`. Y02 sigue con totales por sexo: la edad la trata T05g.
- O05 frente a O03 (7.4, `completion_ratio`): 0,97 viviendas terminadas por visado el mismo año (1992–2025) y 0,95 con
  2 años de retardo (1994–2025); en 2021–2025, de 0,79 a 0,90.
- Piezas reutilizables: `comun.region_map()` (límites de las comunidades, con Canarias en su recuadro), las cifras
  negativas de `bar_figure` a la derecha del cero y `demografia.RANKING_NAMES` (nombres cortos de comunidades) para el ranking de
  PRO-11.

## T05g (relevo generacional, 2026-10-16): lo que sirve a T08b
- Series en `data/processed/`: D08 (1.227 filas), D09, F10 e Y06, e Y02 con España por edad simple. 64 de 64 series
  tratadas y los 23 controles de D08 ok (ejecución 38967215635). Lectores: `loaders.load_d08`, `load_d09`, `load_f10`,
  `load_y06` y `load_y02`.
- D08, por la columna `tabla`:
  - `censo21_personas`: personas de la muestra del Censo 2021 por 10, por `sexo` ("Hombre", "Mujer"), `edad` (de
    "0 años" a "100 y más años") y `tamano_hogar` (de "1 persona" a "5 o más personas"): 1.010 filas, con 0 en los
    cruces sin personas.
  - `59552`: personas en establecimientos colectivos por sexo y edad, con `tamano_hogar` = "Establecimiento colectivo"
    (202 filas).
  - `59535`: hogares (`medida` = "Hogares"), 5 por tamaño ("Ambos sexos", "Todas las edades") y 4 de una persona por
    sexo y edad ("Menos de 65 años" y "65 años o más").
  - `censo2021_miembros`: personas del censo completo por tamaño del hogar y en establecimientos colectivos (nota de
    prensa del 30/06/2023, p. 2).
  - Filtrar siempre por `tabla`: las personas por tamaño están en la muestra y en la nota, los establecimientos
    colectivos en la 59552 y en la nota, y `edad` mezcla edades simples con "Todas las edades", "Menos de 65 años"
    y "65 años o más". Sumar sin filtrar cuenta dos veces.
- Etiquetas al cruzar: D08 dice "Hombre" y "Mujer"; Y02 e Y06, "Hombres", "Mujeres" y "Total". La última edad es
  "100 y más años" en D08 e Y02 y "99 y más años" en Y06: en el grupo de 80 o más da igual. En Y06, cada fila da la
  edad o la generación y la otra columna lleva el total ("Todas las edades" o "Total generación"); las generaciones van
  de "1926 y anteriores" a 2075. Y02 es la población a 1 de enero (2026–2076) e Y06, las defunciones del año
  (2026–2075). En Y02, las CCAA (36680) solo traen "Todas las edades".
- Cifras de partida (cálculo propio con `d08.csv`; T08b las repite con el código). Grupos de edad del INE: menos de 20,
  20–39, 40–59, 60–79 y 80 o más.
  - Viven solos, sobre toda la población del grupo (con establecimientos colectivos, el denominador de PRO-10):
    hombres 0,2 %, 9,0 %, 13,0 %, 13,6 % y 18,9 %; mujeres 0,2 %, 6,7 %, 8,5 %, 19,9 % y 38,7 %.
  - En establecimientos colectivos: menos del 1 % en cada grupo, salvo con 80 o más (hombres 2,4 %; mujeres 4,7 %).
  - Propensión a cada tamaño del hogar (1, 2, 3 y 4 o más personas), en % de la población del grupo en viviendas
    familiares (PRO-11):

    | Grupo | Hombres | Mujeres |
    |---|---|---|
    | Menos de 20 | 0,2 · 6,0 · 22,3 · 71,5 | 0,2 · 6,1 · 22,8 · 70,9 |
    | 20–39 | 9,0 · 17,7 · 27,3 · 46,0 | 6,8 · 18,3 · 27,4 · 47,6 |
    | 40–59 | 13,1 · 17,6 · 25,2 · 44,1 | 8,6 · 20,5 · 27,8 · 43,2 |
    | 60–79 | 13,7 · 42,0 · 24,2 · 20,2 | 20,0 · 42,5 · 20,8 · 16,6 |
    | 80 o más | 19,4 · 50,3 · 17,1 · 13,2 | 40,6 · 33,8 · 13,1 · 12,4 |

  - Tamaño medio: 4,48 personas en el grupo de 4 o más y 5,57 en el de 5 o más (personas de la nota entre hogares de la
    59535). Con las personas de la muestra y esos tamaños salen 18.538.648 hogares, frente a 18.539.223 de la 59535
    (−0,003 %): sirve de prueba de PRO-11 en 2021.
- La muestra se aparta del censo completo hasta un 0,5 % en una celda (contraste 13 del catálogo): T08b toma de ella
  proporciones, no niveles. El control de los hombres de 65 años o más que viven solos da 0,995 frente a 1,00 ± 0,005
  (unos 0,06 puntos salen de clasificar por la edad y no por la estructura del hogar, como la 59535): si falla con un
  fichero nuevo del INE, mirar el contraste antes que el lector. El lector falla si el Parquet trae una columna de
  peso: el factor 10 dejaría de valer.
- Baby boom: generaciones de 1958 a 1977 (`series_ine.BABY_BOOM`, con su control en D09; máximo en 1964, 694.625
  nacimientos; 1958 pasa del umbral por 39). La 36646 da las defunciones por generación sin edad: para darles la
  proporción que vive sola, T08b necesita el grupo de edad de cada generación en el año t, unos t − g años
  (aproximación en los bordes de los grupos; sugerencia sin probar).
- Trampa de la 36646 (revisión de T05g): la generación más antigua de cada año suma también las anteriores. En 2026
  se llama "1926 y anteriores"; desde 2027, solo da el año (t − 100). En 2027, "1927" = 12.039 defunciones y
  "1928" = 5.509; en 2058, "1958" = 50.411 y "1959" = 15.597; en 2075, "1975" = 86.636 y "1976" = 22.432. Desde
  2058 esa generación cae dentro del tramo, y sumar 1958–1977 a ciegas mete defunciones de generaciones anteriores (el
  exceso de la más antigua sobre la siguiente va de unas 35.000 en 2058 a unas 64.000 en 2075). T08b debe tratarla
  como "y anteriores" (fuera del tramo, o repartida con una regla que diga el aviso) o calcular la parte del baby
  boom con la 36647 por edad. Un control de Y06 comprueba que es un grupo abierto: sus defunciones quedan entre las de
  99 y más años de la 36647 y esas menos las de la generación siguiente.
- Corrección de T08b (2026-10-20) a la trampa: el exceso de la generación más antigua sobre la siguiente no es todo
  de generaciones anteriores al tramo. En 2058 casi todo lo es (T08b estima 34.686 defunciones de las nacidas antes
  de 1958); en 2075, casi nada (218): el resto son defunciones de las generaciones de 1958 a 1974 con 100 años o
  más, que sí son del baby boom. Sumar el tramo a ciegas da unas 35.000 defunciones de más en 2058, y el error baja
  después. T08b separa las anteriores con la estimación de `docs/PLAN-APP.md`, 7.5 (pieza 1), y un aviso de PRO-10
  la explica.
- F10, referencia de PRO-10 y no medida: 208.455 viviendas transmitidas por herencia en 2025 (201.612 en 2024).
- Lección: Y02 cambió de forma (España por edad) y los lectores de PRO-07 fallaron cuando el flujo publicó la salida
  nueva. Antes de cambiar las columnas de una serie, buscar sus usos (`load_y02`) y filtrar el total donde haga falta.

## T05h (Catastro, 2026-10-26): lo que sirve a T05i
Leído con un flujo de prueba (`explorar-catastro.yml`) en una rama aparte que no se fusiona,
`claude/t05h-descarga-catastro`: bajó desde GitHub Actions la página de titularidad, sus scripts y los ficheros de 2006
a 2027, y subió el resultado a esa rama. Una tercera pasada corrió `fetch.py` y `profile.py` con los nueve ficheros del
registro: 9 de 9 bajados (HTTP 200, CSV válido) y 9 perfiles sin error (ejecución 40364073271). La rama guarda copias
de los ficheros de España, comunidades y provincias de 2024 a 2026 (commit 1bbd22a, carpeta `explorar/csv/`) y de sus
perfiles (commit 53d6777, `explorar/prueba/`). También copia la página del Catastro y sus scripts: conviene borrarla
antes de hacer público el repositorio. Hay que confirmarlo todo con el fichero que baja `datos.yml`.
- URL: la página arma la URL en `abrecsv(ruta, select)`: `ruta + año + "/" + fichero + ".csv"`, con ruta
  `https://www.catastro.hacienda.gob.es/documentos/estadisticas/propietarios/`. "Padrón urbano - Uso residencial" es
  `P_SPI_{total|aut|prov|mun}_V`; `_V_TPF`, el desglose por tipo de persona fiscal; `_U`, `_R` y `_B`, los padrones
  urbano, rústico y de bienes especiales (sin probar). La página solo enseña estos botones desde 2024 (`show2beta()`).
- Años: hay fichero de 2024, 2025 y 2026. Para 2006–2023 y 2027 el servidor responde HTTP 200 con su página de error
  (HTML, 16.110 bytes): un fichero que falta no da 404. `fetch.py` lo marca como error ("se esperaba csv y llegó html").
  `Last-Modified`: 2026, el 13/10/2026; 2024 y 2025, del 6 al 10 de julio de 2026 (los volvieron a subir). La
  metodología dice: base de datos de primeros de octubre, publicación a primeros de noviembre. Cada año nuevo se añade
  a mano a `CATASTRO_YEARS` (`src/data/sources.py`).
- Registro: `catastro_p_spi_{total|aut|prov}_v_{2024|2025|2026}`, método CATASTRO-CSV, serie R14. En `UNTREATED`
  (`src/data/process.py`, `UNTREATED_CATASTRO`) hasta que T05i escriba el lector y la serie: entonces salen de ahí (el
  test de `tests/test_process.py` lo exige). No se registran el de municipios (1,2 MB) ni el de persona fiscal.
- Forma: separador `;`, fin de línea CRLF, enteros sin separador de miles, sin filas de notas. Codificación Windows-1252
  ("Andalucía"); el de España no lleva acentos. Cabeceras:
  - España: `AREF;NUM_SUJETOS_PASIVOS;U_…;INMUEBLES;I_U_…` (51 columnas, una fila). En 2024 la primera columna se
    llama `EJERCICIO`, no `AREF`: el lector debe aceptar las dos.
  - Comunidades: `AREF;CCAANOM;…` (52 columnas, 17 filas: 15 comunidades, Ceuta y Melilla).
  - Provincias: `AREF;CCAANOM;PROVINCIA;…` (53 columnas, 48 filas).
  - Municipios (no registrado): `AREF;CCAANOM;PROVINCIA;CODINE;MUNINENOMBRE;…`.
  - Sin códigos de comunidad ni de provincia: solo nombres, como "Asturias (Principado de)", "Balears (Illes)",
    "Castilla - La Mancha", "Comunidad Valenciana", "Madrid (Comunidad de)", "Murcia (Región de)", "Rioja (La)",
    "Coruña (A)" y "Palmas (Las)". Hay que llevarlos a los códigos de G01.
  - Columnas de cada tipo de titular (`PF` física, `PJ` jurídica privada, `PE` jurídica pública, `PD` otros) y tramo
    (`HASTA_1`, `HASTA_5`, `HASTA_10`, `HASTA_25`, `HASTA_100`, `MAYOR_100`): `U_PF_HASTA_1`… para titulares e
    `I_U_PF_HASTA_1`… para inmuebles.
- Intervalos no acumulados: en cada fila de los tres años, los 24 `U_` suman `NUM_SUJETOS_PASIVOS` y los 24 `I_U_`
  suman `INMUEBLES`; `I_U_x_HASTA_1` = `U_x_HASTA_1`, y los inmuebles por titular de cada columna caen dentro de su
  tramo. `HASTA_5` es "de 2 a 5", `HASTA_10` "de 6 a 10", y así.
- Cada ámbito cuenta a un titular una vez dentro de su territorio. Los inmuebles cuadran (comunidades y provincias
  suman los de España, en los tres años), pero los titulares no: en 2026, las comunidades suman 18.139.961 frente a
  17.137.186 en España (1.002.775 más) y las provincias, 18.589.299. El tramo también cambia con el ámbito: quien tiene
  una vivienda en Madrid y otra en Toledo está en "1" en cada provincia y en "2 a 5" en España (`U_PF_HASTA_1`: las
  provincias suman 2.203.382 más que España; `U_PF_HASTA_5`, 770.981 menos). Consecuencia: España sale del fichero
  `total` y cada comunidad del `aut`; nunca de sumar provincias. Las comunidades de una provincia dan lo mismo en los
  dos ficheros.
- Cifras de España en 2026 (para cotejar, no son aún valores de control): 17.137.186 titulares y 24.332.088 inmuebles
  de uso residencial; 16.657.427 personas físicas, 12.672.788 de ellas con una vivienda (76,1 %); con más de 10
  viviendas, 11.679 personas físicas con 178.499 viviendas (el 0,79 % de las suyas) y 13.910 personas jurídicas
  privadas con 566.383; con más de 100, 13 personas físicas (2.374 viviendas) y 625 jurídicas privadas (260.983). En
  2024: 16.945.289 titulares y 24.134.136 inmuebles.
- Persona fiscal (no registrado; aparcado con los fondos): `P_SPI_{ámbito}_V_TPF`, 111 columnas: `NUM_SUJETOS_PASIVOS`,
  `PROPIEDADES` y, por tramo, `SP_U_1I_FIS_NA`… para titulares, con su pareja para inmuebles. Tipos: `FIS_NA`, `FIS_EX`,
  `SOCIEDADES`, `ENTIDADES_SINAL`, `ENTIDADES_SINPJ`, `ENTIDADES_EXT`, `AAPP`, `ENTIDADES_NDEF` (letra V) y `OTROS`.
- Otra estadística de la misma página, que no entra: "Titulares" (desde 2014), en tablas PC-Axis del servidor JAXI
  del Catastro (`jaxi/tabla.do?path=/est{año}/catastro/titulares/&file=01001.px`, una página para elegir valores). Da
  1, 2, 3, 4, 5, 6–10, 11–25, 26–50 y más de 50 bienes, pero de todo inmueble urbano o rústico, no solo de viviendas
  (`DATASETS.md`, sección 8).
- Para T05i: un aviso como el de F09 si el último año de R14 se queda viejo (el Catastro sube el año nuevo en octubre o
  noviembre y el registro lo añade a mano). El organismo de la serie (`agency`) pide su fila en `LICENSES`
  (`src/charts/fuentes.py`): un test compara los organismos de `metadatos.json` con esa lista. El test del lector va
  también al paso "Tests del tratamiento" de `datos.yml`, como los de los demás lectores.

## T05i (Catastro, 2026-10-26): lo que sirve a T06d
R14 tratada con su lector, `src/data/catastro.py`, y la serie de `src/data/series_ficheros.py`. Probada en local con
copias de los nueve ficheros idénticas a las que bajó `datos.yml` (el sha256 de cada una es el del manifiesto) y la G01
real: 9.900 filas, 13 de 13 controles y ningún aviso. La revisión independiente (2026-10-27) rehízo las cifras con un
lector propio, sin `src/`: los 13 controles y las 9.900 celdas cuadran. `data/processed/r14.csv` llega a `main` cuando
el usuario fusiona el PR y corre `datos.yml`.
- Salida: `tabla` (`p_spi_{total|aut|prov}_v_{año}`), `periodo` (el año), `nivel` (`nacional`, `ccaa`, `provincia`),
  `codigo` y `territorio` (los de G01), `medida` (`Titulares` o `Viviendas`), `tipo_titular` (`Total`, `Persona
  física`, `Persona jurídica privada`, `Persona jurídica pública`, `Otros`), `tramo` (`Total`, `1`, `2 a 5`, `6 a
  10`, `11 a 25`, `26 a 100`, `Más de 100`) y `valor`. Por año y territorio, 50 filas: los dos totales del fichero (tipo
  y tramo `Total`) y las 24 celdas de tipo y tramo de cada medida. No hay totales por tipo ni por tramo: son sumas de
  las celdas de la fila, exactas, y T06d las hace. España, 17 comunidades (15 y Ceuta y Melilla) y 48 provincias por
  año. Se carga con `load_r14()`.
- España lleva el código 00 y el nombre "España" de G01, pero es el territorio de régimen común: sin el País Vasco ni
  Navarra. Como en A04, la nota de la serie lo dice; SIT-24 y SIT-25 lo dicen en sus avisos.
- Cada ámbito cuenta a un titular una vez dentro de su territorio (confirmado en los nueve ficheros; el tratamiento lo
  comprueba cada vez): las comunidades suman 988.780 titulares más que España en 2024, 994.098 en 2025 y 1.002.775 en
  2026, y las provincias, 1.431.401, 1.439.677 y 1.452.113. Las viviendas sí suman: comunidades y provincias dan las de
  España, y las provincias de cada comunidad, las de su comunidad, en total y por tipo de titular (285 de 285 sumas). Por
  eso, el % de titulares por tramo de una comunidad o una provincia no se compara con el de España: el tramo cambia con
  el ámbito.
- Las ocho comunidades de una provincia (Asturias, Baleares, Cantabria, Madrid, Murcia, La Rioja, Ceuta y Melilla) dan
  las mismas cifras en el fichero de comunidades y en el de provincias.
- España en 2026, para SIT-24 y SIT-25 (y los controles): 17.137.186 titulares y 24.332.088 viviendas. Personas
  físicas: 16.657.427 titulares con 22.731.927 viviendas (93,4 %); 12.672.788 con una sola (76,1 %; 75,9 % en 2024 y
  76,0 % en 2025); con más de 10, 11.679 con 178.499 viviendas (0,79 % de las suyas y 0,73 % de todas); con más de
  100, 13 con 2.374. Personas jurídicas privadas: 284.904 titulares con 1.115.198 viviendas (4,6 %); con más de 10,
  13.910 con 566.383 (2,33 % de todas); con más de 100, 625 con 260.983. Personas jurídicas públicas: 9.135 con 262.394;
  otros: 185.720 con 222.569.
- Controles por territorio, 2026: Andalucía, 3.390.241 titulares, y Almería, 311.128 (perfiles de `datos.yml`, que las
  ligan a su nombre); Madrid, 2.297.760 (copia de T05h: el perfil da la cifra sin el nombre).
- De 2024 a 2026, las personas jurídicas privadas con más de 10 viviendas pasan de 13.853 a 13.910, pero sus viviendas
  bajan de 628.380 a 566.383 (de 2,60 % a 2,33 % de todas); las de más de 100, de 672 con 323.094 a 625 con 260.983.
  Las personas físicas con más de 10: de 11.630 a 11.679, con unas 178.500 viviendas los tres años. Son tres fotos de
  octubre: no dicen si las viviendas se vendieron a personas físicas, cambiaron de uso o de titular fiscal (sin
  verificar; la estadística no sigue a cada vivienda).
- Metodología de R14: la de sujetos pasivos e inmuebles ("Estadística de padrón del IBI"; `DATASETS.md`, sección 9),
  releída en la revisión (2026-10-27). El titular es el sujeto pasivo del IBI, quien figura como contribuyente por uno
  de los derechos del impuesto, sin distinguir el derecho ni el porcentaje de participación; un inmueble puede tener
  varios titulares catastrales (p. 1 y 2). Los tramos son de 1, 2 a 5, 6 a 10, 11 a 25, 26 a 100 y más de 100
  inmuebles (p. 2; las columnas dicen "hasta 1, 5, 10, 25 y 100 incluidos", p. 3). La base de datos es la de primeros
  de octubre, y la metodología fecha la publicación a primeros de noviembre (p. 2 y 5), aunque el fichero de 2026
  lleva en el servidor la fecha del 13/10/2026. No define el uso residencial ni nombra la vivienda principal o
  habitual: R14 cuenta todas las viviendas, sean o no vivienda principal.
- La metodología no dice cuántos titulares cuenta una vivienda con varios dueños. La frase "una vivienda con varios
  dueños cuenta uno" (T03e) era una lectura sin verificar: sale de la nota de R14 y del aviso de SIT-24 en el plan
  (5.6), que dice "titulares fiscales del IBI (sujetos pasivos), no personas propietarias".
- Pie: `loaders.source_note("R14", tables={"R14": {...}})` con las tablas que use cada gráfico (`p_spi_total_v_2026`,
  por ejemplo). Cada tabla lleva su nombre ("estadística de titularidad catastral, uso residencial, comunidades
  autónomas, 2026"), y el organismo, "Dirección General del Catastro", tiene sus condiciones en `LICENSES`
  (`src/charts/fuentes.py`).
- Aviso de serie atrasada: cuando han pasado más de 700 días desde el 1 de enero del último año (desde el 3 de
  diciembre de 2027 con 2026). El año nuevo sale en octubre o noviembre; se añade a `CATASTRO_YEARS` y entra solo en
  R14.
- Lo que el lector rechaza (la serie falla, conserva su salida anterior y frena la subida de `data/processed/`): otra
  cabecera, un fichero de otro ámbito que el de su clave (el de comunidades en la clave de España, por ejemplo; lo
  añadió la revisión), un año del fichero distinto del de su URL, celdas que no son enteros, tramos que no suman el total o
  viviendas por titular fuera de su tramo (serían intervalos acumulados u otro formato), un nombre sin código en G01, un
  territorio repetido o que falta, o el País Vasco o Navarra. Si los ficheros no cuadran entre sí, solo avisa
  (`INDEX.md`).

## Formato nuevo de VDP005_01 y VDP007_01 (MIVAU, 2026-10-22)

El MIVAU cambió los dos CSV el 2026-10-22 (Last-Modified). La ejecución 40396044885 de `datos.yml` (2026-10-26) los
bajó y los tests del tratamiento pararon O01, O02 y O03. Los ficheros se leyeron de la caché de Actions con un flujo
temporal en la rama `explorar/mivau-csv-2026-10`, que no se fusiona (commits a8976d7 y 5ad48fe): borrarla antes de
hacer público el repositorio.

- Cabeceras en mayúsculas: `AÑO`, `MES`, `COMUNIDAD_AUTONOMA`, `PROVINCIA`, `TIPO_VIVIENDA`, `ESTADO`; el valor es
  `VALOR` (VDP005_01) y `NUM_VIVIENDAS` (VDP007_01). Se fue la columna `Descripción`.
- VDP005_01 ya solo trae vivienda libre (23.088 filas: 52 provincias, enero de 2008 a junio de 2026, iniciadas y
  terminadas). Escribe "Libres" en todas las iniciadas y "Libre" en todas las terminadas. Sumas de 2025: 121.827
  iniciadas y 80.792 terminadas, como los controles. O01 sale igual que antes, fila a fila.
- VDP007_01: `TIPO_VIVIENDA` (Protegida, Rehabilitación), `TIPO_TRAMITE` (Calificación, Aprobaciones, Solicitudes) y
  `ESTADO` (Provisional, Definitiva). Llega hasta marzo de 2026. "Protegida / Calificación / Provisional" tiene dos
  filas por mes y provincia (22.776): junta las calificaciones provisionales (antes "Certificación Provisional",
  tabla 1.3) y las solicitudes de calificación de los planes estatales (antes "Solicitudes certificación viviendas",
  tabla 1.1), sin columna que las distinga. La primera fila del fichero nuevo (Jaén, abril de 2009, 2 viviendas) es
  la primera de las solicitudes del fichero viejo, y en 2025 las dos juntas suman 18.323 frente a las 15.503
  provisionales del Boletín (31303000). Por eso O02 y O03 toman del CSV solo la definitiva; la provisional sale del
  Boletín (31202000 mensual por comunidad, 31303000 anual por provincia). O02 pierde la provisional mensual por
  provincia, que ningún gráfico usa. Corrección de la auditoría del 2026-10-28 (A5): la tabla 31202000 da también España
  y las provincias por mes, así que O02 no pierde la provisional mensual por provincia (11.520 filas de provincias en
  `o02.csv`, de 2008M01 a 2026M06).
- Calificaciones definitivas: suma de 2025, 12.858, y del 1T 2026, 5.141, como los controles. 18 cifras de enero a
  marzo de 2026 cambian frente a la salida anterior (Navarra, Barcelona, Bizkaia, Alicante, Castellón...): el MIVAU
  las revisó en el CSV y el Boletín del 8 de octubre aún da las viejas. El tratamiento avisa de esas 18 filas
  repetidas con valores distintos y se queda con el CSV. O03 cambia en las mismas 18 filas. Corrección de la auditoría
  del 2026-10-28 (A3 y A5): que el MIVAU revisara esas cifras en el CSV está sin verificar, porque ningún documento lo
  dice. Las 18 son 15 de provincias y 3 de Navarra como comunidad. Las provincias del CSV suman 5.215 en el 1T 2026, la
  cifra del BOL57; el 5.141 es el de España, que sale de la tabla 31205000, y esa tabla, igual desde el 8 de octubre, da
  5.141 también en comunidades y provincias. Con el CSV por delante, el 1T 2026 daba 5.141 en España, 5.149 en la suma
  de comunidades y 5.215 en la de provincias. T11c (PR #13) hace que O02 y O03 tomen cada mes de la tabla 31205000, con
  el CSV de contraste.


## Formato de noviembre de los CSV del MIVAU (2026-11, T14)

Entre el 5 y el 19 de noviembre de 2026 (Last-Modified) el MIVAU cambió otra vez sus CSV. La ejecución de `datos.yml`
del 16 de noviembre los bajó y los tests del tratamiento pararon todas las series (issue #33). Los ficheros se leyeron
de la caché de Actions con un flujo temporal en la rama `explorar/mivau-csv-2026-11`, que no se fusiona: borrarla antes
de hacer público el repositorio. Arreglo en T14a (PR #40, fusionado el 2026-12-08).

- Nombres comunes en todos: `COD_CCAA`, `NOM_CCAA`, `COD_PROV`, `NOM_PROV`, `ANIO` y `TRIMESTRE` o `MES`; separador
  `;` y coma decimal. La columna propia de cada fichero cambia de nombre: `REGIMEN_VIVIENDA` y `ESTADO_CONSTRUCCION`
  (VDP005_01, O01 y O03), `ESTADO_TRAMITACION` (VDP007_01, O02 y O03; Last-Modified del 11/11), `CATEGORIA_PARQUE`
  (VDP002_01, O06; del 19/11) y `TRAMO_POBLACION` (VDP004_01, O09; del 13/11). VDP005_01 escribe el estado en singular
  ("Iniciada", "Terminada"), con las mismas cifras.
- VDP004_01 (O09): 56.133 filas en el fichero del 13 de noviembre. Marca el trimestre sin dato con "n.s." o "." (no son
  cero), repite filas iguales y dice el nivel de cada fila en `NIVEL_TERRITORIAL` (NACIONAL, CCAA, PROVINCIA).
- Con los ficheros reales, O01 a O06 salen idénticas a las de octubre, fila a fila. O09 gana Araba/Álava (273 filas) y
  Asturias (406), quita 66 filas de "Ceuta y Melilla" juntas y cambia 2.105 de sus 27.569 cifras en 0,1 €/m² como
  mucho (redondeo). Las 745 filas sin territorio del fichero de octubre (resultado de T05d) serían esas 273 + 406 + 66:
  la suma cuadra, pero ningún documento lo dice (sin verificar).
- `src/data/mivau.py` acepta los dos formatos. En el de noviembre, un valor con punto da error (en ese formato sería un
  punto de miles), una marca desconocida también, y el nivel declarado tiene que ser el que dan los códigos.
