# Fight Intelligence — CDC Engine

## 1. Introducción

El motor Change Data Capture (CDC) forma parte de la capa EXTRACTED del proyecto Fight Intelligence — Combat Sports Analytics.

Su propósito es identificar cambios entre diferentes versiones de los datasets mediante la comparación de snapshots, utilizando llaves naturales y hashes SHA-256 por registro.

La implementación se encuentra en `Utilidades/cdc.py` y sigue las especificaciones del contrato CDC v1.1.

## 2. Objetivos

- Identificar inserciones, actualizaciones y eliminaciones.
- Reconocer registros que permanecen sin modificaciones.
- Garantizar la generación determinista de hashes.
- Preservar los valores originales de la capa RAW.
- Facilitar la integración con la infraestructura de extracción incremental.
- Mantener separadas las responsabilidades de detección, persistencia y orquestación.

## 3. Arquitectura

El motor CDC se integra dentro del siguiente flujo de procesamiento:

CSV → RAW → EXTRACTED → TRANSFORMED → SERVING → ANALYTICS

La capa RAW conserva los atributos originales como texto. El motor CDC recibe snapshots mediante DataFrames de Pandas y genera los resultados necesarios para que la infraestructura de extracción gestione los cambios detectados.

El motor no establece conexiones directas con SQLite, no realiza operaciones de persistencia y no modifica los archivos originales.

## 4. Interfaz pública

### 4.1. calculate_row_hash

Firma:

`calculate_row_hash(row: dict[str, str]) -> str`

Genera un hash SHA-256 determinista a partir de los atributos de un registro.

Características:

- Incluye la llave natural como parte del contenido.
- Excluye el atributo técnico `row_hash`.
- Conserva los valores originales como texto.
- No modifica el diccionario recibido.
- Devuelve una cadena hexadecimal de 64 caracteres en minúsculas.

### 4.2. add_row_hashes

Firma:

`add_row_hashes(dataframe: pd.DataFrame, primary_key: str) -> pd.DataFrame`

Genera un hash individual para cada registro del snapshot.

Devuelve un nuevo DataFrame que conserva las columnas originales e incorpora el atributo técnico `row_hash`.

Si la columna `row_hash` ya existe, sus valores se recalculan.

La infraestructura de extracción es responsable de impedir que `row_hash` forme parte de los atributos originales de RAW.

### 4.3. detect_changes

Firma:

`detect_changes(previous: pd.DataFrame, current: pd.DataFrame, primary_key: str) -> pd.DataFrame`

Compara dos snapshots previamente procesados mediante `add_row_hashes`.

El DataFrame resultante contiene exactamente las siguientes columnas, en este orden:

| Columna | Descripción |
|---|---|
| record_id | Identificador natural del registro. |
| change_type | Operación CDC detectada. |
| previous_hash | Hash del snapshot anterior. |
| current_hash | Hash del snapshot actual. |

Los resultados se ordenan por identificador natural.

Los hashes inexistentes se representan mediante `None`.

## 5. Serialización determinista

Para garantizar la reproducibilidad del hashing se utiliza la siguiente configuración:

| Parámetro | Configuración |
|---|---|
| Algoritmo | SHA-256 |
| Formato de serialización | JSON |
| sort_keys | True |
| ensure_ascii | False |
| separators | (",", ":") |
| Codificación | UTF-8 |
| Representación final | Hexadecimal en minúsculas |
| Longitud | 64 caracteres |

El orden original de los atributos no afecta el resultado debido al ordenamiento de las claves durante la serialización.

No se realizan conversiones numéricas, normalizaciones, imputaciones ni modificaciones de los valores originales.

Por ejemplo, los valores "155" y "155.0" se consideran diferentes. Asimismo, una cadena vacía y el texto "NULL" representan contenidos distintos.

## 6. Clasificación de operaciones CDC

| Operación | Snapshot anterior | Snapshot actual | Condición |
|---|---|---|---|
| INSERT | Ausente | Presente | Nuevo identificador. |
| UPDATE | Presente | Presente | Hashes diferentes. |
| DELETE | Presente | Ausente | Identificador ausente en el snapshot actual. |
| UNCHANGED | Presente | Presente | Hashes iguales. |

Una modificación de la llave natural se interpreta como la eliminación del identificador anterior y la inserción del nuevo identificador.

