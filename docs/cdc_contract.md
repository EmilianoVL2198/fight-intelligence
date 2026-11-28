# Fight Intelligence — CDC Interface Contract

**Versión:** 1.1\
**Fecha de actualización:** 27 de noviembre de 2026\
**Capa:** EXTRACTED\
**Estado:** Validado, aprobado conjuntamente e integrado en develop (e57d01b).\
**Responsables:** Emiliano Villalobos Luevano y Jhonatan Enrique Diaz Campos.

## 1. Objetivo

Establecer las especificaciones técnicas y las interfaces de comunicación entre el motor Change Data Capture (CDC) y el pipeline de extracción de Fight Intelligence.

El contrato establece las condiciones necesarias para que ambos componentes puedan desarrollarse, probarse e integrarse de manera independiente, manteniendo la consistencia, trazabilidad y reproducibilidad de los datos.

## 2. Alcance

El mecanismo CDC se basa en la comparación de snapshots mediante llaves naturales y hashes SHA-256 por registro.

No se utilizan fechas de modificación como mecanismo de detección de cambios, debido a que los datasets originales no proporcionan un atributo confiable para este propósito.

| Origen RAW | Destino EXTRACTED | Llave natural |
|---|---|---|
| raw_master | extracted_master | fight_id |
| raw_fighter | extracted_fighter | fighter_id |

## 3. Responsabilidades

### 3.1. Extraction Pipeline — Utilidades/extraction.py

- Recuperar los registros y metadatos de RAW.
- Administrar las conexiones SQLite.
- Recuperar los snapshots anteriores.
- Validar la estructura de las tablas de origen y destino.
- Impedir que row_hash forme parte de los atributos originales de RAW.
- Invocar las funciones públicas del motor CDC.
- Registrar los metadatos de extracción.
- Persistir el historial de cambios.
- Actualizar los snapshots mediante operaciones incrementales.
- Validar la consistencia de los resultados.
- Administrar las transacciones, confirmaciones y rollbacks.

### 3.2. CDC Engine — Utilidades/cdc.py

- Validar las llaves naturales.
- Validar la compatibilidad de esquemas.
- Generar hashes deterministas por registro.
- Permitir el recálculo de hashes en snapshots previamente procesados.
- Validar el formato de los hashes existentes.
- Comparar snapshots.
- Clasificar las operaciones CDC.
- Devolver los resultados mediante DataFrames de Pandas.

El motor CDC no debe administrar conexiones SQLite, ejecutar operaciones SQL ni modificar archivos o bases de datos.

## 4. Interfaces públicas

### 4.1. calculate_row_hash

```python
def calculate_row_hash(row: dict[str, str]) -> str:
```

Recibe un diccionario que representa los atributos de un registro y devuelve su hash SHA-256.

**Requisitos:**

- Incluir todos los atributos originales, incluida la llave natural.
- Excluir el atributo técnico row_hash.
- Utilizar una representación JSON determinista.
- Ordenar las claves antes de serializar.
- Conservar los caracteres Unicode.
- Codificar el contenido mediante UTF-8.
- Devolver una cadena hexadecimal de 64 caracteres en minúsculas.
- No modificar el diccionario recibido.

Los valores originales deben conservarse como texto. No se deben convertir automáticamente cadenas vacías, números, fechas ni otros atributos.

#### Configuración de serialización

La configuración oficial para generar los hashes por registro será:

```python
filtered_row = {
    key: value
    for key, value in row.items()
    if key != "row_hash"
}

serialized_row = json.dumps(
    filtered_row,
    sort_keys=True,
    ensure_ascii=False,
    separators=(",", ":"),
)

return hashlib.sha256(
    serialized_row.encode("utf-8")
).hexdigest()
```

Los parámetros de serialización forman parte del contrato y deberán mantenerse estables entre ejecuciones.

