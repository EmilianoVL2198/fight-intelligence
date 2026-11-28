# Extraction Contract — Fight Intelligence

**Versión:** 1.1\
**Fecha:** Noviembre de 2026\
**Capa:** EXTRACTED\
**Estado:** Validado, aprobado conjuntamente e integrado en develop (e57d01b).

## 1. Propósito

El presente documento establece las especificaciones técnicas y operativas de la capa EXTRACTED del proyecto Fight Intelligence — Combat Sports Analytics.

Su objetivo es garantizar una extracción incremental, consistente, trazable y transaccional de los datasets almacenados en RAW, mediante un mecanismo de Change Data Capture basado en huellas SHA-256 a nivel de registro.

## 2. Alcance

La capa EXTRACTED es responsable de:

- Recuperar los datasets y metadatos de RAW.
- Mantener snapshots actualizados de los registros.
- Integrar el motor CDC conforme al contrato CDC v1.1.
- Aplicar únicamente los cambios efectivos.
- Registrar metadatos de extracción.
- Conservar el historial de cambios.
- Validar la consistencia de los resultados.
- Garantizar la atomicidad de la extracción de ambos datasets.

La capa EXTRACTED no realiza limpieza, imputación, normalización semántica, transformación de tipos de datos ni modelado dimensional. Estas responsabilidades corresponden a las capas posteriores.

## 3. Fuentes de datos

La fuente oficial de extracción es la base SQLite de RAW:

`Ingesta_de_Datos/Base_de_datos/base_datos.db`

| Tabla de origen | Llave natural | Tabla de destino |
|---|---|---|
| raw_master | fight_id | extracted_master |
| raw_fighter | fighter_id | extracted_fighter |

Las dimensiones de referencia de los datasets originales son:

| Dataset | Registros | Columnas RAW | Columnas EXTRACTED previstas |
|---|---:|---:|---:|
| Master | 11,441 | 93 | 94 |
| Fighter | 4,581 | 16 | 17 |
| Total | 16,022 | — | — |

Las dimensiones de referencia corresponden a la versión inicial de los datasets y pueden variar en futuras ingestas.

## 4. Principios de extracción

### 4.1 Lectura consistente

Los datasets y sus metadatos se recuperan mediante una única transacción de lectura sobre RAW.

La conexión de origen se establece en modo de solo lectura para evitar modificaciones accidentales.

Se verifica que las dimensiones de cada dataset coincidan con los metadatos de su última ingesta exitosa.

### 4.2 Conservación de datos

Los valores originales se conservan como cadenas de texto.

La única columna técnica incorporada a los snapshots es `row_hash`, que contiene la huella SHA-256 del registro.

La presencia de una columna reservada `row_hash` en RAW se considera incompatible con el contrato de extracción.

### 4.3 Extracción incremental

La identificación de cambios se realiza comparando el snapshot anterior de EXTRACTED con el estado actual de RAW.

No se utilizan fechas de eventos como indicadores de modificación, debido a que no representan necesariamente el momento en que un registro fue actualizado.

## 5. Integración con el motor CDC

El módulo `Utilidades/cdc.py` proporciona las funciones definidas en el contrato CDC v1.1:

- `calculate_row_hash()`
- `add_row_hashes()`
- `detect_changes()`

El módulo `Utilidades/extraction.py` administra su integración, valida los resultados y controla su persistencia.

Las operaciones reconocidas son:

| Operación | Descripción |
|---|---|
| INSERT | Registro presente únicamente en el estado actual. |
| UPDATE | Registro presente en ambos estados con hashes diferentes. |
| DELETE | Registro presente únicamente en el estado anterior. |
| UNCHANGED | Registro presente en ambos estados con hashes iguales. |

La extracción verifica que el conjunto de operaciones cubra todos los identificadores presentes en la unión de ambos snapshots.

## 6. Modelo de almacenamiento

La base de destino se encuentra en:

`Extraccion_de_Datos/Base_de_datos/extracted.db`

### 6.1 Snapshots

Las tablas `extracted_master` y `extracted_fighter` mantienen el estado vigente de los datasets.

Sus esquemas conservan las columnas originales de RAW e incorporan `row_hash`.

Las llaves naturales actúan como llaves primarias para garantizar la unicidad de los registros.

### 6.2 Metadatos de extracción

