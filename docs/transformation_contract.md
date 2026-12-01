# Fight Intelligence — Contrato técnico TRANSFORMED

**Versión:** 1.0 (aprobado por ambos integrantes; merge a develop pendiente)

**Base:** develop, e57d01b. Python 3.12, pandas 3.1.1, PyArrow 26.0.1.

## 1. Alcance y responsabilidades

A: `feature/transformation`: `Utilidades/transformation_common.py`, `Utilidades/transformation.py`, `tests/test_transformation_common.py`, `tests/test_transformation.py`, `Codes/TRANSFORMACION.ipynb`. B: `feature/fight-transformation`: `Utilidades/fight_transformation.py`, `tests/test_fight_transformation.py`, `docs/fight_transformation.md`. No editar archivos del otro responsable sin acuerdo. B puede usar auxiliares privadas sin depender del módulo de A. Ambos parten del mismo contrato publicado.

## 2. Interfaces

```python
def transform_master(dataframe: pd.DataFrame) -> pd.DataFrame: ...
def transform_fighter(dataframe: pd.DataFrame) -> pd.DataFrame: ...
```

MASTER se importa de `Utilidades.fight_transformation`; FIGHTER de `Utilidades.transformation`. Entrada: snapshot completo con columnas originales y row_hash, valores de SQLite TEXT. Funciones puras, no mutar entrada ni escribir archivos. Salida: mismas filas, mismas claves y hashes asociados, columnas originales en orden de contrato más derivadas en orden indicado. Índice RangeIndex; ordenar por clave natural al publicar. Rechazar columnas faltantes, adicionales o duplicadas, claves vacías o duplicadas y hashes inválidos (64 hex minúsculas). ValueError descriptivo para incumplimientos. No exigir conteos históricos fijos en funciones.

## 3. Reglas comunes

Conservar identificadores y row_hash exactamente, sin recortar ni recalcular. Validar hashes de entrada contra payload original con CDC en orquestador antes de transformar. Otros textos: CRLF y CR a LF, vacíos o solo espacios a nulo; no alterar espacios internos ni capitalización. No tratar cadenas literales NA/None como nulo sin evidencia. Fechas ISO YYYY-MM-DD estrictas; números finitos, conteos enteros no negativos, porcentajes 0–100, medidas físicas positivas, tasas no negativas. Valores no vacíos inválidos: ValueError con columna y ejemplos, excepto duración no resoluble (indicador explícito). No imputar, eliminar filas ni reemplazar ceros. Booleano title_fight: 0/1 únicamente. Mantener height y finish_time como texto, agregar conversiones. Usar tipos nullable pandas; fechas NaT. No redondear conversiones salvo presentación.

## 4. Esquemas de salida

Columnas originales tipificadas, seguidas de row_hash string y derivadas. Las siguientes listas se obtuvieron de los encabezados reales de los CSV.

### MASTER