La operación DELETE representa la ausencia de un registro en el snapshot actual y no necesariamente una eliminación definitiva en el sistema de origen.

## 7. Validaciones y manejo de errores

El motor realiza las siguientes validaciones:

- Existencia de la llave natural.
- Ausencia de identificadores nulos.
- Ausencia de identificadores vacíos.
- Ausencia de identificadores duplicados.
- Identificadores de tipo texto.
- Nombres de columnas válidos y únicos.
- Compatibilidad de esquemas entre snapshots.
- Existencia de la columna `row_hash`.
- Ausencia de hashes nulos.
- Formato hexadecimal válido de 64 caracteres en minúsculas.

Se utiliza `ValueError` para representar valores o estructuras inválidas y `TypeError` para representar tipos de datos incompatibles.

Se permiten snapshots vacíos siempre que conserven el esquema correspondiente.

El orden de las columnas y de los registros no afecta la clasificación de cambios.

## 8. Responsabilidad sobre los hashes

La función `detect_changes` valida el formato de los hashes recibidos, pero no vuelve a calcularlos a partir de los atributos originales.

Por lo tanto, confía en que los snapshots fueron procesados correctamente mediante `add_row_hashes`.

Si un registro es modificado después de calcular su hash, será responsabilidad del componente que prepara el snapshot recalcularlo antes de ejecutar la detección.

Esta decisión evita repetir innecesariamente el proceso de hashing durante la comparación.

## 9. Complejidad computacional

La generación de hashes depende de la cantidad de registros, atributos y longitud de sus valores. El ordenamiento de las claves durante la serialización también contribuye al costo computacional.

La detección de cambios utiliza diccionarios para relacionar identificadores naturales con sus hashes.

Las búsquedas en los diccionarios tienen un costo promedio constante.

El recorrido de los snapshots y la comparación de identificadores tienen un costo lineal promedio respecto a la cantidad de registros.

El ordenamiento final de los identificadores introduce un costo adicional de O(k log k), donde k representa la cantidad de identificadores distintos presentes en ambos snapshots.

El motor requiere memoria adicional para almacenar los diccionarios y los resultados de la comparación.

## 10. Pruebas automatizadas

Las pruebas se encuentran en `tests/test_cdc.py`.

| Función | Pruebas aprobadas |
|---|---:|
| calculate_row_hash | 20 |
| add_row_hashes | 30 |
| detect_changes | 50 |
| Total | 100 |

Las pruebas incluyen escenarios normales, casos límite, entradas inválidas, determinismo, preservación de datos y compatibilidad de esquemas.

Durante la validación del desarrollo se obtuvieron los siguientes resultados:

- Motor CDC: 100 de 100 pruebas aprobadas.
- Suite general del proyecto: 171 de 171 pruebas aprobadas.
- Ruff: sin errores detectados.
- Ruff Format: formato validado.

Tras integrar el orquestador, la suite conjunta reportó 226 pruebas aprobadas y Ruff sin observaciones en los cuatro archivos de extracción y CDC evaluados. Los resultados anteriores corresponden a la rama individual del motor.

## 11. Validación con datasets reales

La validación se realizó utilizando los datasets MASTER y FIGHTER mediante la función `read_raw_csv` de la capa RAW.

| Indicador | MASTER | FIGHTER |
|---|---:|---:|
| Registros | 11,441 | 4,581 |
| Columnas originales | 93 | 16 |
| Columnas con hashing | 94 | 17 |
| Hashes únicos | 11,441 | 4,581 |
| Hashes nulos | 0 | 0 |
| Datos preservados | Sí | Sí |

En total se procesaron 16,022 registros originales.

## 12. Huellas globales y reproducibilidad

La huella global se calcula ordenando los registros mediante su llave natural y seleccionando los pares de identificador y `row_hash`.

Los pares se serializan como una lista JSON compacta, utilizando `ensure_ascii=False`, `separators=(",", ":")` y codificación UTF-8.

Posteriormente se aplica SHA-256 sobre la representación serializada.

### MASTER

Llave natural: `fight_id`

Huella global:

`aef23f5529f0c74d2902792c845d3ca31153661ffc4aadba84a80c0354d34dfd`

### FIGHTER

Llave natural: `fighter_id`

Huella global:

`8813292c7f0daec86d60ff0fa5e6a7f980e9d8a5bce74173689f34d120e7e45a`

