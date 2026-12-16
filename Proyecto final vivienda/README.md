# ¿Por qué cuesta tanto comprar una vivienda en España?

**Proyecto final · Data Analytics | IT Academy · Barcelona Activa**

Comprar una vivienda en España cuesta hoy 8,4 años de la renta bruta del hogar mediano, frente a 6,7 hace una década, y los jóvenes se independizan casi cuatro años más tarde que la media europea. Pero ¿qué dicen los datos oficiales sobre por qué ocurre y sobre lo que puede pasar en los próximos años?

Este proyecto cruza 65 series de 10 organismos oficiales para describir la situación del mercado, contrastar dos hipótesis sobre por qué se ha encarecido el acceso a la vivienda y proyectar un escenario hasta 2041. El resultado es un informe en formato de artículo, una presentación interactiva y una aplicación web en Streamlit que se actualiza de forma automática.

**[Ver la presentación del proyecto](https://kirilenko47.github.io/ITACADEMY/Proyecto%20final%20vivienda/Proyecto_Final_Vivienda_presentacion.html)**

## 🏠 App: Vivienda en España

Como pieza central he desarrollado una aplicación interactiva con 52 gráficos y siete conclusiones calculadas con los datos. Cada gráfico responde a una pregunta, da la respuesta en una frase con sus cifras e indica su fuente, su tabla y la fecha de consulta.

**[Abrir la app](https://vivienda-espana.streamlit.app/)**

También funciona en local y sin red (ver [Cómo ejecutarlo](#cómo-ejecutarlo)).

## Objetivos de la investigación

- Medir cuánto se ha encarecido la vivienda frente a la renta de los hogares, en compra y en alquiler.
- Comprobar si el precio ha subido más en las provincias donde se formaron más hogares que viviendas terminadas.
- Separar cuánto del aumento del esfuerzo para pagar una hipoteca se debe al precio, a la renta y a la financiación (tipos de interés, plazo y parte financiada).
- Proyectar hasta 2041 la diferencia entre hogares y viviendas con la proyección de hogares del INE, como escenario y no como previsión.
- Construir una herramienta que cualquiera pueda consultar y que se actualice sola cuando las fuentes publiquen datos nuevos.

## Hipótesis y resultados

| | Hipótesis | Prueba | Veredicto | Cifras clave |
|---|---|---|---|---|
| H1 · Brecha y precio | Donde se formaron más hogares que viviendas terminadas (2021–2025), el valor tasado subió más | Correlación en 50 territorios (48 provincias, Ceuta y Melilla); nula r = 0, se rechaza si p < 0,05 | Se confirma en parte | r = 0,45 (IC 95 % [0,19; 0,64]; p = 0,001). Sale de los hogares nuevos: r = 0,59, y las viviendas terminadas también van con el precio (r = 0,40). Asociación, no causa |
| H2 · Esfuerzo | Desde 2021, el esfuerzo para comprar sube sobre todo por el precio, más que por la financiación (tipo de interés, plazo y parte financiada) | Reparto exacto del esfuerzo hipotecario del Banco de España en precio, renta y financiación; se confirma si el precio aporta más que la financiación | Se confirma en parte | Del 29,2 % al 38,0 % de la renta (4T 2021–2T 2026): precio +13,0 puntos, financiación +4,1. Hasta el 4T 2023 pesó más la financiación, por la subida de tipos (+8,4 frente a +3,1); desde entonces, el precio (+11,0; la financiación resta 4,9) |

**Punto de partida** (no son hipótesis): desde 2015 el precio sube un 79,9 % y la renta por hogar, un 42,3 %; en 2021–2025 se formaron 754.237 hogares más que viviendas terminadas (el Banco de España calcula unos 750.000).

**Escenario 2041** (sin veredicto): con 139.016 visados al año, la brecha sigue en 968.037 en 2041; cerrarla pediría 217.400 visados al año.

Cifras con los datos de la última consulta de las fuentes, el 14 de diciembre de 2026. El cuaderno [`Analisis/hipotesis_H1_H2.ipynb`](Analisis/hipotesis_H1_H2.ipynb) las calcula paso a paso, con las comprobaciones de robustez.

## Principales hallazgos

- **Precio y renta:** desde 2015 el precio de la vivienda crece mucho más que la renta de los hogares. El precio supera su máximo de 2007, pero no si se descuenta la inflación.
- **Demanda y oferta:** el precio subió más donde más hogares se formaron, y donde más se construyó también subió: es compatible con una oferta que va detrás de la demanda.
- **Esfuerzo:** la financiación, por la subida de tipos, explica el salto del esfuerzo de 2022–2023; desde finales de 2023 lo sube sobre todo el precio, y en 2026 los tipos vuelven a subir.
- **Crédito:** a diferencia de 2007, el crédito no parece el motor: el crédito a los hogares para comprar vivienda equivale al 30,1 % del PIB en el 3T 2026, frente al 63,3 % del 2T 2010.
- **Futuro:** al ritmo actual de visados, la brecha entre hogares y viviendas seguiría abierta en 2041.

El trabajo es observacional: las relaciones entre series son asociaciones, no pruebas de causa, y el reparto del esfuerzo es contable. Cada conclusión de la app dice qué tipo de evidencia la apoya y qué no prueba.

## Datos y metodología

Solo estadística oficial: INE, Banco de España, ministerios de Vivienda y de Transportes, Catastro, Consejo General del Poder Judicial, Instituto Geográfico Nacional, Colegio de Registradores, Eurostat y OCDE.

Un flujo de GitHub Actions descarga cada fuente, la trata, comprueba 316 cifras de control y solo publica los datos nuevos si pasa la batería completa de tests. Si una fuente cambia de formato o falla, se conservan los últimos datos buenos y el flujo avisa.

**Herramientas y técnicas utilizadas:**

- Python, pandas y NumPy.
- Streamlit y Plotly para la app.
- pytest: más de 1.300 tests, con cifras de control calculadas aparte.
- GitHub Actions para la descarga, el tratamiento y los tests automáticos.
- Estadística descriptiva; correlación de Pearson con intervalo de confianza (transformación de Fisher) y p-valor por permutaciones; Spearman y comprobaciones de robustez; reparto exacto del esfuerzo hipotecario (media logarítmica, LMDI); escenarios de proyección.
- Power BI, con un modelo en estrella.
- HTML y JavaScript para la presentación interactiva.

## Contenido del repositorio

| Recurso | Descripción |
|---|---|
| [`Informe_proyecto_final.pdf`](Informe_proyecto_final.pdf) | Artículo de investigación (4 páginas): introducción, método, resultados, discusión y conclusión |
| [`Proyecto_Final_Vivienda_presentacion.html`](Proyecto_Final_Vivienda_presentacion.html) | Presentación interactiva de la defensa; funciona sin internet |
| [`Proyecto_Final_Vivienda_presentacion.pdf`](Proyecto_Final_Vivienda_presentacion.pdf) | La misma presentación en PDF, una página por diapositiva |
| [`App/`](App/) | La aplicación de Streamlit: código, datos tratados, tests y documentación de fuentes y método ([`App/README.md`](App/README.md)) |
| [`Analisis/`](Analisis/) | El cuaderno de las dos hipótesis (`hipotesis_H1_H2.ipynb`) y los scripts de las relaciones que salen en la presentación |
| [`Power Bi/`](Power%20Bi/) | Informe de Power BI con los gráficos de la presentación |
| [`Modelo_estrella_Power_BI/`](Modelo_estrella_Power_BI/) | Modelo en estrella (una tabla de hechos y cuatro dimensiones) en Parquet y proyecto de Power BI |

Dentro de `App/docs/` están el catálogo de series y sus licencias (`DATASETS.md`), las fuentes (`fuentes.md`), el plan de la app con la definición de cada cálculo (`PLAN-APP.md`) y las decisiones fechadas (`DECISIONS.md`).

## Cómo ejecutarlo

Hace falta Python 3.12. Los datos tratados ya están en `App/data/processed/`, así que no hace falta red.

```bash
cd App
pip install -r requirements.txt        # la app
streamlit run app.py
pip install -r requirements-dev.txt    # el tratamiento y los tests
python -m pytest -q
```

Para el cuaderno: `pip install notebook` y, desde `Analisis/`, `jupyter notebook hipotesis_H1_H2.ipynb`.

## Cómo se hizo

El código, los tests y los textos se escribieron con la ayuda de Claude (Anthropic), un asistente de inteligencia artificial, bajo mi dirección: fijé las preguntas, las fuentes admitidas y cada decisión de método, y revisé y aprobé los cambios. El reparto detallado está en [`App/README.md`](App/README.md#cómo-se-hizo-y-quién-hizo-qué).

## Licencias

El código tiene licencia MIT ([`App/LICENSE`](App/LICENSE)). Los datos mantienen las condiciones de cada organismo; el detalle está en [`App/README.md`](App/README.md#licencias). Este proyecto no está respaldado por ninguno de estos organismos.

---

**Xavier Palet Bustillo**
Proyecto final de especialización en Data Analytics · IT Academy · 2026

