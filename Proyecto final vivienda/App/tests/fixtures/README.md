# Ficheros de ejemplo para los tests

Imitan la forma de cada fuente (`docs/DATASETS.md`, sección 2) para probar la descarga y los perfiles sin red.
La forma sale de los perfiles de la primera descarga (`data/raw/perfiles/`, 2026-10-12): cabeceras, separadores,
números, filas de pie y periodos vacíos. Algunas cifras son los valores de control del catálogo; las demás son inventadas.
No son datos: ningún código de la app los lee.

- `ine_79563.csv`, `ine_60135.csv`: CSV del INE (`;`, BOM, punto de miles y coma decimal, `""` en el periodo siguiente).
- `ine_6150.csv`, `ine_60131.csv` a `ine_60136.csv`, `ine_9994.csv`, `ine_9997.csv`, `ine_59531.csv`: CSV del INE para
  el lector y el tratamiento (T05b, `tests/conftest.py`): columnas geográficas con código ("01 Andalucía") y sin
  él (60132 y 60134), periodos con fecha ("1 de julio de 2026"), una tabla sin columna Periodo (59531, Censo 2021)
  y totales nacionales repetidos entre tablas.
- `mivau_vdp004_01.csv`: CSV del MIVAU con coma de separador.
- `mivau_vdp006_01.csv`, `mivau_vdp005_01.csv`, `mivau_vdp007_01.csv`, `mivau_vdp002_01.csv`: CSV del MIVAU (`;`,
  BOM, punto decimal) para el lector de T05d: filas "Total nacional" y de comunidad sin `CPRO`, "Ceuta y Melilla"
  juntas, Murcia sin `CODAUTO`, celdas vacías y columnas que se filtran (`Tipo_de_Vivienda`, `Estado`) o se quitan
  (`Descripción`). `mivau_vdp005_01.csv` y `mivau_vdp007_01.csv` tienen el formato del 2026-10-22 (cabeceras en
  mayúsculas, "Libre" y "Libres", dos filas de "Calificación Provisional" por mes y provincia); los de sufijo
  `_hasta_2026-10` guardan el formato anterior para el lector. Las cifras de Almería y Madrid en 2025M01 son las de `bol_32101000.xls` y `bol_31205000.xls`, y
  las anuales de `bol_32201000.xls` y `bol_31306000.xls` suman los controles de O03 (BOL57 T1.4).
- `bde_si_1_5.csv`: tabla 1.5 del Banco de España (cp1252, separador `,`, filas de metadatos, FUENTE y NOTAS). Dos
  columnas llevan una fuente no oficial o sin licencia abierta, con cifras inventadas, para probar que el perfil y el
  lector las omiten. Columnas trimestrales (SI_1_5.43, SI_1_5.44, SI_1_5.63, con un `_`) y una mensual (SI_1_5.40)
  para el lector y el tratamiento de T05c.
- `eurostat_ilc_lvho07a.json` y `eurostat_ilc_lvho07c.json` (JSON-stat 2.0): las dimensiones del fichero real, valores
  como diccionario (07a) y como lista con huecos (07c), y banderas `e` y `b`. Los totales de los dos coinciden.
- `ocde_house_prices.json` (SDMX-JSON, `dimensionAtObservation=AllDimensions`): las cinco dimensiones de la consulta
  real, las siete medidas, el atributo OBS_STATUS y un país que no es de la OCDE (Rusia), que el tratamiento no pide.
- Apartado Consecuencias (T05f), con los valores de control del catálogo y de las notas de prensa:
  - `ine_59519.csv`, `ine_59524.csv` (Censo 2021, sin columna Periodo): la 59524 da España, comunidades y provincias en
    una sola columna ("18 Ceuta" y "51 Ceuta"), y sus provincias y comunidades suman el total de España.
  - `ine_59515.csv` (viviendas y alojamientos por tamaño del municipio), `ine_54265.csv` y `ine_54070.csv` (personas
    sin hogar; sus totales de España coinciden) y `ine_75682.csv` (plazas, comunidades sin código y "Total nacional").
  - `eurostat_ilc_lvps08.json` y `eurostat_ilc_lvho05a.json` (JSON-stat 2.0): las dimensiones del fichero real, con
    menos edades y años, la UE sin 2008 y banderas `e` y `b`.
- Relevo generacional (T05g), con los valores de control de las notas de prensa y de la API del INE:
  - `ine_36647.csv` y `ine_36646.csv` (defunciones proyectadas por edad y por generación): los mismos totales en las
    dos tablas, edades y generaciones que suman el total de 2026 y una celda vacía (una generación sin defunciones).
    La generación más antigua lleva la etiqueta del INE ("1926 y anteriores") y es un grupo abierto: sus defunciones
    cuadran con las de "99 y más años" de la 36647, como pide el control de Y06.
  - `ine_36643.csv` (población proyectada de España por edad) e `ine_36680.csv` (CCAA, con "Total Nacional").
  - `ine_6526.csv` (nacimientos de 1941 a 1974) e `ine_6524.csv` (mensual desde 1975): los meses reales de España de
    1957 a 1978 (`data/processed/d09.csv`), para el control del tramo del baby boom; los de 2024 de la 6524 suman el
    año. `ine_6506.csv`: anual por sexo.
  - `ine_6149.csv` e `ine_6154.csv` (viviendas transmitidas por título de adquisición): España, una comunidad y
    una provincia.
  - `ine_59535.csv` (hogares por estructura y tamaño) e `ine_59552.csv` (población en establecimientos colectivos por
    edad y sexo, Censo 2021, sin columna Periodo): los totales y las personas solas de la tabla real; las edades de la
    59552, inventadas, suman sus totales. El ZIP de microdatos del censo no es un fichero: lo crea `tests/censo.py`
    al vuelo (`tests/conftest.py`), con las cifras de la muestra real por tamaño, sexo y personas solas (por `VAREDAD`,
    como el lector).
- XLS del Boletín online y del MITMS (T05d), creados por `crear_xls.py` con openpyxl y LibreOffice. Para rehacerlos:
  `python tests/fixtures/crear_xls.py`.
  - `bol_32101000.xls` y `bol_31205000.xls`: hoja ancha mensual (años en la fila 11, meses en la 12, etiquetas en B).
  - `bol_35101000.xls`: dos hojas anchas trimestrales ("Año 2025" sobre "1º", "2º"; columnas de "Variación",
    "n.r" y una fila de "Ceuta y Melilla"). Como la real, no marca el dato provisional; la marca "2º (**)" de las
    tablas de F02 se prueba con filas en `test_boletin.py`.
  - `bol_32201000.xls` y `bol_31306000.xls`: hoja ancha anual. `bol_33102000.xls`: XLSX con extensión .xls y tres
    columnas por año (Total, Principales, "No" sobre "principales").
  - `bol_340101d0.xls`: una hoja por trimestre; una con otra estructura (sin "No consta") y otra con una fila menos.
  - `bol_35103500.xls`: municipios, una hoja por trimestre en la forma antigua (solo total) y la nueva (por
    antigüedad), con la errata "Córdaba" del fichero real.
  - `bolc_09010600.xls`: hoja APAREJA del MITMS, años y meses en filas (del más reciente al más antiguo).