| Columna | Tipo pandas |
|---|---|
| `fight_id` | `string` |
| `event_id` | `string` |
| `event_name` | `string` |
| `event_date` | `datetime64[ns]` |
| `event_location` | `string` |
| `weight_class` | `string` |
| `title_fight` | `boolean` |
| `winner_id` | `string` |
| `result_status` | `string` |
| `method` | `string` |
| `finish_round` | `Int64` |
| `finish_time` | `string` |
| `time_format` | `string` |
| `referee` | `string` |
| `details` | `string` |
| `bonuses` | `string` |
| `r_fighter_id` | `string` |
| `r_fighter_name` | `string` |
| `r_fighter_nick_name` | `string` |
| `r_height` | `string` |
| `r_weight_lbs` | `Float64` |
| `r_reach_inches` | `Float64` |
| `r_stance` | `string` |
| `r_dob` | `datetime64[ns]` |
| `r_slpm` | `Float64` |
| `r_str_acc` | `Float64` |
| `r_sapm` | `Float64` |
| `r_str_def` | `Float64` |
| `r_td_avg` | `Float64` |
| `r_td_acc` | `Float64` |
| `r_td_def` | `Float64` |
| `r_sub_avg` | `Float64` |
| `b_fighter_id` | `string` |
| `b_fighter_name` | `string` |
| `b_fighter_nick_name` | `string` |
| `b_height` | `string` |
| `b_weight_lbs` | `Float64` |
| `b_reach_inches` | `Float64` |
| `b_stance` | `string` |
| `b_dob` | `datetime64[ns]` |
| `b_slpm` | `Float64` |
| `b_str_acc` | `Float64` |
| `b_sapm` | `Float64` |
| `b_str_def` | `Float64` |
| `b_td_avg` | `Float64` |
| `b_td_acc` | `Float64` |
| `b_td_def` | `Float64` |
| `b_sub_avg` | `Float64` |
| `r_total_kd` | `Int64` |
| `b_total_kd` | `Int64` |
| `r_total_sig_landed` | `Int64` |
| `r_total_sig_atmp` | `Int64` |
| `b_total_sig_landed` | `Int64` |
| `b_total_sig_atmp` | `Int64` |
| `r_total_total_str_landed` | `Int64` |
| `r_total_total_str_atmp` | `Int64` |
| `b_total_total_str_landed` | `Int64` |
| `b_total_total_str_atmp` | `Int64` |
| `r_total_td_success` | `Int64` |
| `r_total_td_atmp` | `Int64` |
| `b_total_td_success` | `Int64` |
| `b_total_td_atmp` | `Int64` |
| `r_total_sub_att` | `Int64` |
| `b_total_sub_att` | `Int64` |
| `r_total_rev` | `Int64` |
| `b_total_rev` | `Int64` |
| `r_total_sig_str_landed_head` | `Int64` |
| `r_total_sig_str_atmp_head` | `Int64` |
| `b_total_sig_str_landed_head` | `Int64` |
| `b_total_sig_str_atmp_head` | `Int64` |
| `r_total_sig_str_landed_body` | `Int64` |
| `r_total_sig_str_atmp_body` | `Int64` |
| `b_total_sig_str_landed_body` | `Int64` |
| `b_total_sig_str_atmp_body` | `Int64` |
| `r_total_sig_str_landed_leg` | `Int64` |
| `r_total_sig_str_atmp_leg` | `Int64` |
| `b_total_sig_str_landed_leg` | `Int64` |
| `b_total_sig_str_atmp_leg` | `Int64` |
| `r_total_sig_str_landed_distance` | `Int64` |
| `r_total_sig_str_atmp_distance` | `Int64` |
| `b_total_sig_str_landed_distance` | `Int64` |
| `b_total_sig_str_atmp_distance` | `Int64` |
| `r_total_sig_str_landed_clinch` | `Int64` |
| `r_total_sig_str_atmp_clinch` | `Int64` |
| `b_total_sig_str_landed_clinch` | `Int64` |
| `b_total_sig_str_atmp_clinch` | `Int64` |
| `r_total_sig_str_landed_ground` | `Int64` |
| `r_total_sig_str_atmp_ground` | `Int64` |
| `b_total_sig_str_landed_ground` | `Int64` |
| `b_total_sig_str_atmp_ground` | `Int64` |
| `r_total_ctrl_seconds` | `Int64` |
| `b_total_ctrl_seconds` | `Int64` |
| `rounds_fought` | `Int64` |
| `row_hash` | `string` |

### FIGHTER

| Columna | Tipo pandas |
|---|---|
| `fighter_id` | `string` |
| `fighter_name` | `string` |
| `fighter_nick_name` | `string` |
| `height` | `string` |
| `weight_lbs` | `Float64` |
| `reach_inches` | `Float64` |
| `stance` | `string` |
| `dob` | `datetime64[ns]` |
| `slpm` | `Float64` |
| `str_acc` | `Float64` |
| `sapm` | `Float64` |
| `str_def` | `Float64` |
| `td_avg` | `Float64` |
| `td_acc` | `Float64` |
| `td_def` | `Float64` |
| `sub_avg` | `Float64` |
| `row_hash` | `string` |

## 5. Derivadas obligatorias

MASTER, en este orden:

