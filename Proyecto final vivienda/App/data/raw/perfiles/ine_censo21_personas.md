# Perfil de `ine_censo21_personas`

- Fuente: INE. Método: ZIP. Series: D08.
- URL: https://www.ine.es/ftp/microdatos/censopv/cen21/CensoPersonas_2021.zip
- Nota del registro: Microdatos del Censo 2021: personas de una muestra del 10 % de los hogares
- Descarga: 2026-12-14T23:41:41Z. Bytes: 1298421089. sha256: `39cf1002ca55200d…`. Formato detectado: zip.
- Cabeceras HTTP: Content-Type `application/zip`; Last-Modified `Wed, 15 Jul 2026 12:03:32 GMT`.

Formato real: ZIP con 16 ficheros.

| Fichero | Bytes |
|---|---|
| CSV/ | 0 |
| CSV/CensoPersonas_2021.tab | 1418396918 |
| R/ | 0 |
| R/CensoPersonas_2021.RData | 212070602 |
| SAS/ | 0 |
| SAS/censopersonas_2021.sas7bdat | 1249050624 |
| SAS/CensoPersonas_2021_conFormato.sas | 28961 |
| SPSS/ | 0 |
| SPSS/CensoPersonas_2021.sav | 4895553138 |
| STATA/ | 0 |
| STATA/CensoPersonas_2021.dta | 1219245887 |
| dr_CensoPersonas_2021.xlsx | 60220 |
| Leeme.txt | 2443 |
| md_CensoPersonas_2021.txt | 1063824036 |
| md_CensoPersonas_2021.parquet | 196279212 |
| dr_CensoPersonas_2021.json | 64708 |

## `SAS/CensoPersonas_2021_conFormato.sas`

Primeras líneas:

```text
/************************************************************************
Instituto Nacional de Estadística (INE) www.ine.es
************************************************************************

DESCRIPCIÓN:
Este programa genera un fichero SAS con formatos, partiendo de un fichero sin ellos.

Consta de las siguientes partes:
* 1. Definir la librería de trabajo -->; Libname
* 2. Definición de formatos -->; PROC FORMAT
* 3. Vincular formatos a la base de datos -->; PASO data

Entrada:
- Fichero SAS sin formatos: CensoPersonas_2021.sas7bdat

Salida:
- Fichero SAS con formatos: CensoPersonas_2021_conFormato.sas7bdat

Donde:
* Operación: Censo
* Periodo: 2021

************************************************************************/

/* Directorio de trabajo para la operación estadística */
*%let siglas_periodo = CensoPersonas_2021;
*%let conFormato = _conFormato;

/* 1) Definir la librería de trabajo: introducir el directorio que desee como librería
(se da como ejemplo 'C:\Mis resultados'), y copiar en ese directorio el fichero sas CensoPersonas_2021.sas7bdat*/

*libname ROutput 'C:\Mis resultados';

options fmtsearch = (ROutput ROutput.cat1);

* 2) DEFINICIÓN DE FORMATOS;

PROC FORMAT LIBRARY=ROutput.cat1;

* Tablas 1.........................;
value $T_MES

"01"="Enero"
"02"="Febrero"
"03"="Marzo"
"04"="Abril"
"05"="Mayo"
"06"="Junio"
"07"="Julio"
"08"="Agosto"
"09"="Septiembre"
"10"="Octubre"
"11"="Noviembre"
"12"="Diciembre"
;
value $T_SEXO

"1"="Hombre"
"6"="Mujer"
"N"="No convive con el progenitor 1 ó 2 o cónyuge"
;
value $T_ANOL

""="No consta"
"9999"="Siempre ha vivido en la misma vivienda (Desde que nació o desde que llegó a España por última vez, con posterioridad a 2001)"
"0005"="2011-2015"
"0004"="2001-2010"
"0003"="Llegó a la vivienda antes de 2001 o siempre ha vivido en ella con anterioridad a 2001"
;
value $T_ANOP

"9999"="Siempre ha vivido en el mismo (Desde que nació o desde que llegó a España por última vez)"
"0005"="2011-2015"
"0004"="2001-2010"
"0003"="1991-2000"
"0002"="1981-1990"
"0001"="Antes de 1981"
;
value $T_RESNA

```


## `dr_CensoPersonas_2021.xlsx`

Formato real: XLSX. Hojas: 8. Fichero de referencia: se pintan todas las filas.

### Hoja `Diseño`: 134 filas con dato

```text
    1 Censo de Población y Viviendas 2021. Diseño de registro: Fichero PERSONAS (CensoPersonas_2021)
    2 Variable | Diccionario de la variable | Longitud | Tipo | Decimales | Posición | Orden | Diccionario ubicado en la hoja… | Descripción | Observaciones
    3 CPRO | T_CPRO | 2 | A |  | 1 | 1 | Tablas2 | Código de provincia |  | identificación
    4 CMUN | T_MUNI | 3 | A |  | 3 | 2 | Tablas2 | Código municipio (Observaciones) o tamaño de municipio | Relación de municipios
    5 NVIV |  | 7 | A |  | 6 | 3 |  | Identificador de vivienda/hogar
    6 NORDEN |  | 2 | A |  | 13 | 4 |  | Número de orden de la persona dentro de la vivienda/hogar
    7 MNAC | T_MES | 2 | A |  | 15 | 5 | Tablas1 | Mes de nacimiento |  | datos individuales ddii
    8 ANAC |  | 4 | A |  | 17 | 6 |  | Año de nacimiento | Desde 1920 hasta 2020
    9 VAREDAD | T_EDAD | 3 | A |  | 21 | 7 | Tablas6 | Edad | Desde 0 hasta 100 y más
   10 SEXO | T_SEXO | 1 | A |  | 24 | 8 | Tablas1 | Sexo
   11 PNACIO | T_PAIS | 3 | A |  | 25 | 9 | Tablas2 | Código país de nacionalidad | Países + Apátridas (555)
   12 PNACIM | T_PAIS | 3 | A |  | 28 | 10 | Tablas2 | Código país de nacimiento | Países
   13 CPRO_NAC | T_CPRO | 2 | A |  | 31 | 11 | Tablas2 | Código provincia de nacimiento
   14 CMUN_NAC | T_MUNI | 3 | A |  | 33 | 12 | Tablas2 | Código municipio (Observaciones) o tamaño de municipio de nacimiento | Relación de municipios
   15 RESI_NACIM | T_RESNA | 1 | A |  | 36 | 13 | Tablas1 | Relación entre el lugar de nacimiento y residencia
   16 VARANORES | T_ANOL | 4 | A |  | 37 | 14 | Tablas1 | Año de llegada a la vivienda
   17 VARANOM | T_ANOP | 4 | A |  | 41 | 15 | Tablas1 | Año de llegada al municipio
   18 ANOP | T_ANOP | 4 | A |  | 45 | 16 | Tablas1 | Año de llegada a la provincia
   19 VARANOC | T_ANOP | 4 | A |  | 49 | 17 | Tablas1 | Año de llegada a la Comunidad Autónoma
   20 VARANOE | T_ANOP | 4 | A |  | 53 | 18 | Tablas1 | Año de llegada a España
   21 PAIS_PR | T_PAIS | 3 | A |  | 57 | 19 | Tablas2 | Código de país de procedencia
   22 PROV_PR | T_CPRO | 2 | A |  | 60 | 20 | Tablas2 | Código de provincia de procedencia
   23 CMUN_PR | T_MUNI | 3 | A |  | 62 | 21 | Tablas2 | Código municipio (Observaciones) o tamaño de municipio de procedencia | Relación de municipios
   24 PAIS_ANT | T_PAIS | 3 | A |  | 65 | 22 | Tablas2 | Código país de residencia anterior
   25 CPRO_ANT | T_CPRO | 2 | A |  | 68 | 23 | Tablas2 | Código provincia de residencia anterior
   26 CMUN_ANT | T_MUNI | 3 | A |  | 70 | 24 | Tablas2 | Código municipio (Observaciones) o tamaño municipio de residencia anterior | Relación de municipios
   27 RESI_ANT | T_RESI | 1 | A |  | 73 | 25 | Tablas1 | Relación entre el municipio de residencia actual y anterior
   28 PAIS_UNANO | T_PAIS | 3 | A |  | 74 | 26 | Tablas2 | Código país de residencia hace 1 año
   29 CPRO_UNANO | T_CPRO | 2 | A |  | 77 | 27 | Tablas2 | Código provincia de residencia hace 1 año
   30 CMUN_UNANO | T_MUNI | 3 | A |  | 79 | 28 | Tablas2 | Código municipio (Observaciones) o tamaño municipio de residencia hace 1 año | Relación de municipios
   31 RESI_UNANO | T_RESUN | 1 | A |  | 82 | 29 | Tablas1 | Relación entre el municipio de residencia actual y hace 1 año
   32 PAIS_DANO | T_PAIS | 3 | A |  | 83 | 30 | Tablas2 | Código país de residencia hace 10 años
   33 CPRO_DANO | T_CPRO | 2 | A |  | 86 | 31 | Tablas2 | Código provincia de residencia hace 10 años
   34 CMUN_DANO | T_MUNI | 3 | A |  | 88 | 32 | Tablas2 | Código municipio (Observaciones) o tamaño municipio de residencia hace 10 años | Relación de municipios
   35 RESI_DANO | T_RESUN | 1 | A |  | 91 | 33 | Tablas1 | Relación entre el municipio de residencia actual y hace 10 años
   36 ECIVIL | T_CIVIL | 1 | A |  | 92 | 34 | Tablas1 | Estado civil
   37 ESREAL_CNEDA | T_CNEDA | 2 | A |  | 93 | 35 | Tablas3 | Nivel de estudios (detalle)
   38 ESCUR | T_ESCUR | 2 | A |  | 95 | 36 | Tablas3 | Nivel más alto de la enseñanza principal que cursa
   39 ESCUR2 | T_ESCUR | 2 | A |  | 97 | 37 | Tablas3 | Nivel más alto de otra enseñanza si cursa más de una
   40 TESCUR | T_TSCUR | 2 | A |  | 99 | 38 | Tablas3 | Tipo de estudios en curso
   41 RELA | T_RELAC | 1 | A |  | 101 | 39 | Tablas1 | Relación preferente con la actividad
   42 OCU63 | T_CNO | 2 | A |  | 102 | 40 | Tablas7 | Código de ocupación a 2 dígitos
   43 ACT89 | T_CNAE | 2 | A |  | 104 | 41 | Tablas7 | Código de actividad económica a 2 dígitos
   44 SITU | T_SITU | 1 | A |  | 106 | 42 | Tablas1 | Situación profesional
   45 LTRAB | T_LUGAR | 1 | A |  | 107 | 43 | Tablas1 | Lugar de trabajo
   46 CPRO_TRAB | T_CPRO | 2 | A |  | 108 | 44 | Tablas2 | Provincia de trabajo
   47 CMUN_TRAB | T_MUNI | 3 | A |  | 110 | 45 | Tablas2 | Código municipio (Observaciones) o tamaño municipio de trabajo | Relación de municipios
   48 LEST | T_LUGAR | 1 | A |  | 113 | 46 | Tablas1 | Lugar de estudio
   49 CPRO_EST | T_CPRO | 2 | A |  | 114 | 47 | Tablas2 | Provincia de estudio
   50 CMUN_EST | T_MUNI | 3 | A |  | 116 | 48 | Tablas2 | Código municipio (Observaciones) o tamaño municipio de estudio | Relación de municipios
   51 TIPO_EDIF_VIV | T_EDFV | 1 | A |  | 119 | 49 | Tablas4 | Tipo de vivienda según tipo de edificio |  | datos de vivienda
   52 SUP_VIV | T_SUPV | 2 | A |  | 120 | 50 | Tablas4 | Superficie
   53 TENEN_VIV | T_REGTE | 1 | A |  | 122 | 51 | Tablas4 | Régimen de tenencia
   54 SUP_OCU_VIV | T_1SUPV | 2 | A |  | 123 | 52 | Tablas4 | Superficie por ocupante
   55 NPLANTAS_SOBRE_EDIF | T_NPSED | 2 | A |  | 125 | 53 | Tablas4 | Número plantas sobre rasante
   56 NPLANTAS_BAJO_EDIF | T_NPBED | 1 | A |  | 127 | 54 | Tablas4 | Número plantas bajo rasante
   57 ANO_CONS | T_ANOC | 2 | A |  | 128 | 55 | Tablas4 | Año de construcción (detalle)
   58 NORDEN_PAD |  | 2 | A |  | 130 | 56 |  | Número de orden del progenitor 2 |  | datos de parentesco
   59 NORDEN_MAD |  | 2 | A |  | 132 | 57 |  | Número de orden del progenitor 1
   60 NORDEN_CON |  | 2 | A |  | 134 | 58 |  | Número de orden del cónyuge
   61 NORDEN_OPA |  | 2 | A |  | 136 | 59 |  | Número de orden de otro pariente
   62 FAMILIA | T_AUXIL | 2 | A |  | 138 | 60 | Tablas6 | Número de familia dentro del hogar
   63 NUCLEO | T_AUXIL | 2 | A |  | 140 | 61 | Tablas6 | Número de núcleo dentro del hogar
   64 TIPOPER | T_TIPPE | 1 | A |  | 142 | 62 | Tablas1 | Condición dentro del núcleo
   65 SEXO_MAD | T_SEXO | 1 | A |  | 143 | 63 | Tablas1 | Sexo del progenitor 1 |  | datos del progenitor 1
   66 VAREDAD_MAD | T_EDAD | 3 | A |  | 144 | 64 | Tablas6 | Edad del progenitor 1 | Desde 15 hasta 100 y más
   67 PNACIM_MAD_GR9 | T_PAISG | 2 | A |  | 147 | 65 | Tablas2 | País de nacimiento del progenitor 1 (grandes grupos)
   68 NACIO_MAD_GR10 | T_PAISG | 2 | A |  | 149 | 66 | Tablas2 | País de nacionalidad del progenitor 1 (grandes grupos)
   69 ECIVL_MAD | T_CIVIL | 1 | A |  | 151 | 67 | Tablas1 | Estado civil del progenitor 1
   70 ESREAL_MAD_GR5 | T_ESTGR | 1 | A |  | 152 | 68 | Tablas3 | Nivel de estudios del progenitor 1 (grados)
   71 RELA_MAD | T_RELAC | 1 | A |  | 153 | 69 | Tablas1 | Relación preferente con la actividad del progenitor 1
   72 SITU_MAD | T_1SITU | 1 | A |  | 154 | 70 | Tablas1 | Situación profesional del progenitor 1
   73 SEXO_PAD | T_SEXO | 1 | A |  | 155 | 71 | Tablas1 | Sexo del progenitor 2 |  | datos del progenitor 2
   74 VAREDAD_PAD | T_EDAD | 3 | A |  | 156 | 72 | Tablas6 | Edad del progenitor 2 | Desde 15 hasta 100 y más
   75 PNACIM_PAD_GR9 | T_PAISG | 2 | A |  | 159 | 73 | Tablas2 | País de nacimiento del progenitor 2 (grandes grupos)
   76 NACIO_PAD_GR10 | T_PAISG | 2 | A |  | 161 | 74 | Tablas2 | País de nacionalidad del progenitor 2 (grandes grupos)
   77 ECIVL_PAD | T_CIVIL | 1 | A |  | 163 | 75 | Tablas1 | Estado civil del progenitor 2
   78 ESREAL_PAD_GR5 | T_ESTGR | 1 | A |  | 164 | 76 | Tablas3 | Nivel de estudios del progenitor 2 (grados)
   79 RELA_PAD | T_RELAC | 1 | A |  | 165 | 77 | Tablas1 | Relación preferente con la actividad del progenitor 2
   80 SITU_PAD | T_1SITU | 1 | A |  | 166 | 78 | Tablas1 | Situación profesional del progenitor 2
   81 SEXO_CON | T_SEXO | 1 | A |  | 167 | 79 | Tablas1 | Sexo del cónyuge |  | datos del cónyuge o pareja
   82 VAREDAD_CON | T_EDAD | 3 | A |  | 168 | 80 | Tablas6 | Edad del cónyuge | Desde 15 hasta 100 y más
   83 PNACIM_CON_GR9 | T_PAISG | 2 | A |  | 171 | 81 | Tablas2 | País de nacimiento del cónyuge (grandes grupos)
   84 NACIO_CON_GR10 | T_PAISG | 2 | A |  | 173 | 82 | Tablas2 | País de nacionalidad del cónyuge (grandes grupos)
   85 ECIVL_CON | T_CIVIL | 1 | A |  | 175 | 83 | Tablas1 | Estado civil del cónyuge
   86 ESREAL_CON_GR5 | T_ESTGR | 1 | A |  | 176 | 84 | Tablas3 | Nivel de estudios del cónyuge (grados)
   87 RELA_CON | T_RELAC | 1 | A |  | 177 | 85 | Tablas1 | Relación preferente con la actividad del cónyuge
   88 SITU_CON | T_1SITU | 1 | A |  | 178 | 86 | Tablas1 | Situación profesional del cónyuge
   89 TAM_HOG | T_TAMHN | 1 | N |  | 179 | 87 | Tablas6 | Tamaño del hogar |  | datos del hogar
   90 FAM_HOG | T_NFAMI | 1 | N |  | 180 | 88 | Tablas6 | Número familias en el hogar
   91 NUC_HOG | T_NNUCL | 1 | N |  | 181 | 89 | Tablas6 | Número núcleos en el hogar
   92 ESTRUC_HOG | T_ESTHG | 2 | A |  | 182 | 90 | Tablas5 | Estructura del hogar
   93 TIPO_HOG | T_THG | 2 | A |  | 184 | 91 | Tablas5 | Tipo de hogar
   94 TIPO_NUC | T_TNUC | 1 | A |  | 186 | 92 | Tablas5 | Tipo de núcleo |  | datos del núcleo
   95 TAM_NUC | T_TAMHN | 1 | N |  | 187 | 93 | Tablas6 | Tamaño del núcleo
   96 NHIJOS_NUC | T_NHIJO | 1 | N |  | 188 | 94 | Tablas6 | Número de hijos
   97 TIPO_PAR_NUC1 | T_1TPP | 1 | A |  | 189 | 95 | Tablas5 | Tipo de pareja(de hecho o de derecho)
   98 TIPO_PAR_NUC2 | T_2TPP | 1 | A |  | 190 | 96 | Tablas5 | Tipo de pareja(mismo sexo, distinto sexo)
   99 ESCUR_MI | T_IMPUT | 1 | A |  | 191 | 97 | Tablas1 | Nivel más alto de la enseñanza principal que cursa |  | marcas de imputación
  100 ESCUR2_MI | T_IMPUT | 1 | A |  | 192 | 98 | Tablas1 | Nivel más alto de otras enseñanzas, si cursa más de una
  101 TESCUR_MI | T_IMPUT | 1 | A |  | 193 | 99 | Tablas1 | Tipo de estudios en curso
  102 L_EST_MI | T_IMPUT | 1 | A |  | 194 | 100 | Tablas1 | Lugar de estudio
  103 CPRO_EST_MI | T_IMPUT | 1 | A |  | 195 | 101 | Tablas1 | Provincia de estudio
  104 VARMUN_EST_MI | T_IMPUT | 1 | A |  | 196 | 102 | Tablas1 | Municipio de estudio
  105 ESREAL_CNEDA_MI | T_IMPUT | 1 | A |  | 197 | 103 | Tablas1 | Nivel de estudios (detalle)
  106 RELA_MI | T_IMPUT | 1 | A |  | 198 | 104 | Tablas1 | Relación preferente con la actividad
  107 SITU_MI | T_IMPUT | 1 | A |  | 199 | 105 | Tablas1 | Situación profesional
  108 ACT89_MI | T_IMPUT | 1 | A |  | 200 | 106 | Tablas1 | Código de actividad económica a 2 dígitos
  109 OCU_MI | T_IMPUT | 1 | A |  | 201 | 107 | Tablas1 | Código de ocupación a 2 dígitos
  110 L_TRAB7_MI | T_IMPUT | 1 | A |  | 202 | 108 | Tablas1 | Lugar de trabajo
  111 CPRO_TRAB_MI | T_IMPUT | 1 | A |  | 203 | 109 | Tablas1 | Provincia de trabajo
  112 VARMUN_TRAB_MI | T_IMPUT | 1 | A |  | 204 | 110 | Tablas1 | Municipio de trabajo
  113 VARANORES_MI | T_IMPUT | 1 | A |  | 205 | 111 | Tablas1 | Año de llegada a la vivienda
  114 VARANOM_MI | T_IMPUT | 1 | A |  | 206 | 112 | Tablas1 | Año de llegada al municipio
  115 VARANOP_MI | T_IMPUT | 1 | A |  | 207 | 113 | Tablas1 | Año de llegada a la provincia
  116 VARANOC_MI | T_IMPUT | 1 | A |  | 208 | 114 | Tablas1 | Año de llegada a la CCAA
  117 VARANOE_MI | T_IMPUT | 1 | A |  | 209 | 115 | Tablas1 | Año de llegada a España
  118 PAIS_PR_MI | T_IMPUT | 1 | A |  | 210 | 116 | Tablas1 | País de procedencia
  119 PROV_PR_MI | T_IMPUT | 1 | A |  | 211 | 117 | Tablas1 | Provincia de procedencia
  120 VARMUN_PR_MI | T_IMPUT | 1 | A |  | 212 | 118 | Tablas1 | Municipio de procedencia
  121 PAIS_UNANO_MI | T_IMPUT | 1 | A |  | 213 | 119 | Tablas1 | País de residencia hace 1 año
  122 CPRO_UNANO_MI | T_IMPUT | 1 | A |  | 214 | 120 | Tablas1 | Provincia de residencia hace 1 año
  123 VARMUN_UNANO_MI | T_IMPUT | 1 | A |  | 215 | 121 | Tablas1 | Municipio de residencia hace 1 año
  124 PAIS_DANO_MI | T_IMPUT | 1 | A |  | 216 | 122 | Tablas1 | País de residencia hace 10 años
  125 CPRO_DANO_MI | T_IMPUT | 1 | A |  | 217 | 123 | Tablas1 | Provincia de residencia hace 10 años
  126 VARMUN_DANO_MI | T_IMPUT | 1 | A |  | 218 | 124 | Tablas1 | Municipio de residencia hace 10 años
  127 ECIVIL_MI | T_IMPUT | 1 | A |  | 219 | 125 | Tablas1 | Estado civil
  128 PAD_MI | T_IMPUT | 1 | A |  | 220 | 126 | Tablas1 | Nº secuencial identificativo del progenitor 2
  129 MAD_MI | T_IMPUT | 1 | A |  | 221 | 127 | Tablas1 | Nº secuencial identificativo de progenitor 1
  130 CON_MI | T_IMPUT | 1 | A |  | 222 | 128 | Tablas1 | Nº secuencial identificativo de persona del cónyuge
  131 OPA_MI | T_IMPUT | 1 | A |  | 223 | 129 | Tablas1 | Nº secuencial identificativo de persona de otro pariente
  132 TIPO_MUN_DEGURBA | T_DEGURBA | 1 | A |  | 224 | 130 | Tablas2 | Nº secuencial identificativo de persona de otro pariente
  133 *** TOTAL *** |  | 224
  135 Un registro para cada una de las personas contenidas en el 10% de hogares seleccionados
```