La tabla `extraction_metadata` registra una entrada por dataset en cada extracción exitosa.

| Campo | Descripción |
|---|---|
| extraction_id | Identificador de extracción. |
| source_table | Tabla de origen RAW. |
| target_table | Tabla de destino EXTRACTED. |
| raw_ingestion_id | Identificador de la ingesta RAW asociada. |
| source_sha256 | Huella del archivo fuente registrada en RAW. |
| previous_count | Cantidad de registros anteriores. |
| current_count | Cantidad de registros actuales. |
| inserted_count | Cantidad de inserciones. |
| updated_count | Cantidad de actualizaciones. |
| deleted_count | Cantidad de eliminaciones. |
| unchanged_count | Cantidad de registros sin modificaciones. |
| extracted_at | Fecha y hora de extracción en UTC. |
| status | Estado de extracción exitosa. |

La relación con `raw_ingestion_id` es lógica, debido a que RAW y EXTRACTED se almacenan en bases independientes.

### 6.3 Historial CDC

La tabla `cdc_changes` conserva las operaciones efectivas identificadas durante las extracciones.

| Campo | Descripción |
|---|---|
| change_id | Identificador del cambio. |
| extraction_id | Llave foránea hacia extraction_metadata. |
| record_id | Llave natural del registro afectado. |
| change_type | Tipo de operación efectiva. |
| previous_hash | Huella anterior del registro. |
| current_hash | Huella actual del registro. |

Únicamente se almacenan las operaciones INSERT, UPDATE y DELETE.

Las operaciones UNCHANGED se contabilizan en los metadatos, pero no generan entradas individuales en el historial.

## 7. Atomicidad y persistencia

La extracción de ambos datasets se realiza dentro de una única transacción SQLite mediante `BEGIN IMMEDIATE`.

El proceso comprende:

1. Lectura consistente de RAW.
2. Recuperación de los snapshots anteriores.
3. Generación y validación de hashes.
4. Identificación de operaciones CDC.
5. Validación del conjunto de cambios.
6. Registro de metadatos.
7. Persistencia del historial CDC.
8. Aplicación de cambios sobre los snapshots.
9. Validación del contenido persistido.
10. Confirmación de la transacción.

Si cualquiera de los datasets presenta un error, se revierten las operaciones de ambos mediante ROLLBACK.

La inicialización de las tablas de control se realiza en una transacción independiente. Por lo tanto, estas tablas pueden permanecer inicializadas después de una primera extracción fallida, sin contener registros de dicha ejecución.

## 8. Validaciones de consistencia

Para cada dataset deben cumplirse las siguientes relaciones:

- Actual = Anterior + INSERT - DELETE.
- Actual = INSERT + UPDATE + UNCHANGED.
- Anterior = UPDATE + DELETE + UNCHANGED.

Adicionalmente, se comprueba:

- Correspondencia entre los hashes y las operaciones CDC.
- Integridad de los hashes del snapshot anterior.
- Unicidad de las llaves naturales.
- Correspondencia entre las operaciones identificadas y aplicadas.
- Coincidencia exacta entre el snapshot esperado y el persistido.
- Integridad referencial del historial CDC.

## 9. Mecanismos de protección

### 9.1 Independencia de las bases

RAW y EXTRACTED deben utilizar rutas de bases de datos independientes.

El orquestador rechaza una ejecución cuando ambas rutas resueltas son iguales.

### 9.2 Eliminación total

Cuando un dataset RAW se encuentra vacío y su snapshot anterior contiene registros, la extracción se rechaza por defecto.

Una eliminación total intencional requiere establecer explícitamente `allow_empty=True`.

Esta protección no establece un umbral para eliminaciones parciales.

### 9.3 Integridad de snapshots

Antes de identificar nuevos cambios, se recalculan los hashes del snapshot anterior y se comparan con los hashes almacenados.

Una inconsistencia provoca el rechazo de la extracción.

### 9.4 Compatibilidad de esquemas

Los cambios incompatibles en el esquema de los datasets deben provocar el rechazo de la extracción.

La migración automática de esquemas no forma parte del alcance de esta versión.

## 10. Idempotencia

Cuando RAW no presenta modificaciones entre dos ejecuciones, la segunda extracción debe identificar exclusivamente operaciones UNCHANGED.

En este escenario:

