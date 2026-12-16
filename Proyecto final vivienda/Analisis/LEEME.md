# Análisis

Todo lo de esta carpeta lee los datos tratados de la app (`../App/data/processed/`) y no necesita red.

## El cuaderno de las hipótesis

`hipotesis_H1_H2.ipynb` reproduce los resultados del informe y de la presentación: el punto de partida (precio, renta y brecha entre hogares y viviendas), las dos hipótesis con su prueba y sus comprobaciones de robustez, y el escenario de 2041. Las cifras de contexto y la prueba de H1 salen de las mismas funciones que los gráficos de la app; el reparto del esfuerzo de H2 se calcula en el propio cuaderno, con la fórmula a la vista.

```bash
pip install -r ../App/requirements.txt notebook
jupyter notebook hipotesis_H1_H2.ipynb
```

## Relaciones (`relaciones/`)

Comprobaciones exploratorias que respaldan gráficos de la presentación. No forman parte de la app. Los scripts funcionan desde cualquier carpeta; por ejemplo, desde esta: `python relaciones/cau03_controles.py`.

| Script | Qué calcula |
|---|---|
| `cau03_controles.py` | CAU-03 con controles: brecha frente a la subida del valor tasado en 50 territorios (48 provincias, Ceuta y Melilla; faltan las dos canarias), con renta, población y otras variables. Deja `cau03_provincias.csv`, que lee el siguiente |
| `rel02_rel04_controles.py` | REL-02 (reparto del esfuerzo hipotecario), REL-03 (la brecha partida en hogares nuevos y viviendas terminadas) y REL-04 (Cataluña y zonas tensionadas) |
| `rel01_vivienda_social_ue.py` | REL-01: vivienda social de alquiler frente a la subida real del precio y del alquiler en países europeos (OCDE); deja `rel01_vivienda_social_ue.csv` |
| `rel05_municipios_alquiler_valor.py` | Municipios: índice de precios de alquiler (INE) frente al valor tasado (MIVAU), con un panel de efectos fijos |
| `comun.py` | Funciones de carga que comparten los scripts |

```bash
pip install -r ../App/requirements.txt statsmodels==0.15.0 linearmodels==7.1 scipy==1.18.1
```
