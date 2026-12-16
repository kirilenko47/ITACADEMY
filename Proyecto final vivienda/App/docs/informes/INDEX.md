# Índice de informes (resultado de T01)

Lee esta tabla en lugar de abrir los informes. Cada informe oficial tiene una nota con cifras y páginas en `docs/informes/notas/`. Las notas de los tres informes privados (CaixaBank Research y Observatorio del Ciclo) salieron del repositorio el 2026-10-21, antes de hacerlo público: están en los ficheros del Project de Claude, carpeta `informes-privados/` (`docs/DECISIONS.md`).

| Informe | Organismo | Fecha | Qué aporta | Nota |
|---|---|---|---|---|
| Boletín 57 del Observatorio de Vivienda y Suelo (67 págs.) | MIVAU | jul 2026 (datos 1T 2026) | Tablas trimestrales 2018-2026: precios, transacciones, construcción, alquiler, hipotecas, accesibilidad. Es la fuente principal de datos. | `ObservatoriodeviviendaysueloBoletnnm57primertrimestre2026.md` |
| Nota Breve "Precio de la vivienda" (4 págs.) | CaixaBank Research | 17/09/2026 (datos 2T 2026) | Dato más reciente de precio (2T 2026), compras de extranjeros, hipotecas, municipios | Fuera del repositorio: `informes-privados/2026_09_17_nb_espana_pvm_2t2026.md` |
| Déficit de vivienda, Informe Sectorial 1S 2026 (9 págs.) | CaixaBank Research | 1S 2026 | Déficit de vivienda por provincia, visados frente a déficit, escenarios a 2037 | Fuera del repositorio: `informes-privados/is-immo-2026-1s-es_deficit-vivienda.md` |
| Proyección de hogares 2026-2041 (5 págs.) | INE | 17/06/2026 | Hogares futuros por tamaño y comunidad: base de las proyecciones de demanda | `PROH20262041.md` |
| Informe Anual 2025, capítulo 2 vivienda | Banco de España | 18/06/2026 | Diagnóstico de acceso y oferta, crédito hipotecario, parque de viviendas | `InfAnual_2025.md` |
| Presentación del Informe Anual 2025 (69 diapositivas) | Banco de España | 18/06/2026 | Resumen visual del capítulo de vivienda: precios, alquiler, esfuerzo, oferta | `IIPP-2026-06-18-lopez-salido-es-or.md` |
| Observatorio del Ciclo, "Ciclo económico y precio de la vivienda" (22 págs.) | Boscá, Doménech et al. (aviso legal de BBVA Research) | 16/04/2026 | Causas del precio relativo: capital residencial, demanda, crédito; comparación con UE8 | Fuera del repositorio: `informes-privados/Observatorio_Ciclo_Abr2026_WB.md` |
| Nota metodológica de la tabla 1.5 de la Síntesis de indicadores (12 págs., leída en la web) | Banco de España | sin fecha (leída el 2026-10-13) | Cómo se elaboran R01, A08 y la relación préstamo-valor (F08): insumos del precio por m² (Fomento, Tecnigrama, Tinsa, IPV), alquiler de A08, plazo y superficie. Al final, pasajes de otras fuentes leídas en T05c | `bde-s15-nota-metodologica.md` |

## Cómo encaja cada informe en las 3 páginas de la app

Actualizado el 2026-10-12 (regla de fuentes oficiales, `docs/DATASETS.md`, sección 1). Solo los informes oficiales aportan cifras a la app. El plan de páginas está en `docs/PLAN-APP.md`.

- **Situación:** Boletín 57 del MIVAU (series) y el Informe Anual y su presentación, del Banco de España (precios reales, regional).
- **Causas:** Informe Anual del Banco de España, cap. 2 (déficit, uso residencial del parque, restricciones de oferta, crédito).
- **Proyecciones:** Proyección de hogares 2026-2041 del INE.
- **Sin uso en la app** (fuente no oficial): Nota Breve y "Déficit de vivienda" de CaixaBank Research, y Observatorio del Ciclo.

## Contrastes entre fuentes (para T02: decidir cuál usar y mostrar la diferencia)

Desde el 2026-10-12, las cifras de CaixaBank de esta tabla no entran en la app (fuente no oficial). Registradores sí es fuente oficial (decisión del usuario). La fuente elegida de cada tema está en `docs/DATASETS.md`, sección 4.

| Tema | Fuente A | Fuente B | Observación |
|---|---|---|---|
| Viviendas terminadas 2025 | Banco de España: 92.000 (-9%) | CaixaBank: 99,2 mil (incluye estimación del 4T 2025) | Distinta base y estimación |
| Déficit acumulado 2021-2025 | Banco de España: ~750.000 | CaixaBank: al menos 734.000 | Método y fecha de corte distintos |
| Precio, 2T 2026, interanual | MIVAU valor de tasación: 12,5% | INE (precios de transacción): 12,2%; Registradores (ventas repetidas): 16,8% | Tres indicadores distintos; mostrar los tres |
| Precio, 1T 2026, interanual | MIVAU: 13,9% (2.316 €/m²) | CaixaBank cita lo mismo | Coinciden |
| Crecimiento de hogares | CaixaBank: 1,207 millones desde 2021 | Banco de España: 240.000/año (media 245.000 en 2021-24) | Coherentes: unos 1,2 millones |
| Compras de extranjeros | Registradores, citado por el Boletín 57: 13,9% (1T 2026) | CaixaBank, con datos de Registradores: 14,2% (12 meses hasta 2T 2026) | Misma fuente, distinto periodo. En el mismo trimestre (1T 2026), la serie notarial del MIVAU da 16,5% (provisional). Corregido en T02 |

T02 fijó la fuente de cada contraste: ver `docs/DATASETS.md`, sección 4.

## Hallazgos para T02 (catálogo de datasets)

- El Boletín 57 trae unas 40 tablas trimestrales en texto extraíble. Se pueden cargar con un script (con comprobación cruzada de 2-3 cifras por tabla). Alternativa: las series originales del INE, el Banco de España y el MIVAU.
- Los informes de CaixaBank y la presentación del Banco de España tienen gráficos sin tabla de datos. Para usar sus series, hay que ir a la fuente original (MIVAU, INE, Registradores, Notariado).
- El número de tabla de INEBase de la Proyección de hogares no figura en el PDF: hay que localizarlo en ine.es. Resuelto en T02: es la tabla 54562.
- Posibles huecos (sin verificar del todo, porque no se leyeron todas las secciones): alquiler por municipio (el SERPAVI del MIVAU lo tiene; la presentación del Banco de España da el esfuerzo de alquiler por provincia) y salarios por comunidad.
