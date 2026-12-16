# Vivienda en España — app en Streamlit

[English summary](#in-english)

Pieza de portfolio de datos: qué pasa con el mercado de la vivienda en España, por qué y qué puede pasar hasta 2041 (el relevo generacional llega a 2076).
Todos los datos son oficiales (INE, Banco de España, Ministerio de Vivienda y Agenda Urbana, Ministerio de Transportes y
Movilidad Sostenible, Dirección General del Catastro del Ministerio de Hacienda, CGPJ, IGN, Eurostat, OCDE y, como
corporación de derecho público, el Colegio de Registradores).
Interfaz en español. Cada gráfico dice qué muestra, de qué tabla sale y cuándo se consultó; las series del INE y de los
ministerios de Vivienda y de Transportes dicen además cuándo se actualizaron.

![SIT-01: el precio de la vivienda en España, nominal y descontada la inflación, de 2007 al 2T 2026](docs/capturas/sit-01.png)

Así es cada gráfico de la app: una pregunta, la respuesta en una frase con sus cifras, los avisos para leerlo y la fuente, con la tabla y la fecha de consulta.

**App en vivo:** [vivienda-espana.streamlit.app](https://vivienda-espana.streamlit.app/), en Streamlit Community Cloud. También se puede [ejecutar en local](#ejecutar-en-local) con tres órdenes y sin red.

## Qué dicen los datos

La página Conclusiones calcula siete conclusiones con los datos. Son estas, cada una con su cifra principal y los gráficos de los que sale. Las cifras son las de los datos consultados el 14 de diciembre de 2026; la app muestra siempre las del último tratamiento.

1. **El precio de compra supera su máximo de 2007–2013, pero no si se descuenta la inflación.** En el 3T 2026 está un 35,2 % por encima de aquel máximo (3T 2007) y, descontada la inflación, un 9,4 % por debajo. En el último año sube un 11,9 %. (SIT-01)
2. **Desde 2015, el precio de la vivienda ha subido más que la renta, y comprar cuesta más años de renta que hace un año, aunque menos que en el máximo de 2007–2013.** Una vivienda cuesta 8,4 años de la renta bruta del hogar mediano; un año antes, 7,5, y en el 3T 2007, 9,5. Entre 2015 y 2025 el precio subió un 79,9 % y la renta disponible bruta por hogar, un 42,3 %. (SIT-13 y CAU-17)
3. **El alquiler a precio de mercado ha ganado peso entre los hogares de España desde 2004, y entre sus inquilinos dedicar más del 40 % de la renta a la vivienda es más frecuente que en la UE.** En 2025 vive de alquiler a precio de mercado el 16,7 % de los hogares, frente al 10,0 % en 2004. Entre las personas que viven así, el 26,8 % está en hogares que dedican a la vivienda más del 40 % de su renta disponible; en la UE, el 18,5 %. (SIT-14 y SIT-15)
4. **Los jóvenes de España dejan el hogar de sus padres 3,9 años más tarde que en la UE.** En 2025 se van a los 30,2 años de media; en la UE, a los 26,3. (SIT-17)
5. **Desde 2021 se forman más hogares de los que se terminan viviendas, y el valor tasado tiende a subir más en las provincias donde la brecha es mayor.** En 2025 los hogares aumentaron en 240.932 y se terminaron 93.650 viviendas. Del 1 de enero de 2021 al 1 de enero de 2026 la brecha suma 754.237; el Banco de España calcula unas 750.000 para 2021–2025. La correlación entre provincias es moderada (0,45) y no prueba que la brecha haga subir el precio. (CAU-01, CAU-02 y CAU-03)
6. **La subida del precio coincide con menos crédito que en sus máximos de 2006–2010: se inscriben menos hipotecas, hay menos por cada compraventa y la deuda para vivienda pesa menos frente al PIB.** En los 12 meses hasta septiembre de 2026 se inscribieron 515.702 hipotecas sobre viviendas, un 61,9 % menos que en los 12 meses hasta agosto de 2006, el máximo. (CAU-15)
7. **Aunque el INE proyecta menos hogares nuevos que en 2021–2025, si se terminaran al año tantas viviendas como entonces, la brecha crecería hasta 2038 y seguiría abierta en 2041.** Pasaría de 754.237 a 1.533.616. Con las viviendas que saldrían de los visados de 2025 quedaría en 968.037: menor, pero tampoco se cerraría. Son escenarios, no previsiones. (PRO-03 y PRO-09)

En la app, cada conclusión dice además qué tipo de evidencia la apoya (dato, cruce de series o escenario) y qué no prueba. La app no publica previsiones de precio.

## Qué hay

| Página | Pregunta | Contenido |
|---|---|---|
| Portada | ¿Qué pasa con la vivienda, en cuatro cifras? | Precio de compra, años de renta para comprar, alquiler y brecha entre hogares nuevos y viviendas terminadas |
| 1. Situación | ¿Cómo está hoy el mercado? | Precio de compra, compraventas, alquiler, acceso a la vivienda, consecuencias y propiedad, con las viviendas de las empresas por tramo y por provincia (SIT-01 a SIT-27) |
| 2. Causas | ¿Qué factores acompañan a la subida del precio? | Demanda, oferta, financiación y renta (CAU-01 a CAU-18) |
| 3. Proyecciones | ¿Qué puede pasar hasta 2041? | Hogares y brecha, demografía y relevo generacional, con escenarios propios y sin previsión de precios; el relevo generacional llega a 2076 (PRO-01 a PRO-11) |
| 4. Conclusiones | ¿Qué dicen los datos en conjunto? | Siete conclusiones calculadas con los datos |
| 5. Fuentes y método | ¿De dónde sale cada dato? | Regla de fuentes oficiales, tabla de las series con sus condiciones de uso y método de cada cálculo propio |

| Portada | 1. Situación | 2. Causas |
|:---:|:---:|:---:|
| ![Portada: cuatro cifras, cada una con su fuente](docs/capturas/portada.png) | ![Situación: pestañas y primer gráfico](docs/capturas/situacion.png) | ![Causas: pestañas y primer gráfico](docs/capturas/causas.png) |
| **3. Proyecciones** | **4. Conclusiones** | |
| ![Proyecciones: escenarios de hogares y brecha](docs/capturas/proyecciones.png) | ![Conclusiones: cada una con sus cifras y sus límites](docs/capturas/conclusiones.png) | |

## Cómo está hecha

```mermaid
flowchart TD
    fuentes["Fuentes oficiales<br/>10 organismos"]
    pdf["Cifras que solo<br/>salen en PDF<br/>data/transcritas/"]
    subgraph flujo["GitHub Actions: datos.yml"]
        direction LR
        descarga["Descarga y perfil<br/>de cada fichero"] --> trato["Tratamiento<br/>y controles"] --> suite["Suite completa con<br/>los datos nuevos"]
    end
    fuentes --> flujo
    pdf --> flujo
    flujo -- "si la suite pasa" --> processed["data/processed/<br/>en main"]
    flujo -. "si hay avisos" .-> issue["Issue «Avisos del<br/>flujo de datos»"]
    processed --> app["App de Streamlit"]
```

- `app.py` registra la navegación; `views/` tiene una página por tema.
- `src/data/` descarga, trata y carga las series; `src/charts/` tiene una función por gráfico; `src/models/` tiene las proyecciones (hogares, escenarios y relevo generacional).
- Los datos se descargan y tratan en GitHub Actions (`.github/workflows/datos.yml`): cada lunes y los días 3 y 18 de cada mes baja todas las fuentes, y con cada push a `main` que cambie la descarga o el tratamiento, solo lo que falta (también se lanza a mano). Cada ejecución vuelve a tratar los datos y sube a `main` su registro y, si la suite completa pasa, las tablas de `data/processed/`, con sus metadatos (`metadatos.json`).
- Las cifras que solo se publican en PDF o en notas de prensa (la Estadística Registral Inmobiliaria de Registradores y algunas notas del INE: censo, personas sin hogar y centros de alojamiento) se transcriben a mano en `data/transcritas/`, con el documento, la página y la frase de cada una.
- Si una serie se queda vieja o sin tratar, un control no cuadra o un paso falla, el flujo abre la issue «Avisos del flujo de datos», la pone al día y la cierra cuando ya no queda ningún aviso (`src/data/avisos.py`).
- Los tests no usan la red. Cada regla de datos y de redacción de los gráficos tiene su test.

El proyecto en cifras:

| Qué | Cuánto, a 12 de noviembre de 2026 |
|---|---|
| Series tratadas | 65, de 10 organismos. El catálogo estudió 69 y dejó fuera 4 porque su fuente no es oficial |
| Cifras de control | 316: valores leídos en los informes de los organismos o en los ficheros originales, con los que se compara cada serie tratada. Las 316 cuadran |
| Gráficos | 54 (25 de Situación, 18 de Causas y 11 de Proyecciones), más las cuatro cifras de la portada |
| Conclusiones | 7, calculadas con los datos |
| Tests | Más de 1.300, sin red, y una prueba de navegador en un móvil emulado |
| Código | Unas 23.000 líneas de Python en la app y unas 14.000 en los tests |
| Decisiones anotadas | Más de 450, cada una con su fecha (`docs/DECISIONS.md`) |

Documentación del proyecto: `docs/PLAN-APP.md` (qué se hace y por qué), `docs/DATASETS.md` (catálogo de series y licencias), `docs/DECISIONS.md` (decisiones) y `docs/HISTORIAL.md` (detalle de cada paso hecho).

## Cómo se hizo y quién hizo qué

El proyecto está hecho con Claude, el asistente de IA de Anthropic, que escribió el código. El reparto fue este, y se puede comprobar en `docs/DECISIONS.md` y en `docs/HISTORIAL.md`.

**El autor (`kirilenko47`)**

- Eligió las preguntas y el alcance, y fijó la regla de usar solo fuentes oficiales (2026-10-12). Decidió sus casos dudosos uno a uno: Registradores y Notariado cuentan; el Euríbor también, aunque lo calcule una entidad privada; un estudio que un ministerio encargó a una fundación, no.
- Pidió las partes que no estaban en el plan inicial: la vivienda nueva frente a la de segunda mano, el apartado de consecuencias, el relevo generacional, el panel de construcción y la propiedad por número de viviendas. También pidió los fondos de inversión, y decidió dejarlos fuera: ninguna fuente oficial los separa. Antes de presentar el proyecto pidió la propiedad en una tarta y un apartado más completo: desde T17, la pestaña «Propiedad» da las viviendas de las empresas por tramo y por provincia; un texto sobre los fondos entró y, a petición suya, salió el mismo día.
- Decidió el orden y el tamaño de los pasos.
- Aprobó, uno a uno, cada cambio de un test ya escrito.
- Encargó las revisiones del proyecto entero y decidió qué hacer con sus hallazgos.
- Fusionó los pull requests y desplegó la app.

**Claude**

- Escribió el código, el tratamiento de los datos, los textos de la app, los tests y la documentación, con unas reglas escritas que fijó el autor: solo fuentes oficiales, cada dato con su tabla y su fecha de consulta, y ningún test se cambia para que pase sin su aprobación.
- Revisó el trabajo desde otras sesiones, que no habían escrito el código: cada paso antes de cerrarlo y el proyecto entero seis veces, entre el 21 de octubre y el 9 de noviembre de 2026. Los hallazgos y lo que se hizo con ellos están en `docs/HISTORIAL.md`.

**GitHub Actions** descarga y trata los datos sin que nadie intervenga.

Esta carpeta es una copia, sin el historial, del repositorio de trabajo, que es privado. En su historial se ve así: a 12 de noviembre de 2026, de los 280 commits de `main`, 196 son de Claude, 59 del flujo de datos y 25 del autor (el inicial y las fusiones de los pull requests). Las notas internas de trabajo con Claude (reglas, plan por pasos y registro de cada sesión) no se copian aquí.

## Ejecutar en local

Hace falta Python 3.12 (el de los flujos de Actions). Los datos tratados ya están en `data/processed/`: la app no necesita red.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # solo la app
streamlit run app.py
pip install -r requirements-dev.txt   # la descarga, el tratamiento y los tests
python -m pytest -q
```

`requirements.txt` fija las versiones con las que pasan los tests, y Dependabot propone las nuevas una vez al mes, en un PR por grupo (`.github/dependabot.yml`). El flujo `tests.yml` corre toda la suite en cada push a `main` y en cada PR, y `datos.yml` la corre con los datos recién tratados antes de subirlos: si falla, `data/processed/` se queda como estaba. El flujo `navegador.yml` abre la app en un móvil emulado, con un Chromium de verdad, cuando cambian las versiones o el código de la app: desliza un dedo sobre cada gráfico y comprueba que la página se desplaza (`tests_navegador/`, que `python -m pytest -q` no recoge; cómo lanzarla a mano, en la cabecera de su fichero). Los tests con datos comparan la app con cifras de control que `tests/oraculo.py` calcula con pandas desde los CSV, no con las cifras de un día.

## Desplegar en Streamlit Community Cloud

1. Entra en [share.streamlit.io](https://share.streamlit.io) con tu cuenta de GitHub y da acceso a este repositorio.
2. "Create app" → desplegar desde GitHub: este repositorio, rama `main`, fichero `Proyecto final vivienda/App/app.py`. Streamlit Community Cloud instala `requirements.txt` de esa carpeta.
3. En "Advanced settings", Python 3.12. No hacen falta secretos: la app lee `data/processed/` y no usa la red.
4. Para que la vea cualquiera: "Settings" → "Sharing" → "Who can view this app" → "This app is public and searchable" ([documentación de Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)). Antes, mira las condiciones de los datos (sección Licencias).

Los flujos de GitHub Actions están copiados en `.github/workflows/` (descarga de datos, tests y prueba en el móvil) para que se puedan leer, y porque algunos tests los comprueban. Aquí no se ejecutan, porque GitHub solo ejecuta los flujos de la raíz de un repositorio: funcionan en el repositorio de trabajo, que es privado. Por eso en esta carpeta los datos no se actualizan solos: son los de la fecha de la copia.

Si la app falla tras un cambio, reiníciala: "Manage app" (abajo a la derecha) → ⋮ → "Reboot app" ([documentación de Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/reboot-your-app)).

La app usa unos 240 MB de memoria al abrir la portada y llega a unos 350 MB al recorrer todas las páginas y pestañas (medido en local el 2026-11-02).

## Licencias

- **Código:** MIT (`LICENSE`).
- **Datos:** la licencia MIT no cubre los datos de `data/`: cada serie mantiene las condiciones de su organismo. INE, IGN y las fichas de datos abiertos del Ministerio de Vivienda y Agenda Urbana: CC BY 4.0. Eurostat y OCDE: reutilización permitida citando la fuente; en Eurostat, los datos de terceros y de países de fuera de la UE, la AELC y los candidatos (como el Reino Unido) solo para uso no comercial. Euríbor (F06): lo calcula el European Money Markets Institute (EMMI) y Eurostat lo difunde; sus datos solo se pueden usar con fines no comerciales (el uso comercial pide una licencia de EMMI), y Euribor® es marca registrada de EMMI. Banco de España y los ministerios de Vivienda y de Transportes: reutilización con cita de la fuente (y de la fecha de actualización en los ministerios), sin desnaturalizar los datos ni sugerir su apoyo. Catastro: su aviso legal permite reproducir sus contenidos citando expresamente su origen, sin nombrar una licencia ni el uso comercial; se cita con su enlace. CGPJ y Registradores no declaran licencia: se cita la cifra con su enlace. Este proyecto no está respaldado por ninguno de estos organismos. El detalle por serie está en la página "Fuentes y método" y en `docs/DATASETS.md`, sección 6.
- **Las capturas** de `docs/capturas/` muestran la app y sus datos con las mismas condiciones.

## In English

**Housing in Spain** is a data-portfolio project: a Streamlit app, with its interface in Spanish, about what is happening in the Spanish housing market, which factors go with the rise in prices and what may happen up to 2041.

- **Official data only.** 65 series from 10 public bodies: INE (the national statistics office), Banco de España, two ministries, the Cadastre, the General Council of the Judiciary, the National Geographic Institute, the Land Registrars, Eurostat and the OECD. A scheduled GitHub Actions workflow downloads and processes them, checks 316 control figures and publishes the new data only if the whole test suite passes with them.
- **52 charts and 7 conclusions.** Every chart states what it shows, the table it comes from and the date it was read. The conclusions are computed from the data, and each one gives its figures, its kind of evidence (data, a cross between series, or a scenario) and what it does not prove. The projections are scenarios: the app publishes no price forecast.
- **Tested.** More than 1,300 tests that need no network, and a browser test on an emulated phone.
- **Built with Claude.** The author chose the questions and the scope, set the official-sources rule, approved every change to an existing test, commissioned the reviews and merged every pull request. Claude, Anthropic's AI assistant, wrote the code, the data processing, the texts and the tests under written rules set by the author, and other Claude sessions reviewed the work.

What the data say, as read on 14 December 2026:

- Purchase prices are 35.2% above their 2007 peak, but 9.4% below it once inflation is discounted. They rose 11.9% in the last year.
- A home costs 8.4 years of the median household's gross income, up from 7.5 a year earlier; at the 2007 peak it was 9.5.
- 16.7% of households rent at market price, up from 10.0% in 2004. Of the people who rent at market price, 26.8% live in households that spend more than 40% of their disposable income on housing; in the EU, 18.5%.
- Young people leave their parents' home at 30.2 on average; in the EU, at 26.3.
- In 2025 the number of households grew by 240,932 and 93,650 homes were completed. Since 2021 the gap adds up to 754,237.
- 515,702 home mortgages were registered in the 12 months to September 2026, 61.9% fewer than at the 2006 peak: prices are rising with less credit than then.
- With the INE household projection and construction at its 2021–2025 pace, the gap would reach 1,533,616 by 2041; with the homes that 2025's building permits would yield, 968,037. It stays open in both scenarios.

To run it you need Python 3.12 and no network: `pip install -r requirements.txt` and `streamlit run app.py`.
