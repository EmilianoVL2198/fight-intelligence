# Auditoría de requisitos — Fight Intelligence

**Estado:** certificación técnica a9b2b28, revisión documental completada, pendiente de aprobación conjunta.
**Base:** `772359c` (académica), `4f47dee` (documental), `9e65633` (integración funcional), `a9b2b28db56680d07b8445c57b8a0cb592a40453` (certificación técnica).
**Fuente normativa:** Proyecto final — Fundamentos de Ingeniería de Datos, Universidad de Guadalajara, noviembre de 2026, pp. 2–6. Entrega: 3 de diciembre de 2026, 23:57; valor: 20 %.

## Alcance y criterios

Se contrastó el documento del profesor con el código y las salidas guardadas del ZIP de Git, el inventario y el historial. No se ejecutó nuevamente el pipeline ni se inspeccionaron exhaustivamente todas las capturas o pruebas. Se incorporan las evidencias A1–A6 y la terminal de portabilidad de Emi. Los resultados históricos se distinguen de la certificación final E0–E7. Estados: **C** = respaldado documentalmente en el alcance indicado; **P** = parcial o diferencia de entrega; **V** = pendiente de verificar; **N** = pendiente de elaborar; **NA** = no aplica. No constituyen una calificación.

## Matriz de cumplimiento

