# Plan de la app

Resultado de T03. Fecha: 2026-10-12. Revisado por el subagente `reviewer` el 2026-10-12; correcciones aplicadas.
Actualizado el 2026-10-12: Registradores y Notariado cuentan como fuentes oficiales (decisión del usuario).
Actualizado el 2026-10-13 (T03c, pedido del usuario): apartado 5.5, Consecuencias, con datos de emancipación, hacinamiento, chabolas y personas sin hogar. SIT-17 y SIT-18 pasan de 5.4 a 5.5, y SIT-17 pasa a MVP.
Actualizado el 2026-10-14 (T03d, pedido del usuario): relevo generacional, 7.5 y 7.6, con dos gráficos extra, PRO-10 y PRO-11 (T05g y T08b).
Actualizado el 2026-10-15 (T08): la sección 7 dice cómo quedaron PRO-01 a PRO-08; 7.3 queda verificada y 7.4 tiene los valores por defecto de PRO-09.
Actualizado el 2026-10-16 (T05g): las series de 7.5 están tratadas y verificadas, y el tramo del baby boom de PRO-10 es 1958–1977.
Actualizado el 2026-10-20 (T08b): 7.1 y 7.5 dicen cómo quedaron PRO-10 y PRO-11, y 7.6 queda verificada.
Actualizado el 2026-10-20 (T08c): 7.1 y 7.4 dicen cómo quedó PRO-09, y las preguntas abiertas de 7.4 quedan resueltas.
Actualizado el 2026-10-20 (T09): 2.1, 4 y 8.1 dicen cómo quedaron la portada y las conclusiones, y 11, dónde está su código.
Actualizado el 2026-10-26 (T03e, pedido del usuario): apartado 5.6, Propiedad, con SIT-24 (MVP) y SIT-25 (extra) y la serie R14 del Catastro (pasos T05h, T05i y T06d). Los fondos de inversión quedan aparcados (`DATASETS.md`, sección 8).
Actualizado el 2026-10-26 (T05i): R14 está verificada; la tabla 10.1 queda sin series y 10.2 dice cómo se resolvieron sus dudas. La revisión de T05i (2026-10-27) cambió el aviso de SIT-24: la metodología no dice que una vivienda con varios dueños cuente un titular.
Actualizado el 2026-10-28 (T06d): 5.6 dice cómo quedaron SIT-24 y SIT-25, y 11, dónde está su código.
Actualizado el 2026-11-11 (T13f): 8.1, la conclusión «Hasta 2041» da también el escenario de los visados (PRO-09).
Actualizado el 2026-12-14 (T16, pedido del usuario): SIT-02 (T16a), SIT-22 (T16b) y PRO-08 (T16c, con su pestaña «Accesibilidad») salen de la app, y SIT-24 y SIT-25 pasan a ser un solo gráfico, SIT-24 (T16d). El plan conserva sus filas, marcadas como retiradas, porque sus series siguen en el flujo de datos; los recuentos de la sección 2 y las listas de la 9 son los del plan.
Actualizado el 2026-12-15 (T17a, pedido del usuario): en 5.6, SIT-24 pasa a una tarta con el % de las viviendas de cada grupo, y entran dos gráficos extra, SIT-26 (viviendas de las personas jurídicas privadas por tramo) y SIT-27 (su % de las viviendas de cada provincia). El texto «¿Y los fondos de inversión?», con cifras de los Registradores y del Banco de España, entró en T17a y salió el mismo día a petición del usuario (T17c).
Las series vienen de `docs/DATASETS.md`. Cada gráfico las cita por su ID.
Hecho cuando: cada gráfico apunta a series del catálogo por su ID. El test `tests/test_plan_app.py` lo comprueba.

## Índice

1. Regla de datos: solo fuentes oficiales
2. Estructura de la app
3. Reglas de presentación
4. Portada
5. Página 1: Situación
6. Página 2: Causas
7. Página 3: Proyecciones
8. Páginas sin gráficos propios: Conclusiones, y Fuentes y método
9. Series que usa el plan
10. Dependencias y riesgos para T04–T10
11. Correspondencia con el código

## 1. Regla de datos: solo fuentes oficiales

- Todo dato de la app viene de una fuente oficial (pedido del usuario, 2026-10-12). Definición: `docs/DATASETS.md`, sección 1.
- Organismos que usa el plan: INE, Banco de España, MIVAU, MITMS, CGPJ, Colegio de Registradores, Eurostat, OCDE y, desde T03e, la Dirección General del Catastro (Ministerio de Hacienda; R14). El Catastro no declara licencia: su aviso legal autoriza la reproducción si se cita el origen, y la app cita la fuente con su enlace.
- Series excluidas (fuente no oficial): P08, A07, Y04 e Y05. Ningún gráfico las usa.
- A08 (rentabilidad del alquiler): T05c la trata y explica en parte el contraste 6. Ningún gráfico la usa; añadir uno lo decide el usuario.
- Registradores y Notariado cuentan como fuentes oficiales (decisión del usuario, 2026-10-12). Registradores no declara licencia abierta: la app cita sus cifras con fuente y enlace. El repositorio no guarda sus PDF, pero sí las cifras transcritas (`data/transcritas/`).
- Elaboración propia: solo con insumos oficiales. La página "Fuentes y método" explica cada cálculo.
- Cifras de informes: solo de informes oficiales, con su página, y solo si la fuente original de la cifra es oficial. El plan usa tres, del Informe Anual 2025 del Banco de España (IA):
  - unas 750.000 viviendas de déficit acumulado en 2021–2025 (IA p. 157);
  - 92.000 viviendas terminadas en 2025 (IA p. 133);
  - +1,2 millones de viviendas en uso residencial en 2021–2025, al menos un 60 % ya construidas con otros usos (IA p. 153).
- Sin previsiones de precio. No hay una previsión oficial y las de los bancos quedan excluidas.
- P05 (ventas repetidas) entraba en SIT-02, retirado de la app el 2026-12-14 (T16a); sigue en el flujo de datos. Las dos variantes de F03 (registro y escrituras) entran en CAU-06.

## 2. Estructura de la app

| Página | Pregunta | Tareas | Elementos MVP |
|---|---|---|---|
| Portada | ¿Qué pasa con la vivienda, en cuatro cifras? | T04 (esqueleto), T09 (cifras) | 4 cifras |
| 1. Situación | ¿Cómo está hoy el mercado? | T06a, T06b, T06c, T06d | 15 gráficos |
| 2. Causas | ¿Qué factores acompañan a la subida del precio? | T07a, T07b, T07c | 12 gráficos |
| 3. Proyecciones | ¿Qué puede pasar hasta 2041? | T08, T08b, T08c | 7 gráficos |
| 4. Conclusiones | ¿Qué dicen los datos en conjunto? | T09 | Sin gráficos propios |
| 5. Fuentes y método | ¿De dónde sale cada dato? | T10 | Tabla de series |

- Navegación: `st.navigation` con la portada y las cinco páginas. Cada página se divide en secciones (`st.tabs` o cabeceras).
- Prioridad MVP: el gráfico es necesario para publicar la página. Prioridad Extra: se hace si queda margen, al final de la tarea de su página.
- Total: 38 elementos MVP (4 cifras y 34 gráficos) y 22 gráficos extra. Por eso T06 y T07 se dividen (ver `docs/ROADMAP.md`).
- Ámbito territorial: selector "España / comunidad autónoma" donde la serie lo permite. Los mapas son por provincia, con los códigos de G01 y los límites de G02.

### 2.1 Recorrido rápido

Un reclutador lee la app en pocos minutos. La portada (T09) ofrece este recorrido de nueve gráficos, en este orden:

1. SIT-01: el precio real frente al máximo anterior.
2. SIT-13: los años de renta que cuesta una vivienda.
3. SIT-14: qué hogares viven de alquiler, por edad de la persona de referencia.
4. CAU-01: hogares nuevos frente a viviendas terminadas.
5. CAU-03: precio y brecha por provincia.
6. CAU-04: población y migración.
7. CAU-15: ¿un auge del crédito como el de 2007?
8. PRO-02: hogares nuevos proyectados frente a la construcción actual.
9. PRO-03: escenarios de la brecha hasta 2041.

Hecho en T09: la portada da, para cada paso, la pregunta y la respuesta del gráfico (su subtítulo, con los selectores por defecto), agrupados por página, con un enlace a su pestaña. Los pasos de Proyecciones llevan un aviso: la proyección del INE y la brecha con la construcción de 2021–2025 no son previsiones.

### 2.2 ¿Hay gráficos redundantes?

El revisor propuso reducir el MVP a unos 15 gráficos. El análisis por pares muestra que ninguno es redundante: los gráficos parecidos responden a preguntas distintas.

| Par | Qué comparten | Por qué se mantienen los dos |
|---|---|---|
| SIT-01 y SIT-02 | El precio de compra | SIT-01 da el nivel nominal y real. SIT-02 compara las tres medidas oficiales (contraste 1) |
| SIT-08 y SIT-09 | El alquiler | SIT-08 es anual y llega a 2024. SIT-09 es mensual y está al día |
| SIT-13 y SIT-15 | El esfuerzo | SIT-13 mide el esfuerzo teórico de comprar. SIT-15 mide la carga real de los hogares y compara con la UE |
| CAU-01 y CAU-02 | Los mismos datos | CAU-01 da la historia anual desde 2008. CAU-02 da la brecha acumulada desde 2021 y la contrasta con el Banco de España |
| PRO-03 y PRO-04 | El mismo modelo | PRO-03 responde "¿cuánto crece la brecha?". PRO-04 responde "¿cuánto habría que construir?" |
| SIT-17 y SIT-19 | La emancipación | SIT-17 da la edad media a la que los jóvenes dejan el hogar de sus padres. SIT-19 da el % que sigue en él a cada edad |
| SIT-20 y SIT-21 | El espacio en la vivienda | SIT-20 cuenta habitaciones (Eurostat, cada año, con la UE). SIT-21 cuenta m² por persona (Censo 2021, por provincia) |
| SIT-22 y SIT-23 | Las personas sin hogar | SIT-22 cuenta personas (encuesta de 2022). SIT-23 cuenta plazas de los centros, cada dos años desde 2006 |

Decisión del usuario (2026-10-12): se mantienen todos los gráficos MVP. El recorrido rápido (2.1) cubre la lectura corta. El 2026-12-14 (T16), antes de la presentación en IT Academy, el usuario retiró SIT-02, SIT-22 y PRO-08 de la app y juntó SIT-24 y SIT-25 en uno.

## 3. Reglas de presentación

1. **Fuente bajo cada gráfico**: organismo, tabla o fichero, ID del catálogo, último periodo y fecha de consulta. El texto sale de los metadatos de T05.
2. **Elaboración propia**: el pie dice "Elaboración propia a partir de" y nombra las fuentes y sus ID. Para el INE, usa su fórmula de cita (`DATASETS.md`, sección 6).
3. **Sin cifras escritas a mano**. El título es una pregunta. El subtítulo da la respuesta con cifras que el código calcula desde los datos. Así el texto se actualiza con los datos.
4. **Histórico frente a proyección**: línea continua para el dato observado y discontinua para la proyección. Barras proyectadas con relleno claro. Banda sombreada para el rango de escenarios. Etiquetas: "Proyección del INE: continuidad de tendencias, no es una previsión" o "Escenario propio, no es una previsión".
5. **Precios reales**: índice nominal / IPC (P09) × 100. El IPV y el IPC usan base 2025, así que el índice real queda en base 2025. Para una serie trimestral, usa la media del IPC en el trimestre.
6. **Contrastes**: si dos fuentes oficiales difieren, el gráfico muestra las dos. Una nota dice qué mide cada una (`DATASETS.md`, sección 4).
7. **Series parciales**: si una serie sigue "Parcial" después de T05, su gráfico lleva el aviso "Dato pendiente de verificación".
8. **Estadística experimental del INE** (A01, A02, A03, O08 y R04): el pie lo dice.
9. **Lenguaje de causas**: "coincide con", "va unido a". No uses "causa" ni "provoca" si el método no lo prueba.
10. **Formato**: coma decimal y punto de miles. Porcentajes con un decimal. Periodos en español ("2T 2026", "agosto de 2026"). Unidades en el título del eje.
11. **Accesibilidad**: paleta apta para daltonismo. El color no es la única señal. El subtítulo sirve de texto alternativo.
12. **Biblioteca**: Plotly (ya está en `requirements.txt`).
13. **Nombre de la brecha**: la app dice "brecha entre hogares nuevos y viviendas terminadas". El pie explica que el Banco de España la llama déficit (IA p. 157) y que parte de los hogares nuevos ocupa viviendas ya construidas (IA p. 153). La brecha no es un número de viviendas que faltan.
14. **Móvil y lectura** (revisión del 2026-11-09): arrastrar sobre una figura no hace nada, para que en un móvil el dedo desplace la página; quien quiera ampliar usa el botón de zoom de la barra. En las pantallas táctiles la barra de Plotly no se ve. Los pies, los avisos y las etiquetas grises van en el gris de los ejes, y ningún texto de la interfaz baja de 4,5:1 de contraste (los de dentro de las figuras siguen la regla 11). El contenido y los párrafos tienen tope de ancho. Cada página pone su título en la pestaña del navegador.

