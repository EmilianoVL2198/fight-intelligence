# Fight Intelligence — Transformación MASTER

## Contrato y alcance

TRANSFORMED v1.0, rama `feature/fight-transformation`, base `7a57673`.
`transform_master(dataframe: pd.DataFrame) -> pd.DataFrame` recibe un snapshot
TEXT de EXTRACTED con 93 atributos y `row_hash`. Devuelve 107 columnas con
RangeIndex, preservando el orden de filas, claves y hashes. No escribe archivos,
no consulta SQLite y no modifica la entrada. El orquestador ordena al publicar,
verifica hashes contra el payload y valida referencias y resultados deportivos.

## Reglas

El esquema explícito `_MASTER_SCHEMA` reproduce el orden y tipos del contrato.
Se rechazan columnas faltantes, adicionales o duplicadas, claves naturales
vacías o duplicadas, hashes que no sean 64 hexadecimales minúsculos y valores
no textuales no nulos. Se admiten nulos escalares como ausencia. Los IDs no
vacíos se preservan literalmente; los vacíos o solo espacios se representan
como nulos, incluido winner_id (aclaración acordada). Los textos restantes
normalizan CRLF y CR a LF, sin recortar espacios ni alterar capitalización.
No se interpretan NA/None literales como nulos.

Fechas ISO estrictas, representables en datetime64[ns]; title_fight solo 0/1.
Conteos Int64 no negativos, sin truncamiento; se admiten representaciones
numéricas matemáticamente enteras. Float64 finitos; medidas positivas, tasas
no negativas y porcentajes 0–100. Los errores indican columna y valor.
No se imputan valores ni se eliminan filas. Las estaturas originales se
conservan como texto y se validan pies/pulgadas (0–11 pulgadas y altura positiva).

## Derivadas en orden contractual

| Columna | Tipo | Regla |
|---|---|---|
| r_height_cm | Float64 | (pies × 12 + pulgadas) × 2.54 |
| r_weight_kg | Float64 | libras × 0.45359237 |
| r_reach_cm | Float64 | pulgadas × 2.54 |
| b_height_cm | Float64 | misma regla |
| b_weight_kg | Float64 | misma regla |
| b_reach_cm | Float64 | misma regla |
| finish_time_seconds | Int64 | minutos × 60 + segundos |
| fight_duration_seconds | Int64 | asaltos anteriores + tiempo final |
| duration_unresolved | boolean | duración total nula |
| all_fight_stats_zero | boolean | 44 acumuladas presentes y cero |
| fight_stats_available | boolean | 44 presentes, no todas cero y rounds_fought > 0 |
| r_all_career_stats_zero | boolean | ocho tasas rojas presentes y cero |
| b_all_career_stats_zero | boolean | ocho tasas azules presentes y cero |

Los ocho atributos de carrera son slpm, str_acc, sapm, str_def, td_avg,
td_acc, td_def y sub_avg. Los indicadores de ceros son falsos ante ausencia.
Disponibilidad no certifica completitud semántica; las tasas de carrera no
son necesariamente mediciones históricas a fecha del combate.

## Duración histórica

Se reconoce una gramática finita con lista de minutos y cantidad de asaltos
regulares y OT/2OT; se valida la longitud de la lista y cada límite positivo.
Unlimited Rnd (N) admite espacios repetidos y cualquier asalto positivo;
No Time Limit solo admite el primero. No se usa rounds_fought para duración.
Un tiempo interpretable conserva su conversión aunque el formato sea
incompatible. Tiempo inválido, formato desconocido, ausencia o asalto
incompatible producen duración nula. Un finish_round no numérico,
fraccionario o negativo genera ValueError; cero genera duración no resuelta.
No se sustituye ausencia por cero. Se admiten tiempos finales 0:00 válidos.

## Pruebas y evidencia de ejecución

Entorno auxiliar: Python 3.13.5, pandas 2.2.3. Se ejecutaron 95 pruebas
unitarias con éxito. Se realizó además una prueba experimental sobre el CSV
recibido, leído mediante read_raw_csv y enriquecido con add_row_hashes del
repositorio, simulando la estructura de EXTRACTED sin persistir datos.

| Métrica | Resultado observado |
|---|---:|
| Filas | 11441 |
| Columnas entrada/salida | 94 / 107 |
| Formatos históricos | 36 |
| Duración no resuelta | 0 |
| Duración mínima/máxima (s) | 2 / 5400 |
| all_fight_stats_zero | 332 |
| fight_stats_available | 11109 |
| r_all_career_stats_zero | 264 |
| b_all_career_stats_zero | 427 |
| winner_id nulo | 203 |