### Hoja `Tablas1`: 119 filas con dato

```text
    4  |  | En hoja -Diseño-. Variables:
    5 T_MES |  | MNAC
    6 Código | Descripción
    7 01 | Enero
    8 02 | Febrero
    9 03 | Marzo
   10 04 | Abril
   11 05 | Mayo
   12 06 | Junio
   13 07 | Julio
   14 08 | Agosto
   15 09 | Septiembre
   16 10 | Octubre
   17 11 | Noviembre
   18 12 | Diciembre
   20 T_SEXO |  | SEXO *** (3 veces más)
   21 Código | Descripción
   22 1 | Hombre
   23 6 | Mujer
   24 N | No convive con el progenitor 1 ó 2 o cónyuge
   26 T_ANOL |  | VARANORES
   27 Código | Descripción
   28  | No consta
   29 9999 | Siempre ha vivido en la misma vivienda (Desde que nació o desde que llegó a España por última vez, con posterioridad a 2001)
   30 0005 | 2011-2015
   31 0004 | 2001-2010
   32 0003 | Llegó a la vivienda antes de 2001 o siempre ha vivido en ella con anterioridad a 2001
   34 T_ANOP |  | VARANOM *** (3 veces más)
   35 Código | Descripción
   36 9999 | Siempre ha vivido en el mismo (Desde que nació o desde que llegó a España por última vez)
   37 0005 | 2011-2015
   38 0004 | 2001-2010
   39 0003 | 1991-2000
   40 0002 | 1981-1990
   41 0001 | Antes de 1981
   43 T_RESNA |  | RESI_NACIM
   44 Código | Descripción
   45 2 | Mismo municipio
   46 3 | Distinto municipio de la misma provincia
   47 4 | Distinta provincia de la misma comunidad
   48 5 | Distinta comunidad o antiguos territorios españoles
   49 6 | Nacido en el extranjero
   51 T_RESI |  | RESI_ANT
   52 Código | Descripción
   53 1 | Siempre ha vivido en España y en la misma vivienda desde 2001
   54 2 | Distinta vivienda del mismo municipio
   55 3 | Distinto municipio de la misma provincia
   56 4 | Distinta provincia de la misma comunidad
   57 5 | Otra comunidad
   58 6 | Residía en el extranjero
   59 7 | No consta la residencia anterior, pero siempre ha residido en España
   60 8 | No consta la residencia anterior, y no siempre ha residido en España
   62 T_RESUN |  | RESI_UNANO *** (1 veces más)
   63 Código | Descripción
   64 1 | Misma vivienda
   65 2 | Distinta vivienda del mismo municipio
   66 3 | Distinto municipio de la misma provincia
   67 4 | Distinta provincia de la misma comunidad
   68 5 | Otra comunidad
   69 6 | Residía en el extranjero
   70 7 | No consta la residencia hace un año (o 10), pero siempre ha residido en España
   71 8 | No consta la residencia hace un año (o 10), y no siempre ha residido en España
   72 9 | No había nacido
   74 T_TIPPE |  | TIPOPER
   75 Código | Descripción
   76 C | Vive con cónyuge
   77 P | Es padre y no vive con su cónyuge
   78 M | Es madre y no vive con su cónyuge
   79 H | Es hijo
   80 N | No pertenece a ningún núcleo familiar
   82 T_LUGAR |  | LTRAB *** (1 veces más)
   83 Código | Descripción
   84  | No está ocupado
   85 0 | No consta
   86 2 | Mismo municipio al de residencia
   87 3 | Distinto municipio de la misma provincia
   88 4 | Distinta provincia de la misma comunidad
   89 5 | Otra comunidad
   90 9 | Menor de 15 años o no cursa estudios
   92 T_CIVIL |  | ECIVIL *** (3 veces más)
   93 Código | Descripción
   94 0 | No consta
   95 1 | Soltero/a
   96 2 | Casado/a
   97 3 | Viudo/a
   98 4 | Divorciado/a o Separado/a
   99 N | No convive con el progenitor 1 ó 2 o cónyuge
  101 T_RELAC |  | RELA *** (3 veces más)
  102 Código | Descripción
  103  | Menor de 15 años
  104 1 | Ocupado/a
  105 2 | Parado/a
  106 4 | Pensionista de invalidez
  107 5 | Pensionista de jubilación, prejubilación
  108 6 | Otra situación de inactividad
  109 7 | Estudiante
  110 N | No convive con el progenitor 1 ó 2 o cónyuge
  112 T_SITU |  | SITU
  113 Código | Descripción
  114  | No está ocupado
  115 1 | Trabajador por cuenta propia que emplea personal
  116 2 | Trabajador por cuenta propia que no emplea personal
  117 3 | Trabajador por cuenta ajena fijo o indefinido
  118 4 | Trabajador por cuenta ajena temporal
  119 5 | Otra situación
  121 T_1SITU |  | SITU_MAD *** (2 veces más)
  122 Código | Descripción
  123  | No está ocupado
  124 1 | Trabajador por cuenta propia que emplea personal
  125 2 | Trabajador por cuenta propia que no emplea personal
  126 3 | Trabajador por cuenta ajena fijo o indefinido
  127 4 | Trabajador por cuenta ajena eventual o temporal
  128 5 | Miembro de cooperativas
  129 N | No convive con el progenitor 1 ó 2 o cónyuge
  131 T_IMPUT |  | ESCUR_MI *** (32 veces más)
  132 Código | Descripción
  133 1 | Imputado
  134 0 | No imputado
  135  | No aplicable o No consta
```

### Hoja `Tablas2`: 292 filas con dato