## 4. Portada

Cuatro cifras con su periodo y su fuente. Cada cifra enlaza con su página. Debajo, el recorrido rápido (2.1).

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| POR-01 | Precio de compra | P01 | Cifra: variación interanual del IPV general en el último trimestre. Flecha: cambio frente a la tasa del trimestre anterior | MVP | Precio de compraventa (INE) |
| POR-02 | Años de renta para comprar una vivienda | R01 | Cifra: precio entre renta bruta por hogar en el último trimestre. Flecha: cambio en un año | MVP | Indicador del Banco de España. Pie: precio por m² con el índice de Tinsa en 2005–2006 (nota metodológica, p. 7) |
| POR-03 | Alquiler | A05 | Cifra: variación interanual del IPC del alquiler en el último mes. T05b confirmó la clase 04.1.1 en la tabla 76127; el alias SI_1_5.13 del Banco de España da la misma tasa | MVP | Mide los contratos en vigor, no solo los nuevos |
| POR-04 | Brecha entre hogares nuevos y viviendas terminadas, 2021–2025 | D01, O03 | Cifra: brecha acumulada de CAU-02. Referencia en el pie: Banco de España, unas 750.000 (IA p. 157) | MVP | Elaboración propia. Regla 13 y límites de CAU-02 |

Hecho en T09 (`src/charts/portada.py`): dos cifras por fila. Cada una lleva su ID, lo que mide, la flecha (POR-01, en puntos con un decimal; POR-02, en años con dos decimales, como los publica el Banco de España), el dato con el que se compara, su periodo, sus avisos, su pie y un enlace a la pestaña del gráfico que la desarrolla (SIT-01, SIT-13, SIT-09 y CAU-02). Cada cifra dice lo mismo que ese gráfico (`tests/test_portada.py`). POR-02 da en su texto las dos cifras con dos decimales, que restadas dan la flecha, y POR-04 lleva la regla 13 y los límites de CAU-02 en dos avisos.

## 5. Página 1: Situación

Pregunta de la página: ¿cómo está hoy el mercado de la vivienda?

### 5.1 Precio de compra (T06a)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| SIT-01 | ¿Cuánto ha subido el precio de compra? | P01, P09 (deflactor) | Línea trimestral desde 2007T1. Índice nominal y real (regla 5). Selectores: general, nueva o segunda mano; España o CCAA. Marca el máximo de 2007–2013 y la distancia actual a ese máximo, en nominal y en real. Cuarta vista, nueva frente a segunda mano: los dos tipos en dos paneles con la misma escala (pedida por el usuario, 2026-10-13). Ceuta y Melilla solo tienen la vista general: el INE no separa su IPV | MVP | El IPV mide precios de compraventa. Cada CCAA se deflacta con su IPC (tabla 76136 en P09, desde T05b) |
| SIT-02 | ¿Coinciden las tres medidas oficiales del precio? | P01, P03, P05 | **Retirado de la app el 2026-12-14 (T16a, pedido del usuario).** Línea trimestral: variación interanual del IPV general, del valor tasado medio de España y del índice de ventas repetidas de Registradores (contraste 1). Selector: variación anual o evolución, con el primer trimestre común = 100. La variación del IPV es la que publica el INE; las de P03 y P05 salen de sus niveles. Total nacional de P03: ver 10.2. P05 sale de la tabla del IPVVR de la ERI del 2T 2026 (p. 7), transcrita en T05e: 2015T1–2026T2 | MVP | El IPV mide compraventas. El valor tasado mide tasaciones. Las ventas repetidas comparan la misma vivienda en dos ventas. Datos de Registradores citados con su enlace |
| SIT-03 | ¿Dónde es más cara la vivienda? | P03, R04, G01, G02 | Mapa de provincias y ranking. Vista a: valor tasado de la vivienda libre en €/m² (último trimestre) y su variación interanual. Vista b (cálculo propio): m² que compra un año de renta = renta neta media por hogar (R04, 2023) / valor tasado medio de 2023 (P03, media de los cuatro trimestres) | MVP | Vista b: año 2023 en las dos series. El valor tasado no es el precio de compraventa |
| SIT-04 | Treinta años de valor tasado | P03, P09 (deflactor) | Línea trimestral del total nacional desde 1995T1, nominal y real. El valor real usa el "Índice enlazado" de P09: antes de 2002, el IPC encadenado con las tasas anuales de la tabla 76134 (elaboración propia, T05d) | Extra | Antes de 2002 el deflactor es un cálculo propio: el pie lo dice. Rehecho igual, el índice oficial de 2002–2025 se aparta como mucho un 0,27 % |
| SIT-05 | ¿Sube más el precio en España que en Europa? | P06 (P01 en el aviso) | Línea trimestral, 2015 = 100: España, UE y zona del euro. Selector de países | Extra | Índice de Eurostat, base 2015. Si su variación anual de España no coincide con la del INE (SIT-01), un aviso da las dos y el pie cita P01 |
| SIT-06 | Valor tasado en los municipios grandes | P04 | Ranking de municipios de más de 25.000 habitantes, último trimestre | Extra | — |

### 5.2 Compraventas (T06a)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| SIT-07 | ¿Cuántas viviendas se venden? | F01, F02 | Líneas: compraventas registradas (F01, suma de 12 meses; total, nueva y segunda mano) y transacciones escrituradas ante notario (F02, suma de 4 trimestres). El subtítulo da la variación anual de las dos (contraste 7) | MVP | El registro y la escritura miden momentos distintos de la compraventa. En las vistas Nueva y Segunda mano, los años seguidos en que una fuente da más que la otra y las dos definiciones de vivienda nueva, con la causa de la diferencia sin verificar (auditoría del 2026-10-28, A1) |

### 5.3 Alquiler (T06b)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| SIT-08 | ¿Sube más el alquiler o el precio de compra? | A01, P02 | Líneas anuales desde 2011, 2015 = 100, en los años con los dos índices: IPVA y media anual del IPV (P02, pasado a base 2015); desde 2021, también el IPVA de los contratos nuevos. El subtítulo da lo que sube cada uno desde 2015 y la variación anual de los contratos nuevos y de los que ya existían. Selector: España y las comunidades con IPVA (sin Navarra ni el País Vasco) | MVP | IPVA: estadística experimental con los alquileres de vivienda habitual declarados en el IRPF. Cubre el territorio fiscal común: España sin Navarra ni el País Vasco, que el IPV de España sí incluye. El índice de los contratos nuevos parte del general de 2020 (lo muestran sus cifras; sin nota del INE que lo diga): su nivel no mide la subida desde 2015. Si el IPV ya tiene un año más que el IPVA, un aviso lo dice |
| SIT-09 | ¿Cómo cambia el alquiler mes a mes? | A05, P09 | Línea mensual desde 2002: variación interanual del IPC del alquiler de la vivienda principal (clase 04.1.1), con la del IPC general en gris de referencia (P09, tabla 76125). Marca el máximo y el mínimo (todos sus meses, si se repiten) | MVP | Mide los contratos en vigor, no los nuevos. No hay una serie oficial mensual de contratos nuevos |
| SIT-10 | ¿Dónde es más caro alquilar y cuánto pesa en la renta? | A04, R04, G02 | Mapa de provincias y ranking de los pisos (vivienda colectiva, la gran mayoría de las viviendas alquiladas de SERPAVI; A04 no da un total de todas las viviendas). Vista a: alquiler mediano en €/m² al mes (A04, último año). Vista b (cálculo propio): esfuerzo = alquiler mensual mediano por vivienda × 12 / renta neta media por hogar (R04), en el último año de las dos (2023). SERPAVI no da la mediana de España: la referencia del ranking es la mediana de las provincias. A04 da el alquiler mensual mediano por vivienda en las 52 provincias en 2024 (T05e); en 2023, el año de R04, faltan Araba/Álava y Bizkaia (régimen foral), que quedan sin dato en la vista b | MVP | Vista b: cociente de una mediana (alquiler) entre una media (renta), orientativo. Usa la renta de todos los hogares: si la de los inquilinos es menor, su esfuerzo es mayor |
| SIT-11 | ¿Cuánto ha subido el alquiler en cada provincia y municipio? | A02, A03, G01 | Ranking: variación del IPVA entre 2015 y el último año (2024). Selector: provincias (A02) o municipios de más de 10.000 habitantes (A03, con su provincia de G01). Los territorios sin dato de 2015 no entran, y un aviso los cuenta | Extra | Estadística experimental. Compara la evolución del alquiler, no su nivel |
| SIT-12 | ¿Con qué índice se actualizan los contratos? | A06, P09 | Línea mensual del IRAV desde noviembre de 2024, con dos decimales, como lo publica el INE, y la variación anual del IPC general en gris de referencia (P09, tabla 76125) | Extra | Es un índice de actualización, no un precio de mercado: el límite de la actualización anual de los contratos (artículo 18 de la LAU), según la resolución del INE de 18 de diciembre de 2024 (BOE-A-2024-26685). Es el menor de tres tasas, así que no supera la del IPC general |

### 5.4 Acceso a la vivienda (T06b)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| SIT-13 | ¿Cuántos años de renta cuesta una vivienda? | R01 | Dos paneles trimestrales con el mismo eje x: precio entre renta bruta por hogar (años) y esfuerzo teórico anual (%). Cada panel marca su máximo de 2007–2013 (todos sus trimestres, si se repite). Cada medida da su último trimestre | MVP | Elaboración del Banco de España. Esfuerzo sin deducciones fiscales. Pie: precio por m² con el índice de Tinsa en 2005–2006. La serie cubre 1987T1–2026T2 (T05c) |
| SIT-14 | ¿Qué hogares viven de alquiler? | R06 | Líneas anuales 2004–2025: % de hogares en propiedad, de alquiler a precio de mercado, de alquiler por debajo de ese precio y en cesión gratuita, como los publica el INE. Selector de edad de la persona de referencia (tabla 9994). La tabla mide hogares (T05b), y el título lo dice. La tabla de datos añade la propiedad con y sin hipoteca (desde 2010) | MVP | Encuesta de Condiciones de Vida. La edad es la de la persona de referencia. Definiciones de la pregunta HA3 del cuestionario |
| SIT-15 | ¿Cuántas personas dedican demasiado a la vivienda? | R08 | Dos paneles anuales con la misma escala: % de población con sobrecarga del coste de la vivienda, en toda la población y entre los inquilinos a precio de mercado; España y UE (desde 2010) en cada uno | MVP | Definición de Eurostat (glosario). Mide personas. Las marcas de Eurostat (estimado, ruptura de la serie), con sus años |
| SIT-16 | Propietarios e inquilinos en la UE | R07 | Barras apiladas al 100 %: % de población por régimen de tenencia (propietarios sin y con hipoteca, inquilinos a precio de mercado y a precio reducido o gratis) en el último año con dato de la UE y de España. Los 27 países y la UE (sin otros agregados), del que tiene más propietarios al que menos, con España y la UE en negrita | Extra | Mide personas, no hogares: sus cifras de España no coinciden con SIT-14. Las marcas de Eurostat del año |

SIT-17 y SIT-18 pasaron a 5.5 (T03c, 2026-10-13).

### 5.5 Consecuencias (T06c)