| Parámetro | Propósito |
|---|---|
| sort_keys=True | Independencia del orden de los atributos. |
| ensure_ascii=False | Conservación de caracteres Unicode. |
| separators=(",", ":") | Serialización compacta y consistente. |
| encode("utf-8") | Codificación reproducible. |
| hexdigest() | Representación hexadecimal del SHA-256. |

Cualquier modificación de esta configuración deberá acordarse entre ambos responsables, ya que podría generar diferencias en los hashes de registros cuyos valores originales no hayan cambiado.

### 4.2. add_row_hashes

```python
def add_row_hashes(
    dataframe: pd.DataFrame,
    primary_key: str,
) -> pd.DataFrame:
```

Recibe un DataFrame con los atributos originales y el nombre de su llave natural.

Devuelve un nuevo DataFrame que contiene los atributos originales y una columna técnica denominada row_hash.

**Requisitos:**

- Conservar la cantidad de registros.
- Conservar los valores originales.
- Conservar las columnas originales y su orden.
- Conservar el índice del DataFrame.
- Agregar row_hash como última columna cuando no exista previamente.
- Validar la existencia de la llave natural.
- Rechazar llaves naturales nulas, vacías o duplicadas.
- Rechazar llaves compuestas exclusivamente por espacios en blanco.
- Rechazar llaves naturales que no sean cadenas de texto.
- Impedir el uso de row_hash como llave natural.
- No modificar el DataFrame recibido.
- Admitir DataFrames vacíos con un esquema válido.

#### Recálculo de hashes

El motor CDC permite recalcular la columna row_hash de un snapshot previamente procesado.

Cuando esta columna exista, su valor anterior deberá excluirse del cálculo y sustituirse por el hash generado a partir de los atributos originales.

El recálculo no deberá modificar los demás atributos ni generar columnas técnicas duplicadas.

Si los atributos originales permanecen sin cambios, los hashes recalculados deberán coincidir con los generados anteriormente.

La responsabilidad de impedir que row_hash forme parte de los atributos originales de RAW corresponde exclusivamente al pipeline de extracción.

#### Dimensiones esperadas para los datasets iniciales

| Dataset | Entrada | Salida |
|---|---|---|
| master | 11,441 × 93 | 11,441 × 94 |
| fighter | 4,581 × 16 | 4,581 × 17 |

Estas dimensiones corresponden a los datasets iniciales del proyecto y podrán variar cuando se incorporen, modifiquen o eliminen registros.

### 4.3. detect_changes

```python
def detect_changes(
    previous: pd.DataFrame,
    current: pd.DataFrame,
    primary_key: str,
) -> pd.DataFrame:
```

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

#### Alcance de la validación de hashes

La función detect_changes deberá comprobar que los hashes existentes:

- No sean nulos.
- Sean cadenas de texto.
- Contengan exactamente 64 caracteres.
- Utilicen exclusivamente caracteres hexadecimales en minúsculas.

La función detect_changes no está obligada a recalcular los hashes ni a comprobar que estos correspondan criptográficamente con los atributos originales de cada registro.

El motor confía en que los snapshots recibidos fueron procesados correctamente mediante add_row_hashes y que sus hashes no fueron alterados posteriormente.

La comprobación de integridad del snapshot persistido corresponde al pipeline de extracción.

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

El motor CDC utilizará None para representar los hashes ausentes.

Si Pandas representa una ausencia mediante un marcador nulo equivalente, el pipeline deberá convertirlo a None antes de persistirlo en SQLite.

## 6. Escenarios obligatorios

### 6.1. Primera extracción

El snapshot anterior estará vacío, pero conservará el esquema esperado, incluyendo row_hash.

Todos los registros del snapshot actual deberán clasificarse como INSERT.

### 6.2. Extracción sin modificaciones

Cuando ambos snapshots contengan las mismas llaves naturales y hashes, todos los registros deberán clasificarse como UNCHANGED.

### 6.3. Extracción con modificaciones