- Los snapshots conservan exactamente su contenido.
- No se generan nuevas operaciones efectivas.
- El historial CDC permanece sin modificaciones.
- Los metadatos registran las nuevas ejecuciones exitosas.

Por lo tanto, la idempotencia corresponde al estado de los datos y al historial de cambios efectivos, no al número de registros de auditoría.

## 11. Interfaz de ejecución

El punto de entrada del pipeline es la función `run_extraction()` del módulo `Utilidades/extraction.py`.

Su ejecución utiliza las rutas definidas en `Utilidades/config.py`.

El notebook `Codes/EXTRACCION.ipynb` proporciona una interfaz de ejecución, observación y validación que incluye:

- Verificación de fuentes.
- Inspección de snapshots.
- Resumen de operaciones CDC.
- Visualización gráfica.
- Auditoría de metadatos.
- Consulta del historial.
- Validación de integridad.
- Conciliación de registros.
- Comprobación de idempotencia.
- Resumen ejecutivo.

Las variables `EXECUTE_EXTRACTION` y `EXECUTE_IDEMPOTENCY_TEST` permiten controlar explícitamente las operaciones de escritura desde el notebook.

## 12. Estado de validación

| Validación | Resultado |
|---|---|
| Suite conjunta | 226 aprobadas |
| Pruebas propias de extracción | 55 aprobadas |
| Ruff en extraction.py, cdc.py y sus dos archivos de pruebas | Sin observaciones |
| Primera extracción real | 16,022 INSERT |
| Idempotencia real | 16,022 UNCHANGED; 0 cambios efectivos |
| Integración incremental mixta | Aprobada |
| Rollback sobre snapshots existentes | Aprobado |
| Protección contra eliminación total | Aprobada |
| Integridad de hashes persistidos | Aprobada |
| Huellas entre equipos | FIGHTER coincide; MASTER difiere por CRLF internos, diagnóstico reproducido |
| Notebook definitivo | Conciliación 10/10; idempotencia aprobada |
| Aprobación conjunta | Aprobada |

Los resultados, condiciones y limitaciones de los experimentos se detallan en [extracted_integration.md](extracted_integration.md).

## 13. Limitaciones

La implementación actual conserva únicamente el snapshot vigente de cada dataset.

El historial CDC almacena identificadores, operaciones y hashes, pero no conserva el contenido completo de las versiones anteriores. Por ello, no permite reconstruir íntegramente todos los estados históricos.

La atomicidad de EXTRACTED no implica que las ingestas de ambos datasets en RAW sean globalmente atómicas.

La lectura y el procesamiento de los datasets se realizan en memoria mediante Pandas, por lo que la escalabilidad hacia volúmenes considerablemente mayores deberá evaluarse posteriormente.

Las pruebas de idempotencia requieren que no existan modificaciones concurrentes de RAW ni otras ejecuciones de extracción durante la comprobación.

La comprobación de hashes no detecta necesariamente una modificación simultánea del contenido y su hash. El rollback no repara corrupción previa. La validación de esquemas existentes no certifica todas sus restricciones SQL.

Los saltos de línea internos se conservan como parte del contenido original. La normalización posterior se realizará explícitamente en TRANSFORMED conforme a su contrato técnico.

## 14. Entrega hacia TRANSFORMED

La capa TRANSFORMED utilizará los snapshots vigentes de EXTRACTED como fuente de datos.

Los metadatos y el historial CDC estarán disponibles como mecanismos de trazabilidad y auditoría.

Las operaciones de limpieza, conversión de tipos, normalización, enriquecimiento y preparación analítica deberán realizarse sin modificar directamente los snapshots de EXTRACTED.

## 15. Documentos relacionados

- `docs/data_contract.md`
- `docs/data_quality.md`
- `docs/cdc_contract.md`
- `docs/extracted_integration.md`
- `Utilidades/extraction.py`
- `Utilidades/cdc.py`
- `tests/test_extraction.py`
- `Codes/EXTRACCION.ipynb`

## 16. Control de versiones

| Versión | Fecha | Descripción |
|---|---|---|
| 1.0 | Noviembre de 2026 | Definición inicial del contrato de extracción, persistencia, validaciones y garantías transaccionales. |
| 1.1 | Noviembre de 2026 | Actualización documental de resultados de integración y limitaciones; sin cambios de interfaz. |