```text
    4  |  | En hoja -Diseño-. Variables:
    5 T_CPRO |  | CPRO *** (7 veces más)
    6 Código | Descripción
    7  | No consta
    8 00 | No consta
    9 01 | Araba/Álava
   10 02 | Albacete
   11 03 | Alicante/Alacant
   12 04 | Almería
   13 05 | Ávila
   14 06 | Badajoz
   15 07 | Balears, Illes
   16 08 | Barcelona
   17 09 | Burgos
   18 10 | Cáceres
   19 11 | Cádiz
   20 12 | Castellón /Castelló
   21 13 | Ciudad Real
   22 14 | Córdoba
   23 15 | Coruña, A
   24 16 | Cuenca
   25 17 | Girona
   26 18 | Granada
   27 19 | Guadalajara
   28 20 | Gipuzkoa
   29 21 | Huelva
   30 22 | Huesca
   31 23 | Jaén
   32 24 | León
   33 25 | Lleida
   34 26 | Rioja, La
   35 27 | Lugo
   36 28 | Madrid
   37 29 | Málaga
   38 30 | Murcia
   39 31 | Navarra
   40 32 | Ourense
   41 33 | Asturias
   42 34 | Palencia
   43 35 | Palmas, Las
   44 36 | Pontevedra
   45 37 | Salamanca
   46 38 | Santa Cruz de Tenerife
   47 39 | Cantabria
   48 40 | Segovia
   49 41 | Sevilla
   50 42 | Soria
   51 43 | Tarragona
   52 44 | Teruel
   53 45 | Toledo
   54 46 | Valencia/València
   55 47 | Valladolid
   56 48 | Bizkaia
   57 49 | Zamora
   58 50 | Zaragoza
   59 51 | Ceuta
   60 52 | Melilla
   61 53 | Antiguos territorios españoles
   62 66 | Nacidos extranjero
   63 99 | Siempre ha vivido misma provincia/No había nacido
   65 T_MUNI |  | CMUN *** (7 veces más)
   66 Código | Descripción
   67 991 | Tamaño municipio <=2000
   68 992 | 2001 <= Tamaño municipio <=5000
   69 993 | 5001 <= Tamaño municipio <= 10000
   70 666 | Nacido en el extranjero o en antiguos territorios españoles
   71 999 | Siempre ha vivido misma provincia / No había nacido / No consta
   73 T_DEGURBA
   74 Código | Descripción | TIPO_MUN_DEGURBA ***
   75 1 | Urbano
   76 2 | Intermedio
   77 3 | Rural
   79 T_PAISG |  | PNACIM_MAD_GR9 *** (5 veces más)
   80 Código | Descripción
   81 N | No convive con el progenitor 1 ó 2 o cónyuge
   82 02 | España
   83 03 | Unión Europea (sin España)
   84 04 | Resto de Europa
   85 05 | África
   86 06 | América del Norte
   87 07 | Centro América y Caribe
   88 08 | Sudamérica
   89 09 | Asia
   90 10 | Oceanía
   91 11 | Apátrida
   93 T_PAIS |  | PNACIO *** (5 veces más)
   94 Código | Descripción
   95 102 | Austria
   96 103 | Bélgica
   97 104 | Bulgaria
   98 106 | Chipre
   99 107 | Dinamarca
  100 108 | España
  101 109 | Finlandia
  102 110 | Francia
  103 111 | Grecia
  104 112 | Hungría
  105 113 | Irlanda
  106 115 | Italia
  107 117 | Luxemburgo
  108 118 | Malta
  109 121 | Países Bajos
  110 122 | Polonia
  111 123 | Portugal
  112 125 | Reino Unido
  113 126 | Alemania
  114 128 | Rumanía
  115 131 | Suecia
  116 136 | Letonia
  117 141 | Estonia
  118 142 | Lituania
  119 143 | República Checa
  120 144 | República Eslovaca
  121 146 | Croacia
  122 147 | Eslovenia
  123 101 | Albania
  124 114 | Islandia
  125 116 | Liechtenstein
  126 119 | Mónaco
  127 120 | Noruega
  128 124 | Andorra
  129 129 | San Marino
  130 130 | Santa Sede
  131 132 | Suiza
  132 135 | Ucrania
  133 137 | Moldavia
  134 138 | Belarús
  135 139 | Georgia
  136 145 | Bosnia y Herzegovina
  137 148 | Armenia
  138 154 | Rusia
  139 156 | Macedonia
  140 157 | Serbia
  141 158 | Montenegro
  142 199 | Otros países de Europa
  143 201 | Burkina Faso
  144 202 | Angola
  145 203 | Argelia
  146 204 | Benin
  147 205 | Botswana
  148 206 | Burundi
  149 207 | Cabo Verde
  150 208 | Camerún
  151 209 | Comores
  152 210 | Congo
  153 211 | Costa de Marfil
  154 212 | Djibouti
  155 213 | Egipto
  156 214 | Etiopía
  157 215 | Gabón
  158 216 | Gambia
  159 217 | Ghana
  160 218 | Guinea
  161 219 | Guinea-Bissau
  162 220 | Guinea Ecuatorial
  163 221 | Kenia
  164 222 | Lesotho
  165 223 | Liberia
  166 224 | Libia
  167 225 | Madagascar
  168 226 | Malawi
  169 227 | Mali
  170 228 | Marruecos
  171 229 | Mauricio
  172 230 | Mauritania
  173 231 | Mozambique
  174 232 | Namibia
  175 233 | Níger
  176 234 | Nigeria
  177 235 | República Centroafricana
  178 236 | Sudáfrica
  179 237 | Ruanda
  180 238 | Santo Tomé y Príncipe
  181 239 | Senegal
  182 240 | Seychelles
  183 241 | Sierra Leona
  184 242 | Somalia
  185 243 | Sudán
  186 244 | Swazilandia
  187 245 | Tanzania
  188 246 | Chad
  189 247 | Togo
  190 248 | Túnez
  191 249 | Uganda
  192 250 | República Democrática del Congo
  193 251 | Zambia
  194 252 | Zimbabwe
  195 253 | Eritrea
  196 254 | Sudán del Sur
  197 299 | Otros países de África
  198 301 | Canadá
  199 302 | Estados Unidos de América
  200 303 | México
  201 310 | Antigua y Barbuda
  202 311 | Bahamas
  203 312 | Barbados
  204 313 | Belice
  205 314 | Costa Rica
  206 315 | Cuba
  207 316 | Dominica
  208 317 | El Salvador
  209 318 | Granada
  210 319 | Guatemala
  211 320 | Haití
  212 321 | Honduras
  213 322 | Jamaica
  214 323 | Nicaragua
  215 324 | Panamá
  216 325 | San Vicente y las Granadinas
  217 326 | República Dominicana
  218 327 | Trinidad y Tobago
  219 328 | Santa Lucía
  220 329 | San Cristóbal y Nieves
  221 340 | Argentina
  222 341 | Bolivia
  223 342 | Brasil
  224 343 | Colombia
  225 344 | Chile
  226 345 | Ecuador
  227 346 | Guyana
  228 347 | Paraguay
  229 348 | Perú
  230 349 | Surinam
  231 350 | Uruguay
  232 351 | Venezuela
  233 399 | Otros países de América
  234 401 | Afganistán
  235 402 | Arabia Saudí
  236 403 | Bahréin
  237 404 | Bangladesh
  238 405 | Myanmar
  239 407 | China
  240 408 | Emiratos Árabes Unidos
  241 409 | Filipinas
  242 410 | India
  243 411 | Indonesia
  244 412 | Iraq
  245 413 | Irán
  246 414 | Israel
  247 415 | Japón
  248 416 | Jordania
  249 417 | Camboya
  250 418 | Kuwait
  251 419 | Laos
  252 420 | Líbano
  253 421 | Malasia
  254 422 | Maldivas
  255 423 | Mongolia
  256 424 | Nepal
  257 425 | Omán
  258 426 | Pakistán
  259 427 | Qatar
  260 430 | Corea
  261 431 | Corea del Norte
  262 432 | Singapur
  263 433 | Siria
  264 434 | Sri Lanka
  265 435 | Tailandia
  266 436 | Turquía
  267 437 | Vietnam
  268 439 | Brunei
  269 440 | Islas Marshall
  270 441 | Yemen
  271 442 | Azerbaiyán
  272 443 | Kazajstán
  273 444 | Kirguistán
  274 445 | Tadyikistán
  275 446 | Turkmenistán
  276 447 | Uzbekistán
  277 448 | Bhután
  278 449 | Palestina
  279 499 | Otros países de Asia
  280 501 | Australia
  281 502 | Fiji
  282 504 | Nueva Zelanda
  283 505 | Papúa Nueva Guinea
  284 506 | Islas Salomón
  285 507 | Samoa
  286 508 | Tonga
  287 509 | Vanuatu
  288 511 | Micronesia
  289 512 | Tuvalu
  290 513 | Islas Cook
  291 514 | Kiribati
  292 515 | Nauru
  293 516 | Palaos
  294 517 | Timor Oriental
  295 599 | Otros países de Oceanía
  296 555 | Apátridas
  297 966 | Antiguos territorios españoles
  298 999 | Siempre ha vivido en España / No había nacido
  299  | No consta
```

### Hoja `Tablas3`: 53 filas con dato

```text
    4  |  | En hoja -Diseño-. Variables:
    5 T_CNEDA |  | ESREAL_CNEDA
    6 Código | Descripción
    7  | (Menor de 15 años)
    8 01 | Analfabetos
    9 02 | Estudios primarios incompletos
   10 03 | Educación primaria
   11 04 | Primera etapa de educación secundaria y similar
   12 05 | Segunda etapa de educación secundaria con orientación general
   13 06 | Segunda etapa de educación secundaria con orientación profesional
   14 07 | Educación postsecundaria no superior
   15 08 | Enseñanzas de formación profesional etc
   16 09 | Grados universitarios etc
   17 10 | Grados universitarios de más de 240 créditos ECTS, licenciados.
   18 11 | Másteres etc
   19 12 | Doctorado universitario.
   21 T_ESCUR |  | ESCUR *** (1 veces más)
   22 Código | Descripción
   23  | Menor de 15 años o no cursa estudios
   24 01 | Educación primaria e inferior
   25 02 | Primera etapa de Educación Secundaria y similar
   26 03 | Educación Secundaria obligatoria (4º curso)
   27 04 | Enseñanzas de bachillerato y similar
   28 05 | Enseñanzas de formación profesional, artes plásticas y diseño y deportivas de grado medio y equivalentes
   29 06 | Enseñanzas de escuelas Oficiales de Idiomas
   30 07 | Enseñanzas profesionales de música y danza y similares
   31 08 | Enseñanzas de formación profesional, artes plásticas y diseño y deportivas de grado superior y equivalentes
   32 09 | Grados universitarios de hasta 240 créditos ECTS, diplomaturas universitarias, títulos propios universitarios de experto o especialista, y similares
   33 10 | Grados universitarios de más de 240 créditos ECTS, licenciaturas y equivalentes
   34 11 | Másteres, especialidades en Ciencias de la Salud por el sistema de residencia y similares
   35 12 | Doctorado
   36 99 | Cursa estudios pero no hay información sobre los mismos
   38 T_TSCUR |  | TESCUR
   39 Código | Descripción
   40  | Menor de 15 años o no cursa estudios universitarios o no consta el tipo de estudios
   41 01 | Educación
   42 02 | Artes y humanidades
   43 03 | Ciencias sociales, periodismo y documentación
   44 04 | Negocios, administración y derecho
   45 05 | Ciencias
   46 06 | Informática
   47 07 | Ingeniería, industria y construcción
   48 08 | Agricultura, ganadería, silvicultura, pesca, y veterinaria
   49 09 | Salud y servicios sociales
   50 10 | Servicios
   51 99 | Sectores desconocidos o no especificados
   53 T_ESTGR |  | ESREAL_MAD_GR5 *** (2 veces más)
   54 Código | Descripción
   55 N | No convive con el progenitor 1 ó 2 o cónyuge
   56 1 | Educación primaria e inferior
   57 2 | Primera etapa de Educación Secundaria y similar
   58 3 | Segunda etapa de Educación Secundaria y Educación Postsecundaria no Superior
   59 4 | Educación Superior
```

### Hoja `Tablas4`: 81 filas con dato

```text
    4  |  | En hoja -Diseño-. Variables:
    5 T_EDFV |  | TIPO_EDIF_VIV
    6 Código | Descripción
    7 2 | Vivienda en edificio residencial con una vivienda
    8 3 | Vivienda en edificio residencial con dos viviendas
    9 4 | Vivienda en edificio residencial con tres viviendas o más
   10 5 | Vivienda en edificio no residencial
   11 9 | No consta
   13 T_SUPV |  | SUP_VIV
   14 Código | Descripción
   15 02 | Hasta 30 m2
   16 03 | 30-45 m2
   17 04 | 46-60 m2
   18 05 | 61-75 m2
   19 06 | 76-90 m2
   20 07 | 91-105 m2
   21 08 | 106-120 m2
   22 09 | 121-150 m2
   23 10 | 151-180 m2
   24 11 | Más de 180 m2
   25 99 | No consta
   27 T_REGTE |  | TENEN_VIV
   28 Código | Descripción
   29 2 | En propiedad
   30 3 | En alquiler
   31 4 | Otro régimen de tenencia
   32 9 | No consta
   34 T_1SUPV |  | SUP_OCU_VIV
   35 Código | Descripción
   36  | No aplicable
   37 02 | Menos de 10m2 por ocupante
   38 03 | Entre 10 y menos de 15m2 por ocupante
   39 04 | Entre 15 y menos de 20m2 por ocupante
   40 05 | Entre 20 y menos de 30m2 por ocupante
   41 06 | Entre 30 y menos de 40m2 por ocupante
   42 07 | Entre 40 y menos de 60m2 por ocupante
   43 08 | Entre 60 y menos de 80m2 por ocupante
   44 09 | 80m2 o más por ocupante
   45 99 | No consta
   47 T_NPSED |  | NPLANTAS_SOBRE_EDIF
   48 Código | Descripción
   49 02 | 1
   50 03 | 2
   51 04 | 3
   52 05 | 4
   53 06 | 5
   54 07 | 6
   55 08 | 7
   56 09 | 8
   57 10 | 9
   58 11 | 10 ó más
   59 99 | No consta
   61 T_NPBED |  | NPLANTAS_BAJO_EDIF
   62 Código | Descripción
   63 2 | 0
   64 3 | 1
   65 4 | 2 ó más
   66 9 | No consta
   68 T_ANOC |  | ANO_CONS
   69 Código | Descripción
   70 02 | Antes 1900
   71 03 | 1900 a 1920
   72 04 | 1921 a 1940
   73 05 | 1941 a 1950
   74 06 | 1951 a 1960
   75 07 | 1961 a 1970
   76 08 | 1971 a 1980
   77 09 | 1981 a 1990
   78 10 | 1991 a 2000
   79 11 | 2001 a 2010
   80 12 | 2011
   81 13 | 2012
   82 14 | 2013
   83 15 | 2014
   84 16 | 2015
   85 17 | 2016
   86 18 | 2017
   87 19 | 2018
   88 20 | 2019
   89 21 | 2020
   90 99 | No consta
```

### Hoja `Tablas5`: 45 filas con dato