Pedido del usuario (2026-10-13): un apartado de consecuencias con datos de chabolismo, hacinamiento y edad de emancipación de los jóvenes.
La pestaña muestra lo que va unido al mercado de 5.1 a 5.4 en la vida de las personas: cuándo se van de casa los jóvenes, cuánto espacio tienen, quién vive en chabolas o sin hogar y cuántos desahucios hay.
Regla 9: el plan no estima la causa; el texto dice "va unido a" o "coincide con". Las series nuevas (D07 y R09 a R13) las trató T05f (2026-10-14). Lo que se buscó y no entra (Estudio-Mapa de 2015, FOESSA, Consejo de la Juventud): `DATASETS.md`, sección 8.

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| SIT-17 | ¿A qué edad se van de casa los jóvenes? | D06 | Líneas anuales 2000–2025: edad media de emancipación, España y UE (desde 2002). El subtítulo da la diferencia en años en el último año con las dos, y la edad de España en 2000 y en su mínimo | MVP | Edad media estimada por Eurostat con la EU-LFS: la edad a la que la mitad de los jóvenes ya no vive con sus padres. Las marcas de Eurostat (ruptura de la serie), con sus años |
| SIT-19 | ¿Cuántos jóvenes viven todavía con sus padres? | D07 | Líneas anuales desde 2004: % que vive con sus padres, de 18 a 24, de 25 a 29 y de 25 a 34 años, en España; la UE desde 2010 en el grupo elegido. Selector de edad (por defecto, de 25 a 29 años): el grupo elegido, de España y de la UE, en color; los otros dos de España, en gris | MVP | Encuesta de Condiciones de Vida de la UE (EU-SILC), con a quién cuenta en el hogar de sus padres. Contraste 11: la Encuesta Continua de Hogares del INE daba el 55,0 % de 25 a 29 años en 2020. Las marcas de Eurostat de las líneas que se ven |
| SIT-20 | ¿Vive más gente en casas sin espacio suficiente? | R09 | Líneas anuales desde 2004: tasa de hacinamiento de España y de la UE (desde 2010). Selector: toda la población, jóvenes de 15 a 29 años, y bajo y sobre el umbral de pobreza; fuera de la vista total, España entera va en gris de contexto. La misma escala en todas las vistas. El subtítulo da el último año y el mínimo de España desde la última ruptura de la serie (2011) | MVP | Definición de Eurostat: habitaciones que necesita el hogar según quién vive en él (glosario). Mide personas, no hogares, y no se compara con SIT-21. Umbral de pobreza: el 60 % de la renta mediana equivalente. Las marcas de Eurostat |
| SIT-21 | ¿Cuántos hogares tienen 15 m² o menos por persona? | R10, G02 | Cálculo propio con el Censo 2021 (`indicadores.small_space`): % de viviendas principales con 15 m² útiles o menos por persona, como mínimo. Selector: provincias (mapa y ranking, con España de referencia) o tamaño del hogar (barras de 2 a 5 o más personas, con todos los hogares de referencia). Un hogar cuenta si todo su tramo de superficie da 15 m² o menos por persona; los de una persona no se pueden contar (el tramo más pequeño llega a 29 m²) y los de seis o más cuentan como de cinco: es una cota inferior. Las viviendas sin superficie ("No consta") quedan en el total | Extra | Cota inferior, y por qué. Mide m², no habitaciones: no se compara con SIT-20. Dato de 2021 (1 de enero). Cada vivienda principal es un hogar; los alojamientos no entran (SIT-22) |
| SIT-22 | ¿Cuántas personas viven en chabolas o sin hogar? | R11, R12 | **Retirado de la app el 2026-12-14 (T16b, pedido del usuario).** El subtítulo da las cifras: personas sin hogar atendidas en centros en 2022, con el cambio desde 2012, el % de hombres y las que pernoctaron en espacios públicos o en alojamientos de fortuna (R12); alojamientos (chabolas, caravanas…) del Censo 2021 y las personas que viven en ellos (R11). Dos figuras de barras, una debajo de otra: dónde pernoctaron las personas sin hogar (R12) y alojamientos por tamaño del municipio (R11) | MVP | No hay una estadística oficial periódica del chabolismo. El Censo 2021 sale de registros y cuenta los alojamientos con población: puede quedarse corto (inferido). La encuesta cuenta a las personas de 18 años o más que usan los centros de los municipios de más de 20.000 habitantes. Qué son los alojamientos de fortuna y el espacio público. Si los lugares no suman el total (redondeo de la encuesta), un aviso lo dice |
| SIT-23 | ¿Cuántas plazas hay para personas sin hogar? | R13 | Selector: evolución en España (barras bienales 2006–2024 de plazas existentes y ocupadas, media diaria, con una raya en el cambio de método de 2022) o las comunidades en su último año (2024, de más a menos plazas). La ocupación (ocupadas / existentes) va en la tabla y en el subtítulo | Extra | Cuenta plazas, no personas. Desde 2022, las plazas ocupadas son las de personas de 18 años o más y la capacidad cuenta todas: la ocupación no se compara del todo con la de antes. En 2024, el 26,2 % de los centros atendía solo a personas inmigrantes, y las plazas en centros para inmigrantes crecieron un 100,9 % desde 2022: con esa variación, unas 10.700 de las 13.198 plazas que la red ganó de 2022 a 2024 están en esos centros (cálculo propio). Si las comunidades no suman España, un aviso lo dice (redondeo) |
| SIT-18 | ¿Cuántos desahucios hay? | F09 | Barras trimestrales apiladas de lanzamientos practicados desde 2013, por tipo (ejecución hipotecaria, LAU y otros). Selector: España y las 50 provincias del CGPJ. El subtítulo da el último trimestre por tipo, el cambio frente al mismo trimestre del año anterior y el último año completo frente al primero | Extra | CGPJ: lanzamientos de inmuebles (la serie no separa las viviendas). Ceuta y Melilla no tienen fila. El tercer trimestre es el más bajo casi todos los años: coincide con agosto, inhábil en los juzgados (artículo 183 de la LOPJ) |

### 5.6 Propiedad (T06d)

Pedido del usuario (2026-10-26): cuántas personas tienen una vivienda, cuántas dos, de tres a cinco, de seis a veinte y más de veinte. El usuario eligió en una tarjeta hacer solo esta parte y aparcar la de los fondos de inversión, que ninguna fuente oficial separa (`DATASETS.md`, sección 8).
Pedido del usuario (2026-12-15, T17a): la propiedad en una tarta, en %, y un apartado más completo, porque a quién pertenecen las viviendas es un tema candente y hay quien culpa a los fondos de la subida del precio. Ninguna fuente oficial separa a los fondos: SIT-26 y SIT-27 miran a las personas jurídicas privadas, lo más cerca que llega el Catastro, y sus avisos dicen que la estadística no separa los fondos ni las SOCIMI. El texto «¿Y los fondos de inversión?» de T17a (las compras de las personas jurídicas, de los Registradores, y el alquiler de las sociedades, del Banco de España) salió de la pestaña el mismo día, a petición del usuario (T17c).
La única fuente oficial con propietarios por número de viviendas es la estadística de titularidad del Catastro (R14). Sus tramos son 1, 2 a 5, 6 a 10, 11 a 25, 26 a 100 y más de 100: la app no puede dar "2", "3 a 5", "6 a 20" ni "más de 20", y el aviso lo dice.
R14 cuenta titulares fiscales (el sujeto pasivo del IBI de cada inmueble), no personas propietarias, y no cubre el País Vasco ni Navarra. La tenencia de los hogares sigue en SIT-14 (R06).

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| SIT-24 | ¿Quién tiene las viviendas? | R14 | Desde T17a (pedido del usuario, 2026-12-15), una tarta con el hueco en el centro (el total de viviendas del año): una porción por grupo, con su % (las pequeñas, fuera y a la derecha), en este orden: personas físicas con hasta 5, de 6 a 10 y más de 10 viviendas (tres azules, más oscuros cuantas más), personas jurídicas privadas (bermellón), otros titulares (gris) y personas jurídicas públicas (verde); leyenda debajo y, al pasar por encima, las viviendas y los titulares. Antes, desde T16d (pedido del usuario, 2026-12-14), un solo gráfico en lugar de SIT-24 y SIT-25: barras horizontales con las viviendas de uso residencial de España (sin el País Vasco ni Navarra) en un año, en número y en %, de las personas físicas con hasta 5, de 6 a 10 y más de 10 viviendas (el Catastro no corta en 3: decisión del usuario), de las personas jurídicas (privadas y públicas, juntas) y de otros titulares; el título de la figura da el total. Al pasar por encima, también los titulares. Selector de año (el último por defecto). La tabla separa las jurídicas privadas y las públicas | MVP | Viviendas: inmuebles de uso residencial, foto de octubre; un edificio de un solo dueño sin división horizontal es un inmueble (inferido). Tramos del Catastro (no corta en 3). Sin el País Vasco ni Navarra. Titulares fiscales del IBI (sujetos pasivos), no personas propietarias. Tipo de titular por el NIF, sin fondos ni SOCIMI. Más de 10 viviendas es el umbral de gran tenedor de la Ley 12/2023, artículo 3 k, que también cuenta la superficie y que una comunidad puede bajar: no es el número legal de grandes tenedores |
| SIT-25 | ¿Cuántos grandes propietarios hay? | R14 | **Retirado de la app el 2026-12-14 (T16d, pedido del usuario): sus cifras van en SIT-24.** Barras: titulares con más de 10 viviendas (umbral de gran tenedor de la Ley 12/2023, artículo 3 k) y con más de 100, personas físicas frente a personas jurídicas privadas, con las viviendas que suman y su % de las viviendas de uso residencial. Si el Catastro da varios años, líneas desde el primero | Extra | El umbral legal también cuenta la superficie (más de 1.500 m²), y una comunidad puede bajarlo a cinco viviendas en una zona tensionada: el Catastro no permite contar eso. Las personas jurídicas privadas son sociedades y otras entidades: la estadística no separa los fondos ni las SOCIMI. Los avisos de R14 de SIT-24 |
| SIT-26 | ¿Cuántas viviendas tienen las empresas y otras entidades privadas? | R14 | T17a (pedido del usuario, 2026-12-15). Barras horizontales: las viviendas de las personas jurídicas privadas de España (sin el País Vasco ni Navarra) en el último año, una barra por tramo del Catastro (1, 2 a 5, 6 a 10, 11 a 25, 26 a 100 y más de 100 viviendas por titular), con su número y su % de todas las viviendas de uso residencial, y una marca con las del primer año. El subtítulo da su total y su %, y las de las que tienen más de 100, en los dos años. Al pasar por encima, también los titulares. La tabla da los tres años | Extra | La estadística no separa los fondos ni las SOCIMI, y un grupo que reparte sus viviendas entre varias sociedades cuenta como varios titulares: el tramo de más de 100 no mide a los grandes grupos. El % es sobre todas las viviendas. Fotos de octubre: un cambio no dice si se vendieron. El Catastro cuenta lo que tienen, no lo que compran |
| SIT-27 | ¿En qué provincias tienen más viviendas las empresas y otras entidades privadas? | R14, G02 | T17a. Mapa y ranking del % de las viviendas de uso residencial de cada provincia que tienen las personas jurídicas privadas en el último año, con España de referencia. El subtítulo da las provincias de los extremos, cuántas pasan de España y en cuántas sube o baja desde el primer año. La tabla da todas, con el % del primer año y el cambio en puntos | Extra | Sin fondos ni SOCIMI. Las viviendas de las provincias suman las de España y se comparan; los titulares no. Una provincia esconde municipios y barrios. Sin el País Vasco ni Navarra (en gris) |

Hecho en T16d (2026-12-14): SIT-24 y SIT-25 pasan a ser un solo gráfico, SIT-24, como dice su fila; el selector de ámbito (comunidad y provincia) y la vista de evolución de SIT-25 salen de la app. Lo que sigue es cómo quedaron en T06d.

Hecho en T06d (2026-10-28). SIT-24: selector de ámbito (España, comunidad autónoma o provincia) y, en una comunidad o una provincia, su territorio; las comunidades van en el orden de su código y las provincias por orden alfabético. Dos paneles de barras del último año (titulares y viviendas que tienen, en % y número); el subtítulo da el % con una sola vivienda, cuántas personas físicas tienen más de 10 y el % de las viviendas de las personas físicas que suman, y el % con una sola en el primer año; en una comunidad o una provincia dice "allí". La tabla da el cambio de cada tramo desde el primer año. Avisos: titular fiscal, reparto de las viviendas por tipo de titular, tramos del Catastro, el ámbito (con los titulares que las comunidades o las provincias suman de más), sin el País Vasco ni Navarra, y uso residencial y foto de octubre. SIT-25, solo España: vista "En 2026" (barras de titulares y de viviendas, personas físicas frente a jurídicas privadas, con más de 10 y con más de 100) y vista "De 2024 a 2026" (líneas de los de más de 10, en dos paneles, con la cifra de cada año). El artículo 3 k, confirmado en el BOE el 2026-10-28 (redacción del Real Decreto-ley 29/2026): más de diez inmuebles urbanos de uso residencial o más de 1.500 m², cada vivienda de una finca cuenta aunque no haya división horizontal inscrita, y una comunidad puede bajarlo a cinco o más en un entorno tensionado; el aviso lo dice. Un aviso añade que, para el Catastro, un edificio de un solo dueño sin división horizontal es un solo inmueble (inferido del artículo 6 del texto refundido de la Ley del Catastro).

