# Cifras transcritas

Cifras copiadas a mano de los informes y notas que la app cita. El Colegio de Registradores publica la Estadística
Registral Inmobiliaria (ERI) en PDF (y algunas cifras en notas web) y sin licencia abierta (T05e). Las notas de prensa
del INE dan cifras que sus tablas de INEbase no traen (T05f y T05g). El repositorio no guarda los informes ni las notas, solo
las cifras que usa, cada una con su documento, su página (en los PDF) y la fecha de consulta. Las lee
`src/data/transcritas.py`, y el tratamiento (`src/data/process.py`) las trata como un fichero más de su serie.

## Ficheros

- `fuentes.csv`: un informe o una nota por fila. `clave` (`eri_2026_2t`, `nota_ecapsh_2024`), `edicion` (trimestre del
  informe de la ERI, año de la edición de la nota del INE), `documento` (título, fecha y si es PDF o nota web), `url`
  y `fecha_consulta`.
- `p05.csv` (P05): índice de precio de la vivienda de ventas repetidas (IPVVR), de la tabla de un solo informe
  (ERI 2T 2026, p. 7). Una fila por trimestre con los cuatro métodos (`aritmetico`, `aritmetico_suavizado`,
  `geometrico`, `geometrico_suavizado`), su `media`, `fuente` y `pagina`.
- `f03a.csv` (variante (a) de F03): % de compras de vivienda por extranjeros. `tipo` es `porcentaje` (la cifra del
  trimestre) o `variacion_pp` (la variación trimestral en puntos que da el texto). `cita` copia la frase del informe;
  `pagina` va vacía en las dos notas web de 2020.
- Notas de prensa del INE, una cifra por fila con `periodo`, `valor`, `fuente`, `pagina` y `cita`; las demás columnas
  son las dimensiones de la serie. Todas son de España.
  - `r11.csv` (R11): personas residentes en los hogares familiares, en las viviendas convencionales y en los
    alojamientos (Censo 2021, nota del 30/06/2023, p. 2). `tipo_vivienda` usa las categorías de la tabla 59515.
  - `d08.csv` (D08): personas residentes según el número de miembros del hogar y en establecimientos colectivos, de
    la misma tabla de la nota (p. 2). `tamano_hogar` usa los nombres de la tabla 59535 ("5 o más personas") y
    "Establecimiento colectivo". Los controles de D08 comprueban que cada cifra es de la columna de personas.
  - `r12.csv` (R12): personas sin hogar en 2012, de la tabla de la p. 12 de la nota de la EPSH 2022, que compara las
    dos ediciones.
  - `r13.csv` (R13): plazas existentes y ocupadas (media diaria) de 2006 a 2024, del gráfico de la nota web de la
    ECAPSH 2024 (sin páginas), con las frases que dan las de 2020 (nota de 2020, p. 5), 2022 (nota de 2022, p. 3) y
    2024, y las plazas de los centros específicos para inmigrantes en 2024. `indicador` usa los nombres de la tabla
    75682.

## Reglas que comprueba el lector

- F03 (a): toda cifra sale en su `cita`, escrita como en el informe (`15,98`). El signo de una variación puede ir en
  palabras.
- P05: cada informe revisa la serie entera, así que la tabla sale de un solo informe y no se mezclan. No hay `cita`:
  la media debe ser la de los cuatro métodos (diferencia de 0,1 como mucho, por redondeo) y no puede faltar un
  trimestre. Un error de menos de 0,4 en un solo método no se ve: copia la tabla con cuidado.
- F03 (a): un trimestre sale en varios informes. Vale la cifra del más reciente, y las demás deben coincidir con ella
  tras redondear. Cada `variacion_pp` se compara con las cifras de los dos trimestres.
- Notas del INE: la cifra sale en su `cita` como la escribe la nota: con punto de miles en el texto y las tablas
  ("7.199") y sin él en los datos de los gráficos de las notas web ("13033"). La cita de una fila de tabla es el título
  de la tabla y la fila tal cual; la de un gráfico, su título y la lista de valores de la serie entre corchetes: hay una
  fila por valor, y salen en ella en el orden de los periodos. En una fila de tabla con varias cifras, el lector no
  sabe de qué columna es cada una: los controles de la serie lo comprueban. Las filas de una nota en PDF llevan su
  página. Si dos filas dan la misma cifra (dos notas, o el texto y el gráfico de una), deben coincidir; vale la de
  la nota más reciente.

Un error de transcripción hace fallar la serie (y `tests/test_transcritas.py`).

## Añadir una edición de la ECAPSH (R13)

1. Añade la nota a `fuentes.csv` y sus cifras a `r13.csv`, con su cita. La nota nueva repite el gráfico desde 2006:
   copia sus dos series enteras y deja las de la nota anterior como contraste. Si la nota nueva da otra cifra para un
   año ya transcrito (una revisión del INE), el lector falla: quita la fila antigua de ese año, deja la nueva y anota
   la revisión en `docs/DECISIONS.md`.
2. Cambia en el registro (`src/data/sources.py`) la tabla de plazas por comunidad de la edición nueva y pon al día los
   controles de R13 (`src/data/series_ine.py`) y `tests/test_transcritas.py`. Si pasan 1.400 días desde el inicio del
   último año, el tratamiento avisa de que la serie está atrasada.

## Añadir un trimestre

1. Añade el informe a `fuentes.csv`, con su URL y la fecha de consulta.
2. P05: cambia la tabla entera por la del informe nuevo (todas las filas con la misma `fuente`).
3. F03 (a): añade la fila del trimestre y, si el texto la da, la de su variación, con la `cita` literal.
4. Pon al día lo que nombra el informe más reciente: los controles de P05 (`src/data/series_ficheros.py`) y de F03 (a)
   (`src/data/series_mivau.py`), y los tests de `tests/test_transcritas.py` que fijan el número de trimestres, el
   último trimestre y la clave del último informe.
5. Corre `python -m pytest -q` y haz push: el flujo `datos.yml` rehace las series. Si pasan más de 300 días desde el
   inicio del último trimestre, el tratamiento avisa de que la serie está atrasada.