Ambas huellas fueron reproducidas correctamente mediante ejecuciones desde la terminal y el notebook.

También se comprobó que reorganizar los registros no modifica las huellas globales.

La comparación entre desarrolladores confirmó la coincidencia de FIGHTER. En MASTER se identificaron 406 registros con CRLF internos en `details`; al normalizarlos exclusivamente en memoria se reprodujo la huella indicada arriba. Las huellas originales no son idénticas. Véase [extracted_integration.md](extracted_integration.md).

## 13. Simulación integral

Se construyeron snapshots modificados artificialmente a partir de los datasets reales.

Las modificaciones se realizaron exclusivamente en memoria.

| Operación | MASTER | FIGHTER | Total |
|---|---:|---:|---:|
| INSERT | 5 | 5 | 10 |
| UPDATE | 10 | 10 | 20 |
| DELETE | 3 | 3 | 6 |
| UNCHANGED | 11,428 | 4,568 | 15,996 |
| Total CDC | 11,446 | 4,586 | 16,032 |

Se identificaron correctamente los 36 cambios efectivos y se verificó la correspondencia de los identificadores afectados.

El 99.78 % de las operaciones correspondió a registros sin modificaciones dentro del escenario simulado.

Este porcentaje representa el potencial de evitar escrituras innecesarias, no una reducción equivalente del tiempo total de procesamiento.

## 14. Consistencia matemática

Se utilizan las siguientes variables:

- P: cantidad de registros anteriores.
- C: cantidad de registros actuales.
- I: inserciones.
- U: actualizaciones.
- D: eliminaciones.
- S: registros sin modificaciones.

Las relaciones verificadas son:

- C = P + I - D
- C = I + U + S
- P = U + D + S
- Total CDC = I + U + D + S

Todas las relaciones fueron verificadas satisfactoriamente para ambos datasets.

## 15. Rendimiento

Las mediciones se realizaron mediante `perf_counter()` en un entorno Linux Mint con Python 3.12.3 y Pandas 3.1.1.

Resultados de una ejecución del notebook:

| Operación | MASTER (s) | FIGHTER (s) |
|---|---:|---:|
| Lectura RAW | 0.4436 | 0.0436 |
| Hashing anterior | 6.9317 | 0.5836 |
| Hashing actual | 14.7064 | 0.9040 |
| Detección CDC | 0.9789 | 0.3631 |
| Total medido | 23.0607 | 1.8944 |

La etapa de generación de hashes representa la mayor parte del tiempo medido.

La detección de cambios procesó aproximadamente 11,692 operaciones por segundo para MASTER y 12,629 para FIGHTER.

Estos resultados corresponden a mediciones experimentales y pueden variar entre ejecuciones.

El total medido representa la suma de las etapas evaluadas, no el tiempo completo del pipeline.

No se incluyen operaciones de persistencia, orquestación ni escritura en bases de datos.

## 16. Notebook de demostración

El archivo `Codes/CDC_DEMO.ipynb` contiene las siguientes secciones:

1. Introducción.
2. Configuración del entorno.
3. Generación determinista de hashes.
4. Demostración de las operaciones CDC.
5. Procesamiento de datasets reales.
6. Huellas globales.
7. Simulación integral.
8. Visualización de resultados.
9. Análisis de rendimiento.
10. Conclusiones.

Las visualizaciones se desarrollaron mediante Plotly y permiten interpretar los resultados del motor CDC.

## 17. Limitaciones

- El motor depende de la estabilidad de las llaves naturales.
- Se requiere un snapshot anterior para comparar versiones. La primera extracción puede utilizar un snapshot vacío con el esquema correspondiente.
- La infraestructura de extracción debe conservar el estado anterior necesario para realizar las comparaciones.
- Los hashes deben recalcularse cuando se modifican los atributos originales.
- La detección de cambios no implica automáticamente su persistencia.
- Los tiempos experimentales no constituyen un benchmark estadístico.
- Las simulaciones no representan modificaciones reales en los archivos originales.

## 18. Conclusiones

El motor CDC implementado permite identificar cambios entre snapshots de manera determinista, modular y reproducible.

Las pruebas automatizadas y las simulaciones sobre los datasets reales respaldan la correcta clasificación de registros y la preservación de los datos originales.

La separación entre detección, persistencia y orquestación facilita la integración con la infraestructura de extracción incremental y contribuye a la mantenibilidad del proyecto Fight Intelligence.