El resultado podrá contener simultáneamente operaciones INSERT, UPDATE, DELETE y UNCHANGED.

### 6.4. Snapshot actual vacío

Todos los registros del snapshot anterior deberán clasificarse como DELETE.

El motor CDC deberá admitir este escenario.

La decisión de autorizar una eliminación masiva en producción corresponde al pipeline de extracción.

### 6.5. Ambos snapshots vacíos

La función deberá devolver un DataFrame vacío con las cuatro columnas de salida establecidas.

### 6.6. Cambio incompatible de esquema

El motor deberá rechazar la comparación mediante ValueError.

La evolución automática de esquemas queda fuera del alcance de esta versión.

### 6.7. Diferente orden de registros o columnas

Las diferencias en el orden de los registros o atributos no deberán generar operaciones UPDATE cuando las llaves naturales y los valores originales permanezcan sin cambios.

### 6.8. Recálculo de hashes

Cuando se procese nuevamente un snapshot mediante add_row_hashes sin modificar sus atributos originales, los hashes resultantes deberán coincidir con los anteriores.

## 7. Validaciones y manejo de errores

El motor CDC distinguirá entre errores de estructura, errores de valor y errores de tipo.

### 7.1. ValueError

Se utilizará para rechazar:

- Llaves naturales inexistentes.
- Llaves naturales nulas, vacías o duplicadas.
- Llaves compuestas exclusivamente por espacios en blanco.
- Columnas duplicadas.
- Nombres de columnas vacíos.
- Uso de row_hash como llave natural.
- Esquemas incompatibles.
- Ausencia de row_hash en snapshots previamente procesados.
- Hashes nulos.
- Hashes con longitud incorrecta.
- Hashes con caracteres ajenos al formato hexadecimal en minúsculas.

### 7.2. TypeError

Se utilizará para rechazar:

- Nombres de atributos que no sean cadenas de texto.
- Valores originales incompatibles con el contrato RAW.
- Llaves naturales que no sean cadenas de texto.
- Hashes no nulos que no sean cadenas de texto.

### 7.3. Responsabilidad del pipeline

No se deberán corregir, eliminar ni imputar silenciosamente registros inválidos.

El pipeline será responsable de capturar los errores, detener la extracción y revertir cualquier modificación no confirmada.

Tanto ValueError como TypeError, así como cualquier otro error que impida completar correctamente la extracción, deberán provocar el rollback de la transacción correspondiente.

## 8. Consistencia de conteos

Sean:

- P: cantidad de registros anteriores.
- C: cantidad de registros actuales.
- I: inserciones.
- U: actualizaciones.
- D: eliminaciones.
- S: registros sin cambios.

Deben cumplirse las siguientes relaciones:

```text
C = P + I - D

C = I + U + S

P = U + D + S

Total CDC = I + U + D + S
```

Todos los conteos deben ser enteros no negativos.

El pipeline deberá validar estas relaciones antes de confirmar una extracción.

## 9. Persistencia

El pipeline almacenará el estado vigente de cada dataset en su tabla de snapshot correspondiente.

### 9.1. Tablas de almacenamiento

| Tabla | Responsabilidad |
|---|---|
| extracted_master | Snapshot vigente de combates. |
| extracted_fighter | Snapshot vigente de peleadores. |
| extraction_metadata | Metadatos y conteos de cada extracción. |
| cdc_changes | Historial de cambios efectivos. |

### 9.2. Historial de cambios

Las operaciones INSERT, UPDATE y DELETE serán almacenadas en cdc_changes.

Las operaciones UNCHANGED no serán almacenadas individualmente en el historial, pero su cantidad deberá registrarse en extraction_metadata.

Cada cambio persistido deberá estar asociado con un identificador de extracción válido.

El historial conservará los identificadores, tipos de cambio y hashes correspondientes. No almacenará versiones completas de los registros históricos.

Por lo tanto, el historial proporciona trazabilidad de cambios, pero no permite reconstruir por sí solo todos los snapshots anteriores.

