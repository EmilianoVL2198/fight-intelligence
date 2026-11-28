# Fight Intelligence — CDC Interface Contract

**Versión:** 1.0  
**Fecha:** 27 de noviembre de 2026  
**Capa:** EXTRACTED  
**Estado:** Pendiente de validación conjunta  
**Responsables:** Emiliano Villalobos Luevano y Jhonatan Enrique Diaz Campos.

## 1. Objetivo

Establecer las especificaciones técnicas y las interfaces de comunicación entre el motor Change Data Capture (CDC) y el pipeline de extracción de Fight Intelligence.

El contrato garantiza que ambos componentes puedan desarrollarse, probarse e integrarse de manera independiente, manteniendo la consistencia, trazabilidad y reproducibilidad de los datos.

## 2. Alcance

El mecanismo CDC se basa en la comparación de snapshots mediante llaves naturales y hashes SHA-256 por registro.

No se utilizan fechas de modificación como mecanismo de detección de cambios, debido a que los datasets originales no proporcionan un atributo confiable para este propósito.

| Origen RAW | Destino EXTRACTED | Llave natural |
|---|---|---|
| raw_master | extracted_master | fight_id |
| raw_fighter | extracted_fighter | fighter_id |

## 3. Responsabilidades

### Extraction Pipeline — Utilidades/extraction.py

- Recuperar los registros y metadatos de RAW.
- Administrar las conexiones SQLite.
- Recuperar los snapshots anteriores.
- Invocar las funciones públicas del motor CDC.
- Registrar los metadatos de extracción.
- Persistir el historial de cambios.
- Actualizar los snapshots mediante operaciones incrementales.
- Validar la consistencia de los resultados.
- Administrar las transacciones, confirmaciones y rollbacks.

### CDC Engine — Utilidades/cdc.py

- Validar las llaves naturales.
- Validar la compatibilidad de esquemas.
- Generar hashes deterministas por registro.
- Comparar snapshots.
- Clasificar las operaciones CDC.
- Devolver los resultados mediante DataFrames de Pandas.

El motor CDC no debe administrar conexiones SQLite, ejecutar operaciones SQL ni modificar archivos o bases de datos.

## 4. Interfaces públicas

### 4.1. calculate_row_hash

    def calculate_row_hash(row: dict[str, str]) -> str:

Recibe un diccionario que representa los atributos de un registro y devuelve su hash SHA-256.

Requisitos:

- Incluir todos los atributos originales, incluida la llave natural.
- Excluir el atributo técnico row_hash.
- Utilizar una representación JSON determinista.
- Ordenar las claves antes de serializar.
- Codificar el contenido mediante UTF-8.
- Devolver una cadena hexadecimal de 64 caracteres en minúsculas.
- No modificar el diccionario recibido.

Los valores originales deben conservarse como texto. No se deben convertir automáticamente cadenas vacías, números, fechas ni otros atributos.

La configuración exacta de serialización JSON deberá quedar documentada en cdc_engine.md y mantenerse estable entre ejecuciones.

### 4.2. add_row_hashes

    def add_row_hashes(
        dataframe: pd.DataFrame,
        primary_key: str,
    ) -> pd.DataFrame:

Recibe un DataFrame con los atributos originales y el nombre de su llave natural.

Devuelve un nuevo DataFrame que contiene todas las columnas originales y una columna adicional denominada row_hash.

Requisitos:

- Conservar la cantidad de registros.
- Conservar los valores originales.
- Conservar las columnas originales y su orden.
- Agregar row_hash como última columna.
- Validar la existencia de la llave natural.
- Rechazar llaves naturales nulas, vacías o duplicadas.
- Rechazar llaves compuestas exclusivamente por espacios en blanco.
- No modificar el DataFrame recibido.
- Admitir DataFrames vacíos con un esquema válido.
- Rechazar una columna row_hash preexistente en la entrada RAW.

Dimensiones esperadas para los datasets iniciales:

| Dataset | Entrada | Salida |
|---|---|---|
| master | 11,441 × 93 | 11,441 × 94 |
| fighter | 4,581 × 16 | 4,581 × 17 |

### 4.3. detect_changes

    def detect_changes(
        previous: pd.DataFrame,
        current: pd.DataFrame,
        primary_key: str,
    ) -> pd.DataFrame:

Recibe dos snapshots previamente procesados mediante add_row_hashes.

Ambos snapshots deben contener la llave natural, los atributos originales y la columna row_hash.

La función debe validar que los esquemas sean compatibles. Se permiten diferencias en el orden de las columnas, pero no diferencias en los nombres o cantidad de atributos.

El resultado debe contener exactamente las siguientes columnas, en este orden:

| Columna | Tipo lógico | Descripción |
|---|---|---|
| record_id | str | Valor de la llave natural. |
| change_type | str | Operación CDC detectada. |
| previous_hash | str o None | Hash del registro anterior. |
| current_hash | str o None | Hash del registro actual. |

Debe existir exactamente un resultado por cada llave natural presente en la unión de ambos snapshots.

El orden de las filas del resultado no forma parte del contrato.

Los snapshots de entrada no deben modificarse.

## 5. Clasificación de operaciones

| Operación | Snapshot anterior | Snapshot actual | Condición |
|---|---|---|---|
| INSERT | No existe | Existe | Nueva llave natural. |
| UPDATE | Existe | Existe | Hashes diferentes. |
| DELETE | Existe | No existe | Llave natural eliminada. |
| UNCHANGED | Existe | Existe | Hashes iguales. |