## 6. Página 2: Causas

Pregunta de la página: ¿qué factores acompañan a la subida del precio?
Marco: el del Informe Anual 2025 del Banco de España (capítulo 2): demanda (hogares), oferta (construcción y uso del parque) y financiación.
La página no estima efectos causales. Muestra cruces de series y los lee con prudencia (regla 9).

### 6.1 Demanda frente a oferta (T07a)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| CAU-01 | ¿Se terminan tantas viviendas como hogares nuevos se forman? | D01, D02, O03 | Barras anuales 2008–2025: aumento de hogares y viviendas terminadas. Aumento de hogares: D02 hasta 2020 (cuarto trimestre a cuarto trimestre: la EPA cambia de base de población en el 1T 2021, `docs/DECISIONS.md`) y D01 desde 2021 (1 de enero a 1 de enero). Una marca señala el cambio de fuente | MVP | Cambio de fuente en 2021 (contraste 4) y salto de la EPA en el 1T 2021 por su cambio de base. O03 es elaboración propia (O01 más O02) |
| CAU-02 | ¿Cuánto ha crecido la brecha desde 2021? | D01, O03 | Cálculo propio (contraste 3): brecha = aumento de hogares desde el 1 de enero de 2021 − viviendas terminadas desde 2021. Cascada por año y total acumulado, hasta el último día con hogares (D01 los da el día 1 de cada trimestre) con viviendas terminadas de todos los meses anteriores: el año en curso va rayado. Marca de referencia: Banco de España, unas 750.000 (IA p. 157), frente a la brecha de los años completos 2021–2025 | MVP | Regla 13. Parte de un equilibrio supuesto en 2021. El año en curso no es completo. No descuenta segundas residencias, viviendas turísticas ni compras de no residentes. Un dato nacional no mide la tensión de cada ciudad |
| CAU-03 | ¿Suben más los precios donde la brecha es mayor? | P03, D01, O03 (por provincia: O01 y O02) | Dispersión por provincia. Eje x (cálculo propio): brecha 2021–2025 por cada 1.000 hogares de 2021 = aumento de hogares (D01, tabla 60133) − viviendas terminadas en la provincia (O01 más O02). Eje y: variación del valor tasado entre la media de 2021 y la de 2025 (P03). Recta de ajuste y coeficiente de correlación calculados por el código | MVP | Asociación entre provincias, no prueba de causa. El valor tasado no es precio de compraventa. Las viviendas terminadas en una provincia no sirven siempre a sus hogares nuevos |

### 6.2 Demanda (T07a)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| CAU-04 | ¿Cuánto crece la población y cuánto aporta la migración? | D03, D05, D04 | Tres paneles desde 2002: población residente (semestral hasta 2020 y trimestral desde 2021), aumento de la población de cada año (D03) junto al saldo migratorio exterior (anual, desde 2021) y % de población nacida en el extranjero | MVP | Coincidir en el tiempo no prueba una causa. D05 empieza en 2021. El aumento de la población también recoge el saldo vegetativo. Las cifras provisionales del INE |
| CAU-05 | ¿Más personas u hogares más pequeños? | D01, D03 | Cálculo propio: hogares = población / personas por hogar, con la población residente (D03) y las personas por hogar implícitas (población / hogares de D01). Descompone el aumento de hogares de cada año desde 2021 en efecto población y efecto tamaño (Shapley, dos factores). Barras apiladas por año y el aumento total | Extra | D01 no da la población en hogares: usa D03 y lo avisa. El tamaño medio de D01 tiene dos decimales, que no bastan para el cálculo |
| CAU-06 | ¿Cuánto compran los extranjeros? | F03 | Dos paneles de líneas trimestrales: % de compras de vivienda por extranjeros en el registro (F03 a, Registradores, fuente elegida, desde el 2T 2020) y en las escrituras ante notario (F03 b, MIVAU, desde el 1T 2007), contraste 5; y las escrituras según la residencia del comprador extranjero (residentes en España y no residentes) | MVP | El registro y la escritura miden momentos distintos y dan niveles distintos. El último trimestre del MIVAU es provisional. Datos de Registradores citados con su enlace. Falta el 1T 2022 del registro: la línea se corta |

### 6.3 Oferta (T07b)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| CAU-07 | ¿Cuánto se construye? | O01, O02, O03 | Dos paneles. Barras anuales desde 1991: viviendas terminadas (O03), con la cifra del Banco de España como punto (92.000 en 2025, IA p. 133). Líneas desde enero de 2015 (suma de 12 meses): viviendas libres iniciadas y terminadas (O01) y calificaciones definitivas de vivienda protegida (O02). La tabla da todas las sumas desde diciembre de 2008 y, antes, los años | MVP | Contraste 2: el MIVAU y el Banco de España no coinciden en 2025 (cada uno con su variación); la causa no está verificada. Si la diferencia no pasa de 500, coinciden al redondeo a miles del Banco de España. O03 es elaboración propia (O01 más O02). Las iniciadas son solo de vivienda libre. La tabla anual de O02 avisa de datos estimados en 2003–2005 |
| CAU-08 | ¿Qué anticipan los visados? | O05, O03 | Línea mensual desde 1992 (suma de 12 meses): viviendas con visado de dirección de obra nueva, con su último mes, y las viviendas terminadas (O03) en gris, de referencia. El subtítulo dice desde cuándo los visados superan a las terminadas | MVP | La obra necesita el visado para ejecutarse (nota metodológica del MITMS): el visado es anterior a la obra. Si los visados acaban antes que las terminadas, el aviso lo dice, y añade el del MITMS de publicaciones pospuestas, con su fecha de consulta, mientras los visados acaben en mayo de 2026, el último mes del día en que se leyó por última vez (2026-10-20) |
| CAU-09 | ¿Hay viviendas para tantos hogares? | O06, D02 | Tres paneles anuales 2002–2025: parque total a 31 de diciembre (O06) y hogares de la EPA del cuarto trimestre (D02), en millones; viviendas por hogar (cálculo propio: parque / hogares); y % de viviendas no principales (O06), en barras. El subtítulo compara con finales de 2021, el primer año con la base nueva de la EPA: viviendas por hogar y aumento de hogares, del parque, de las principales y de las no principales | MVP | El parque es una estimación del MIVAU con métodos indirectos (metodología de febrero de 2025). Hogares de la EPA, sin unir con D01, cuya cifra del día más cercano al 31 de diciembre da el aviso (contraste 4); su cambio de base del 1T 2021 y cuánto bajan sus hogares. El gráfico no dibuja las viviendas principales (las da la tabla); el aviso cita su definición del MIVAU (residencia habitual de uno o más hogares: no puede haber más principales que hogares) y da su diferencia con la EPA, sin verificar la causa |
| CAU-10 | ¿Cuántas viviendas no son residencia habitual? | O07, O08, G01, G02 | Selector de tres vistas, cada una con mapa de provincias y ranking (las 10 primeras y las 10 últimas): viviendas vacías y de uso esporádico (Censo 2021, O07; cálculo propio sobre las viviendas del censo) y viviendas turísticas (último periodo de O08 con el número y el % de España: el % que publica el INE, también sobre el Censo 2021). Sin el dato de España, el ranking no lleva línea de referencia. El subtítulo da las tres cifras de España | MVP | Definiciones del censo por el consumo eléctrico; vacía no significa disponible. Fechas distintas (2021 y 2026). O08 es experimental y cuenta viviendas ofrecidas en tres plataformas. La nota de prensa del censo daba cifras provisionales distintas de la tabla 59531 |
| CAU-11 | ¿Cuesta más construir? | O09, O10, P09 | Líneas trimestrales desde 2005, media de 2015 = 100: precio medio del suelo urbano (O09, todos los municipios), costes de construcción de edificios (O10) e IPC general (P09); los dos últimos, media de los tres meses de cada trimestre | Extra | El precio del suelo es una media de lo que se vende cada trimestre, no un índice. O10 cambia de base (2015 y 2021) y cómo se enlazan las bases anteriores no está verificado. Compara cuánto cambian, no sus niveles |
| CAU-12 | ¿Qué dicen los certificados de fin de obra? | O04, O03 | Barras anuales agrupadas desde 1992: viviendas con certificado de fin de obra (O04, años completos, suma de 12 meses) frente a viviendas terminadas (O03). El subtítulo da en cuántos años dan menos y el rango del cociente | Extra | Otra estadística del MITMS (contraste 2): la causa de la diferencia no está verificada |
| CAU-13 | ¿Cuánta vivienda social en alquiler hay? | O11 | Barras horizontales: los países con dato y las medias de la OCDE y de la UE, de más a menos, con España destacada. Dos decimales mientras España empate a un decimal con otro país (excepción a la regla 10; hoy, con Estonia y Portugal), y un aviso dice con cuáles; si no, un decimal. Las medias, sin año en la tabla | Extra | El libro de la OCDE da la cifra exacta (T05e): España, 1,13 % (dato de 2019); media de la OCDE, 7,07 %. Cada país tiene su año: el pie da el de España, no el último periodo de la serie (2023). Definición de la OCDE y sus notas sobre España |

### 6.4 Financiación (T07c)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| CAU-14 | ¿Cuánto cuesta financiar una vivienda? | F05, F06 | Dos paneles mensuales desde enero de 2009, el primer mes del tipo de las hipotecas: Euríbor a 12 meses (F06) y tipo medio al inicio de las hipotecas sobre viviendas (F05), con dos decimales, como los publica el INE (excepción a la regla 10); y % de esas hipotecas a tipo fijo (F05). La tabla da el Euríbor desde enero de 1994, con tres decimales, como el BOE. El subtítulo da el último tipo y su distancia al mínimo, el Euríbor de ese mes y del último, y el % a tipo fijo frente a la media de 2009 | MVP | Qué cuenta el INE: hipotecas sobre viviendas inscritas, en el mes de la inscripción, y el tipo ponderado por el capital (metodología de marzo de 2014, pp. 6, 8 y 12). El Euríbor lo calcula el EMMI, entidad privada, y el Banco de España lo publica en el BOE como tipo oficial de referencia (decisión del usuario, 2026-10-13). El tipo medio efectivo (TEDR) y el % a tipo fijo de las operaciones nuevas del Banco de España (IA p. 132), frente a las medias anuales del INE: miden cosas distintas |
| CAU-15 | ¿Es un auge del crédito como el de 2007? | F04, F01, P09 | Tres paneles mensuales en sumas de 12 meses: hipotecas sobre viviendas desde diciembre de 2003 (F04), con su máximo; su importe medio, nominal y real (en euros del último mes con IPC, con la media del IPC de los 12 meses de cada suma, P09); e hipotecas por cada 100 compraventas registradas (cálculo propio con F01, desde diciembre de 2007, el primer mes con 12 meses de compraventas), con la línea de 100. El subtítulo compara el último dato con un año antes y con el máximo, dice si el importe nominal es récord y cuánto queda del máximo real | MVP | El cociente no es el % de compras con hipoteca: el INE no publica para qué se pide cada hipoteca, y una hipoteca y su compra no tienen por qué inscribirse el mismo mes; en 2007–2011 pasa de 100. El Banco de España da en torno al 52 % de compras con hipoteca en 2025 (70 % en 2007 y 45 % en 2013) y un 14 % más de hipotecas y un 27,5 % más de nuevo crédito en 2025 (IA p. 132); el aviso da las cifras del INE de esos años. Cómo se calcula el importe real |
| CAU-16 | ¿Cuánto crédito tienen los hogares? | F07, F08 | Selector de cinco vistas, como CAU-10: saldo del crédito a los hogares para vivienda (% del PIB, trimestral), su variación en un año (mensual), tipo de los préstamos libres para vivienda (F07, mensual, dos decimales), créditos dudosos (% del crédito, trimestral) y relación préstamo-valor media con el % de préstamos de más del 80 % del valor (dos paneles, trimestral). El subtítulo da las cifras de todas las vistas, y el pie cita F08 y F07 en todas | Extra | Cada medida con su entrada de la nota metodológica de la tabla 1.5, citada por su nombre. El saldo baja aunque el nuevo crédito crece (IA p. 132: +27,5 % en 2025 y «el mayor ritmo de amortizaciones»). Que el tipo sea el de la entrada de los nuevos préstamos (TAE): sin verificar. La relación préstamo-valor del Banco de España (66,4 %, IA p. 132, sin año ni estadística de origen) frente a la media de la serie (64,8 %) |