```text
    4  |  | En hoja -Diseño-. Variables:
    5 T_ESTHG |  | ESTRUC_HOG
    6 Código | Descripción
    7 01 | Hogar con una mujer sola menor de 65 años
    8 02 | Hogar con un hombre solo menor de 65 años
    9 03 | Hogar con una mujer sola de 65 años o más
   10 04 | Hogar con un hombre solo de 65 años o más
   11 05 | Hogar con un solo progenitor que convive con algún hijo menor de 25 años
   12 06 | Hogar con un solo progenitor que convive con todos sus hijos de 25 años o más
   13 07 | Hogar formado por pareja sin hijos
   14 08 | Hogar formado por pareja con hijos en donde algún hijo es menor de 25 años
   15 09 | Hogar formado por pareja con hijos en donde todos los hijos de 25 años o más
   16 10 | Hogar formado por pareja o un solo progenitor que convive con algún hijo menor de 25 años y otra(s) persona(a)
   17 11 | Otro tipo de hogar
   19 T_THG |  | TIPO_HOG
   20 Código | Descripción
   21 01 | Hogar unipersonal
   22 02 | Hogar multipersonal pero que no forma familia
   23 03 | Hogar de una familia sin otras personas adicionales y ningún núcleo
   24 04 | Hogar de una familia sin otras personas adicionales y sólo un núcleo
   25 05 | Hogar de una familia sin otras personas adicionales y un núcleo y otras personas
   26 06 | Hogar de una familia sin otras personas adicionales y dos núcleos o más
   27 07 | Hogar de una familia, con otras personas no emparentadas
   28 08 | Hogar de dos o más familias
   30 T_TNUC |  | TIPO_NUC
   31 Código | Descripción
   32 1 | Pareja sin hijos
   33 2 | Pareja con hijos
   34 4 | Progenitor 1 con hijo(s)
   35 3 | Progenitor 2 con hijo(s)
   36 9 | No es aplicable
   38 T_1TPP |  | TIPO_PAR_NUC1
   39 Código | Descripción
   40 1 | Pareja de derecho
   41 2 | Pareja de hecho (ambos solteros)
   42 3 | Pareja de hecho (otro tipo)
   43 4 | Núcleo que no es pareja
   44 9 | No es aplicable
   46 T_2TPP |  | TIPO_PAR_NUC2
   47 Código | Descripción
   48 1 | Pareja de distinto sexo
   49 2 | Pareja del mismo sexo, femenino
   50 3 | Pareja del mismo sexo, masculino
   51 4 | Núcleo que no es pareja
   52 9 | No es aplicable
```

### Hoja `Tablas6`: 24 filas con dato

```text
    4  |  | En hoja -Diseño-. Variables:
    5 T_EDAD |  | VAREDAD *** (3 veces más)
    6 Código | Descripción
    7 N | No convive con este progenitor / cónyuge
    8 100 | 100 o más
   10 T_AUXIL |  | FAMILIA *** (1 veces más)
   11 Código | Descripción
   12 NN | No existe ninguno en el hogar
   14 T_NFAMI |  | FAM_HOG
   15 Código | Descripción
   16 2 | 2 ó más
   17 9 | No es aplicable
   19 T_NNUCL |  | NUC_HOG
   20 Código | Descripción
   21 3 | 3 ó más
   22 9 | No es aplicable
   24 T_NHIJO |  | NHIJOS_NUC
   25 Código | Descripción
   26 4 | 4 ó más
   27 9 | No es aplicable
   29 T_TAMHN |  | TAM_HOG *** (1 veces más)
   30 Código | Descripción
   31 5 | 5 ó más
   32 9 | No es aplicable
```

### Hoja `Tablas7`: 158 filas con dato

```text
    4  |  | En hoja -Diseño-. Variables:
    5 T_CNO |  | OCU63
    6 Código | Descripción
    7 11 | Miembros del poder ejecutivo y de los cuerpos legislativos; directivos de la Administración Pública y organizaciones de interés social; directores ejecutivos
    8 12 | Directores de departamentos administrativos y comerciales
    9 13 | Directores de producción y operaciones
   10 14 | Directores y gerentes de empresas de alojamiento, restauración y comercio
   11 15 | Directores y gerentes de otras empresas de servicios no clasificados bajo otros epígrafes
   12 21 | Profesionales de la salud
   13 22 | Profesionales de la enseñanza infantil, primaria, secundaria y postsecundaria
   14 23 | Otros profesionales de la enseñanza
   15 24 | Profesionales de las ciencias físicas, químicas, matemáticas y de las ingenierías
   16 25 | Profesionales en derecho
   17 26 | Especialistas en organización de la Administración Pública y de las empresas y en la comercialización
   18 27 | Profesionales de las tecnologías de la información
   19 28 | Profesionales en ciencias sociales
   20 29 | Profesionales de la cultura y el espectáculo
   21 31 | Técnicos de las ciencias y de las ingenierías
   22 32 | Supervisores en ingeniería de minas, de industrias manufactureras y de la construcción
   23 33 | Técnicos sanitarios y profesionales de las terapias alternativas
   24 34 | Profesionales de apoyo en finanzas y matemáticas
   25 35 | Representantes, agentes comerciales y afines
   26 36 | Profesionales de apoyo a la gestión administrativa; técnicos de las fuerzas y cuerpos de seguridad
   27 37 | Profesionales de apoyo de servicios jurídicos, sociales, culturales, deportivos y afines
   28 38 | Técnicos de las tecnologías de la información y las comunicaciones (TIC)
   29 41 | Empleados en servicios contables, financieros, y de servicios de apoyo a la producción y al transporte
   30 42 | Empleados de bibliotecas, servicios de correos y afines
   31 43 | Otros empleados administrativos sin tareas de atención al público
   32 44 | Empleados de agencias de viajes, recepcionistas y telefonistas; empleados de ventanilla y afines (excepto taquilleros)
   33 45 | Empleados administrativos con tareas de atención al público no clasificados bajo otros epígrafes
   34 50 | Camareros y cocineros propietarios
   35 51 | Trabajadores asalariados de los servicios de restauración
   36 52 | Dependientes en tiendas y almacenes
   37 53 | Comerciantes propietarios de tiendas
   38 54 | Vendedores (excepto en tiendas y almacenes)
   39 55 | Cajeros y taquilleros (excepto bancos)
   40 56 | Trabajadores de los cuidados a las personas en servicios de salud
   41 57 | Otros trabajadores de los cuidados a las personas
   42 58 | Trabajadores de los servicios personales
   43 59 | Trabajadores de los servicios de protección y seguridad
   44 61 | Trabajadores cualificados en actividades agrícolas
   45 62 | Trabajadores cualificados en actividades ganaderas, (incluidas avícolas, apícolas y similares)
   46 63 | Trabajadores cualificados en actividades agropecuarias mixtas
   47 64 | Trabajadores cualificados en actividades forestales, pesqueras y cinegéticas
   48 71 | Trabajadores en obras estructurales de construcción y afines
   49 72 | Trabajadores de acabado de construcciones e instalaciones (excepto electricistas), pintores y afines
   50 73 | Soldadores, chapistas, montadores de estructuras metálicas, herreros, elaboradores de herramientas y afines
   51 74 | Mecánicos y ajustadores de maquinaria
   52 75 | Trabajadores especializados en electricidad y electrotecnología
   53 76 | Mecánicos de precisión en metales, ceramistas, vidrieros, artesanos y trabajadores de artes gráficas
   54 77 | Trabajadores de la industria de la alimentación, bebidas y tabaco
   55 78 | Trabajadores de la madera, textil, confección, piel, cuero, calzado y otros operarios en oficios
   56 81 | Operadores de instalaciones y maquinaria fijas
   57 82 | Montadores y ensambladores en fábricas
   58 83 | Maquinistas de locomotoras, operadores de maquinaria agrícola y de equipos pesados móviles, y marineros
   59 84 | Conductores de vehículos para el transporte urbano o por carretera
   60 91 | Empleados domésticos
   61 92 | Otro personal de limpieza
   62 93 | Ayudantes de preparación de alimentos
   63 94 | Recogedores de residuos urbanos, vendedores callejeros y otras ocupaciones elementales en servicios
   64 95 | Peones agrarios, forestales y de la pesca
   65 96 | Peones de la construcción y de la minería
   66 97 | Peones de las industrias manufactureras
   67 98 | Peones del transporte, descargadores y reponedores
   68 XX | No consta
   69  | No está ocupado
   71 T_CNAE |  | ACT89
   72 Código | Descripción
   73 01 | Agricultura, ganadería, caza y servicios relacionados con las mismas
   74 02 | Silvicultura y explotación forestal
   75 03 | Pesca y acuicultura
   76 05 | Extracción de antracita, hulla y lignito
   77 06 | Extracción de crudo de petróleo y gas natural
   78 07 | Extracción de minerales metálicos
   79 08 | Otras industrias extractivas
   80 09 | Actividades de apoyo a las industrias extractivas
   81 10 | Industria de la alimentación
   82 11 | Fabricación de bebidas
   83 12 | Industria del tabaco
   84 13 | Industria textil
   85 14 | Confección de prendas de vestir
   86 15 | Industria del cuero y del calzado
   87 16 | Industria de la madera y del corcho, excepto muebles; cestería y espartería
   88 17 | Industria del papel
   89 18 | Artes gráficas y reproducción de soportes grabados
   90 19 | Coquerías y refino de petróleo
   91 20 | Industria química
   92 21 | Fabricación de productos farmacéuticos
   93 22 | Fabricación de productos de caucho y plásticos
   94 23 | Fabricación de otros productos minerales no metálicos
   95 24 | Metalurgia; fabricación de productos de hierro, acero y ferroaleaciones
   96 25 | Fabricación de productos metálicos, excepto maquinaria y equipo
   97 26 | Fabricación de productos informáticos, electrónicos y ópticos
   98 27 | Fabricación de material y equipo eléctrico
   99 28 | Fabricación de maquinaria y equipo n.c.o.p.
  100 29 | Fabricación de vehículos de motor, remolques y semirremolques
  101 30 | Fabricación de otro material de transporte
  102 31 | Fabricación de muebles
  103 32 | Otras industrias manufactureras
  104 33 | Reparación e instalación de maquinaria y equipo
  105 35 | Suministro de energía eléctrica, gas, vapor y aire acondicionado
  106 36 | Captación, depuración y distribución de agua
  107 37 | Recogida y tratamiento de aguas residuales
  108 38 | Recogida, tratamiento y eliminación de residuos; valorización
  109 39 | Actividades de descontaminación y otros servicios de gestión de residuos
  110 41 | Construcción de edificios
  111 42 | Ingeniería civil
  112 43 | Actividades de construcción especializada
  113 45 | Venta y reparación de vehículos de motor y motocicletas
  114 46 | Comercio al por mayor e intermediarios del comercio, excepto de vehículos de motor y motocicletas
  115 47 | Comercio al por menor, excepto de vehículos de motor y motocicletas
  116 49 | Transporte terrestre y por tubería
  117 50 | Transporte marítimo y por vías navegables interiores
  118 51 | Transporte aéreo
  119 52 | Almacenamiento y actividades anexas al transporte
  120 53 | Actividades postales y de correos
  121 55 | Servicios de alojamiento
  122 56 | Servicios de comidas y bebidas
  123 58 | Edición
  124 59 | Actividades cinematográficas, de vídeo y de programas de televisión, grabación de sonido y edición musical
  125 60 | Actividades de programación y emisión de radio y televisión
  126 61 | Telecomunicaciones
  127 62 | Programación, consultoría y otras actividades relacionadas con la informática
  128 63 | Servicios de información
  129 64 | Servicios financieros, excepto seguros y fondos de pensiones
  130 65 | Seguros, reaseguros y fondos de pensiones, excepto Seguridad Social obligatoria
  131 66 | Actividades auxiliares a los servicios financieros y a los seguros
  132 68 | Actividades inmobiliarias
  133 69 | Actividades jurídicas y de contabilidad
  134 70 | Actividades de las sedes centrales; actividades de consultoría de gestión empresarial
  135 71 | Servicios técnicos de arquitectura e ingeniería; ensayos y análisis técnicos
  136 72 | Investigación y desarrollo
  137 73 | Publicidad y estudios de mercado
  138 74 | Otras actividades profesionales, científicas y técnicas
  139 75 | Actividades veterinarias
  140 77 | Actividades de alquiler
  141 78 | Actividades relacionadas con el empleo
  142 79 | Actividades de agencias de viajes, operadores turísticos, servicios de reservas y actividades relacionadas con los mismos
  143 80 | Actividades de seguridad e investigación
  144 81 | Servicios a edificios y actividades de jardinería
  145 82 | Actividades administrativas de oficina y otras actividades auxiliares a las empresas
  146 84 | Administración Pública y defensa; Seguridad Social obligatoria
  147 85 | Educación
  148 86 | Actividades sanitarias
  149 87 | Asistencia en establecimientos residenciales
  150 88 | Actividades de servicios sociales sin alojamiento
  151 90 | Actividades de creación, artísticas y espectáculos
  152 91 | Actividades de bibliotecas, archivos, museos y otras actividades culturales
  153 92 | Actividades de juegos de azar y apuestas
  154 93 | Actividades deportivas, recreativas y de entretenimiento
  155 94 | Actividades asociativas
  156 95 | Reparación de ordenadores, efectos personales y artículos de uso doméstico
  157 96 | Otros servicios personales
  158 97 | Actividades de los hogares como empleadores de personal doméstico
  159 98 | Actividades de los hogares como productores de bienes y servicios para uso propio
  160 99 | Actividades de organizaciones y organismos extraterritoriales
  161 XX | No consta
  162  | No está ocupado
```


## `Leeme.txt`

Primeras líneas:

```text
#########################################################################################################################
INSTITUTO NACIONAL DE ESTADÍSTICA www.ine.es

FICHEROS DE MICRODATOS
OPERACION ESTADISTICA: Censo de Personas y Viviendas 2021
Fichero: Personas
AÑO: 2021

Leeme.txt
############################################################

Este directorio contiene:

1- Este archivo (leeme.txt)
2- Un fichero Excel con el diseño de registro de los microdatos ( "dr_CensoPersonas_2021.xlsx")
3- El fichero de microdatos en formato txt, ancho fijo ("md_CensoPersonas_2021.txt"). La longitud de cada
variable se puede consultar en el fichero Excel del diseño de registro "dr_CensoPersonas_2021.xlsx"
4- Cinco directorios: CSV, R, SAS, SPSS, STATA

Contenido de los directorios:

1- El directorio CSV contiene:
a) El fichero de microdatos en formato CSV, el separador es la TABULACIÓN ("CensoPersonas_2021.csv")

2- El directorio R contiene:
a) El fichero de microdatos en formato RData ("CensoPersonas_2021.RData")

3- El directorio SAS contiene:
a) Fichero de microdatos en formato SAS, con los datos codificados (es decir,
las variables cualitativas son un código numérico, por ejemplo '40' en lugar
de 'Segovia') ("CensoPersonas_2021.sas7bdat")
b) Programa SAS con las sentencias para dar formato a las variables del fichero
de microdatos anterior ("CensoPersonas_2021_conFormato.sas")

4- El directorio SPSS contiene:
a) Fichero de microdatos en formato SPSS, con los diccionarios de las variables
integrados ("CensoPersonas_2021.sav")

5- El directorio STATA contiene:
a) Fichero de microdatos en formato STATA, sin los diccionarios de las variables
integrados ("CensoPersonas_2021.dta"). Las etiquetas de las variables y valores pueden consultarse en el
fichero Excel del diseño de registro "dr_CensoPersonas_2021.xlsx"

#########################################################################################################################


Actualizaciones:

```


