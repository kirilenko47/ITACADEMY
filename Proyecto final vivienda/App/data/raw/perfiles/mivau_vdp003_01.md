# Perfil de `mivau_vdp003_01`

- Fuente: MIVAU. Método: MIVAU-CSV. Series: F02.
- URL: https://cdn.mivau.gob.es/portal-web-mivau/Datos_MIVAU/CSV/VDP003_01.csv
- Nota del registro: Transacciones; el catálogo vio solo ceros en una parte del fichero
- Descarga: 2026-12-14T23:33:52Z. Bytes: 1662081. sha256: `2260f8086de6c1c2…`. Formato detectado: csv.
- Cabeceras HTTP: Content-Type `text/csv`; Last-Modified `Thu, 05 Nov 2026 08:07:23 GMT`.

Codificación: utf-8-sig. Separador: `;`. Números: punto decimal. Filas de datos: 26962. Columnas: 10.

Primeras líneas:

```text
COD_CCAA;NOM_CCAA;COD_PROV;NOM_PROV;TIPO_TRANSACCION;REGIMEN_VIVIENDA;ANIO;TRIMESTRE;NUM_TRANSACCIONES;IMPORTE_TRANSACCIONES_EUR
00;Nacional;00;Nacional;NUEVA;LIBRE;2010;1;0;186759,4
00;Nacional;00;Nacional;NUEVA;LIBRE;2023;4;0;267078
00;Nacional;00;Nacional;NUEVA;LIBRE;2008;2;0;190543,8
00;Nacional;00;Nacional;NUEVA;LIBRE;2016;2;0;173950,9
```

Columna del valor: **IMPORTE_TRANSACCIONES_EUR** (26962 filas con dato).

Columnas:

- **COD_CCAA**: 20 valores distintos, 0 vacíos.
  - Valores: 00 (180); 01 (4328); 02 (1623); 03 (541); 04 (541); 05 (1082); 06 (541); 07 (4869); 08 (2705); 09 (2164); 10 (1443); 11 (992); 12 (1804); 13 (451); 14 (451); 15 (451); 16 (1443); 17 (451); 18 (451); 19 (451)
- **NOM_CCAA**: 20 valores distintos, 0 vacíos.
  - Valores: Andalucía (4328); Aragón (1623); Asturias, Principado de (541); Balears, Illes (541); Canarias (1082); Cantabria (541); Castilla y León (4869); Castilla-La Mancha (2705); Cataluña (2164); Ceuta (451); Comunitat Valenciana (1443); Extremadura (992); Galicia (1804); Madrid, Comunidad de (451); Melilla (451); Murcia, Región de (451); Nacional (180); Navarra, Comunidad Foral de (451); País Vasco (1443); Rioja, La (451)
- **COD_PROV**: 53 valores distintos, 0 vacíos.
  - Numérica: mínimo 0, máximo 52, 180 ceros. Ejemplos distintos: 00, 04, 14, 11, 41
- **NOM_PROV**: 53 valores distintos, 0 vacíos.
  - Valores: Albacete (541); Alicante/Alacant (541); Almería (541); Araba/Álava (541); Asturias (541); Badajoz (541); Balears, Illes (541); Barcelona (541); Bizkaia (451); Burgos (541); Cantabria (541); Castellón/Castelló (451); Ceuta (451); Ciudad Real (541); Coruña, A (451); Cuenca (541); Cáceres (451); Cádiz (541); Córdoba (541); Gipuzkoa (451); Girona (541); Granada (541); Guadalajara (541); Huelva (541); Huesca (541); Jaén (541); León (541); Lleida (541); Lugo (451); Madrid (451); Melilla (451); Murcia (451); Málaga (541); Nacional (180); Navarra (451); Ourense (451); Palencia (541); Palmas, Las (541); Pontevedra (451); Rioja, La (451) … y 13 más
- **TIPO_TRANSACCION**: 2 valores distintos, 0 vacíos.
  - Valores: NUEVA (12832); SEGUNDA_MANO (14130)
- **REGIMEN_VIVIENDA**: 2 valores distintos, 0 vacíos.
  - Valores: LIBRE (17550); PROTEGIDA (9412)
- **ANIO**: 23 valores distintos, 0 vacíos.
  - Valores: 2004 (1196); 2005 (1196); 2006 (1196); 2007 (1196); 2008 (1196); 2009 (1196); 2010 (1196); 2011 (1196); 2012 (1196); 2013 (1196); 2014 (1196); 2015 (1196); 2016 (1196); 2017 (1196); 2018 (1196); 2019 (1196); 2020 (1196); 2021 (1196); 2022 (1196); 2023 (1196); 2024 (1196); 2025 (1196); 2026 (650)
- **TRIMESTRE**: 4 valores distintos, 0 vacíos.
  - Periodos: 1 … 4
  - Periodos con dato: 1 … 4
  - Lista: 1, 2, 3, 4
- **NUM_TRANSACCIONES**: 3186 valores distintos, 0 vacíos.
  - Numérica: mínimo 0, máximo 22301, 8613 ceros. Ejemplos distintos: 0, 2538, 149, 72, 70
- **IMPORTE_TRANSACCIONES_EUR**: 9503 valores distintos, 0 vacíos.
  - Numérica: mínimo 0, máximo 659254, 17429 ceros. Ejemplos distintos: 186759,4, 267078, 190543,8, 173950,9, 191446,5