### 6.5 Precio frente a renta (T07c)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| CAU-17 | ¿Suben los precios más que las rentas? | P02, R02, D02, R03, R05 | Líneas anuales desde 2007, el primer año del IPV, con 2015 = 100: media anual del IPV (P02); renta disponible bruta por hogar (cálculo propio: R02, suma de los cuatro trimestres, entre la media de los cuatro trimestres de hogares de D02); renta neta media por hogar (R03, en el año de la renta); ganancia media anual por trabajador (R05). El subtítulo compara 2015 con el último año del IPV y con el último año con las cuatro series, y 2007 con el último año | MVP | R03: la encuesta del año t da la renta del año t − 1. R02 incluye las ISFLSH. D02 no es una serie continua: la EPA cambia de base en el 1T 2021 sin rehacer los trimestres anteriores, y sus hogares bajan del 4T 2020 al 1T 2021 (el aviso da cuánto). R05 es por trabajador. Todas en euros corrientes |
| CAU-18 | ¿Está cara la vivienda frente a otros países de la OCDE? | P07 | Dos rankings de barras del último trimestre de España: precio frente a renta disponible por habitante (`HPI_YDH_AVG`) y precio frente a alquiler (`HPI_RPI_AVG`), en % de la media de largo plazo de cada país, con la zona del euro y la OCDE en gris y España destacada. El subtítulo da el puesto de España, su distancia a su media, la de los agregados y su máximo de la serie. La tabla une los dos rankings | Extra | Cada país frente a su propia media: no dice dónde es más cara la vivienda; de qué años es la media, sin verificar. Definición del precio frente a renta (ficha HM1.2 de la OCDE, p. 2); la ficha no define el precio frente a alquiler. Los países y agregados sin el trimestre quedan fuera, y un aviso los lista con su último trimestre |

## 7. Página 3: Proyecciones

Pregunta de la página: ¿qué puede pasar hasta 2041?
Solo usa proyecciones del INE y escenarios propios con datos oficiales. No hay previsiones de precio.
PRO-10 y PRO-11 (T08b) pasan de 2041 con la proyección nacional del INE, que llega a 2076: el eje y el aviso lo dicen.

### 7.1 Gráficos (T08; PRO-10 y PRO-11, T08b; PRO-09, T08c)

| ID | Gráfico | Series | Cálculo y tipo | Prioridad | Avisos en pantalla |
|---|---|---|---|---|---|
| PRO-01 | ¿Cuántos hogares habrá en 2041? | D01, Y01 | Líneas: hogares observados (D01, el día 1 de cada trimestre desde el 1 de enero de 2021, continua) y proyectados por el INE (Y01, a 1 de enero, 2026–2041, discontinua), con la unión marcada el 1 de enero de 2026; de puntos, la senda B de 7.2 (aumento medio de 2021–2025) desde ese dato observado. El subtítulo da el aumento hasta 2041 con las dos sendas y compara lo que la ECP da en 2026 con lo que el INE proyecta para todo el año | MVP | Proyección del INE: continuidad de tendencias, no es una previsión. La unión de las dos fuentes (contraste 9): el INE parte de 2.710 hogares menos que la ECP, por una causa sin verificar. La línea de puntos es un escenario propio |
| PRO-02 | ¿Se formarán tantos hogares como ahora? | D01, Y01, O03 | Barras anuales del aumento de hogares, de 1 de enero a 1 de enero: observado (D01, 2021–2025) y proyectado (Y01, 2026–2040, relleno claro). De puntos, el aumento medio de 2021–2025 (senda B); en gris, las viviendas terminadas (O03) de media en 2021–2025 y en el último año, en una sola línea si difieren menos de un 1 %. Las referencias van en la leyenda, y el eje marca cada 5 años. El subtítulo compara el ritmo de 2021–2025 con el primer y el último tramo de 5 años del INE, y da el año desde el que el aumento proyectado queda por debajo de la construcción de 2021–2025 | MVP | Proyección del INE. Cómo se mide el aumento de cada año. Un hogar nuevo no pide siempre una vivienda nueva (IA p. 153). Qué son las viviendas terminadas (O01 más O02, BOL57 p. 10) |
| PRO-03 | ¿Cuánto puede crecer la brecha? | D01, Y01, O03 | Modelo de 7.2. Líneas de la brecha acumulada: observada desde el 1 de enero de 2021 (CAU-02, continua) y, del 1 de enero de 2026 al de 2041, las dos sendas de demanda ("Con la proyección del INE", discontinua; "Al ritmo de 2021–2025", de puntos), con la banda entre ellas. Control: viviendas terminadas al año, de 0 a 700.000 de 5.000 en 5.000 (el máximo de O03 es de 658.510, en 2006), con la media exacta de 2021–2025 por defecto. El subtítulo da la brecha de 2041 con las dos sendas y dice si se cierra, si llega a un máximo o si sigue creciendo | MVP | Escenario propio, no es una previsión, con la fórmula. Regla 13 (IA p. 153 y 157). El supuesto de partida de CAU-02 (sin brecha el 1 de enero de 2021: cerrar la brecha es volver a ese punto) y los límites del modelo. El último tramo de la brecha observada no es un año completo |
| PRO-04 | ¿Cuántas viviendas habría que terminar cada año? | D01, Y01, O03 | Modelo de 7.2. Dos barras de relleno claro: viviendas terminadas al año que cierran la brecha el 1 de enero que elige el usuario (de 2027 a 2041; por defecto, 2041), con la senda del INE y al ritmo de 2021–2025, frente a la media de 2021–2025 (raya gris). El subtítulo dice cuántas veces es esa media y el último año en que España terminó tantas viviendas (O03). La tabla da los 15 años de cierre | MVP | Escenario propio, no es una previsión, con la fórmula. Regla 13. El supuesto de partida de CAU-02 y los límites del modelo |
| PRO-05 | ¿Cómo serán los hogares? | Y01 | Barras horizontales: hogares por tamaño (1, 2, 3 y 4 personas o más) a 1 de enero de 2026 y de 2041, las dos con relleno claro (las dos son proyección), en número o en % del total (selector). El subtítulo da el tamaño que más crece, los que bajan y el tamaño medio del hogar que publica el INE | MVP | Proyección del INE. El % es de elaboración propia |
| PRO-06 | ¿Dónde crecerán más los hogares? | Y01, G01, G02 | Mapa y ranking: variación de hogares del 1 de enero de 2026 al de 2041 (%), por provincia o por comunidad (selector), con la de España como referencia; las barras del ranking, con relleno claro y borde (regla 4). El ranking de comunidades usa nombres cortos (Madrid, Murcia, Navarra y Asturias); la tabla, los del INE. El subtítulo da la variación de España, los extremos y los territorios en los que bajarían | MVP | Proyección del INE. La variación y el puesto son de elaboración propia |
| PRO-07 | ¿Cuánta población habrá? | Y02, Y03, D03, D05 | Dos paneles. Población a 1 de enero: observada (D03, desde 2021, continua) y proyectada (Y02, discontinua). Migración exterior de cada año: inmigraciones, emigraciones y saldo proyectados (Y03) y saldo observado (D05, 2021–2024, continua), cada flujo en el centro de su año. Un selector amplía de 2041 a 2076 (población) y 2075 (migración), con el máximo de población marcado. La leyenda va debajo del gráfico | MVP | El resultado depende de los supuestos de migración del INE. La unión de las dos fuentes de población (contraste 12): el INE parte de 6.277 habitantes menos que la ECP (cifra provisional), cuya tabla se actualizó después de la proyección; la causa, sin verificar. Qué es el saldo migratorio exterior y de dónde sale cada tramo |
| PRO-08 | ¿Mejora la accesibilidad si el precio crece menos que la renta? | R01, R02, D02, P01 | **Retirado de la app el 2026-12-14 (T16c, pedido del usuario), con su pestaña «Accesibilidad».** Cálculo propio: años de renta (R01, observados desde el 1T 2007, continua) proyectados 10 años desde el último trimestre, con dos controles de −5 % a 15 % al año, de 0,1 en 0,1: crecimiento del precio y de la renta por hogar. Valor por defecto de los dos: crecimiento medio de la renta disponible bruta por hogar (R02 entre la media anual de D02) en 2021–2025, un 5,5 %; con él, el cociente no cambia. Dos referencias con la renta elegida, del IPV (P01): de raya y punto, el precio al ritmo medio de los 10 últimos años (crecimiento medio anual del índice entre el último trimestre y el mismo de 10 años antes) y, de puntos, al de su último año (desde T13h; antes, solo la del último año). Referencias: el máximo de 2007–2013 y el cociente de hace 10 años. El subtítulo da el resultado del escenario, el crecimiento del precio que devolvería el cociente al de hace 10 años y el resultado a los dos ritmos del IPV, primero el de 10 años | Extra | Aritmética de escenarios, no es una previsión, con la fórmula. Cómo calcula R01 el Banco de España (nota metodológica, citada por sus entradas) y la comprobación de T08: en 2021–2025, la renta que implica R01 creció un 6,41 % al año, y la de R02 entre D02, un 5,49 %. Comparables, no iguales. La renta por hogar empieza en 2021 por el cambio de base de la EPA |
| PRO-09 | ¿Cuándo se cierra la brecha si se construye más? | D01, Y01, O03, O05 | Panel de 7.4 en la pestaña "Hogares y brecha", con el modelo de 7.2 y las dos sendas a la vez, sin selector. Tres controles: viviendas visadas de obra nueva al año (O05), de la media de 2021–2025 (118.692) a 900.000 de 5.000 en 5.000, con las de 2025 por defecto (139.016); paso de visado a vivienda terminada, del 50 % al 100 % de 1 en 1 (por defecto, 95 %); y retardo, de 0 a 4 años (por defecto, 2). Viviendas terminadas del año t = paso × visadas del año t − retardo: los primeros años salen de las visadas ya concedidas. Dos paneles. Arriba, barras anuales de viviendas terminadas (observadas, O03, en gris; de visados ya concedidos, rayadas; del escenario, con relleno claro y borde) y líneas del aumento de hogares (D01 y las dos sendas). Abajo, la brecha a 1 de enero, observada desde 2021 y del escenario hasta 2041, con la banda entre las sendas. La leyenda va debajo. El subtítulo da las terminadas al año frente a 2021–2025, la brecha de 2041 con las dos sendas, el año de cierre o el aviso de que no se cierra antes del 1 de enero de 2041, las visadas al año que la cerrarían ese día y el último año con tantas visadas (O05). La tabla da también las visadas que la cerrarían en cada 1 de enero | Extra | Escenario propio, no es una previsión: el paso y el retardo son supuestos del usuario, con los valores por defecto y de dónde salen. Una vivienda visada no es una vivienda terminada (nota metodológica del MITMS) y qué son las terminadas (O01 más O02). Los años que salen de visados ya concedidos y el último mes de O05, con lo que va de año; el aviso del MITMS de publicaciones pospuestas, mientras los visados acaben en el mes en que se leyó (como en CAU-08). Regla 13, el supuesto de partida de CAU-02 y los límites del modelo |
| PRO-10 | ¿Cuántas viviendas pueden quedar libres por fallecimiento? | Y06, D08, D09, F10, O03, O06, Y02, Y01, D01 | Modelo de 7.5, en la pestaña "Relevo generacional". Dos paneles. Arriba, barras anuales 2026–2075: hogares de una persona que se disuelven por fallecimiento, con la parte de las generaciones del baby boom (1958–1977, tramo de D09) en otro tono, y las referencias en la leyenda: viviendas terminadas, media de 2021–2025 (O03), y viviendas transmitidas por herencia en el último año completo (F10). Con una cuota por debajo del 100 %, una línea de puntos da las que no vuelven a ser vivienda principal. Abajo, defunciones proyectadas (Y06), con su máximo. Control: % de esas viviendas que vuelve a ser vivienda principal, de 0 a 100 de 5 en 5 y el % del parque que es vivienda principal (O06, 72,2 % en 2025); por defecto, 100 %. El subtítulo y la tabla de datos dan su efecto en la brecha de 7.2 (D01, Y01 y O03) a 1 de enero de 2041, con las dos sendas; la tabla, también la variante de la proporción que vive sola (Y01 e Y02) | Extra | Estimación propia, no es una previsión. Una vivienda que queda libre no es una vivienda en venta. No predice precios. Sesgos de 7.5. Desde 2058, las defunciones de las generaciones anteriores al baby boom dentro de la más antigua de Y06 son una estimación (7.5) |
| PRO-11 | ¿Cuándo dejará de crecer el número de hogares? | D01, Y01, Y02, D08, O03, G01, G02 | Dos vistas (selector), en la pestaña "Relevo generacional". España: línea de hogares de 2021 a 2076, observados (D01, continua), del INE (Y01, hasta 2041, discontinua) y extensión propia de 7.5 (Y02 y D08, de puntos), con el máximo marcado si lo hay y el valor de 2076. Provincias: mapa por clases (ya en 2026, 2027–2030, 2031–2035, 2036–2040 y no antes de 2041) y ranking de las 10 primeras y las 10 últimas (con las empatadas), con España de referencia, del año desde el que el aumento de hogares de Y01 queda por debajo de las viviendas terminadas de la provincia (media de 2021–2025, O03) y ya no vuelve a superarlas. La tabla y el cursor dan también el año desde el que los hogares dejan de crecer, o "no antes de 2041" | Extra | Desde 2041, escenario propio con propensiones constantes. La prueba del método sin el ajuste frente a Y01 y la unión con D01 (contraste 9). El cruce dice cuándo deja de crecer la brecha, no cuándo se cierra. Ver 7.6 |