| ID / requisito (página) | Implementación | Archivo responsable | Evidencia disponible | Estado | Acción pendiente |
|---|---|---|---|---|---|
| R01 Pregunta (2) | Patrones técnicos asociados a victoria y comparación de perfiles | `README.md` | Pregunta explícita | C | Mantener alcance descriptivo, no causal |
| R02 Usuario objetivo (2) | Tablero de análisis deportivo | `README.md` | Analistas y aficionados de MMA | C | Confirmar en revisión conjunta |
| R03 Tablero o modelo (2) | Tablero de seis secciones | `streamlit/app.py` | Navegación y código | C | Conservar capturas finales |
| R04 Uno o dos datasets nuevos (2) | MASTER y FIGHTER | `README.md`, `Codes/INGESTA.ipynb` | Confirmación de Jhon de que no se reutilizaron datos de actividades 1–3 | C | Conservar confirmación del equipo |
| R05 Columnas pertinentes, medida y miles de filas (2) | Combates, resultados, estadísticas y perfiles | `README.md`, `docs/data_contract.md` | 11,441 × 93 y 4,581 × 16 declarados; filas en INGESTA | C | Ficha Kaggle verificada; versión numérica no visible, instantánea identificada por SHA-256 |
| R06 Cada capa lee solo de la anterior (3) | CSV → SQLite RAW → SQLite EXTRACTED → Parquet → DuckDB → vistas | `Utilidades/config.py`, `ingestion.py`, `extraction.py`, `transformation.py`, `serving.py`, `streamlit/data_access/duckdb_provider.py` | Rutas, contratos y reconstrucción aislada certificada | C | Conservar evidencia de reconstrucción aislada |
| R07 RAW: CSV y tablas raw en base_datos.db (3,5) | Ingesta transaccional | `Utilidades/ingestion.py`, `Codes/INGESTA.ipynb` | CSV y DB incluidos en inventario certificado | C | Conservar en ZIP oficial |
| R08 EXTRACTED: tablas y metadatos (3,5) | Snapshots y metadatos en extracted.db separado | `Utilidades/extraction.py` | DB separada incluida y conciliada | P | Aprobar diferencia de arquitectura |
| R09 CDC y log JSON/JSONL (3,5) | Exportaciones CDC y metadatos | `Utilidades/academic_exports.py` | 16,022 cambios; cuatro metadatos certificados | C | Conservar JSON/JSONL |
| R10 Parquet por etiqueta (3,5) | Parquet originales y alias académicos | `Utilidades/academic_compatibility.py` | Alias certificados SHA-256 | P | Aprobar nomenclatura |
| R11 Lineage y log (3,5) | Lineage por dataset, row_hash y log del manifiesto | `Utilidades/academic_lineage.py` | A2/A6: 2 JSON y 2 líneas JSONL | C | Incluir archivos; log no acumulativo |
| R12 Bitácora justificada (3,5,6) | Bitácoras de reglas justificadas | `Utilidades/academic_bitacora.py` | A3/A6: 10 y 6 reglas | C | Conservar en reporte |
| R13 Calidad antes/después (3,5,6) | Tablas de calidad comparables | `Utilidades/academic_quality.py` | A4/A6: 25 y 21 indicadores | C | Conservar en reporte e interpretar alcance |
| R14 SERVING: esquema estrella por dataset (3,5) | Dos hechos, cuatro dimensiones compartidas, metadatos | `docs/serving_schema.sql`, `Utilidades/serving.py` | Notebook: 11,441 combates, 22,882 participaciones, 4,581 peleadores; 134 comparaciones | P | Justificar granularidades y dimensiones compartidas; acordar adecuación al requisito |
| R15 SERVING: mismas filas y cero huérfanas (3) | Validación de modelo y persistencia | `Utilidades/serving_validation.py`, `serving.py` | 63/63 comprobaciones; diez FK sin huérfanos | C | Conservar auditoría |
| R16 Notebook MODELADO (3,5) | Copia MODELADO de SERVING | `Utilidades/academic_compatibility.py` | MODELADO idéntico a SERVING ejecutado | P | Aprobar alias |
| R17 Notebooks ejecutados con resultados (3) | Seis notebooks | `Codes/` | 6 notebooks, 67 celdas, 33.711 s | C | Conservar salidas |
| R18 utils.py actualizado (3,5) | Fachada de 13 funciones | `Utilidades/utils.py` | A5/A6: test_facade aprobado | C | Revisión conjunta de adecuación |
| R19 App lee serving.db con hechos y dimensiones (3) | Proveedor read-only y siete vistas | `streamlit/data_access/duckdb_provider.py`, `Utilidades/serving_analytics.py` | Siete vistas leídas; HTTP 200 | C | Conservar evidencia |
| R20 Al menos tres gráficas (3) | Dashboard Octagon Pro | `streamlit/views/` | Capturas finales de gráficas | C | Revisión conjunta |
| R21 Carpeta Streamlit autónoma (4,5) | App autónoma y resolución local prioritaria | `streamlit/serving_path.py`, `streamlit/requirements.txt` | Base autónoma idéntica y pip check aprobado | C | Conservar copia |
| R22 Rutas relativas/portables (4) | Rutas derivadas de __file__ | `streamlit/serving_path.py`, `Utilidades/config.py` | Portabilidad certificada; revisar rutas de salidas históricas | P | Revisión final |
| R23 Imágenes de la app (4,5) | Octagon Pro con componentes CSS | `streamlit/components/` | CSS/SVG integrados; capturas PNG de evidencia | P | Aprobar diferencia frente a banner |
| R24 Modelo joblib (4,5) | Modalidad A, sin ML | `README.md` | Alcance explícito | NA | No agregar modelo |
| R25 Orden y nombres de carpetas (4,5) | Estructura por capas | Inventario Git | Directorios presentes; diferencias R08–R13, R16, R21 | P | Revisar paquete académico completo |
| R26 Portada con nombres, códigos, materia, fecha (6) | Portada modular LaTeX | `docs/report/sections/00_portada.tex` | Portada completa | C | Revisión conjunta |
| R27 Propósito y fuente con etiqueta, nombre, URL, formato y justificación (6) | Pregunta y fuente en README | `README.md` | Propósito, URL, licencia declarada y cobertura documentados | C | Versión numérica no visible; conservar SHA-256 |
| R28 Mapa completo con productos (6) | Seis diagramas Mermaid | `docs/diagrams/` | Seis diagramas vectoriales | C | Conservar diagramas revisados |
| R29 Sección RAW con filas/columnas (6) | Evidencias de ingesta | `Codes/INGESTA.ipynb`, `docs/evidencias/raw/` | Reporte RAW y dimensiones | C | Revisión PDF |
| R30 Sección EXTRACTED con conciliación y CDC (6) | Notebook y contrato | `Codes/EXTRACCION.ipynb`, `docs/extracted_integration.md` | Reporte EXTRACTED y CDC | C | Revisión PDF |
| R31 Sección TRANSFORMED con bitácora/calidad (6) | Evidencias cruzadas | `docs/evidencias/transformed/` | Bitácoras y calidad certificadas | C | Revisión PDF |
| R32 Sección SERVING con PK/FK y validación (6) | DDL y notebook | `docs/serving_schema.sql`, `Codes/SERVING.ipynb` | Diagrama y auditoría 63/63 | C | Revisión PDF |
| R33 Capturas y explicación de gráficas (6) | Dashboard | `streamlit/views/` | Diez capturas incorporadas | C | Revisión conjunta |
| R34 Conclusiones y limitaciones (6) | Alcance descriptivo | `README.md` | Conclusiones descriptivas redactadas | P | Aprobación conjunta |
| R35 Formato PDF (6) | Estructura LaTeX modular | `docs/report/main.tex` | LaTeX y PDF de revisión | P | Aprobar PDF |
| R36 ZIP único y PDF dentro (6) | Git archive solo para auditoría | `.gitignore`, inventario | Entrega provisional 206 archivos verificados | P | Incorporar PDF aprobado y generar ZIP oficial |