### 9.3. Actualización incremental

El pipeline aplicará las operaciones CDC de la siguiente manera:

| Operación CDC | Acción sobre el snapshot |
|---|---|
| INSERT | Insertar el registro actual. |
| UPDATE | Actualizar el registro existente. |
| DELETE | Eliminar el registro anterior. |
| UNCHANGED | Conservar el registro sin modificaciones. |

El snapshot resultante deberá corresponder con el estado actual de RAW, incluyendo los hashes generados por el motor CDC.

### 9.4. Trazabilidad

Cada extracción exitosa deberá registrar la referencia a la ingesta RAW correspondiente mediante:

- raw_ingestion_id.
- source_sha256.
- Tabla de origen.
- Tabla de destino.
- Fecha y hora de extracción en UTC.
- Conteos de registros y operaciones CDC.
- Estado de la extracción.

La relación entre los metadatos RAW y EXTRACTED será lógica, debido a que ambas capas utilizan archivos SQLite independientes.

## 10. Atomicidad

El pipeline será responsable de ejecutar las operaciones de ambos datasets dentro de una misma transacción EXTRACTED.

La transacción deberá incluir:

- Registro de metadatos.
- Persistencia del historial CDC.
- Actualización de snapshots.
- Validación de resultados.

Ante cualquier error durante la persistencia o validación, deberán revertirse los cambios no confirmados de ambos datasets.

El motor CDC no ejecutará commit ni rollback.

Las funciones auxiliares de persistencia no deberán confirmar transacciones de manera independiente. El control transaccional corresponderá al orquestador del pipeline.

## 11. Reproducibilidad entre entornos

El hash de archivo utilizado en RAW representa la integridad física de los bytes originales.

El hash por registro utilizado en CDC representa los valores de cada registro mediante una serialización determinista.

Durante el desarrollo se identificaron diferencias entre los archivos originales de ambos integrantes ocasionadas por saltos de línea CRLF y LF.

La normalización temporal de estos saltos produjo hashes de archivo coincidentes.

Los archivos RAW originales se conservarán sin modificaciones.

La comparación se realizó: FIGHTER coincide y MASTER presenta diferencias por 406 registros con CRLF internos en `details`. La normalización exclusivamente diagnóstica en memoria reproduce la huella del otro entorno. Véase [extracted_integration.md](extracted_integration.md).

### 11.1. Huella global del snapshot

Para facilitar esta comprobación se utilizará una huella global calculada a partir de los pares de llaves naturales y hashes individuales.

El procedimiento será:

1. Recuperar los datos originales mediante read_raw_csv.
2. Generar los hashes mediante add_row_hashes.
3. Ordenar los registros por su llave natural.
4. Seleccionar únicamente la llave natural y row_hash.
5. Serializar los pares mediante JSON.
6. Calcular el SHA-256 de la representación resultante.

```python
ordered = hashed.sort_values(primary_key)

records = list(
    ordered[[primary_key, "row_hash"]]
    .itertuples(index=False, name=None)
)

serialized = json.dumps(
    records,
    ensure_ascii=False,
    separators=(",", ":"),
).encode("utf-8")

fingerprint = hashlib.sha256(
    serialized
).hexdigest()
```

La huella global será utilizada como mecanismo de verificación de reproducibilidad entre entornos.

No sustituye al hash físico del archivo RAW ni a los hashes individuales utilizados por el motor CDC.

### 11.2. Tratamiento de discrepancias

Si las huellas globales no coinciden, deberán identificarse los registros y atributos responsables de las diferencias.

Si existen diferencias ocasionadas por saltos de línea dentro de campos de texto, cualquier política adicional de normalización deberá acordarse y documentarse explícitamente.

No se aplicarán normalizaciones silenciosas a los atributos originales.

## 12. Criterios de aceptación

### 12.1. Motor CDC