### 7.2 Método de los escenarios (PRO-03 y PRO-04)

- Punto de partida: brecha acumulada a 1 de enero de 2026. Es el cálculo propio de CAU-02 (contraste 3).
- Demanda, senda A (INE): aumento anual de hogares según Y01, año a año, 2026–2041.
- Demanda, senda B (ritmo reciente): aumento medio anual de hogares según D01 en 2021–2025, constante.
- Oferta: viviendas terminadas al año, constantes. El usuario elige el valor. Valor por defecto: media de O03 en 2021–2025.
- Brecha del año t = brecha inicial + suma, hasta t, de (aumento de hogares − viviendas terminadas).
- Construcción necesaria para cerrar la brecha en N años = (brecha inicial + aumento de hogares en esos N años) / N.
- Incertidumbre: la banda entre las sendas A y B. No es un intervalo de probabilidad.
- Límites: los de CAU-02 y la regla 13. Además, el modelo no tiene demolición, cambio de uso, vivienda vacía ni segunda residencia, y el precio no afecta a la demanda. PRO-10 mide uno de esos canales, la vivienda heredada que no vuelve a ser vivienda principal (7.5).
- Tests de T08: con los valores de control del catálogo, la brecha inicial es 754.613.

### 7.3 Observación para T08 (verificada en T08)

Cálculo propio con valores de control del catálogo (D01 y O03, contraste 3) y de la nota de prensa del INE (PROH p. 1).
T08 lo repitió con los datos descargados (2026-10-15): todas las cifras salen iguales, y `tests/test_escenarios.py` las comprueba. Están en PRO-01 a PRO-04, con las cifras exactas (por ejemplo, 93.645 viviendas terminadas al año y 244.567 hogares más al año).

- Construcción de 2021–2025: 468.223 viviendas terminadas en total. Unas 93.600 al año.
- Senda B: +1.222.836 hogares entre 2021 y 2026. Unos 244.600 al año.
- Senda A (INE): +2.184.048 hogares entre 2026 y 2041, concentrados al principio:

| Tramo | Hogares nuevos (PROH p. 1) | Al año | Brecha al año con la construcción de 2021–2025 |
|---|---|---|---|
| 2026–2031 | 1.024.156 | unos 204.800 | crece unos 111.000 |
| 2031–2036 | 696.381 | unos 139.300 | crece unos 45.600 |
| 2036–2041 | 463.511 | unos 92.700 | casi no cambia (unos −900) |

- Con la senda B, la brecha crece unos 151.000 al año.
- Brecha a 1 de enero de 2041 con la construcción de 2021–2025: unos 1,53 millones (senda A) o unos 3,02 millones (senda B).
- Cerrar la brecha a 1 de enero de 2041 pide unas 196.000 viviendas terminadas al año (senda A) o unas 295.000 (senda B).
- Consecuencia para el diseño: PRO-02 muestra el perfil por tramos. En 2026–2031, la senda A queda un 16 % por debajo del ritmo de 2021–2025. Después baja mucho más.
- Lectura con la regla 13: la brecha no es un número de viviendas que faltan. Parte de los hogares nuevos ocupa viviendas ya construidas (IA p. 153).

### 7.4 Panel interactivo de construcción (PRO-09, propuesta del usuario, 2026-10-12)

Propuesta: un panel donde el usuario mueve la construcción y ve cuándo se cierra la brecha. Es un gráfico extra. Va en el paso T08c, después de T08b: lo decidió el usuario al cerrar T08 (2026-10-15).

- Base: la brecha inicial, la demanda (senda A del INE o senda B de ritmo reciente) y el modelo de 7.2. Son los mismos cálculos de PRO-03 y PRO-04.
- Controles (deslizantes):
  - Visados de obra nueva al año (O05). Valor por defecto: media del último año completo con datos. Rango: desde la media de 2021–2025 hasta un máximo que el usuario elige.
  - Paso de visado a vivienda terminada (porcentaje) y retardo en años. Son supuestos del usuario, no datos oficiales. Valor por defecto: el cociente O03 / O05 de los años con las dos series, calculado en T08.
  - Demanda: senda A o senda B (selector).
- Salidas, en cada cambio:
  - Brecha acumulada desde el 1 de enero de 2026, con la banda entre las dos sendas.
  - Año en que la brecha llega a cero, o aviso de que no se cierra antes de 2041.
  - Viviendas terminadas al año que harían falta para cerrarla en el año que elige el usuario (PRO-04).
- Reglas:
  - La cifra de visados no es una cifra de terminadas. El paso y el retardo se muestran como supuestos en el gráfico, con la etiqueta "Escenario propio, no es una previsión".
  - La brecha no es un número de viviendas que faltan (regla 13).
  - Los cálculos se hacen en el navegador, con los datos ya cargados por T05. No hay estado guardado en el servidor.
- Dependencias: O05 está verificada desde T05d (`docs/DATASETS.md`), y el panel dice el último mes con dato. El MITMS avisaba de publicaciones pospuestas el 2026-10-14 y el 2026-10-20; el 2026-11-02, ya no (`docs/fuentes.md`). O03 y D01 ya están en el modelo de 7.2.
- Preguntas abiertas: ¿qué valor máximo de visados se muestra?, ¿el paso y el retardo se fijan con una fuente oficial o son solo supuestos?, ¿entra en el MVP o en los extra?
- Cálculo de T08 (2026-10-15, `completion_ratio()` en `src/data/indicadores.py`, con test): viviendas terminadas (O03) por vivienda visada (O05), en la suma de los años con las dos series.
  - El mismo año: 0,97 (1992–2025). Con 1 año de retardo: 0,96. Con 2: 0,95 (1994–2025).
  - Solo 2021–2025: 0,79 el mismo año, 0,87 con 1 año y 0,90 con 2. Es más bajo porque los visados crecen (de 108.318 en 2021 a 139.016 en 2025) y parte de ellos sigue en obra.
  - Propuesta: paso del 95 % y retardo de 2 años, por defecto. Ninguna fuente oficial publica el paso; es el cociente de las dos series, un supuesto del usuario que el gráfico dice.
  - Visados por defecto: los de 2025, 139.016 (el último año completo). Con el paso del 95 %, unas 132.000 viviendas terminadas al año: la brecha no se cierra antes de 2041 con ninguna senda. Cerrarla a 1 de enero de 2041 pide unos 206.000 visados al año con la senda A y unos 310.000 con la B (sin el retardo). El máximo de la serie es de 865.561 visados, en 2006: el control puede llegar ahí.
- Hecho en T08c (2026-10-20): `pro_09()` en `src/charts/hogares_brecha.py`, con `built_from_permits()` y `needed_permits()` en `src/models/escenarios.py`, y `annual_permits()` y `permits_lag_fit()` en `src/data/indicadores.py`. Los valores por defecto salen de los datos cada vez (`permits_defaults()`), y hoy son los de T08.
  - Respuesta a las preguntas abiertas: el control de visados llega a 900.000 (el máximo de la serie, redondeado hacia arriba a 50.000); el paso y el retardo son supuestos del usuario, porque ninguna fuente oficial los publica, con valores por defecto calculados con O03 y O05; y PRO-09 es un extra.
  - Retardo por defecto: el de la correlación más alta entre las viviendas terminadas de cada año (O03) y las visadas de 0 a 4 años antes (O05). Correlaciones: 0,873 (0 años, 1992–2025), 0,964 (1), 0,973 (2, 1994–2025), 0,890 (3) y 0,762 (4). Sale 2 años, también en los mismos años para todos los retardos (1996–2025): 0,973 frente a 0,964 con 1 año.
  - Paso por defecto: el cociente con ese retardo, 0,9485 (1994–2025), en % entero: 95 %. En 2021–2025 es de 0,903, y el aviso lo dice.
  - Visados ya concedidos: con el retardo de 2 años, las viviendas terminadas de 2026 y 2027 salen de las visadas en 2024 y 2025 (127.721 y 139.016), que el control no cambia; las visadas del control cuentan desde 2026 y dan viviendas desde 2028. Por eso cerrar la brecha el 1 de enero de 2041 pide 217.430 visados al año con la senda A y 337.629 con la B: más que las cifras de T08, que no tenían el retardo.
  - Sin selector de senda: la banda entre las sendas, que pide esta sección, necesita las dos, como en PRO-03.
  - La construcción necesaria va en viviendas visadas, la palanca del panel: el subtítulo da las del 1 de enero de 2041, y la tabla, las de cada 1 de enero desde 2029 (antes, ninguna vivienda de un visado nuevo se termina). El año de cierre que elige el usuario sigue en PRO-04, justo encima.
  - Resultados con los valores por defecto: 121.335 viviendas terminadas en 2026 y 132.065 al año desde 2027. La brecha del 1 de enero de 2041 sería de 968.413 con la senda A, con un máximo de 1.185.314 el 1 de enero de 2034, y de 2.452.873 con la B: no se cierra con ninguna. Con 250.000 visados al año, la senda A la cierra durante 2038; con 300.000, durante 2035; con 400.000, la A durante 2032 y la B durante 2035.

### 7.5 Relevo generacional (PRO-10 y PRO-11, pedido del usuario, 2026-10-14)

Pregunta del usuario: ¿se puede predecir, por ejemplo con machine learning, cuándo aumentará la oferta y se relajarán los precios cuando fallezca la generación del baby boom?

- Respuesta del plan: la parte demográfica se puede proyectar; la del precio, no.
  - La mortalidad por edad se proyecta bien: es la base de las proyecciones del INE. Según la nota de prensa de las Proyecciones de población 2026–2076 (17/06/2026), las defunciones crecerían "hasta alcanzar su valor máximo en 2064". Y06 da unas 450.800 en 2026 y unas 683.300 en 2064, las cifras del gráfico de la nota (verificadas en T05g).
  - Lo incierto es el comportamiento: qué hacen los herederos con la vivienda y cuánta gente llega. Se trata con escenarios.
  - El precio no se modela: depende de tipos, renta, migración y de dónde quedan libres las viviendas. Sin previsiones de precio (sección 1).
- Sin machine learning: no hay episodios pasados con los que entrenar (las generaciones del baby boom aún no han llegado a las edades de más mortalidad), y las series nacionales son cortas y se mueven juntas. Daría una fecha con aspecto preciso y sin base. Se usa un modelo de cohortes, el mismo tipo de cálculo que hace el INE.
- Código: `src/models/relevo.py` (T08b), con funciones puras y tests con tablas de ejemplo.