## Resultados históricos verificables en el snapshot

| Indicador | Resultado | Fuente |
|---|---|---|
| RAW | 16,022 filas; SQLite OK | `Codes/INGESTA.ipynb` |
| EXTRACTED | 16,022 cambios iniciales; 10/10 validaciones; idempotencia PASS | `Codes/EXTRACCION.ipynb` |
| TRANSFORMED | MASTER 11,441 × 107; FIGHTER 4,581 × 21; cero filas eliminadas | `docs/evidencias/transformed/validacion_cruzada/linux/08_conciliacion_resultados.md` |
| Calidad | 11,109 combates con estadísticas, 332 en cero, 0 duraciones sin resolver, 754 perfiles con estadísticas de carrera en cero | `docs/evidencias/transformed/validacion_cruzada/linux/05_transformation_manifest.json` |
| Pruebas TRANSFORMED | 358 aprobadas en 14.70 s, Linux | `docs/evidencias/transformed/validacion_cruzada/linux/03_pytest.txt` |
| Equivalencia lógica | Hashes MASTER y FIGHTER iguales entre Linux y macOS; no igualdad binaria | `docs/evidencias/transformed/validacion_cruzada/{linux,macos}/07_huellas_logicas.json` |
| SERVING | 1,214 fechas, 1,259 eventos, 154 categorías, 4,581 peleadores, 11,441 combates, 22,882 participaciones, 2 metadatos | `Codes/SERVING.ipynb` |
| Vistas SERVING | 11,441 / 22,882 / 4,124 / 6,056 / 1,259 / 154 / 1 filas (overview, performance, summary, division, event, weight, quality) | `Codes/SERVING.ipynb` |
| Publicación SERVING | 134 comparaciones; published=true; sources_unchanged=true; 4.439 s en ejecución guardada | `Codes/SERVING.ipynb` |

La cobertura calculada es 11,109 / 11,441 = 97.10 %. Los 457 peleadores sin participación se deducen de 4,581 − 4,124. Las 442 y 443 pruebas comunicadas corresponden a etapas previas; la terminal de portabilidad respalda 446 pruebas. A6 respalda 422 pruebas locales posteriores a A5. La suite completa posterior confirmó 466 pruebas y la lectura final de las siete vistas fue certificada en E0–E7. Las 43 pruebas DEMO fueron reportadas en terminal por Jhon en el commit de dashboard previo a la integración; no equivalen a pruebas de datos reales.

## Inventario histórico de evidencias (previo a E0–E7)

