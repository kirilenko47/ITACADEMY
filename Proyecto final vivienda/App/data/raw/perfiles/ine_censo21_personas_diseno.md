# Perfil de `ine_censo21_personas_diseno`

- Fuente: INE. Método: ZIP. Series: D08.
- URL: https://www.ine.es/ftp/microdatos/censopv/cen21/dr_CensoPersonas_2021.zip
- Nota del registro: Diseño de registro y valores válidos del fichero de personas del Censo 2021
- Descarga: 2026-12-14T23:41:42Z. Bytes: 293954. sha256: `11c79db92ada19aa…`. Formato detectado: zip.
- Cabeceras HTTP: Content-Type `application/zip`; Last-Modified `Wed, 15 Jul 2026 12:04:12 GMT`.

Formato real: ZIP con 3 ficheros.

| Fichero | Bytes |
|---|---|
| Diseño Registro Microdatos Personas 2021_NoEstandarizado.xls | 883712 |
| dr_CensoPersonas_2021.xlsx | 60220 |
| dr_CensoPersonas_2021.json | 64708 |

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