- Las tres funciones públicas respetan las firmas establecidas.
- Los hashes son deterministas.
- La serialización respeta la configuración oficial.
- Los valores originales se conservan.
- Las entradas no se modifican.
- El recálculo de hashes funciona correctamente.
- Los resultados CDC respetan los nombres y orden de las columnas.
- Las cuatro operaciones se clasifican correctamente.
- Los hashes ausentes se representan correctamente.
- Las excepciones respetan las reglas establecidas.

### 12.2. Pruebas automatizadas del motor CDC

La suite de pruebas deberá cubrir, como mínimo:

- Generación determinista de SHA-256.
- Independencia del orden de los atributos.
- Preservación de valores originales.
- Recálculo de hashes existentes.
- Validación de llaves naturales.
- Validación de tipos de datos.
- Primera extracción.
- Extracción sin modificaciones.
- Cambios mixtos.
- Eliminación total.
- Ambos snapshots vacíos.
- Esquemas incompatibles.
- Diferente orden de columnas y registros.
- Llaves naturales inválidas en ambos snapshots.
- Ausencia de row_hash.
- Hashes nulos, inválidos o de tipo incorrecto.
- Correspondencia exacta de previous_hash y current_hash.
- Ausencia de mutaciones en los DataFrames originales.
- Nombres y orden de las cuatro columnas de salida.

### 12.3. Pipeline de extracción

- Las tablas EXTRACTED se crean correctamente.
- Los snapshots conservan los atributos originales.
- Los metadatos permiten identificar la ingesta RAW correspondiente.
- Los cambios efectivos se almacenan correctamente.
- Los registros UNCHANGED no generan escrituras innecesarias sobre el snapshot.
- Los conteos CDC cumplen las relaciones de consistencia.
- Los snapshots resultantes coinciden con el estado actual de RAW.
- Las pruebas unitarias del pipeline son exitosas.

### 12.4. Integración

- La integración permite ejecutar ambos datasets correctamente.
- La primera extracción genera las inserciones esperadas.
- Una segunda extracción sin modificaciones no genera nuevos cambios efectivos.
- Las simulaciones de cambios producen los conteos esperados.
- Un fallo de persistencia permite revertir la transacción completa.
- Las huellas globales coinciden entre ambos entornos, o las diferencias se encuentran justificadas y documentadas.
- Todas las pruebas automatizadas conjuntas son exitosas.
- Ruff no presenta observaciones pendientes en los módulos desarrollados.
- Ambos responsables aprueban la implementación mediante revisión cruzada.

### 12.5. Evidencia de integración

Los resultados se consolidan en [extracted_integration.md](extracted_integration.md). La excepción controlada durante el procesamiento de FIGHTER demuestra rollback global sobre snapshots existentes; no constituye por sí sola una prueba de fallo físico de escritura o de commit. La integración fue aprobada conjuntamente. RAW y EXTRACTED conservan los valores originales; la normalización posterior corresponde a TRANSFORMED. Las interfaces de la versión 1.1 no cambian.

## 13. Control de versiones

Cualquier modificación de las interfaces públicas, la serialización de hashes, los esquemas de salida o las reglas de clasificación deberá acordarse entre ambos responsables.

Los cambios deberán documentarse y someterse a revisión mediante GitHub antes de integrarse a develop.

### Historial de versiones

| Versión | Fecha | Descripción |
|---|---|---|
| 1.0 | 27/11/2026 | Definición inicial del contrato CDC y las interfaces de integración. |
| 1.1 | 27/11/2026 | Formalización de la serialización JSON, autorización del recálculo de hashes, distinción de excepciones, delimitación de responsabilidades, verificación de reproducibilidad y ampliación de los criterios de aceptación. |

---

**Proyecto:** Fight Intelligence — Combat Sports Analytics\
**Capa:** EXTRACTED\
**Documento:** docs/cdc_contract.md\
**Versión vigente propuesta:** 1.1
