# Fight Intelligence — EXTRACTED Integration Report

**Fecha:** Noviembre de 2026
**Estado:** Validación técnica completada; revisión conjunta pendiente.
**Rama:** `integration/extracted`

## 1. Alcance y trazabilidad

Integración de `Utilidades/extraction.py` y `Utilidades/cdc.py` conforme al contrato CDC v1.1. Commit de integración `232fab8`; orquestador `e7553de`; motor `b599722`; documentación de extracción `4899846`. Entorno local reportado: Darwin, Python 3.12.9, SQLite 3.45.3, Pandas 3.1.1. Las evidencias proceden de salidas de terminal compartidas y del notebook ejecutado el 28 de noviembre de 2026; no son una nueva ejecución independiente.

## 2. Calidad del código

226 pruebas aprobadas en 0.75 s: 71 previas, 55 de extracción y 100 de CDC. Ruff sin observaciones en `Utilidades/extraction.py`, `Utilidades/cdc.py`, `tests/test_extraction.py` y `tests/test_cdc.py`. No se afirma que Ruff esté limpio en todo el repositorio. Las pruebas experimentales de terminal son adicionales y no se contabilizan como casos nuevos de Pytest.

## 3. Experimentos de integración

| Experimento | Resultado observado |
|---|---|
| Primera carga real temporal | 11,441 INSERT MASTER; 4,581 INSERT FIGHTER; historial 16,022; metadatos 2 |
| Idempotencia real temporal | 16,022 UNCHANGED; snapshots e historial idénticos; metadatos 2 → 4 |
| Incremental sintético | Por dataset: 1 INSERT, 1 UPDATE, 1 DELETE, 1 UNCHANGED; snapshots correctos; historial 12; metadatos 4 |
| Rollback global | Fallo inyectado durante hashing de FIGHTER; ambos snapshots, historial y metadatos idénticos al estado previo; recuperación con 1 INSERT y 1 UPDATE por dataset |
| Eliminación total | FIGHTER vacío bloqueado por defecto; con `allow_empty=True`, 3 DELETE, hashes anteriores preservados y actuales NULL; historial 5 → 8; metadatos 2 → 4 |
| Corrupción | Hash hexadecimal incorrecto y contenido alterado con hash intacto rechazados; rollback global; restauración manual y recuperación con 4 UNCHANGED |


### Rollback global ante fallos de persistencia SQL

**Estado:** PASS

#### Objetivo

Comprobar que un fallo durante una operación SQL de escritura
provoca la reversión completa de la transacción de extracción,
incluyendo las modificaciones realizadas previamente sobre
otros datasets.

#### Metodología

Se utilizaron datasets sintéticos y bases SQLite temporales,
empleando el orquestador de extracción y el motor CDC reales.

Se generó un snapshot inicial de dos registros por dataset.
Posteriormente se modificó un registro de MASTER y otro de
FIGHTER mediante una nueva ingesta RAW.

Se instaló un trigger SQLite sobre extracted_fighter para
provocar una excepción IntegrityError durante una operación
UPDATE.

El trigger verificó previamente que la modificación de MASTER
ya hubiera sido aplicada dentro de la misma transacción.

Se utilizó RAISE(ABORT) para delegar la reversión global
al orquestador de extracción.

#### Resultados

| Indicador | Inicial | Tras el fallo | Recuperación |
|---|---:|---:|---:|
| Snapshot MASTER | 2 | 2 | 2 |
| Snapshot FIGHTER | 2 | 2 | 2 |
| Historial CDC | 4 | 4 | 6 |
| Metadatos | 2 | 2 | 4 |

Se comprobó la igualdad exacta de los snapshots, el historial
CDC y los metadatos antes y después del fallo.

Tras eliminar el trigger, una nueva ejecución procesó
correctamente un UPDATE y un UNCHANGED por dataset.

Las comprobaciones de integridad SQLite e integridad
referencial resultaron satisfactorias.

#### Conclusión

El orquestador garantiza la atomicidad global ante el fallo
de persistencia SQL evaluado, preservando el último estado
consistente y permitiendo una recuperación posterior.

La prueba complementa los escenarios de rollback ante
fallos de procesamiento y satisface el criterio de
aceptación de persistencia transaccional evaluado.

Las bases de datos definitivas no fueron modificadas.

Todos los experimentos reportaron integridad SQLite y llaves foráneas correctas. Las bases y datasets temporales se eliminaron al finalizar. La prueba de eliminación total modificó artificialmente RAW y su conteo de metadatos; no acredita una ingesta real de un archivo vacío ni la procedencia de esa versión. El rollback inyectado prueba una excepción de procesamiento, no un fallo físico de escritura o de commit.