Piezas:

1. **Hogares que se disuelven por fallecimiento** (PRO-10).
   - Hogares disueltos del año t = suma, por sexo y grupo de edad, de las defunciones proyectadas del grupo (Y06) × la proporción del grupo que vive sola (D08).
     - T08b lo hace por edad simple, no por grupo: Y06 da las defunciones por edad simple (tabla 36647, de 0 a "99 y más años"), y D08 junta 99 y "100 y más años" en una edad. Da 117.231 hogares en 2026, un máximo de 201.952 en 2067 y 193.527 en 2075: cada año, más que las 93.645 viviendas terminadas al año en 2021–2025.
   - Solo cuenta la muerte de quien vive solo. La de un miembro de una pareja no deja libre la vivienda: deja un hogar de una persona.
   - Proporción que vive sola: último dato de D08, constante (escenario base). Variante: crece hasta 2041 al ritmo de los hogares de una persona por habitante (Y01 entre Y02) y queda fija después.
     - T08b cambia la variante: multiplica la proporción por los hogares de una persona del INE (Y01) entre los del método de la pieza 3 sin el ajuste, cada año hasta 2041, y la deja fija después (un 4,9 % más que el censo en 2026 y un 5,7 % más en 2041). Y01 entre Y02 también sube porque la población envejece, y el cálculo ya cuenta la edad: la contaría dos veces. Da 2.048.619 hogares disueltos en 2026–2040, un 5,4 % más que el escenario base (1.944.307). Va en la tabla de datos y en un aviso.
   - Parte del baby boom: las defunciones de las generaciones de 1958 a 1977, el tramo que fijó T05g con los nacimientos (D09: los años seguidos con más de 650.000; `docs/DECISIONS.md`). Y06 da las defunciones por generación; la más antigua de cada año suma también las anteriores, y desde 2058 cae dentro del tramo (`docs/HALLAZGOS-T05.md`, sección T05g).
     - T08b: quien muere en t y nació en g tiene t − g − 1 o t − g años, y lleva la media de las dos proporciones. Desde 2058, las defunciones de las generaciones anteriores al tramo dentro de la más antigua se estiman: sus supervivientes × la mortalidad de todo ese grupo (sus defunciones entre la población de 99 años o más a 1 de enero, Y02); los supervivientes de partida son la población de 100 años o más del 1 de enero de 2058. Dan 34.686 defunciones en 2058 y 218 en 2075. La mortalidad media del grupo es algo más baja que la de los más viejos: la estimación retrasa algunas de esas defunciones (la parte del baby boom de 2058 y los años siguientes puede salir algo alta, y el aviso lo dice), y casi no cambia su total: de los 129.553 supervivientes de 2058, quedan 688 en 2076, con 118 años o más.
     - Resultado: el baby boom es el 7,5 % de los hogares disueltos en 2026, más de la mitad en 2048–2069 y un máximo del 80,5 % en 2059.
   - Sesgos, en el aviso. Las defunciones se concentran en las personas más frágiles, que viven más a menudo en residencias o con familia: aplicar la proporción de todo el grupo a todas sus defunciones da una cifra algo alta. En sentido contrario, el cálculo no cuenta las viviendas que quedan libres cuando una persona mayor se muda a una residencia o con sus hijos. D08 da la población en establecimientos colectivos por sexo y edad (tabla 59552, T05g), y la proporción que vive sola la lleva en el denominador, como Y06, que cuenta las defunciones de toda la población: con 80 años o más vive en uno el 2,4 % de los hombres y el 4,7 % de las mujeres (Censo 2021, cálculo propio). Ninguno de los dos sesgos se puede medir con el catálogo.
2. **Cuota que vuelve a ser vivienda principal** (control de PRO-10).
   - La vivienda de un hogar disuelto pasa a otros hogares, que casi siempre ya tienen casa: el 88,2 % de los hogares cuya persona de referencia tiene 65 años o más vive en propiedad (R06, 2025). Pueden venderla, alquilarla, usarla como segunda residencia o dejarla vacía.
   - Cuota = % de los hogares disueltos cuya vivienda vuelve a ser vivienda principal. Deslizante de 0 a 100 %. Por defecto, 100 %: es el supuesto implícito de la brecha de 7.2, que solo cuenta hogares y viviendas terminadas.
   - Brecha ajustada del año t = brecha de 7.2 + (1 − cuota) × hogares disueltos acumulados desde el 1 de enero de 2026.
     - T08b: el control va de 5 en 5 y tiene también el 72,2 % de la marca. Con el 72,2 %, la brecha del 1 de enero de 2041 sube en 540.517 con las dos sendas: 2.074.509 con la proyección del INE y 3.558.969 al ritmo de 2021–2025.
   - Marca de referencia: el 72,2 % del parque es vivienda principal (O06, 2025: 19.571.428 de 27.099.556, cálculo con los valores de control del catálogo). Es el uso medio de una vivienda, no una estimación de la cuota, y el aviso lo dice.
   - Referencia observada: viviendas transmitidas por herencia (F10). No mide lo mismo: cuenta también las que hereda el cónyuge que sigue en la vivienda y las segundas residencias.
3. **Hogares hasta 2076** (PRO-11, vista España).
   - Y01 acaba en 2041, y el grueso de las defunciones llega después. Extensión propia con el método del INE (Proyección de hogares, metodología de junio de 2026, secciones 3 y 5): hogares de cada tamaño = población en viviendas familiares de cada sexo y grupo de edad × su propensión a vivir en un hogar de ese tamaño, entre el tamaño (para 4 o más, entre su tamaño medio: 4,48 personas en el Censo 2021, de D08).
   - Población: Y02 por sexo y edad (tabla 36643, hasta 2076), sin la de establecimientos colectivos (D08, proporción constante por grupo).
   - Propensiones: las de D08, ajustadas por tamaño del hogar para que 2041 cuadre con Y01, y constantes después. El INE las extrapola con límites (metodología, sección 5); dejarlas fijas es un supuesto propio, y el aviso lo dice.
     - T08b: un factor por tamaño, el cociente entre Y01 y el método sin el ajuste el 1 de enero de 2041: 1,057 (1 persona), 1,013 (2), 0,948 (3) y 0,954 (4 o más). El grupo de 4 o más divide entre 4,4802 personas.
   - Prueba de T08b: sin el ajuste, la extensión de 2026–2041 frente a Y01. La diferencia sale en la tabla de datos.
     - Resultado: 188.161 hogares menos que el INE el 1 de enero de 2026 (−0,95 %) y 9.531 menos el de 2041 (−0,04 %).
   - Salida: hogares de 2021 a 2076 y el año del máximo, si lo hay antes de 2076.
     - Resultado: máximo de 22.502.200 hogares el 1 de enero de 2055 y 21.988.236 el de 2076.
4. **Año de cruce por provincia** (PRO-11, vista Provincias).
   - Primer año en que el aumento de hogares de Y01 queda por debajo de la media de viviendas terminadas de la provincia en 2021–2025 (O03), y primer año en que los hogares bajan.
     - T08b: el cruce es el primer año desde el que el aumento queda por debajo y ya no vuelve a superarla, y el año en que los hogares dejan de crecer, el primero desde el que su aumento ya no vuelve a ser positivo. Con los datos de hoy, la segunda definición da lo mismo que "el primer año en que bajan" en todas las provincias; la primera solo cambia en León (por debajo en 2027 y, para siempre, desde 2029).
   - Desde el cruce, con la construcción reciente, la brecha de la provincia deja de crecer. No se cierra: la brecha acumulada sigue ahí.
   - Llega solo a 2041. No necesita T05g: Y01 y O03 ya están tratadas.

Fuera de alcance: PRO-10 por provincia (las defunciones por provincia solo llegan a 2041, y haría falta la proporción que vive sola en cada provincia), el efecto en el precio y quién compra la vivienda heredada.

### 7.6 Observación para T08b (cálculo provisional, verificado en T08b)

Cálculo propio del 2026-10-14 con `data/processed/` (Y01 y O03, ya tratadas). T08b lo repitió con el código (`src/models/relevo.py`, vista Provincias de PRO-11) el 2026-10-20: todas las cifras cuadran. La app las calcula con los datos de cada momento. Con la definición de cruce de T08b (7.5, pieza 4), en 4 provincias pasa ya en 2026: Cáceres, Palencia, Soria y Zamora.

- Aumento de hogares del año t = hogares a 1 de enero de t + 1 − hogares a 1 de enero de t (Y01).
- España: el aumento baja de 222.972 (2026) a 76.180 (2040). Queda por debajo de la media de viviendas terminadas de 2021–2025 (93.645 al año, O03) en 2038 (92.739). Cuadra con los tramos de 7.3.
- 52 territorios (50 provincias, Ceuta y Melilla):
  - Los hogares ya bajan en 2026 en Palencia y Zamora. Empiezan a bajar antes de 2041 en Jaén (2037), León (2038), Asturias (2039), Cáceres y Lugo (2040).
  - En 39, el aumento de hogares queda por debajo de la construcción reciente antes de 2041. Ejemplos: Málaga en 2035, Madrid y Barcelona en 2036, e Illes Balears en 2038.
  - En 13 no pasa antes de 2041: Alicante, Almería, Castellón, Girona, Granada, Huelva, Las Palmas, Lleida, Murcia, Santa Cruz de Tenerife, Tarragona, Toledo y Valencia.
  - Las Palmas y Santa Cruz de Tenerife: O03 no tiene 2024 (T05d), y la media usa cuatro años.
- Lectura: con la construcción reciente, la presión demográfica neta deja de crecer antes en el interior y el noroeste, y no antes de 2041 en buena parte del Mediterráneo y en Canarias. Por sí sola no dice nada del precio, y la brecha acumulada sigue ahí.

## 8. Páginas sin gráficos propios

### 8.1 Conclusiones (T09)

- De 5 a 7 conclusiones. Cada una tiene una frase, los gráficos que la apoyan (por su ID), el tipo de evidencia (dato, cruce o escenario) y sus límites.
- Las cifras salen del código, como en las demás páginas.
- Cada conclusión separa correlación de causa.
- T09 también rellena las cifras de la portada (POR-01 a POR-04) y el recorrido rápido (2.1).

Hecho en T09 (`src/charts/conclusiones.py`): siete conclusiones. La frase y las cifras se calculan con los datos y los mismos filtros que sus gráficos, y cada cifra queda anotada con el gráfico que la da: un test comprueba que su subtítulo, con los selectores por defecto, da la misma (`tests/test_conclusiones.py`). Tipos de evidencia: dato (cifras de un organismo oficial, a veces con un cálculo sencillo), cruce (cálculo propio que relaciona series de fuentes o temas distintos) y escenario (proyección del INE o supuesto propio; no es una previsión). Cada gráfico enlaza con su pestaña.

Desde T13f (revisión del 2026-11-09, X4), «Hasta 2041» da dos escenarios de construcción: el de PRO-03, con las viviendas terminadas al año de 2021–2025, y el de PRO-09 con sus valores por defecto, con las que saldrían de las viviendas visadas del último año completo. La frase de la conclusión sigue siendo la del primero, que lo dice («si se terminaran al año tantas viviendas como entonces»); las cifras del segundo van detrás, con la comparación entre los dos. El recorrido de 2.1 no cambia.

| Conclusión | Gráficos | Evidencia | Qué no prueba |
|---|---|---|---|
| El precio de compra | SIT-01, SIT-03, SIT-05 | Dato | Es la media de España, y el índice de Eurostat tiene otra base que el del INE (desde T16a, sin la frase de las tres medidas, que citaba SIT-02) |
| Comprar frente a la renta | SIT-13, CAU-17 | Dato y cruce | Por qué cambia el precio; el esfuerzo cambia con el tipo de interés; el año de partida cambia la comparación (desde 2007, el primer año del IPV), y los hogares de la EPA cambian de base en 2021 |
| El alquiler | SIT-14, SIT-15, SIT-08, SIT-09 | Dato | Son encuestas, y el índice de los contratos nuevos es experimental y anual |
| Los jóvenes | SIT-17, SIT-19, SIT-20 | Dato | El efecto de la vivienda frente al del empleo, los salarios o los estudios |
| Hogares y viviendas | CAU-01, CAU-02, CAU-03, CAU-04 | Cruce | La brecha no son viviendas que faltan (regla 13: el Banco de España la llama déficit), y una correlación entre provincias no es una causa |
| El crédito | CAU-15, CAU-16, CAU-14, SIT-01 | Dato y cruce | Qué mueve el precio; el tipo de interés y el importe también cuentan |
| Hasta 2041 | PRO-02, PRO-03, PRO-04, PRO-09, CAU-02 | Escenario | Son escenarios, no previsiones, y la brecha de partida supone que no había brecha en 2021; en el escenario de los visados, el paso de vivienda visada a terminada y el retardo son supuestos propios |