| Grupo | Ubicación | Uso | Estado |
|---|---|---|---|
| RAW | `docs/evidencias/raw/` (4 PNG), INGESTA y AUDITORIA_RAW | Ingesta, integridad y calidad | Capturas inventariadas, inspección visual pendiente |
| EXTRACTED | `docs/evidencias/extracted/` (10 PNG), EXTRACCION y CDC_DEMO | CDC, idempotencia, rollback, pruebas | Capturas inventariadas, inspección visual pendiente |
| TRANSFORMED | `docs/evidencias/transformed/` y `validacion_cruzada/` | Manifiesto, pruebas, conciliación y equivalencia | Textos y hashes seleccionados revisados; capturas pendientes |
| SERVING | `Codes/SERVING.ipynb` | Publicación y cardinalidades | Salida guardada revisada; evidencia final de Emi pendiente |
| DASHBOARD | Evidencias locales de bloques 1–6, fuera del ZIP | DEMO y pruebas | Solicitar originales seleccionados; capturas finales pendientes |
| Integración | Historial Git: 5579f36 y 1af5d52 | Integración de ramas | Historial confirmado; ejecución final pendiente de evidencia |

## Notebooks: snapshot histórico previo a E0–E7

| Notebook | Celdas de código | Con contador de ejecución |
|---|---:|---:|
| INGESTA | 6 | 6 |
| AUDITORIA_RAW | 22 | 22 |
| CDC_DEMO | 18 | 18 |
| EXTRACCION | 12 | 10 |
| TRANSFORMACION | 6 | 5 |
| SERVING | 3 | 2 |

Los contadores no garantizan una ejecución limpia ni prueban que todas las salidas correspondan al código actual. Revisar controles de escritura antes de ejecutar nuevamente.

## Prioridades históricas y decisiones conjuntas

1. Portabilidad Streamlit y empaquetado académico completo (R07–R11, R21, R25, R36).
2. Exportaciones CDC, lineage, bitácora y calidad (R09–R13); conservar interfaces actuales.
3. Nombre MODELADO, utils.py y ejecución final de notebooks (R16–R18).
4. Evidencias reales de SERVING, integración y Octagon Pro (R15, R19–R20, R33).
5. Reporte y diagramas con formato oficial (R26–R35).

No modificar código, contratos, dependencias ni ramas compartidas sin autorización. DuckDB 2.0.1 produjo instrucción ilegal en Linux Mint con Intel i5-3210M según diagnóstico comunicado; causa exacta no demostrada. Validación real completada posteriormente en equipo compatible de Emi. `requirements.txt` fija Python-librerías, entre ellas pandas 3.1.1, numpy 2.5.5, pyarrow 26.0.1, duckdb 2.0.1, streamlit 1.67.0, plotly 7.2.0, pytest 9.2.0 y ruff 0.17.6; no confundir versiones declaradas con instaladas en cada equipo.

## Certificación final E0–E7

Commit `a9b2b28db56680d07b8445c57b8a0cb592a40453`: 466 pruebas en 13.20 s, 63/63 SERVING, 13/13 productos, 206/206 entrega y 80/80 evidencias. Ruff limitado a 12 archivos. El estado automático de revisión visual permanece pendiente; las diez capturas fueron revisadas según el equipo. Los inventarios corresponden a los paquetes provisionales. Seis notebooks ejecutados, 67 celdas en 33.711 s; MODELADO es copia idéntica de SERVING ejecutado. Cero fallos y omisiones en Pytest. Siete PK, diez FK sin huérfanos, 134 comparaciones de origen. La reconstrucción aislada se realizó una vez; los 13 productos se reprodujeron binariamente sobre los mismos insumos.

| Vista | Filas certificadas |
|---|---:|
| vw_fight_overview | 11,441 |
| vw_fighter_performance | 22,882 |
| vw_fighter_summary | 4,124 |
| vw_fighter_division_summary | 6,056 |
| vw_event_summary | 1,259 |
| vw_weight_class_summary | 154 |
| vw_data_quality | 1 |

## Pendientes vigentes

aprobar conjuntamente diferencias de rúbrica y PDF; comprobar identidad técnica tras la conciliación; limpiar y construir el ZIP oficial, actualizar inventarios y SHA-256 y realizar auditoría independiente. Los estados P se conservan donde falta aceptación académica o empaquetado definitivo. No equivalen a una calificación del profesor. Consultar `docs/academic_validation.md` para las limitaciones técnicas.