### 5.1. Representación de hashes

| Operación | previous_hash | current_hash |
|---|---|---|
| INSERT | None | SHA-256 actual |
| UPDATE | SHA-256 anterior | SHA-256 actual |
| DELETE | SHA-256 anterior | None |
| UNCHANGED | SHA-256 anterior | SHA-256 actual idéntico |

Los valores ausentes deben representar una ausencia real y no una cadena vacía ni las cadenas literales "None", "NULL" o "nan".

Si Pandas representa una ausencia mediante un marcador nulo equivalente, el pipeline deberá convertirlo a None antes de persistirlo en SQLite.

## 6. Escenarios obligatorios

### Primera extracción

El snapshot anterior estará vacío, pero conservará el esquema esperado, incluyendo row_hash.

Todos los registros del snapshot actual deberán clasificarse como INSERT.

### Extracción sin modificaciones

Cuando ambos snapshots contengan las mismas llaves naturales y hashes, todos los registros deberán clasificarse como UNCHANGED.

### Extracción con modificaciones

El resultado podrá contener simultáneamente operaciones INSERT, UPDATE, DELETE y UNCHANGED.

### Snapshot actual vacío

Todos los registros del snapshot anterior deberán clasificarse como DELETE.

El motor CDC deberá admitir este escenario. La decisión de autorizar una eliminación masiva en producción corresponde al pipeline de extracción.

### Ambos snapshots vacíos

La función deberá devolver un DataFrame vacío con las cuatro columnas de salida establecidas.

### Cambio incompatible de esquema

El motor deberá rechazar la comparación mediante ValueError.

La evolución automática de esquemas queda fuera del alcance de esta versión.

## 7. Validaciones y manejo de errores

El motor deberá rechazar mediante ValueError:

- Llaves naturales inexistentes.
- Llaves naturales nulas, vacías o duplicadas.
- Columnas duplicadas.
- Esquemas incompatibles.
- Ausencia de row_hash en snapshots previamente procesados.
- Hashes ausentes o inválidos en registros existentes.

No se deberán corregir, eliminar ni imputar silenciosamente registros inválidos.

El pipeline será responsable de capturar los errores, detener la extracción y revertir cualquier modificación no confirmada.

## 8. Consistencia de conteos

Sean:

- P: cantidad de registros anteriores.
- C: cantidad de registros actuales.
- I: inserciones.
- U: actualizaciones.
- D: eliminaciones.
- S: registros sin cambios.

Deben cumplirse las siguientes relaciones:

    C = P + I - D

    C = I + U + S

    P = U + D + S

    Total CDC = I + U + D + S

Todos los conteos deben ser enteros no negativos.

## 9. Persistencia

El pipeline almacenará el estado vigente de cada dataset en su tabla de snapshot correspondiente.

Las operaciones INSERT, UPDATE y DELETE serán almacenadas en cdc_changes.

Las operaciones UNCHANGED no serán almacenadas individualmente en el historial, pero su cantidad deberá registrarse en extraction_metadata.

El historial conservará los identificadores, tipos de cambio y hashes correspondientes. No almacenará versiones completas de los registros históricos.

Por lo tanto, el historial proporciona trazabilidad de cambios, pero no permite reconstruir por sí solo todos los snapshots anteriores.

## 10. Atomicidad

El pipeline será responsable de ejecutar las operaciones de ambos datasets dentro de una misma transacción EXTRACTED.

Ante cualquier error durante la persistencia o validación, deberán revertirse los cambios no confirmados de ambos datasets.

El motor CDC no ejecutará commit ni rollback.

## 11. Reproducibilidad entre entornos

El hash de archivo utilizado en RAW representa la integridad física de los bytes originales.

El hash por registro utilizado en CDC representa los valores de cada registro mediante una serialización determinista.

Durante el desarrollo se identificaron diferencias entre los archivos originales de ambos integrantes ocasionadas por saltos de línea CRLF y LF.

La normalización temporal de estos saltos produjo hashes de archivo coincidentes.

Los archivos RAW originales se conservarán sin modificaciones.

Antes de aprobar la integración, se comprobará si los hashes por registro coinciden entre ambos entornos. Si existen diferencias ocasionadas por saltos de línea dentro de campos de texto, cualquier política adicional de normalización deberá acordarse y documentarse explícitamente.

## 12. Criterios de aceptación

- Las tres funciones públicas respetan las firmas establecidas.
- Los resultados CDC respetan los nombres y orden de las columnas.
- Las cuatro operaciones se clasifican correctamente.
- Los snapshots vacíos se procesan correctamente.
- Los hashes son deterministas.
- Las entradas no se modifican.
- Las pruebas unitarias del motor CDC son exitosas.
- Las pruebas unitarias del pipeline son exitosas.
- La integración permite ejecutar ambos datasets correctamente.
- Una segunda extracción sin modificaciones no genera nuevos cambios efectivos.
- Las simulaciones de cambios producen los conteos esperados.
- Un fallo de persistencia permite revertir la transacción completa.
- Ruff no presenta observaciones pendientes en los módulos desarrollados.

## 13. Control de versiones

Cualquier modificación de las interfaces públicas, la serialización de hashes, los esquemas de salida o las reglas de clasificación deberá acordarse entre ambos responsables.

Los cambios deberán documentarse y someterse a revisión mediante GitHub antes de integrarse a develop.