### 8.2 Fuentes y método (T10)

- Tabla generada desde los metadatos de T05: ID, serie, organismo, tabla o fichero, periodo, último dato, fecha de consulta y licencia.
- Método de cada cálculo propio: precios reales, viviendas terminadas totales (O03), brecha, cruce provincial, m² por año de renta, esfuerzo del alquiler, renta por hogar, viviendas por hogar y escenarios.
- La regla de fuentes oficiales y la lista de fuentes excluidas.

## 9. Series que usa el plan

Series de los gráficos MVP (T05 las carga primero), 44:
A01, A04, A05, D01, D02, D03, D04, D05, D06, D07, F01, F02, F03, F04, F05, F06, G01, G02, O01, O02, O03, O05, O06, O07, O08, P01, P02, P03, P05, P09, R01, R02, R03, R04, R05, R06, R08, R09, R11, R12, R14, Y01, Y02, Y03.

Series que solo usan gráficos extra, 20:
A02, A03, A06, D08, D09, F07, F08, F09, F10, O04, O09, O10, O11, P04, P06, P07, R07, R10, R13, Y06.

Series del catálogo que el plan no usa, 5:
- P08, A07, Y04 e Y05: excluidas (fuente no oficial).
- A08: tratada en T05c (contraste 6 explicado en parte, `DATASETS.md`); ningún gráfico la usa.

Todas las series de prioridad "núcleo" están en algún gráfico MVP. La prioridad del catálogo sigue este plan: `núcleo` si un gráfico MVP usa la serie y `opcional` si solo la usan gráficos extra. Un test lo comprueba.

## 10. Dependencias y riesgos para T04–T10

### 10.1 Series parciales en gráficos MVP

T05 confirma primero estas series. Sin ellas, los gráficos MVP no se publican, o llevan el aviso de la regla 7. F02, O02, O03 y O05 salieron de la tabla en T05d (2026-10-13), y A04 y G02 en T05e (2026-10-13): el flujo las trata y sus controles cuadran. R14, que entró con T03e (2026-10-26), salió en T05i (2026-10-26): T05h la registró y T05i la trató y la verificó. Hoy no queda ninguna.

| Serie | Gráficos MVP | Qué falta | Tareas |
|---|---|---|---|

### 10.2 Otros riesgos

- **Total nacional de P03**: el valor tasado es una media en €/m². No vale sumar provincias ni hacer la media simple. Usa el total nacional del MIVAU (fichero 35101000) o el alias SI_1_5.4 del Banco de España, que publica el dato del MIVAU.
- **Total nacional de O01**: es un número de viviendas. Sí vale sumar las provincias.
- **F02, F03, O03 y O05**: T05d los trata en el flujo desde el Boletín online (MIVAU) y el MITMS. El MIVAU revisa el último trimestre (F02 y O02 en el 1T 2026). F02 y F03 marcan el dato provisional (`bandera` = p) y el pie lo dice; O02, O03, P03 y P04 no lo marcan, y su pie dice que el último periodo puede cambiar (`LAST_PERIOD_MAY_CHANGE` en `src/data/loaders.py`, desde T06a). El Boletín 57 queda como contraste.
- **Resueltos en T05**: SIT-14 (la tabla 9994 mide hogares, T05b), SIT-01 (IPC por comunidad: tabla 76136, en P09, T05b) y la descarga (GitHub Actions descarga y trata los datos, T05a).
- **Licencias sin leer** (OCDE y Boletín online): T10 las confirma antes de publicar. El aviso legal del CGPJ no tiene texto (2026-10-13): la app cita la fuente con su enlace. G02 son las Líneas límite del IGN, con licencia CC BY 4.0 (leída en T05e): el pie de cada mapa lleva la atribución (`DATASETS.md`, sección 6). El aviso legal del Banco de España (leído en T05c) permite el uso privado con cita: T10 confirma que una app pública cabe en él.
- **R01 y A08**: T05c leyó la nota metodológica del Banco de España. El precio por m² usa el índice de Tinsa (tasadora privada) en 2005 y 2006; el usuario decidió mantener las dos series, y el pie de POR-02 y SIT-13 y la página "Fuentes y método" lo explican.
- **P05 y F03 (a)**: la ERI de Registradores solo publica informes en PDF. T05e transcribió la tabla del IPVVR (2015T1–2026T2) y el % de compras de extranjeros (2020T2–2026T2, sin el 1T 2022) en `data/transcritas/`, con informe y página (y, en F03 (a), la frase del informe). Cada trimestre nuevo se añade a mano (`data/transcritas/LEEME.md`); el tratamiento avisa si pasan más de 300 días desde el inicio del último trimestre.
- **F03 (b)**: T05d lee el fichero 340101d0 del MIVAU: residentes y no residentes, cada uno en españoles y extranjeros, desde el 1T 2007, por provincia.
- **Series de 5.5 (T05f, 2026-10-14)**: D07, R09, R10, R11, R12 y R13 están en `data/processed/`, con todos sus controles ok. Las personas en alojamientos (R11), la cifra de 2012 de las personas sin hogar (R12) y la serie de plazas de 2006 a 2022 (R13) salen de notas de prensa del INE: están en `data/transcritas/`, con su cita y su página (la nota de 2024 de R13 es una página web, sin páginas). La ECAPSH es bienal: cada edición se añade a mano (`data/transcritas/LEEME.md`), y R13 da un aviso en `INDEX.md` cuando su último periodo empezó hace más de 1.400 días. Detalle para T06c: `docs/HALLAZGOS-T05.md`.
- **Series de 7.5 (T03d, 2026-10-14; T05g, 2026-10-16)**: D08, D09, F10 e Y06 están en `data/processed/`, verificadas y con todos sus controles ok, e Y02 da España por edad simple. D08 sale de una muestra del 10 % de los hogares del Censo 2021 (contraste 13 del catálogo): T08b toma de ella proporciones, no niveles. Detalle para T08b (etiquetas, cifras de partida y prueba de 2021): `docs/HALLAZGOS-T05.md`. La vista Provincias de PRO-11 solo usa Y01 y O03. T08b (2026-10-20) hizo PRO-10 y PRO-11 con ellas; la trampa de la generación más antigua de Y06 se resuelve con la estimación de 7.5 (pieza 1).
- **R14 (T03e, 2026-10-26; resuelto en T05i, 2026-10-26)**: la metodología del Catastro no decía si las columnas "hasta 5, 10, 25 y 100" son acumuladas (si lo fueran, cada tramo sería una resta) ni si un titular con viviendas en varios municipios cuenta una vez en el total de España. T05h lo vio en copias de los ficheros y T05i lo confirmó con los que bajó `datos.yml` (idénticos, con el sha256 del manifiesto); el tratamiento lo comprueba en cada ejecución (`src/data/catastro.py`; `HALLAZGOS-T05.md`). Los intervalos no son acumulados: en cada fila suman el total, y las viviendas por titular de cada tramo caen dentro de él; la metodología de sujetos pasivos e inmuebles los llama "de 2 a 5", "de 6 a 10"… (p. 2). Cada ámbito cuenta a un titular una vez dentro de su territorio: las viviendas de comunidades y provincias suman las de España, pero los titulares no (en 2026 las comunidades suman 1.002.775 más). España sale, pues, del fichero de España y cada comunidad del suyo, nunca de sumar provincias. El tramo también cambia con el ámbito (quien tiene una vivienda en Madrid y otra en Toledo está en "1" en cada provincia y en "2 a 5" en España): T06d lo dice en los avisos de SIT-24 cuando se elige una comunidad o una provincia, y no compara su reparto por tramos con el de España. Hay ficheros de 2024, 2025 y 2026. El titular es el sujeto pasivo del IBI, y la metodología no separa la vivienda principal. R14 llega a `data/processed/` cuando el usuario fusiona el PR de T05i y corre `datos.yml`. Antes de publicar SIT-25, T06d confirma el texto en vigor del artículo 3 k de la Ley 12/2023: en octubre de 2026 lo cambiaron dos reales decretos-leyes (el 26/2026, que el Congreso derogó, y el 29/2026), que mantienen el umbral de más de diez viviendas.

## 11. Correspondencia con el código

Guía para T04–T08. T04 puede ajustar los nombres y anotar el cambio en `docs/DECISIONS.md`.

- `src/data/`: una función de carga por serie (`load_p01()`, `load_d01()`...) con `st.cache_data`, y los metadatos de cada serie (fuente, tabla, último periodo y fecha de consulta).
- `src/data/`: un módulo de cálculos propios: O03, precios reales, brecha, cruce provincial, m² por año de renta, esfuerzo del alquiler, renta por hogar y viviendas por hogar. Desde T06a, los cálculos del tratamiento están en `calculos.py` y los de las páginas en `indicadores.py`.
- `src/models/`: los escenarios de PRO-03, PRO-04 y PRO-08 (`escenarios.py`, T08; los de PRO-08 se quedan, con sus tests, tras retirar el gráfico en T16c) y los visados de PRO-09 (T08c), y el relevo generacional de 7.5 (PRO-10 y PRO-11, `relevo.py`, T08b), que usa la brecha de `escenarios.py`.
- `src/charts/`: una función por gráfico, con el ID en el nombre (`sit_01()`, `cau_02()`). Devuelve un `Chart` (`src/charts/estilo.py`, desde T06a): las figuras de Plotly, el subtítulo con la respuesta, la tabla de datos con su formato, el pie y los avisos. Desde T06b, cada sección tiene su módulo (`situacion.py` para precio y compraventas, `alquiler.py`, `acceso.py`, desde T06c, `consecuencias.py`, desde T07a, `demanda_oferta.py` y `demanda.py`, desde T07b, `oferta.py`, y, desde T07c, `financiacion.py` y `precio_renta.py` para la página Causas; desde T08, `hogares_brecha.py` (con PRO-09 desde T08c), `demografia.py` y `accesibilidad.py` (borrado en T16c, al retirar PRO-08) para la página Proyecciones, y, desde T08b, `relevo_generacional.py`) y las piezas comunes (periodos, textos, tablas, figura de líneas, mapa, ranking, desde T06c, barras horizontales y marcas de Eurostat, desde T07a, la figura con paneles, desde T07b, las notas de O03 y del cambio de base de la EPA y, desde T07c, el rango de un eje de fechas y la bajada de hogares de la EPA en ese cambio) están en `comun.py`. El mapa por clases de PRO-11 (`class_map`, T08b) está en `estilo.py`, junto al de escala continua (`choropleth`).
- Desde T09, `src/charts/portada.py` (POR-01 a POR-04 y el recorrido de 2.1) y `src/charts/conclusiones.py` (8.1). En `src/ui.py`, `CHART_TABS` da la página y la pestaña de cada gráfico que enlazan la portada y las conclusiones, y `chart_link()` abre la página en esa pestaña (`?seccion=`). Desde T13g el enlace lleva también el gráfico (`&grafico=sit-09`) y `scroll_to_chart()` baja hasta él, una vez por visita.
- 5.6 (T06d; un solo gráfico desde T16d, y tres desde T17a): `src/charts/propiedad.py` (`sit_24()`, con los grupos de `indicadores.OWNER_GROUPS` y `owner_groups()`; `sit_25()` salió en T16d; `sit_26()` y `sit_27()`, desde T17a, con `holder_share_by_place()`) y la pestaña "Propiedad" de `views/situacion.py`; R14 se carga con `load_r14()` (T05i), y los cálculos están en `src/data/indicadores.py` (`r14_cells`, `holdings_by_bracket`, `holdings_by_type`, `large_holders` y `holders_over_spain`). Tests: `tests/test_propiedad.py`, con cifras de control de `tests/oraculo.py`.
- `views/` (antes `pages/`): un fichero por página. La página solo llama a funciones de `src/charts/`.
- Tests: cada cálculo propio tiene un test con datos de ejemplo y un valor de control. Ejemplo: la brecha 2021–2025 da 754.613 con los valores del catálogo.
