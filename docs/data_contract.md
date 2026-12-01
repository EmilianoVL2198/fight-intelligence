# Fight Intelligence — RAW Data Contract

**Version:** 1.0  
**Layer:** RAW  
**Storage engine:** SQLite  
**Project:** Fight Intelligence — Combat Sports Analytics  
**Date:** November 2026

## 1. Propósito

Establecer las especificaciones técnicas de la capa RAW del pipeline de ingeniería de datos, definiendo las fuentes originales, estructura de almacenamiento, reglas de ingesta, mecanismos de validación y responsabilidades de las etapas posteriores.

## 2. Fuentes de datos

| Fuente | Granularidad | Registros de referencia | Columnas | Llave natural candidata |
|---|---|---:|---:|---|
| master.csv | Combate | 11,441 | 93 | fight_id |
| fighter.csv | Peleador | 4,581 | 16 | fighter_id |

Las cantidades corresponden a la versión inicial de los datasets y no constituyen restricciones permanentes del pipeline.

La unicidad de las llaves naturales y la integridad referencial deberán verificarse mediante la auditoría de calidad.

### 2.1. Identificación de versiones

**master.csv**

SHA-256:  
`61e69306df626af77f8730b4e8a46306769c2c0ef5366a6bf51046f24dc1c741`

Tamaño: 6,293,190 bytes.

**fighter.csv**

SHA-256:  
`5a55b4cacf0b7e6799f27fab6c001527f0db3c1fe8af14b13d6f550b58149882`

Tamaño: 454,720 bytes.

## 3. Arquitectura de almacenamiento

La base de datos RAW se encuentra en:

`Ingesta_de_Datos/Base_de_datos/base_datos.db`

| Tabla | Descripción |
|---|---|
| raw_master | Datos originales de los combates. |
| raw_fighter | Datos originales de los peleadores. |
| ingestion_metadata | Historial de ingestas exitosas. |

Las tablas RAW conservan la versión vigente de cada fuente. Los metadatos conservan el historial de las versiones cargadas, pero no copias históricas completas de los registros.

## 4. Reglas de preservación

- Las columnas originales se almacenan utilizando el tipo TEXT de SQLite.
- Se conserva el orden original de las columnas y la secuencia de inserción de los registros.
- Los campos vacíos se conservan como cadenas vacías.
- Los marcadores textuales de valores faltantes no se convierten automáticamente en valores nulos.
- No se realizan imputaciones, normalizaciones ni conversiones de tipos de negocio.
- No se eliminan registros duplicados.
- Los archivos CSV originales no se modifican.
- La preservación corresponde a los valores de los campos interpretados, no a una reproducción binaria del archivo.

## 5. Validación estructural

El lector CSV debe rechazar archivos con encabezados vacíos, encabezados duplicados, ausencia de encabezados o registros con una cantidad de campos diferente a la estructura declarada.

La validación semántica, la unicidad de identificadores y la integridad referencial corresponden a los procesos de auditoría de calidad.

## 6. Metadatos de ingesta

| Campo | Tipo | Descripción |
|---|---|---|
| ingestion_id | INTEGER | Identificador autoincremental. |
| source_file | TEXT | Nombre del archivo original. |
| target_table | TEXT | Tabla de destino. |
| sha256 | TEXT | Huella digital de la fuente. |
| size_bytes | INTEGER | Tamaño del archivo en bytes. |
| row_count | INTEGER | Cantidad de registros. |
| column_count | INTEGER | Cantidad de columnas. |
| ingested_at | TEXT | Fecha y hora UTC de ingesta. |
| status | TEXT | Estado de carga exitosa. |

## 7. Idempotencia y versionado

La ingesta compara la huella SHA-256 de la fuente con la última versión cargada en la tabla de destino.

| Estado | Comportamiento |
|---|---|
| SUCCESS | Carga completada y registrada. |
| SKIPPED | La versión vigente coincide con la fuente y supera las validaciones. |
| Excepción | La operación se interrumpe y se propaga el error. |

Las operaciones omitidas o fallidas no generan nuevos registros en ingestion_metadata.

Una fuente modificada reemplaza la versión vigente de su tabla RAW mediante una transacción.

## 8. Integridad transaccional

Cada dataset se procesa mediante una transacción explícita de SQLite.

La operación incluye la creación o sustitución de la tabla, inserción de registros, validación de contenido y registro de metadatos.

Si ocurre una excepción antes de confirmar los cambios, se ejecuta un rollback.

La atomicidad se garantiza individualmente por dataset, no para ambas fuentes como una única transacción global.

## 9. Validaciones posteriores a la carga

- Correspondencia en cantidad de registros.
- Correspondencia en nombres y orden de columnas.
- Verificación de tipos de almacenamiento.
- Comparación de los valores almacenados contra la fuente interpretada.
- Comprobación de integridad estructural de SQLite.

## 10. Relaciones candidatas

Las siguientes relaciones deberán comprobarse durante la auditoría:

- raw_master.r_fighter_id → raw_fighter.fighter_id
- raw_master.b_fighter_id → raw_fighter.fighter_id

La capa RAW no impone restricciones de llave foránea que puedan impedir la preservación de los datos originales.

## 11. Responsabilidades de las capas posteriores

| Capa | Responsabilidad |
|---|---|
| RAW | Preservación y trazabilidad de las fuentes. |
| EXTRACTED | Extracción incremental y detección de cambios mediante CDC. |
| TRANSFORMED | Limpieza, tipificación, normalización e integración. |
| SERVING | Modelado dimensional y almacenamiento analítico. |
| ANALYTICS | Visualización e interpretación de indicadores. |

## 12. Reproducibilidad

La base de datos RAW es un artefacto generado por el pipeline y no se almacena en el repositorio Git.

La reconstrucción de esta capa requiere los archivos CSV originales, el entorno de dependencias del proyecto y la ejecución de `Codes/INGESTA.ipynb` o de la función `run_ingestion()`.

## 13. Limitaciones

La lectura de los datasets se realiza en memoria mediante Pandas. El procesamiento por lotes podrá evaluarse si el volumen de las fuentes aumenta considerablemente.

Las estadísticas deportivas originales no se consideran automáticamente correctas ni representativas del momento histórico de cada combate. Su interpretación estará sujeta a la auditoría y a las reglas de transformación posteriores.