## `md_CensoPersonas_2021.txt`

Primeras líneas:

```text
01992083174802091989 3161081080105932020202099999999999999999999999010593108010593108010593106 2 9 21020902211 01 0101CNN N N NNNNNN N N NNNN1 4702021413211070412021 00 00 00000000 1 3
01992083174801081973 4711081080105930004000499999999999999999999999010593108019921108019921108 1599333010599 21020902211 02 0101CNN N N NNNNNN N N NNNN6 310202132 211070412021 0000000000 00000000 1 3
01992113133702021970 5061081080105930004000499999999999999999999999010593108019921108019921406 1524733010599 21020702211 01040101CNN N N NNNNNN N N NNNN1 5302024312411080424231 0000000000 00000000 003
01992113133701041967 5311081080105932017201799999999999999999999999010593108019921108019922406 1134922019929 21020702211 02040101CNN N N NNNNNN N N NNNN6 5002024313411080424231 0000100 00 00000000 003
01992113133704032008 12610810801992299999999999999999999999999999999999911080199211080199211 9 210207022110102 030101H6 50020243131 5302024312NN N N NNNN411080424231 000000100 03
01992113133703032008 12610810801992299999999999999999999999999999999999911080199211080199211 9 210207022110102 040101H6 50020243131 5302024312NN N N NNNN411080424231 000000100 03
01992116683503092007 13110810801992299999999999999999999999999999999999911080199211080199211 9 21030702211 01 020101H6 4308024313NN N N NNNNNN N N NNNN311050443244 0000001 0 03
01992116683501071977 4361083436666660004000499999999000434399999999010593108019921108019921406 1598733010599 21030702211 030101MNN N N NNNNNN N N NNNNNN N N NNNN311050443244 0000000000 01 00000000 03
01992116683502102000 206108343666666000400049999999900043439999999901059310801992110801992110508 7 53907521030702211 01 030101H6 4308024313NN N N NNNNNN N N NNNN3110504432440 00000 00 00 00000001 0 03
01992127535101021973 4761081080105930004000199999999999999999999999 7108019921108019921204 1928143010599 20730502211 040101MNN N N NNNNNN N N NNNNNN N N NNNN411050444344 0000000000 0000000 03
01992127535103032005 156108108019922000499999999999999999999999999999999210801992110801992110403 7 30105920730502211 01 040101H6 4702022214NN N N NNNNNN N N NNNN4110504443440 00000 0 0000001 0 03
01992127535102112002 186108108010593000400049999999999999999999999901059310801992110801992110508 7 30105920730502211 01 040101H6 4702022214NN N N NNNNNN N N NNNN4110504443440 00000 00 00000001 0 03
01992127535104062010 10110810801992299999999999999999999999999999999999911080199211080199211 9 20730502211 01 030101H6 4702022214NN N N NNNNNN N N NNNN411050444344 0000001 0 03
01992074100902061972 4811081080999352016201600010001999999909059999010593108019921108010593108 1812233010599 20920802211 01 0101CNN N N NNNNNN N N NNNN6 5402021314211070412021 000000000000 000000000 1 3
01992074100901101966 5461081080105932017201799999999999999999999999010593108019921108010593106 1524743010599 20920802211 02 0101CNN N N NNNNNN N N NNNN1 4802021413211070412021 0000000000 00000000 1 3
01992126778601031968 5261081080105930004000499999999999999999999999010593108019921108019921110 1228533010599 40320705210 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100010199999 0000000000 00000000 3
01992153047504012006 14610810801992299999999999999999999999999999999999911080199211080199211 9 406205052100102 030101H6 43020223141 4602022213NN N N NNNN411080424211 000000100 03
01992153047503112000 201108108492755000400040004000499999994905999901059310801992110801992110405 7 301059406205052100102 040101H6 43020223141 4602022213NN N N NNNN4110804242110 00000 0000 00000000100 03
01992153047501061974 4611081084999150004000400040004999999949059999010593108019921108019921204 1972435319919 40620505210 02030101CNN N N NNNNNN N N NNNN6 4302022314411080424211 0000000 0000 000000000 003
01992153047502031977 4361081084999150004000400040004999999949059999010593108019921108019921206 1218643010599 40620505210 01030101CNN N N NNNNNN N N NNNN1 4602022213411080424211 000000000000 000000000 003
01992122063902011975 4511081080105930003000399999999999999999999999010593108019921108019921204 1714322019929 40720604210 01030101CNN N N NNNNNN N N NNNN6 4802022413311080423111 0000000 00 00000000 003
01992122063901041972 4861081080105930003000399999999999999999999999010593108019921108019921208 1919733010599 40720604210 02030101CNN N N NNNNNN N N NNNN1 4502022212311080423111 0000000000 00000000 003
01992122063903122004 161108108019922999999999999999999999999999999999999110801992110801992110403 7 301059407206042100201 0101H6 48020224131 4502022212NN N N NNNN3110804231110 00000 000000100 3
01992075513402101961 596108108209934 0003000399999999999 999010593108019922108019922210 1258433019919 40720704210 01 0101CNN N N NNNNNN N N NNNN1 620202242 211070412011 0000000 01 00000000 0 3
01992075513401111958 621108108200634 0003000299999999999 999010593108019922108019922210 2 9 40720704210 02 0101CNN N N NNNNNN N N NNNN6 5902022413211070412011 00 01 00000000 0 3
01992056147701021970 5011081082006940004000400040004999999931992999319925108019921108019921208 1XX9032019929 20920602205 02040101CNN N N NNNNNN N N NNNN6 490202242 411080424211 0000 00 0000 000000000 003
01992056147704112003 176108108319925000400040004000499999993199299931992510801992110801992110404 7 301059209206022050102 030101H6 490202242 1 5002022413NN N N NNNN4110804242110 00000 0000 00000000100 03
01992056147703061999 216108108319925000400040004000499999993199299931992510801992110801992110608 2 301059209206022050102 040101H6 490202242 1 5002022413NN N N NNNN4110804242110 00000 0000 00000000000 03
01992056147702051971 4961081082006940004000400040004999999931992999319925108019921108019921208 2 9 20920602205 01040101CNN N N NNNNNN N N NNNN1 5002022413411080424211 00 0000 000000000 003
01992154537602031959 61110810820069400030003000199999999999 999010593108019921108019921205 1335933010599 40720703210 01 0101CNN N N NNNNNN N N NNNN6 6202022413211070412011 00000000001 00000000 0 3
01992154537601091958 6261081082006940003000300039999999999920067999200674108019921108019921208 1589633010599 40720703210 02 0101CNN N N NNNNNN N N NNNN1 6102022313211070412011 00000000000 000000000 0 3
01992060172103012014 6110810801992299999999999999999999999999999999999911080199219999999991 9 211208022110102 0101H6 44020224121 4702022412NN N N NNNN311080423111 000 100 3
01992060172102101976 4461081080105930004000199999999999999999999999 7108019921108019921210 1610122019929 21120802211 01030101CNN N N NNNNNN N N NNNN1 4702022412311080423111 0000100 00 0000000 003
01992060172101051973 4711081080105930004000199999999999999999999999 7108019921108019921208 1XX0122019929 21120802211 02030101CNN N N NNNNNN N N NNNN6 4402022412311080423111 0000 00 00 0000000 003
01992012762601061936 8411081080199220005999999999999999999999999999999992108019921108019922205 5 9 40620504212 02 0101CNN N N NNNNNN N N NNNN6 780202235 311110712011 00 0 0000000 0 3
01992012762602091942 7861081080199220005999999999999999999999999999999992108019921108019922205 5 9 40620504212 01 0101CNN N N NNNNNN N N NNNN1 840202235 311110712011 00 0 0000000 0 3
01992012762603081958 6261083486666662019201920172017000434828059999010593108019921108280065005 1919732019929 40620504212 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN311110799999 0000000 00000000000000 3
01992108132201011951 6961081080199220005000599999999999999999999999010593108019921108010593208 5 9 40520804212 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100030199999 00 00 00000000 3
01992175304701111981 3911081080105930005000299999999999999999999999 7108019921108019922108 1812233010599 40720904212 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100020199999 0000000000 0000000 3
01992149662402011966 54110810847991500040004000300019999999 999010593108019921108019921406 1844933010599 40920706208 030101PNN N N NNNNNN N N NNNNNN N N NNNN311110732144 000000000010 00000000 03
01992149662401061956 646342342666666202020209999999920173429999999901059310801059334266 6005 6 9 40920706208 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN311110799999 11 00 11 0000100 3
01992149662403091989 3111081080105930005000500050005999999937274999372745108019921108372745004 4 9 4092070620802 0101HNN N N NNNN1 5402024313NN N N NNNN311110732144 00 0000 00000000 0 3
01992054238501011957 631108108019922 999999999999999999999999999999992108019922108019922208 5 9 40720606208 02030101CNN N N NNNNNN N N NNNN6 620202245 311090423111 00 0000000 003
01992054238503071991 291108108010593 000399999999999999999999999 7108019922108019922108 6 9 407206062080102 0101H6 620202245 1 630202245 NN N N NNNN311090423111 01 0 000000100 3
01992054238502121958 626108108019913 000299999999999999999999999019913108019922108019922208 5 9 40720606208 01030101CNN N N NNNNNN N N NNNN1 630202245 311090423111 00 0 00000000 003
01992011529002101964 566108108069915 000200020002999999906991999069915108019922108019922204 1928143010599 40620606208 01030101CNN N N NNNNNN N N NNNN1 5602022213311090423111 00000000 000 000000000 003
01992011529003041988 321108108010593 000299999999999999999999999 7108019922108019922004 2 9 406206062080102 0101H6 56020222141 5602022213NN N N NNNN311090423111 00 0 000000 00 3
01992011529001061964 561108108139935 000100010001999999913993999136665108019922108019922204 1784233010599 40620606208 02030101CNN N N NNNNNN N N NNNN6 5602022214311090423111 00000000 000 000000000 003
01992068401201081953 671108108109915 000200020002999999910991999109915108019922108019922304 5 9 40720906208 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100040199999 00 000 000000000 3
01992021072701021931 896108108059915 000100010001999999905991999059915108019922108019922303 6 9 40620906208 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100030199999 00 000 000000000 3
01992002520202111970 5011081080105930003000399999999999999999999999010593108019921108019921208 1515633010599 40620506208 01030101CNN N N NNNNNN N N NNNN6 5107022413311080423111 0000000000 00000000 003
01992002520201121969 516108315666666000399999999999900033159999931566 6108019921108019921208 1524733019919 40620506208 02030101CNN N N NNNNNN N N NNNN1 5002022413311080423111 0000000 01 0000000 003
01992002520203082001 191108108019922999999999999999999999999999999999999110801992110801992110509 037 448054406205062080201 0101H6 51070224131 5002022413NN N N NNNN3110804231110 000000 000000100 3
01992134383502031943 776108108059915 000100010001999999905991999059915108019922108019922203 6 9 40620706208 01 0101CNN N N NNNNNN N N NNNN1 810202215 211070412011 01 000 000000000 0 3
01992134383501071939 811108108379915 000100010001999999937274999372745108019922108019922203 5 9 40620706208 02 0101CNN N N NNNNNN N N NNNN6 770202216 211070412011 00 000 000000000 0 3
01992077224101121939 81610810837991500040004000100019999999 999010593108019921108019921304 6 9 40620906208 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100030199999 00 0010 00000000 3
01992120969601081960 606108108019922 999999999999999999999999999999992108019922108019922110 1228543010599 20520802204 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100010199999 00000000 0000000 3
01992067428105052005 151108108010593000400049999999999999999999999901059310801992110801992110403 7 30105920920502211 02 060101H6 4602024413NN N N NNNNNN N N NNNN5111007454440 00000 00 00000001 0 03
01992067428104022003 171108108010593000400049999999999999999999999901059310801992110801992110404 13793420199230105920920502211 02 060101H6 4602024413NN N N NNNNNN N N NNNN5111007454440 0000000000 00 00000001 0 03
01992067428103072001 19110810801059300040004999999999999999999999990105931080199211080199211050908097 53120120920502211 02 060101H6 4602024413NN N N NNNNNN N N NNNN51110074544400000000 00 00000001 0 03
01992067428106082011 9610810801992299999999999999999999999999999999999911080199219999999991 9 20920502211 02 050101H6 4602024413NN N N NNNNNN N N NNNN511100745444 000 1 0 03
01992067428102061974 4661081080801950004000400010001999999908059999010593108019921108019921411 1218633010599 20920502211 060101MNN N N NNNNNN N N NNNNNN N N NNNN511100745444 000000000000 000000000 03
01992067428101111964 5611081080905952020202020202020999999909059999090595108090595108280795109 6 9 20920502211 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN511100799999 00 0000 000000000 3
01992008511504012007 13110810801992200049999999999999999999999999999999921080199211080199211 9 209206022110201 030101H6 51020224131 5102022413NN N N NNNN411080424211 0 000000100 03
01992008511503022004 161108108010593000400049999999999999999999999901059310801992110801992110404 7 301059209206022110201 040101H6 51020224131 5102022413NN N N NNNN4110804242110 00000 00 0000000100 03
01992008511502071969 5111081084802040004000400049999999999948059999010593108019921108019921208 1218633010599 20920602211 01040101CNN N N NNNNNN N N NNNN6 5102022413411080424211 00001000000 000000000 003
01992008511501011969 5161081082003040004000400039999999999948059999010593108019921108019921210 1418433010599 20920602211 02040101CNN N N NNNNNN N N NNNN1 5102022413411080424211 00000000000 000000000 003
01992085620801061988 3211083266666662020202099999999000432699999999010593108010593108019933205 1515643010599 40530806208 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100020199999 0000000000 01 00000000 3
01992082253601011978 4261081080105930004000400030003999999936059999010593108019921108019921108 2 9 40520806208 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100010199999 00 0000 000000000 3
01992048140902091974 4661081082807950003000300030003999999913059999010593108019921108019921206 4 9 40520405208 01040101CNN N N NNNNNN N N NNNN1 480202224 411080424211 00 0000 000000000 003
01992048140901071972 4811081080105930003000399999999999999999999999010593108019921108019921204 4 9 40520405208 02040101CNN N N NNNNNN N N NNNN6 460202234 411080424211 00 00 00000000 003
01992048140903032011 9110810801992299999999999999999999999999999999999911080199219999999991 9 405204052080102 040101H6 460202234 1 480202224 NN N N NNNN411080424211 000 100 03
01992048140904032011 9610810801992299999999999999999999999999999999999911080199219999999991 9 405204052080102 030101H6 460202234 1 480202224 NN N N NNNN411080424211 000 100 03
01992170718903032007 13110810801992299999999999999999999999999999999999911080199211080199211 9 405205052080102 0101H6 410202242 1 5002022213NN N N NNNN311080423111 000000100 3
01992170718901111970 5011081080105930004000499999999999999999999999010593108019921108019921204 1843833010599 40520505208 02030101CNN N N NNNNNN N N NNNN6 410202242 311080423111 0000000000 00000000 003
01992170718902111979 4161081080105930004000400049999999999948059999010593108019921108019921208 2 9 40520505208 01030101CNN N N NNNNNN N N NNNN1 5002022213311080423111 00 001 000000000 003
01992164096801111982 3811081080105930004000299999999999999999999999 7108019921108019921106 1972333010599 40520806207 NNNNNNN N N NNNNNN N N NNNNNN N N NNNN100020199999 0000000000 0000000 3
01992168900401051972 4811081080105930004000199999999999999999999999 7108019921108019921204 1935632019929 40520405208 02040101CNN N N NNNNNN N N NNNN6 4602022213411080424211 0000000 00 0000000 003
01992168900402111974 4661081080105930004000499999999999999999999999010593108019921108019921204 1928133010599 40520405208 01040101CNN N N NNNNNN N N NNNN1 4802022213411080424211 0000000000 00000000 003
01992168900404062010 10110810801992299999999999999999999999999999999999911080199211080199211 9 405204052080102 030101H6 46020222131 4802022213NN N N NNNN411080424211 000000100 03
```