| Columna | Tipo | Regla |
|---|---|---|
| r_height_cm | Float64 | (pies × 12 + pulgadas) × 2.54 |
| r_weight_kg | Float64 | r_weight_lbs × 0.45359237 |
| r_reach_cm | Float64 | r_reach_inches × 2.54 |
| b_height_cm | Float64 | Igual para esquina azul |
| b_weight_kg | Float64 | Igual para esquina azul |
| b_reach_cm | Float64 | Igual para esquina azul |
| finish_time_seconds | Int64 | minutos × 60 + segundos (0–59) |
| fight_duration_seconds | Int64 | Suma de asaltos anteriores + tiempo final |
| duration_unresolved | boolean | Duración total nula |
| all_fight_stats_zero | boolean | Todos los r_total_* y b_total_* presentes e iguales a cero |
| fight_stats_available | boolean | rounds_fought > 0 y no todas las estadísticas acumuladas son cero, y todas están presentes |
| r_all_career_stats_zero | boolean | Ocho indicadores de carrera de esquina roja presentes e iguales a cero |
| b_all_career_stats_zero | boolean | Igual para esquina azul |

FIGHTER, en este orden: height_cm, weight_kg, reach_cm (Float64, mismas conversiones); all_career_stats_zero (boolean). Los ocho indicadores son slpm, str_acc, sapm, str_def, td_avg, td_acc, td_def, sub_avg. Indicadores de todos ceros son False si falta algún valor; no equivalen a diagnóstico de error. fight_stats_available es conservador y no certifica completitud semántica. No usar rounds_fought para calcular duración. Altura acepta pies y pulgadas con pulgadas 0–11; valor vacío produce nulo.

## 6. Duración histórica (responsable B)

Interpretar lista de minutos entre paréntesis para formatos finitos, incluidos OT y 2OT. Validar finish_round >= 1 y dentro de lista; tiempo final no superior a duración del asalto. Unlimited Rnd (N): asaltos de N minutos, sin máximo; aceptar espacios repetidos. No Time Limit: duración igual a tiempo final solo si finish_round == 1. Formato desconocido, tiempo inválido, asalto incompatible o datos faltantes: duración nula, duration_unresolved True; finish_time_seconds nulo si el tiempo no es interpretable. No sustituir duración por cero. Ejemplos: 3 Rnd (5-5-5), ronda 2, 1:11 = 371 s; 2 Rnd (10-5), ronda 2, 1:11 = 671 s; 1 Rnd + OT (12-3), ronda 2, 1:11 = 791 s. Conservar formatos originales. Formatos observados y frecuencias:

| Formato | Registros |
|---|---:|
| 3 Rnd (5-5-5) | 9337 |
| 5 Rnd (5-5-5-5-5) | 902 |
| 2 Rnd (10-5) | 311 |
| 3 Rnd (10-5-5) | 293 |
| 3 Rnd + OT (5-5-5-5) | 159 |
| 1 Rnd + OT (12-3) | 88 |
| 2 Rnd (10-10) | 64 |
| 3 Rnd (3-3-3) | 58 |
| No Time Limit | 41 |
| 2 Rnd (5-5) | 40 |
| 1 Rnd (20) | 27 |
| 1 Rnd (15) | 23 |
| 3 Rnd (10-10-10) | 22 |
| 1 Rnd + 2OT (15-3-3) | 20 |
| 3 Rnd (4-4-4) | 9 |
| 1 Rnd (10) | 8 |
| 1 Rnd (12) | 6 |
| 3 Rnd (10-10-5) | 5 |
| 2 Rnd (3-3) | 3 |
| 1 Rnd + OT (30-5) | 3 |
| 1 Rnd (18) | 2 |
| 1 Rnd (30) | 2 |
| 1 Rnd + OT (15-10) | 2 |
| 1 Rnd + OT (15-3) | 2 |
| Unlimited Rnd  (15) | 2 |
| 5 Rnd (3-3-3-3-3) | 2 |
| 4 Rnd (10-10-10-10) | 1 |
| 3 Rnd (2-2-2) | 1 |
| 5 Rnd (4-4-4-4-4) | 1 |
| 1 Rnd + OT (31-5) | 1 |
| Unlimited Rnd (10) | 1 |
| Unlimited Rnd (20) | 1 |
| 3 Rnd (8-8-8) | 1 |
| 1 Rnd + OT (27-3) | 1 |
| 1 Rnd + OT (30-3) | 1 |
| 1 Rnd + 2OT (24-3-3) | 1 |

