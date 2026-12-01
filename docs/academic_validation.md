# Validación académica A1–A6

Base funcional `9e65633`; implementación `aa930d4`. Linux Mint, Python 3.12.3, pytest 9.2.0. Evidencia externa: `Fight_Intelligence_Evidencias_A1_A6.zip` (73 archivos de texto; integridad ZIP comprobada). No se incorporan logs crudos al repositorio.

| Bloque | Commit | Evidencia principal | Resultado |
|---|---|---|---|
| A1 | 3180245 | A1/03_exportaciones.txt | 11,441 + 4,581 cambios; 2 metadatos |
| A2 | d00038e | A2/02_transformacion.txt | 11,441 × 107 y 4,581 × 21 |
| A3 | 598fdf7 | A3/05_contenido_bitacoras.txt | 10 y 6 reglas |
| A4 | fdc5f30 | A4/06_contenido_calidad.txt | 25 y 21 indicadores |
| A5 | aa930d4 | A5/08_equivalencia_archivos.txt | 3 copias idénticas |
| A6 | aa930d4 | A6/15_resumen_validacion.txt | 422 pruebas aprobadas |

## Calidad EXTRACTED → TRANSFORMED

| Dataset | Filas antes/después | Columnas antes/después | Faltantes antes/después | Completitud global antes/después | Completitud compartida antes/después |
|---|---:|---:|---:|---:|---:|
| MASTER | 11,441 / 11,441 | 94 / 107 | 24,852 / 28,833 | 97.69 % / 97.64 % | 97.69 % / 97.69 % |
| FIGHTER | 4,581 / 4,581 | 17 / 21 | 5,888 / 8,340 | 92.44 % / 91.33 % | 92.44 % / 92.44 % |

Las columnas nuevas modifican el denominador. La completitud compartida no demuestra igualdad de valores individuales. Se conservaron las claves y 16,022 referencias row_hash; no se recalculan hashes de valores transformados. MASTER: 332 combates con estadísticas en cero, 11,109 disponibles, 0 duraciones sin resolver; FIGHTER: 754 perfiles con estadísticas de carrera en cero. Fuente: A2/02_transformacion.txt y A4/01_diagnostico_calidad.txt, A4/06_contenido_calidad.txt.

## Regresión local histórica (A6)

| Sesión | Pruebas | Tiempo | Archivo |
|---|---:|---:|---|
| Académica | 20 | 1.03 s | A6/02_pytest_academic.txt |
| Pipeline | 358 | 15.07 s | A6/12_regresion_pipeline.txt |
| Dashboard | 44 | 13.53 s | A6/13_regresion_dashboard.txt |
| Total | 422 | 29.63 s | A6/15_resumen_validacion.txt |

Tres sesiones independientes, cero fallos y cero omisiones dentro de las sesiones. Ruff: 11 archivos académicos correctos. A6/07_reproducibilidad_integral.txt confirma 13 huellas; A6/14_integridad_post_regresion.txt confirma 18 (13 productos y 5 originales). A6/09_exclusiones_git.txt confirma 13 exclusiones. No se verificaron nuevamente CSV y RAW mediante hashes en A6.

No se ejecutaron test_serving.py, test_serving_analytics.py, test_serving_draft.py, test_serving_persistence.py ni test_dashboard_provider.py por precaución ante SIGILL de DuckDB 2.0.1 en el equipo Linux. Causa exacta no demostrada. La terminal externa `terminal/portabilidad_446.txt` respalda 446 pruebas previas (13.16 s), Ruff, instalación autónoma y pip check; no certifica la suite posterior a A5. En A6, 466 era una expectativa condicionada; la ejecución integrada posterior confirmó ese total. El número de pruebas no mide cobertura de código.

## Certificación integrada posterior

Commit `a9b2b28db56680d07b8445c57b8a0cb592a40453`: 466 pruebas aprobadas en 13.20 s (terminal final), 63/63 SERVING, 134 comparaciones, 13/13 productos reproducibles, 6 notebooks y 67 celdas en 33.711 s. Los 422 locales y 446 previos son históricos. Inventarios verificados: 206/206 y 80/80. Se realizó una reconstrucción aislada desde CSV; no se realizó una segunda reconstrucción integral desde cero. La reproducibilidad binaria de los 13 productos corresponde a los mismos insumos. Los inventarios citados pertenecen a los paquetes provisionales, no al ZIP oficial.

## Cierre y limitaciones vigentes

La suite integrada registró cero fallos y cero omisiones; Ruff check y format aprobaron 12 archivos del alcance acordado. Se verificaron siete vistas, siete restricciones PK y diez FK sin huérfanos, y la copia autónoma de SERVING. Las diez capturas se revisaron manualmente; el JSON automático conserva `manual_ui: pending`. Los avisos TCP de Jupyter no impidieron la ejecución. La discrepancia histórica de hashes RAW y las mejoras menores de A2 (cierre explícito de conexión, JSON estricto y prueba integral con Parquet real) se conservan como observaciones, no como correcciones implementadas.

Quedan pendientes la aceptación conjunta de las diferencias de rúbrica (alias, fachada, bases separadas, dimensiones compartidas y CSS/SVG), la aprobación del PDF y el inventario oficial. No se autorizan cambios funcionales ni merges compartidos mediante este documento.

## Procedencia de la instantánea

La ficha de Kaggle consultada el 1 de diciembre de 2026 declara CC0 (Public Domain), fuente UFCStats.com y cobertura del 12 de noviembre de 1993 al 8 de agosto de 2026; actualización prevista trimestral. El número exacto de versión no es visible. La instantánea certificada se identifica por fecha de corte y SHA-256 de los CSV. La declaración CC0 no constituye una verificación jurídica independiente de los derechos de la fuente original.

- `master.csv`: `61e69306df626af77f8730b4e8a46306769c2c0ef5366a6bf51046f24dc1c741`
- `fighter.csv`: `5a55b4cacf0b7e6799f27fab6c001527f0db3c1fe8af14b13d6f550b58149882`