## `md_CensoPersonas_2021.parquet`

Parquet de microdatos. Filas: 4707186. Columnas: 130.

Columnas (tipo; cada valor con su número de filas):

- **CPRO** (string): 52 valores distintos, 0 vacíos.
  - Valores: 01 (33654); 02 (38644); 03 (187653); 04 (72435); 05 (15751); 06 (67100); 07 (118770); 08 (564134); 09 (35326); 10 (38701); 11 (124610); 12 (58996); 13 (49298); 14 (77871); 15 (111606); 16 (19652); 17 (78484); 18 (92302); 19 (26356); 20 (72185); 21 (52410); 22 (21700); 23 (62804); 24 (44130); 25 (43519); 26 (31505); 27 (32524); 28 (667259); 29 (168746); 30 (150995); 31 (65872); 32 (30181); 33 (100359); 34 (15209); 35 (112534); 36 (93910); 37 (32194); 38 (104432); 39 (58292); 40 (15221); 41 (193419); 42 (8793); 43 (81234); 44 (13325); 45 (70394); 46 (256967); 47 (51426); 48 (114457); 49 (16634); 50 (96420); 51 (8054); 52 (8739)
- **CMUN** (string): más de 150 valores distintos; 0 vacíos, 0 que no son números. Números: mínimo 1, máximo 993, suma 1283149025.
- **NVIV** (string): más de 150 valores distintos; 0 vacíos, 0 que no son números. Números: mínimo 1, máximo 1853662, suma 4361362090515.
- **NORDEN** (string): 28 valores distintos, 0 vacíos.
  - Valores: 01 (1853662); 02 (1354165); 03 (832815); 04 (449698); 05 (137772); 06 (46683); 07 (17351); 08 (7344); 09 (3475); 10 (1790); 11 (965); 12 (540); 13 (295); 14 (174); 15 (120); 16 (85); 17 (63); 18 (50); 19 (40); 20 (31); 21 (22); 22 (15); 23 (11); 24 (8); 25 (5); 26 (4); 27 (2); 28 (1)
- **MNAC** (string): 12 valores distintos, 0 vacíos.
  - Valores: 01 (415878); 02 (365601); 03 (404665); 04 (391166); 05 (404730); 06 (384535); 07 (395514); 08 (392426); 09 (396009); 10 (395442); 11 (374135); 12 (387085)
- **ANAC** (string): 101 valores distintos, 0 vacíos.
  - Valores: 1920 (1127); 1921 (864); 1922 (1265); 1923 (1810); 1924 (2551); 1925 (3586); 1926 (4862); 1927 (6184); 1928 (8147); 1929 (10043); 1930 (12619); 1931 (14336); 1932 (17455); 1933 (19396); 1934 (21075); 1935 (22909); 1936 (25251); 1937 (24482); 1938 (23170); 1939 (21166); 1940 (33194); 1941 (27704); 1942 (31184); 1943 (36906); 1944 (38120); 1945 (41095); 1946 (39846); 1947 (42149); 1948 (46926); 1949 (45201); 1950 (44142); 1951 (45728); 1952 (48653); 1953 (49520); 1954 (49941); 1955 (52919); 1956 (54434); 1957 (58509); 1958 (60640); 1959 (62025); 1960 (63818); 1961 (63946); 1962 (65229); 1963 (68263); 1964 (71492); 1965 (71225); 1966 (71922); 1967 (73787); 1968 (73701); 1969 (74177); 1970 (74808); 1971 (76090); 1972 (77358); 1973 (77979); 1974 (80233); 1975 (80510); 1976 (81772); 1977 (80808); 1978 (79281); 1979 (75817); 1980 (73871); 1981 (70325); 1982 (67627); 1983 (64137); 1984 (62156); 1985 (59886); 1986 (57641); 1987 (56262); 1988 (55136); 1989 (54476); 1990 (53195); 1991 (52379); 1992 (52802); 1993 (50592); 1994 (49100); 1995 (48083); 1996 (47395); 1997 (47422); 1998 (46008); 1999 (46933); 2000 (47619); 2001 (47133); 2002 (46906); 2003 (48296); 2004 (48691); 2005 (49264); 2006 (49986); 2007 (50534); 2008 (52445); 2009 (49918); 2010 (49415); 2011 (47955); 2012 (46619); 2013 (44443); 2014 (44436); 2015 (44183); 2016 (42524); 2017 (40193); 2018 (37704); 2019 (36465); 2020 (33681)
- **VAREDAD** (string): 101 valores distintos, 0 vacíos.
  - Valores: 0 (33681); 1 (36465); 2 (37704); 3 (40193); 4 (42524); 5 (44183); 6 (44436); 7 (44443); 8 (46619); 9 (47955); 10 (49415); 11 (49918); 12 (52445); 13 (50534); 14 (49986); 15 (49264); 16 (48691); 17 (48296); 18 (46906); 19 (47133); 20 (47619); 21 (46933); 22 (46008); 23 (47422); 24 (47395); 25 (48083); 26 (49100); 27 (50592); 28 (52802); 29 (52379); 30 (53195); 31 (54476); 32 (55136); 33 (56262); 34 (57641); 35 (59886); 36 (62156); 37 (64137); 38 (67627); 39 (70325); 40 (73871); 41 (75817); 42 (79281); 43 (80808); 44 (81772); 45 (80510); 46 (80233); 47 (77979); 48 (77358); 49 (76090); 50 (74808); 51 (74177); 52 (73701); 53 (73787); 54 (71922); 55 (71225); 56 (71492); 57 (68263); 58 (65229); 59 (63946); 60 (63818); 61 (62025); 62 (60640); 63 (58509); 64 (54434); 65 (52919); 66 (49941); 67 (49520); 68 (48653); 69 (45728); 70 (44142); 71 (45201); 72 (46926); 73 (42149); 74 (39846); 75 (41095); 76 (38120); 77 (36906); 78 (31184); 79 (27704); 80 (33194); 81 (21166); 82 (23170); 83 (24482); 84 (25251); 85 (22909); 86 (21075); 87 (19396); 88 (17455); 89 (14336); 90 (12619); 91 (10043); 92 (8147); 93 (6184); 94 (4862); 95 (3586); 96 (2551); 97 (1810); 98 (1265); 99 (864); 100 (1127)
- **SEXO** (string): 2 valores distintos, 0 vacíos.
  - Valores: 1 (2308514); 6 (2398672)
- **PNACIO** (string): más de 150 valores distintos; 0 vacíos, 0 que no son números. Números: mínimo 101, máximo 555, suma 575117924.
- **PNACIM** (string): más de 150 valores distintos; 0 vacíos, 0 que no son números. Números: mínimo 101, máximo 599, suma 616833466.
- **CPRO_NAC** (string): 54 valores distintos, 0 vacíos.
  - Valores: 01 (23248); 02 (46683); 03 (120559); 04 (58025); 05 (21802); 06 (87105); 07 (70050); 08 (401865); 09 (39920); 10 (54859); 11 (125561); 12 (41900); 13 (63109); 14 (97073); 15 (102913); 16 (29303); 17 (47641); 18 (102452); 19 (19998); 20 (63852); 21 (50067); 22 (19982); 23 (89381); 24 (54147); 25 (35239); 26 (26865); 27 (38040); 28 (444991); 29 (125361); 30 (126880); 31 (52718); 32 (33951); 33 (93949); 34 (21340); 35 (86060); 36 (85669); 37 (41211); 38 (76286); 39 (51934); 40 (19616); 41 (185728); 42 (12647); 43 (50707); 44 (17566); 45 (61683); 46 (197269); 47 (48846); 48 (99594); 49 (25697); 50 (77674); 51 (9028); 52 (9568); 53 (379); 66 (719195)
- **CMUN_NAC** (string): más de 150 valores distintos; 0 vacíos, 0 que no son números. Números: mínimo 1, máximo 993, suma 1674197613.
- **RESI_NACIM** (string): 5 valores distintos, 0 vacíos.
  - Valores: 2 (2131564); 3 (1046326); 4 (161268); 5 (648833); 6 (719195)
- **VARANORES** (string): 10 valores distintos, 1033663 vacíos.
  - Valores: 0003 (178347); 0004 (987940); 0005 (616449); 2016 (166697); 2017 (191320); 2018 (236212); 2019 (285293); 2020 (299413); 9999 (711852); (vacía) (1033663)
- **VARANOM** (string): 11 valores distintos, 0 vacíos.
  - Valores: 0001 (575066); 0002 (231331); 0003 (277823); 0004 (532107); 0005 (337302); 2016 (82551); 2017 (92227); 2018 (111828); 2019 (134398); 2020 (141807); 9999 (2190746)
- **ANOP** (string): 11 valores distintos, 0 vacíos.
  - Valores: 0001 (373639); 0002 (124804); 0003 (152976); 0004 (257866); 0005 (152424); 2016 (35210); 2017 (39236); 2018 (45262); 2019 (54330); 2020 (55882); 9999 (3415557)
- **VARANOC** (string): 11 valores distintos, 0 vacíos.
  - Valores: 0001 (358526); 0002 (103998); 0003 (117510); 0004 (189233); 0005 (116884); 2016 (27033); 2017 (30281); 2018 (34853); 2019 (42202); 2020 (43050); 9999 (3643616)
- **VARANOE** (string): 11 valores distintos, 0 vacíos.
  - Valores: 0001 (28402); 0002 (20924); 0003 (66164); 0004 (314905); 0005 (89429); 2016 (31775); 2017 (41584); 2018 (50081); 2019 (72895); 2020 (44230); 9999 (3946797)
- **PAIS_PR** (string): más de 150 valores distintos; 0 vacíos, 0 que no son números. Números: mínimo 101, máximo 999, suma 4136129817.
- **PROV_PR** (string): 54 valores distintos, 281673 vacíos.
  - Valores: 01 (8147); 02 (14600); 03 (28723); 04 (16216); 05 (10460); 06 (22445); 07 (24627); 08 (86877); 09 (13669); 10 (18549); 11 (23939); 12 (11313); 13 (19585); 14 (23511); 15 (17770); 16 (13101); 17 (17195); 18 (28618); 19 (12448); 20 (14364); 21 (10574); 22 (8282); 23 (25685); 24 (16809); 25 (12864); 26 (8261); 27 (10393); 28 (116073); 29 (25446); 30 (23590); 31 (11801); 32 (9737); 33 (16231); 34 (8029); 35 (19708); 36 (14214); 37 (13878); 38 (15367); 39 (11699); 40 (8568); 41 (29892); 42 (5741); 43 (19705); 44 (8726); 45 (27740); 46 (31225); 47 (13536); 48 (23703); 49 (9430); 50 (17503); 51 (4474); 52 (4915); 99 (3415557); (vacía) (281673)
- **CMUN_PR** (string): más de 150 valores distintos; 281953 vacíos, 0 que no son números. Números: mínimo 1, máximo 999, suma 3745417532.
- **PAIS_ANT** (string): más de 150 valores distintos; 3257 vacíos, 0 que no son números. Números: mínimo 101, máximo 999, suma 4371997329.
- **CPRO_ANT** (string): 55 valores distintos, 347622 vacíos.
  - Valores: 01 (10946); 02 (18497); 03 (67075); 04 (32138); 05 (11530); 06 (31586); 07 (53932); 08 (280110); 09 (20312); 10 (24403); 11 (39796); 12 (22873); 13 (24761); 14 (30278); 15 (52058); 16 (14887); 17 (39363); 18 (54886); 19 (17210); 20 (33555); 21 (20202); 22 (12186); 23 (31940); 24 (30565); 25 (22074); 26 (14685); 27 (16786); 28 (308456); 29 (63110); 30 (47194); 31 (34325); 32 (17347); 33 (45564); 34 (11142); 35 (51083); 36 (34419); 37 (22617); 38 (50850); 39 (31150); 40 (11314); 41 (71808); 42 (7071); 43 (37849); 44 (10206); 45 (37900); 46 (108509); 47 (25769); 48 (58950); 49 (12202); 50 (33588); 51 (3720); 52 (4041); 66 (436136); 99 (1754610); (vacía) (347622)
- **CMUN_ANT** (string): más de 150 valores distintos; 783758 vacíos, 0 que no son números. Números: mínimo 1, máximo 999, suma 2475860197.
- **RESI_ANT** (string): 8 valores distintos, 0 vacíos.
  - Valores: 1 (502266); 2 (1252344); 3 (1336736); 4 (180567); 5 (651515); 6 (436136); 7 (344365); 8 (3257)
- **PAIS_UNANO** (string): más de 150 valores distintos; 0 vacíos, 0 que no son números. Números: mínimo 101, máximo 999, suma 544861822.
- **CPRO_UNANO** (string): 55 valores distintos, 13 vacíos.
  - Valores: 01 (33184); 02 (38141); 03 (182679); 04 (70627); 05 (15344); 06 (66310); 07 (116515); 08 (555195); 09 (34852); 10 (38309); 11 (122839); 12 (57758); 13 (48565); 14 (77374); 15 (110222); 16 (19328); 17 (76495); 18 (90773); 19 (25604); 20 (71162); 21 (51559); 22 (21163); 23 (62286); 24 (43767); 25 (42547); 26 (31041); 27 (32097); 28 (657191); 29 (164968); 30 (147911); 31 (64680); 32 (29732); 33 (99305); 34 (15156); 35 (110980); 36 (92658); 37 (31877); 38 (102532); 39 (57240); 40 (14975); 41 (191216); 42 (8581); 43 (79074); 44 (13031); 45 (68592); 46 (252053); 47 (50894); 48 (113177); 49 (16458); 50 (95048); 51 (8080); 52 (8711); 66 (43636); 99 (33681); (vacía) (13)