## 4. Reproducibilidad

Las huellas globales se calculan conforme al procedimiento del contrato CDC: pares de llave natural y hash, ordenados por llave, JSON compacto UTF-8 y SHA-256.

| Dataset / entorno | Huella global |
|---|---|
| MASTER local original | `01fa9ed06e7af60428245fafc37ed2d368156ca61474ca55af881c63e9526f4d` |
| MASTER Jhonatan | `aef23f5529f0c74d2902792c845d3ca31153661ffc4aadba84a80c0354d34dfd` |
| MASTER local normalizado en memoria | `aef23f5529f0c74d2902792c845d3ca31153661ffc4aadba84a80c0354d34dfd` |
| FIGHTER ambos entornos | `8813292c7f0daec86d60ff0fa5e6a7f980e9d8a5bce74173689f34d120e7e45a` |

Se detectaron 406 CRLF internos en 406 registros de `details` (3.55 % de MASTER). La sustitución experimental de CRLF por LF en memoria reprodujo exactamente la huella de Jhonatan. RAW no se modificó. La igualdad de huellas originales de MASTER no se alcanzó; la discrepancia está explicada.

**Política propuesta, pendiente de aprobación:** conservar los valores originales en RAW y EXTRACTED; usar una misma versión física de las fuentes para reproducibilidad estricta; documentar hashes físicos y globales; realizar cualquier normalización analítica explícitamente en TRANSFORMED. Cambiar de versión CRLF a LF podría generar 406 UPDATE aun sin cambios semánticos. No modificar la serialización CDC.

## 5. Ejecución definitiva

Evidencia: `Codes/EXTRACCION.ipynb`, salidas guardadas de 12 celdas de código, sin errores registrados.

| Tabla | Inicial | Primera carga | Segunda carga |
|---|---:|---:|---:|
| extracted_master | 0 | 11,441 | 11,441 |
| extracted_fighter | 0 | 4,581 | 4,581 |
| cdc_changes | 0 | 16,022 | 16,022 |
| extraction_metadata | 0 | 2 | 4 |

Primera carga: 16,022 INSERT. Segunda carga: 16,022 UNCHANGED, sin cambios efectivos. Conciliación 10/10; snapshots e historial preservados; metadatos nuevos registrados. RAW 6.88 MiB; EXTRACTED 11.00 MiB. Los controles del notebook deben quedar deshabilitados para evitar escrituras involuntarias; las salidas conservadas representan la ejecución previa con controles activos.

## 6. Rendimiento observado

| Ejecución | Tiempo (s) |
|---|---:|
| Primera carga temporal | 3.3689 |
| Prueba temporal de idempotencia, primera carga | 3.3858 |
| Prueba temporal de idempotencia, segunda carga | 4.5851 |
| Notebook definitivo, primera carga | 3.5651 |
| Notebook definitivo, segunda carga | 4.7605 |

El segundo recorrido definitivo fue 33.53 % más lento. El resultado es compatible con el costo de lectura y recálculo de hashes anteriores; no se aisló causalmente cada etapa. Las mediciones no constituyen un benchmark formal. Los tiempos del motor individual en Linux Mint documentados en `cdc_engine.md` excluyen persistencia y no son directamente comparables.

## 7. Limitaciones y pendientes

- El historial conserva hashes y operaciones, no versiones completas de registros.
- La atomicidad de EXTRACTED no implica atomicidad global de RAW.
- El procesamiento en memoria requiere evaluación de escalabilidad.
- La protección de eliminación total no bloquea eliminaciones parciales masivas.
- El rollback no repara corrupción preexistente; SHA-256 no autentica cambios simultáneos de contenido y hash.
- La restricción SQLite de longitud del hash no garantiza por sí sola formato hexadecimal; el pipeline y CDC realizan validaciones adicionales.
- La comprobación del esquema existente no certifica todas las restricciones SQL.
- No se ha documentado aquí una inyección específica de fallo de persistencia o commit; revisar este criterio del contrato antes de aprobar.

## 8. Cierre y aprobación

- [x] Integración y pruebas conjuntas reportadas.
- [x] Primera carga, idempotencia, cambios mixtos y pruebas de resistencia.
- [x] Diagnóstico de discrepancia entre equipos.
- [x] Ejecución definitiva del notebook.
- [ ] Confirmar controles del notebook deshabilitados y evidencias conservadas.
- [ ] Revisar criterio de fallo de persistencia y política CRLF/LF.
- [ ] Aprobación de ambos responsables.
- [ ] Merge a `develop` mediante revisión en GitHub.

Documentos relacionados: [Extraction Contract](extraction_contract.md), [CDC Interface Contract](cdc_contract.md), [CDC Engine](cdc_engine.md).