## 7. Orquestación y persistencia (responsable A)

`run_transformation(extracted_db: Path = EXTRACTED_DB, processed_dir: Path = PROCESSED_DIR) -> dict` en transformation.py. Leer ambos snapshots y metadatos en una transacción SQLite de solo lectura; verificar integridad, hashes, correspondencia con metadatos recientes y referencias de participantes/ganadores. No modificar EXTRACTED. Validar que ganador sea participante en win y nulo en draw/no_contest; participantes distintos y existentes en FIGHTER. Validar esquema, conteos, claves, hashes y tipos de salida. Importar transform_master de forma diferida para permitir pruebas independientes con sustituto explícito mediante monkeypatch.

Publicar `master.parquet`, `fighter.parquet` y `transformation_manifest.json` en PROCESSED_DIR. Usar PyArrow, sin índice, compresión snappy. Escribir y verificar roundtrip en directorio temporal antes de reemplazar. Manifest: versión contrato, IDs de extracción y SHA de fuentes, conteos, hashes SHA-256 de Parquet, fecha UTC y conteos de indicadores de calidad. Publicar manifest al final; consumidor debe verificar hashes antes de usar archivos. Restaurar versiones anteriores ante excepción de publicación controlada. No prometer atomicidad multiarchivo ante caída de proceso o concurrencia; ejecución de escritor único, consumidor sin lectura concurrente o con verificación y rechazo de conjunto inconsistente. No modificar archivos ajenos al pipeline. Ignorar manifest generado mediante regla específica de gitignore acordada por A; no versionar Parquet.

## 8. Aceptación y pruebas

B: pruebas de tipos, no mutación, claves/hash, nulos, ceros, fechas, conversiones, formatos finitos/OT/ilimitados/sin límite, duración inválida, indicadores y esquema. A: pruebas comunes, FIGHTER, lectura SQLite, validación de referencias, persistencia/roundtrip, fallos controlados y recuperación, reconstrucción repetida. Ambos: pytest y Ruff dirigidos; tras integración ejecutar suite completa y prueba real temporal. Esperar 11,441 combates y 4,581 peleadores para la versión auditada, no como constantes de producción. Reconciliar claves y hashes con EXTRACTED; verificar que base fuente no cambie. Comparar contenido lógico de Parquet entre ejecuciones, no exigir igualdad de bytes del manifest con timestamp. Las huellas originales pueden diferir entre equipos por CRLF; no exigir igualdad de row_hash si fuente física difiere. Reportar casos de duración no resuelta y calidad, sin inventar métricas. No realizar merge hasta revisión conjunta.

## 9. Límites

No CDC adicional, imputación, modelado dimensional ni interfaz Streamlit en esta fase. Estadísticas históricas potencialmente incompletas se conservan; SERVING decide filtros analíticos. No interpretar indicadores de carrera de MASTER como mediciones históricas verificadas a fecha del combate. Cualquier cambio de interfaz, esquema o regla se acuerda y versiona antes de integrar.

## 10. Registro de aceptación

Validación del commit `477160f` en macOS y Linux Mint: 358 pruebas aprobadas en cada equipo; MASTER 11,441 × 107 y FIGHTER 4,581 × 21; cero duraciones no resueltas; 11,109 combates con estadísticas disponibles y 332 con estadísticas en cero. Reproducibilidad local y preservación de EXTRACTED verificadas. Las huellas SHA-256 del contenido lógico coinciden entre equipos al excluir `row_hash`, sin modificar el linaje ni exigir igualdad binaria de los Parquet.

Ambos integrantes aprobaron el cierre técnico. La fusión a `develop` permanece pendiente. Véase el [informe de integración y evidencias](transformed_integration.md). No se modifican las interfaces, reglas ni esquemas del contrato v1.0.