- **CMUN_UNANO** (string): más de 150 valores distintos; 43651 vacíos, 0 que no son números. Números: mínimo 1, máximo 999, suma 1288855800.
- **RESI_UNANO** (string): 9 valores distintos, 0 vacíos.
  - Valores: 1 (3303317); 2 (1191760); 3 (82760); 4 (11934); 5 (40083); 6 (43636); 7 (6); 8 (9); 9 (33681)
- **PAIS_DANO** (string): más de 150 valores distintos; 0 vacíos, 0 que no son números. Números: mínimo 101, máximo 999, suma 923708791.
- **CPRO_DANO** (string): 55 valores distintos, 85 vacíos.
  - Valores: 01 (28457); 02 (35225); 03 (152407); 04 (58385); 05 (14440); 06 (61148); 07 (93529); 08 (468339); 09 (31598); 10 (36157); 11 (111200); 12 (50761); 13 (45179); 14 (71511); 15 (99120); 16 (18131); 17 (63754); 18 (80766); 19 (21874); 20 (61935); 21 (45481); 22 (18709); 23 (59028); 24 (41442); 25 (36696); 26 (27285); 27 (29486); 28 (542680); 29 (135323); 30 (126228); 31 (55220); 32 (27213); 33 (91353); 34 (14295); 35 (93885); 36 (83664); 37 (29726); 38 (85169); 39 (51472); 40 (13844); 41 (171362); 42 (7792); 43 (67383); 44 (11927); 45 (60592); 46 (219350); 47 (46548); 48 (100196); 49 (15808); 50 (82387); 51 (7264); 52 (7117); 66 (279057); 99 (418203); (vacía) (85)
- **CMUN_DANO** (string): más de 150 valores distintos; 279157 vacíos, 0 que no son números. Números: mínimo 1, máximo 999, suma 1532395767.
- **RESI_DANO** (string): 9 valores distintos, 0 vacíos.
  - Valores: 1 (1456026); 2 (1922848); 3 (390646); 4 (56664); 5 (183642); 6 (279057); 7 (76); 8 (24); 9 (418203)
- **ECIVIL** (string): 5 valores distintos, 0 vacíos.
  - Valores: 0 (200456); 1 (2038492); 2 (1889619); 3 (283149); 4 (295470)
- **ESREAL_CNEDA** (string): 13 valores distintos, 670501 vacíos.
  - Valores: 01 (12817); 02 (162007); 03 (502712); 04 (1218017); 05 (511988); 06 (354293); 07 (5896); 08 (349778); 09 (410104); 10 (352246); 11 (113934); 12 (42893); (vacía) (670501)
- **ESCUR** (string): 14 valores distintos, 4290902 vacíos.
  - Valores: 01 (4431); 02 (26632); 03 (43198); 04 (69624); 05 (46564); 06 (18798); 07 (380); 08 (49786); 09 (117589); 10 (9179); 11 (19429); 12 (8708); 99 (1966); (vacía) (4290902)
- **ESCUR2** (string): 12 valores distintos, 4694254 vacíos.
  - Valores: 01 (125); 02 (351); 03 (140); 04 (747); 05 (1649); 06 (7045); 07 (1694); 08 (749); 09 (340); 10 (10); 11 (82); (vacía) (4694254)
- **TESCUR** (string): 11 valores distintos, 4581449 vacíos.
  - Valores: 01 (13379); 02 (14449); 03 (16744); 04 (26428); 05 (9386); 06 (5391); 07 (16211); 08 (1912); 09 (17329); 10 (4508); (vacía) (4581449)
- **RELA** (string): 7 valores distintos, 670501 vacíos.
  - Valores: 1 (1862904); 2 (380748); 4 (103149); 5 (676334); 6 (721079); 7 (292471); (vacía) (670501)
- **OCU63** (string): 63 valores distintos, 2844282 vacíos.
  - Valores: 11 (5113); 12 (23000); 13 (18558); 14 (13891); 15 (11080); 21 (74637); 22 (89046); 23 (23934); 24 (43527); 25 (18267); 26 (40772); 27 (17848); 28 (19220); 29 (17557); 31 (31308); 32 (7698); 33 (11905); 34 (2259); 35 (53310); 36 (31203); 37 (33733); 38 (21969); 41 (35316); 42 (8668); 43 (59884); 44 (29356); 45 (46854); 50 (28325); 51 (73101); 52 (95524); 53 (35321); 54 (16869); 55 (12027); 56 (41118); 57 (18915); 58 (41596); 59 (43536); 61 (22754); 62 (8263); 63 (2345); 64 (3506); 71 (57164); 72 (22125); 73 (22070); 74 (27634); 75 (27185); 76 (6648); 77 (19272); 78 (13312); 81 (26769); 82 (6339); 83 (12059); 84 (68269); 91 (34681); 92 (73497); 93 (9766); 94 (18923); 95 (47332); 96 (8797); 97 (37593); 98 (28360); (vacía) (2844282); XX (61996)
- **ACT89** (string): 90 valores distintos, 2844282 vacíos.
  - Valores: 01 (82645); 02 (3378); 03 (2969); 05 (134); 06 (29); 07 (291); 08 (1368); 09 (147); 10 (39396); 11 (4675); 12 (140); 13 (4674); 14 (4486); 15 (3728); 16 (5996); 17 (4358); 18 (6597); 19 (874); 20 (9741); 21 (5341); 22 (9167); 23 (9350); 24 (7401); 25 (24677); 26 (2861); 27 (4498); 28 (12152); 29 (15331); 30 (4942); 31 (6089); 32 (3511); 33 (8922); 35 (3708); 36 (3899); 37 (571); 38 (8546); 39 (183); 41 (46853); 42 (5558); 43 (69890); 45 (31325); 46 (97729); 47 (183360); 49 (56127); 50 (1219); 51 (3323); 52 (23663); 53 (10420); 55 (22870); 56 (120053); 58 (5092); 59 (7127); 60 (2818); 61 (7331); 62 (32293); 63 (3273); 64 (19300); 65 (6149); 66 (10411); 68 (13511); 69 (32834); 70 (10492); 71 (26138); 72 (8534); 73 (12999); 74 (12691); 75 (2567); 77 (8999); 78 (5711); 79 (5493); 80 (12956); 81 (55779); 82 (34161); 84 (131947); 85 (130347); 86 (99814); 87 (31160); 88 (26022); 90 (8784); 91 (1792); 92 (3543); 93 (22688); 94 (13874); 95 (6196); 96 (30954); 97 (38541); 98 (15); 99 (370); (vacía) (2844282); XX (1033)
- **SITU** (string): 6 valores distintos, 2844282 vacíos.
  - Valores: 1 (66340); 2 (258566); 3 (1142513); 4 (389986); 5 (5499); (vacía) (2844282)
- **LTRAB** (string): 6 valores distintos, 2844282 vacíos.
  - Valores: 0 (37676); 2 (770846); 3 (905664); 4 (52581); 5 (96137); (vacía) (2844282)
- **CPRO_TRAB** (string): 54 valores distintos, 2844282 vacíos.
  - Valores: 00 (37676); 01 (14864); 02 (14395); 03 (62945); 04 (28689); 05 (6058); 06 (23255); 07 (41083); 08 (241405); 09 (13780); 10 (13576); 11 (36594); 12 (23590); 13 (16823); 14 (28234); 15 (42867); 16 (7492); 17 (29585); 18 (31302); 19 (9128); 20 (30011); 21 (17348); 22 (9023); 23 (24524); 24 (15363); 25 (17615); 26 (12404); 27 (12108); 28 (307058); 29 (57705); 30 (57757); 31 (27392); 32 (10397); 33 (35550); 34 (5850); 35 (41186); 36 (34303); 37 (11782); 38 (36700); 39 (20871); 40 (5804); 41 (69145); 42 (3749); 43 (28079); 44 (5218); 45 (23203); 46 (101047); 47 (21177); 48 (46156); 49 (5594); 50 (40340); 51 (2453); 52 (2651); (vacía) (2844282)
- **CMUN_TRAB** (string): más de 150 valores distintos; 2844282 vacíos, 0 que no son números. Números: mínimo 1, máximo 999, suma 598811950.
- **LEST** (string): 6 valores distintos, 0 vacíos.
  - Valores: 0 (33767); 2 (193559); 3 (136342); 4 (22123); 5 (30493); 9 (4290902)
- **CPRO_EST** (string): 54 valores distintos, 4290811 vacíos.
  - Valores: 01 (2752); 02 (3303); 03 (14131); 04 (5157); 05 (1102); 06 (4516); 07 (6778); 08 (48972); 09 (2586); 10 (3029); 11 (9908); 12 (4581); 13 (3544); 14 (6374); 15 (8852); 16 (1314); 17 (4652); 18 (9713); 19 (1946); 20 (5978); 21 (3793); 22 (1155); 23 (4578); 24 (2920); 25 (5096); 26 (3778); 27 (1698); 28 (61207); 29 (12509); 30 (13302); 31 (5261); 32 (1699); 33 (6679); 34 (1068); 35 (9222); 36 (6052); 37 (3579); 38 (8260); 39 (4287); 40 (1113); 41 (18666); 42 (592); 43 (5138); 44 (724); 45 (4724); 46 (23412); 47 (4183); 48 (9181); 49 (848); 50 (6948); 51 (813); 52 (723); 99 (33979); (vacía) (4290811)
- **CMUN_EST** (string): más de 150 valores distintos; 4290811 vacíos, 0 que no son números. Números: mínimo 1, máximo 999, suma 89519438.
- **TIPO_EDIF_VIV** (string): 5 valores distintos, 0 vacíos.
  - Valores: 2 (1241545); 3 (185608); 4 (3221176); 5 (42046); 9 (16811)
- **SUP_VIV** (string): 11 valores distintos, 0 vacíos.
  - Valores: 02 (34214); 03 (215969); 04 (688582); 05 (1001217); 06 (976911); 07 (603179); 08 (348882); 09 (374506); 10 (183818); 11 (235992); 99 (43916)
- **TENEN_VIV** (string): 3 valores distintos, 0 vacíos.
  - Valores: 2 (3591460); 3 (756915); 4 (358811)
- **SUP_OCU_VIV** (string): 9 valores distintos, 0 vacíos.
  - Valores: 02 (149799); 03 (421008); 04 (689717); 05 (1357594); 06 (761164); 07 (693424); 08 (290737); 09 (299827); 99 (43916)
- **NPLANTAS_SOBRE_EDIF** (string): 11 valores distintos, 0 vacíos.
  - Valores: 02 (1130363); 03 (551903); 04 (486099); 05 (629644); 06 (594077); 07 (374700); 08 (267679); 09 (206271); 10 (134662); 11 (236647); 99 (95141)
- **NPLANTAS_BAJO_EDIF** (string): 4 valores distintos, 0 vacíos.
  - Valores: 2 (4440302); 3 (170351); 4 (15147); 9 (81386)
- **ANO_CONS** (string): 21 valores distintos, 0 vacíos.
  - Valores: 02 (58549); 03 (162325); 04 (142794); 05 (104233); 06 (247764); 07 (644122); 08 (844493); 09 (555628); 10 (732723); 11 (998168); 12 (29594); 13 (23263); 14 (12937); 15 (9499); 16 (8186); 17 (8037); 18 (9428); 19 (10267); 20 (9447); 21 (3017); 99 (92712)
- **NORDEN_PAD** (string): 14 valores distintos, 3580899 vacíos.
  - Valores: 01 (811489); 02 (264188); 03 (37501); 04 (9997); 05 (2280); 06 (546); 07 (185); 08 (56); 09 (21); 10 (9); 11 (10); 12 (3); 13 (2); (vacía) (3580899)
- **NORDEN_MAD** (string): 16 valores distintos, 3259317 vacíos.
  - Valores: 01 (542529); 02 (789381); 03 (80989); 04 (26787); 05 (5718); 06 (1686); 07 (481); 08 (164); 09 (60); 10 (34); 11 (16); 12 (13); 13 (2); 14 (4); 15 (5); (vacía) (3259317)
- **NORDEN_CON** (string): 17 valores distintos, 2694792 vacíos.
  - Valores: 01 (932794); 02 (974944); 03 (73389); 04 (23937); 05 (5149); 06 (1475); 07 (446); 08 (147); 09 (51); 10 (30); 11 (15); 12 (8); 13 (4); 14 (2); 15 (2); 17 (1); (vacía) (2694792)
- **NORDEN_OPA** (string): 28 valores distintos, 1874255 vacíos.
  - Valores: 01 (93351); 02 (329794); 03 (1066598); 04 (907549); 05 (287923); 06 (91387); 07 (31568); 08 (12580); 09 (5534); 10 (2983); 11 (1538); 12 (934); 13 (440); 14 (237); 15 (109); 16 (107); 17 (68); 18 (46); 19 (55); 20 (17); 21 (30); 22 (21); 23 (26); 24 (19); 25 (8); 26 (5); 27 (4); (vacía) (1874255)
- **FAMILIA** (string): 7 valores distintos, 0 vacíos.
  - Valores: 01 (3944121); 02 (18396); 03 (419); 04 (71); 05 (24); 06 (7); NN (744148)
- **NUCLEO** (string): 8 valores distintos, 0 vacíos.
  - Valores: 01 (3664311); 02 (126751); 03 (6322); 04 (492); 05 (72); 06 (25); 07 (2); NN (909211)
- **TIPOPER** (string): 5 valores distintos, 0 vacíos.
  - Valores: C (2012394); H (1473897); M (251010); N (909211); P (60674)
- **SEXO_MAD** (string): 3 valores distintos, 0 vacíos.
  - Valores: 1 (1558); 6 (1446311); N (3259317)
- **VAREDAD_MAD** (string): 87 valores distintos, 0 vacíos.
  - Valores: 15 (14); 16 (39); 17 (112); 18 (254); 19 (488); 20 (804); 21 (1241); 22 (1690); 23 (2283); 24 (3106); 25 (3809); 26 (4831); 27 (6057); 28 (8070); 29 (9658); 30 (11921); 31 (14261); 32 (17169); 33 (20213); 34 (23876); 35 (27475); 36 (30905); 37 (34244); 38 (37793); 39 (41037); 40 (44159); 41 (46422); 42 (48805); 43 (49752); 44 (50328); 45 (49448); 46 (49176); 47 (47370); 48 (46765); 49 (44596); 50 (43884); 51 (42911); 52 (41614); 53 (40633); 54 (38221); 55 (36556); 56 (34678); 57 (31045); 58 (27953); 59 (25817); 60 (23932); 61 (21523); 62 (19917); 63 (17857); 64 (15420); 65 (14011); 66 (12515); 67 (11784); 68 (11452); 69 (10231); 70 (9801); 71 (9783); 72 (9866); 73 (8828); 74 (8434); 75 (8552); 76 (7841); 77 (7564); 78 (6527); 79 (5768); 80 (7019); 81 (4592); 82 (5094); 83 (5320); 84 (5641); 85 (5211); 86 (4925); 87 (4580); 88 (4113); 89 (3432); 90 (3262); 91 (2586); 92 (2291); 93 (1738); 94 (1367); 95 (1090); 96 (830); 97 (589); 98 (391); 99 (281); 100 (428); N (3259317)