Se comprobó igualdad de claves y hashes, no mutación y reproducibilidad
lógica entre dos ejecuciones. SHA-256 de MASTER:
`2fbfe9a0590d856c5598dcc88677789b217efe0e451c39b6f6e8eb57f6117d46`.

## Validación pendiente en entorno de referencia

```bash
python -m ruff format Utilidades/fight_transformation.py tests/test_fight_transformation.py
python -m ruff check Utilidades/fight_transformation.py tests/test_fight_transformation.py
python -m pytest tests/test_fight_transformation.py -q
python -m pytest -q
```

Las validaciones de Ruff del módulo, Python 3.12/pandas 3.1.1,
lectura real de EXTRACTED y roundtrip PyArrow fueron completadas.
Los resultados se documentan en la siguiente sección.
Queda pendiente la prueba conjunta con el orquestador TRANSFORMED.
No se modifica el contrato compartido.

---

## Validación integral en el entorno del proyecto

Fecha: 28 de noviembre de 2026.

### Entorno de ejecución

- Sistema operativo: Linux Mint.
- Python: 3.12.3.
- Pandas: 3.1.1.
- PyArrow: 26.0.1.

### Pruebas automatizadas

| Validación | Resultado |
|---|---|
| Pruebas unitarias MASTER | 95/95 aprobadas |
| Tiempo de pruebas MASTER | 7.80 segundos |
| Pruebas generales | 321/321 aprobadas |
| Tiempo de pruebas generales | 8.77 segundos |
| Ruff check del módulo y pruebas | Aprobado |
| Ruff format del módulo y pruebas | Aprobado |

### Resultados con datos reales

| Indicador | Resultado |
|---|---:|
| Registros de entrada | 11441 |
| Columnas de entrada | 94 |
| Registros de salida | 11441 |
| Columnas de salida | 107 |
| Columnas derivadas | 13 |
| Registros eliminados | 0 |
| Tiempo de transformación | 12.7709 s |
| Duraciones no resueltas | 0 |
| Estadísticas de combate en cero | 332 |
| Estadísticas disponibles | 11109 |
| Estadísticas de carrera rojas en cero | 264 |
| Estadísticas de carrera azules en cero | 427 |
| Ganadores nulos | 203 |
| Duración mínima | 2 s |
| Duración máxima | 5400 s |

### Esquema de salida

| Tipo | Columnas |
|---|---:|
| Int64 | 48 |
| Float64 | 26 |
| string | 24 |
| boolean | 6 |
| datetime64[ns] | 3 |
| Total | 107 |

### Validación Parquet

- Motor: PyArrow.
- Compresión: Snappy.
- Tamaño: 2587575 bytes.
- Escritura y lectura: aprobadas.
- Igualdad del DataFrame recuperado: aprobada.

SHA-256 del archivo temporal generado:

`7dccf99fcd591054a202241bc2f3769673e82e2064d4cbcfab5fd986b8c181a3`

El hash corresponde al archivo generado durante esta
ejecución y no constituye una garantía de igualdad
binaria entre diferentes entornos o versiones.

### Integridad y reproducibilidad

- Ingesta RAW: aprobada.
- Extracción CDC: aprobada.
- Integridad SQLite EXTRACTED: aprobada.
- Preservación de registros: aprobada.
- Preservación de llaves naturales: aprobada.
- Preservación de row_hash: aprobada.
- Ausencia de mutación del DataFrame: aprobada.
- Reproducibilidad lógica: aprobada.
- Integridad de los CSV originales: aprobada.
- Integridad de RAW y EXTRACTED: aprobada.
- Eliminación de archivos temporales: aprobada.

### Limitaciones y observaciones

La validación se realizó utilizando bases SQLite y
archivos Parquet temporales, sin modificar las bases
oficiales del proyecto.

La prueba valida la transformación MASTER, pero no
sustituye la validación conjunta del orquestador
TRANSFORMED ni de la transformación FIGHTER.

La revisión global de Ruff detectó 10 observaciones
de lint y 6 archivos pendientes de formateo fuera
del alcance de esta contribución. No se modificaron
dichos archivos.

**Resultado final: VALIDACIÓN INTEGRAL MASTER APROBADA.**