- **PNACIM_MAD_GR9** (string): 10 valores distintos, 0 vacíos.
  - Valores: 02 (1189012); 03 (45393); 04 (15849); 05 (58473); 06 (3214); 07 (22118); 08 (97641); 09 (15943); 10 (226); N (3259317)
- **NACIO_MAD_GR10** (string): 11 valores distintos, 0 vacíos.
  - Valores: 02 (1293506); 03 (38139); 04 (11827); 05 (44917); 06 (1630); 07 (9231); 08 (34867); 09 (13632); 10 (59); 11 (61); N (3259317)
- **ECIVL_MAD** (string): 6 valores distintos, 0 vacíos.
  - Valores: 0 (33262); 1 (161478); 2 (988621); 3 (122007); 4 (142501); N (3259317)
- **ESREAL_MAD_GR5** (string): 5 valores distintos, 0 vacíos.
  - Valores: 1 (209897); 2 (419875); 3 (288092); 4 (530005); N (3259317)
- **RELA_MAD** (string): 7 valores distintos, 0 vacíos.
  - Valores: 1 (780031); 2 (210324); 4 (30788); 5 (108622); 6 (312672); 7 (5432); N (3259317)
- **SITU_MAD** (string): 7 valores distintos, 667838 vacíos.
  - Valores: 1 (28362); 2 (94783); 3 (504333); 4 (150340); 5 (2213); (vacía) (667838); N (3259317)
- **SEXO_PAD** (string): 3 valores distintos, 0 vacíos.
  - Valores: 1 (1124523); 6 (1764); N (3580899)
- **VAREDAD_PAD** (string): 87 valores distintos, 0 vacíos.
  - Valores: 15 (1); 16 (7); 17 (13); 18 (31); 19 (88); 20 (167); 21 (265); 22 (413); 23 (514); 24 (782); 25 (1175); 26 (1545); 27 (2109); 28 (2857); 29 (3765); 30 (4812); 31 (6435); 32 (7989); 33 (9765); 34 (12175); 35 (15412); 36 (18157); 37 (20849); 38 (24995); 39 (27796); 40 (31328); 41 (33285); 42 (36038); 43 (38220); 44 (40291); 45 (39852); 46 (39991); 47 (39206); 48 (39093); 49 (38423); 50 (37268); 51 (36532); 52 (36174); 53 (35472); 54 (34193); 55 (32822); 56 (32091); 57 (30121); 58 (27063); 59 (25079); 60 (23868); 61 (22146); 62 (20123); 63 (18102); 64 (15999); 65 (14268); 66 (12749); 67 (11418); 68 (11060); 69 (9736); 70 (8825); 71 (8559); 72 (8550); 73 (7387); 74 (6712); 75 (6755); 76 (6105); 77 (5730); 78 (4684); 79 (4111); 80 (4769); 81 (3020); 82 (3127); 83 (3333); 84 (3367); 85 (2954); 86 (2497); 87 (2351); 88 (2050); 89 (1733); 90 (1389); 91 (1114); 92 (881); 93 (654); 94 (515); 95 (320); 96 (245); 97 (151); 98 (111); 99 (74); 100 (86); N (3580899)
- **PNACIM_PAD_GR9** (string): 10 valores distintos, 0 vacíos.
  - Valores: 02 (936914); 03 (36125); 04 (10454); 05 (57530); 06 (2082); 07 (9744); 08 (57529); 09 (15660); 10 (249); N (3580899)
- **NACIO_PAD_GR10** (string): 11 valores distintos, 0 vacíos.
  - Valores: 02 (1013068); 03 (31760); 04 (7971); 05 (35882); 06 (1129); 07 (3969); 08 (20356); 09 (12048); 10 (77); 11 (27); N (3580899)
- **ECIVL_PAD** (string): 6 valores distintos, 0 vacíos.
  - Valores: 0 (19061); 1 (97441); 2 (935692); 3 (23869); 4 (50224); N (3580899)
- **ESREAL_PAD_GR5** (string): 5 valores distintos, 0 vacíos.
  - Valores: 1 (127654); 2 (377611); 3 (232085); 4 (388937); N (3580899)
- **RELA_PAD** (string): 7 valores distintos, 0 vacíos.
  - Valores: 1 (778215); 2 (81521); 4 (34927); 5 (166570); 6 (63783); 7 (1271); N (3580899)
- **SITU_PAD** (string): 7 valores distintos, 348072 vacíos.
  - Valores: 1 (40249); 2 (142725); 3 (492645); 4 (99406); 5 (3190); (vacía) (348072); N (3580899)
- **SEXO_CON** (string): 3 valores distintos, 0 vacíos.
  - Valores: 1 (1008484); 6 (1003910); N (2694792)
- **VAREDAD_CON** (string): 87 valores distintos, 0 vacíos.
  - Valores: 15 (7); 16 (17); 17 (107); 18 (196); 19 (384); 20 (1009); 21 (1525); 22 (2174); 23 (3042); 24 (4133); 25 (5428); 26 (7106); 27 (9089); 28 (11595); 29 (14011); 30 (16567); 31 (18913); 32 (21661); 33 (24128); 34 (26932); 35 (29776); 36 (32318); 37 (34983); 38 (38213); 39 (40649); 40 (43573); 41 (45573); 42 (48268); 43 (49803); 44 (50771); 45 (49933); 46 (50259); 47 (48614); 48 (48530); 49 (47703); 50 (47099); 51 (46921); 52 (46951); 53 (46991); 54 (46077); 55 (45781); 56 (46250); 57 (44482); 58 (42733); 59 (42149); 60 (42202); 61 (41487); 62 (40836); 63 (39434); 64 (36695); 65 (35801); 66 (33687); 67 (33667); 68 (33069); 69 (30868); 70 (29540); 71 (30315); 72 (31170); 73 (27469); 74 (25608); 75 (26134); 76 (23850); 77 (22560); 78 (18511); 79 (15926); 80 (18545); 81 (11183); 82 (11799); 83 (11807); 84 (11578); 85 (9873); 86 (8344); 87 (7030); 88 (5800); 89 (4373); 90 (3330); 91 (2417); 92 (1820); 93 (1165); 94 (788); 95 (501); 96 (315); 97 (196); 98 (128); 99 (74); 100 (75); N (2694792)
- **PNACIM_CON_GR9** (string): 10 valores distintos, 0 vacíos.
  - Valores: 02 (1711086); 03 (71623); 04 (26210); 05 (55858); 06 (4831); 07 (20738); 08 (101040); 09 (20641); 10 (367); N (2694792)
- **NACIO_CON_GR10** (string): 11 valores distintos, 0 vacíos.
  - Valores: 02 (1820496); 03 (64918); 04 (21555); 05 (38731); 06 (3010); 07 (9196); 08 (37569); 09 (16717); 10 (145); 11 (57); N (2694792)
- **ECIVL_CON** (string): 6 valores distintos, 0 vacíos.
  - Valores: 0 (32592); 1 (218275); 2 (1679100); 3 (10224); 4 (72203); N (2694792)
- **ESREAL_CON_GR5** (string): 5 valores distintos, 0 vacíos.
  - Valores: 1 (320227); 2 (634276); 3 (397568); 4 (660323); N (2694792)
- **RELA_CON** (string): 7 valores distintos, 0 vacíos.
  - Valores: 1 (1039161); 2 (184103); 4 (54195); 5 (428707); 6 (300461); 7 (5767); N (2694792)
- **SITU_CON** (string): 7 valores distintos, 973233 vacíos.
  - Valores: 1 (43393); 2 (162364); 3 (664384); 4 (165538); 5 (3482); (vacía) (973233); N (2694792)
- **TAM_HOG** (int32): 5 valores distintos, 0 vacíos.
  - Valores: 1 (499497); 2 (1042700); 3 (1149351); 4 (1247704); 5 (767934)
- **FAM_HOG** (int32): 3 valores distintos, 0 vacíos.
  - Valores: 0 (642126); 1 (4024320); 2 (40740)
- **NUC_HOG** (int32): 4 valores distintos, 0 vacíos.
  - Valores: 0 (733263); 1 (3681899); 2 (269038); 3 (22986)
- **ESTRUC_HOG** (string): 11 valores distintos, 0 vacíos.
  - Valores: 01 (123080); 02 (167669); 03 (148043); 04 (60705); 05 (314849); 06 (203457); 07 (635822); 08 (1594498); 09 (371472); 10 (630127); 11 (457464)
- **TIPO_HOG** (string): 8 valores distintos, 0 vacíos.
  - Valores: 01 (499497); 02 (142629); 03 (56129); 04 (3120098); 05 (258616); 06 (233619); 07 (355858); 08 (40740)
- **TIPO_NUC** (string): 5 valores distintos, 0 vacíos.
  - Valores: 1 (745148); 2 (2312069); 3 (142455); 4 (598303); 9 (909211)
- **TAM_NUC** (int32): 5 valores distintos, 0 vacíos.
  - Valores: 2 (1169012); 3 (1150440); 4 (1144156); 5 (334367); 9 (909211)
- **NHIJOS_NUC** (int32): 6 valores distintos, 0 vacíos.
  - Valores: 0 (745148); 1 (1320066); 2 (1348293); 3 (304542); 4 (79926); 9 (909211)
- **TIPO_PAR_NUC1** (string): 5 valores distintos, 0 vacíos.
  - Valores: 1 (2547381); 2 (249651); 3 (260185); 4 (740758); 9 (909211)
- **TIPO_PAR_NUC2** (string): 5 valores distintos, 0 vacíos.
  - Valores: 1 (3032018); 2 (10377); 3 (14822); 4 (740758); 9 (909211)
- **ESCUR_MI** (string): 3 valores distintos, 4292868 vacíos.
  - Valores: 0 (396606); 1 (17712); (vacía) (4292868)
- **ESCUR2_MI** (string): 3 valores distintos, 4694254 vacíos.
  - Valores: 0 (12448); 1 (484); (vacía) (4694254)
- **TESCUR_MI** (string): 2 valores distintos, 4581449 vacíos.
  - Valores: 0 (125737); (vacía) (4581449)
- **L_EST_MI** (string): 2 valores distintos, 4324669 vacíos.
  - Valores: 0 (382517); (vacía) (4324669)
- **CPRO_EST_MI** (string): 2 valores distintos, 4323342 vacíos.
  - Valores: 0 (383844); (vacía) (4323342)
- **VARMUN_EST_MI** (string): 2 valores distintos, 4373419 vacíos.
  - Valores: 0 (333767); (vacía) (4373419)
- **ESREAL_CNEDA_MI** (string): 3 valores distintos, 670501 vacíos.
  - Valores: 0 (3959853); 1 (76832); (vacía) (670501)
- **RELA_MI** (string): 3 valores distintos, 670501 vacíos.
  - Valores: 0 (3534171); 1 (502514); (vacía) (670501)
- **SITU_MI** (string): 3 valores distintos, 2844282 vacíos.
  - Valores: 0 (1859776); 1 (3128); (vacía) (2844282)
- **ACT89_MI** (string): 3 valores distintos, 2845315 vacíos.
  - Valores: 0 (1851411); 1 (10460); (vacía) (2845315)
- **OCU_MI** (string): 3 valores distintos, 2906278 vacíos.
  - Valores: 0 (1449208); 1 (351700); (vacía) (2906278)
- **L_TRAB7_MI** (string): 2 valores distintos, 2881958 vacíos.
  - Valores: 0 (1825228); (vacía) (2881958)
- **CPRO_TRAB_MI** (string): 2 valores distintos, 2881958 vacíos.
  - Valores: 0 (1825228); (vacía) (2881958)
- **VARMUN_TRAB_MI** (string): 2 valores distintos, 3455702 vacíos.
  - Valores: 0 (1251484); (vacía) (3455702)
- **VARANORES_MI** (string): 2 valores distintos, 1751763 vacíos.
  - Valores: 0 (2955423); (vacía) (1751763)
- **VARANOM_MI** (string): 3 valores distintos, 2190483 vacíos.
  - Valores: 0 (2455098); 1 (61605); (vacía) (2190483)
- **VARANOP_MI** (string): 3 valores distintos, 3413975 vacíos.
  - Valores: 0 (1076647); 1 (216564); (vacía) (3413975)
- **VARANOC_MI** (string): 3 valores distintos, 3640507 vacíos.
  - Valores: 0 (962830); 1 (103849); (vacía) (3640507)
- **VARANOE_MI** (string): 3 valores distintos, 3946577 vacíos.
  - Valores: 0 (732223); 1 (28386); (vacía) (3946577)
- **PAIS_PR_MI** (string): 3 valores distintos, 3946797 vacíos.
  - Valores: 0 (591506); 1 (168883); (vacía) (3946797)
- **PROV_PR_MI** (string): 3 valores distintos, 3695648 vacíos.
  - Valores: 0 (1009956); 1 (1582); (vacía) (3695648)
- **VARMUN_PR_MI** (string): 3 valores distintos, 2538105 vacíos.
  - Valores: 0 (2168818); 1 (263); (vacía) (2538105)
- **PAIS_UNANO_MI** (string): 3 valores distintos, 33681 vacíos.
  - Valores: 0 (4670074); 1 (3431); (vacía) (33681)
- **CPRO_UNANO_MI** (string): 2 valores distintos, 33694 vacíos.
  - Valores: 0 (4673492); (vacía) (33694)
- **VARMUN_UNANO_MI** (string): 3 valores distintos, 33696 vacíos.
  - Valores: 0 (4673118); 1 (372); (vacía) (33696)
- **PAIS_DANO_MI** (string): 3 valores distintos, 418203 vacíos.
  - Valores: 0 (4250127); 1 (38856); (vacía) (418203)
- **CPRO_DANO_MI** (string): 3 valores distintos, 418288 vacíos.
  - Valores: 0 (4288891); 1 (7); (vacía) (418288)
- **VARMUN_DANO_MI** (string): 3 valores distintos, 418303 vacíos.
  - Valores: 0 (4288511); 1 (372); (vacía) (418303)
- **ECIVIL_MI** (string): 3 valores distintos, 200456 vacíos.
  - Valores: 0 (3459984); 1 (1046746); (vacía) (200456)
- **PAD_MI** (string): 3 valores distintos, 3580899 vacíos.
  - Valores: 0 (1102166); 1 (24121); (vacía) (3580899)
- **MAD_MI** (string): 3 valores distintos, 3259317 vacíos.
  - Valores: 0 (1414703); 1 (33166); (vacía) (3259317)
- **CON_MI** (string): 3 valores distintos, 2694792 vacíos.
  - Valores: 0 (1851932); 1 (160462); (vacía) (2694792)
- **OPA_MI** (string): 2 valores distintos, 1874252 vacíos.
  - Valores: 0 (2832934); (vacía) (1874252)
- **TIPO_MUN_DEGURBA** (string): 3 valores distintos, 0 vacíos.
  - Valores: 1 (2579789); 2 (1503289); 3 (624108)
