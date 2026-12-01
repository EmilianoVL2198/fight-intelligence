# Fight Intelligence — Contrato técnico SERVING

**Versión:** 1.1 · **Estado:** revisión de reglas aprobada por ambos integrantes; validación de implementación pendiente.

## 1. Alcance

TRANSFORMED Parquet → DuckDB persistente → Streamlit de solo lectura. Reconstrucción completa, sin ML ni CDC adicional. El universo es el dataset registrado, no exclusivamente UFC. `serving_schema.sql` es el DDL normativo de este contrato. No modificar RAW, EXTRACTED ni TRANSFORMED.

## 2. Entradas y conciliación

Leer `Transformacion_de_Datos/Processed/{master,fighter}.parquet` y `transformation_manifest.json`. Verificar versión TRANSFORMED 1.0, SHA-256 físico, dimensiones, nombres y tipos según MASTER_OUTPUT y FIGHTER_OUTPUT de transformation.py, claves únicas no nulas, indicadores del manifiesto, referencias, consistencia de eventos y ganador. Rechazar entradas inválidas. Capturar bytes del manifiesto y verificar nuevamente las huellas antes de publicar; no ejecutar concurrentemente con TRANSFORMED. Los hashes de filas son procedencia EXTRACTED, no hashes del contenido transformado. No recalcularlos. Los valores nulos se conservan.

| Objeto | Filas de referencia |
|---|---:|
| dim_fighter | 4581 |
| dim_event | 1259 |
| dim_date | 1214 |
| dim_weight_class | 154 |
| fact_fight | 11441 |
| fact_fighter_performance | 22882 |
| serving_metadata | 2 |

Total de seis tablas dimensionales: 41531. Fechas 1993-11-12 a 2026-08-08. Estas cifras corresponden al snapshot auditado, no son restricciones fijas para futuras cargas. Derivar expectativas de cada entrada válida.

## 3. Mapeo normativo

- dim_fighter: las 21 columnas de FIGHTER sin renombrar; dob DATE. Mantener los 457 sin participaciones. Las estadísticas de carrera son atributos de fuente, no métricas recalculadas ni necesariamente históricas.
- dim_date: fechas distintas de MASTER, año, trimestre (1–4), mes (1–12), día del mes. No calendario continuo.
- dim_event: una fila por event_id, nombre, fecha, ubicación; comprobar unicidad de atributos antes de deduplicar.
- dim_weight_class: etiqueta original intacta. División derivada nullable; clasificación exact, mapped o unresolved. Exact: etiqueta idéntica a una división reconocida. Mapped: equivalencia explícita revisada; unresolved: cualquier otra. Lista inicial exacta: Lightweight, Welterweight, Middleweight, Featherweight, Heavyweight, Bantamweight, Light Heavyweight, Flyweight, Women's Strawweight, Women's Flyweight, Women's Bantamweight, Women's Featherweight, Women's Atomweight, Open Weight, Catch Weight, Super Heavyweight. Mapeo inicial conservador: prefijos WEC o Strikeforce seguidos exactamente de una división de la lista; Ultimate Fighter seguido de número y división explícita seguida de Tournament. No mapear Pride ni categorías ambiguas por similitud nominal; ampliar solo mediante tabla de equivalencias revisada. No inferir organización del evento ni sexo de una persona. Conservar todas las etiquetas originales.
- fact_fight: columnas generales MASTER según DDL; event_name y event_location se recuperan por dim_event. Fechas DATE. Mantener ganador nullable, ambos participantes, flags y row_hash.
- fact_fighter_performance: dos filas por combate; red toma r_ como propio y b_ como rival, blue al revés. `snapshot_` conserva atributos de esquina (incluidas estadísticas de carrera, sin afirmar que fueron medidos antes del combate). `total_*` toma los 22 acumulados propios y `opponent_total_*` los del rival. row_hash es el mismo de MASTER en ambas filas. outcome win/loss si result_status win según winner_id; draw y no_contest para ambos. No convertir no contest en derrota. No sustituir atributos de esquina con dim_fighter. Los campos generales y flags se obtienen por join con fact_fight.
- serving_metadata: una fila por master/fighter; fecha UTC común, versión SERVING, hash de bytes del manifiesto, hash Parquet, source_sha256 y extraction_id del manifiesto, dimensiones de entrada. No almacenar hash del propio DuckDB dentro de él.

## 4. Interfaces y propiedad de archivos

Responsable del modelo: `Utilidades/serving.py`, `tests/test_serving.py`, `tests/test_serving_integration.py`, `Codes/SERVING.ipynb`, `docs/serving.md`. API `build_serving(processed_dir: Path = PROCESSED_DIR, serving_db: Path = SERVING_DB) -> dict`. Devuelve ruta, conteos por tabla, versión, huellas de entrada y duración de ejecución; lanza excepción ante fallo. DDL ubicado en docs/serving_schema.sql. Usar config.py existente.

Responsable analítico (Jhon): `Utilidades/serving_analytics.py`, `tests/test_serving_analytics.py`, `docs/serving_analytics.md`. API `create_analytics_views(connection: duckdb.DuckDBPyConnection) -> None`. No abrir/cerrar conexión, commit, rollback, escritura de archivos ni modificar tablas. El orquestador llama a esta función antes de validar/publicar. Para pruebas independientes ejecutar DDL compartido en DuckDB :memory: y cargar fixtures sintéticos con INSERT explícito de columnas.

## 5. Vistas obligatorias

- `vw_fight_overview`: una fila por fight_id, todas las columnas fact_fight más event_name, event_location, division, classification_status, year, quarter, month, day, r_fighter_name, b_fighter_name (catálogo), winner_name nullable.
- `vw_fighter_performance`: todas las columnas fact_fighter_performance más event_id, event_date, event_name, weight_class, division, classification_status, method, result_status, title_fight, fight_duration_seconds, duration_unresolved, fight_stats_available, all_fight_stats_zero, year, fighter_name, opponent_name (catálogo). Una fila por participación.
- `vw_fighter_summary`: una fila por fighter_id participante, fighter_name y métricas de §6.
- `vw_fighter_division_summary`: una fila por fighter_id y weight_class original, fighter_name, division, classification_status y mismas métricas. No agrupar divisiones desconocidas como una división deportiva.
- `vw_event_summary`: una fila por event_id, event_name, event_date, event_location, fights, decisive_fights, draws, no_contests, fights_with_stats, title_fights.
- `vw_weight_class_summary`: una fila por weight_class, division, classification_status y mismos seis conteos (fights, decisive_fights, draws, no_contests, fights_with_stats, title_fights).
- `vw_data_quality`: una fila con fights, fighters, participating_fighters, fighters_without_participation, fights_with_stats, fights_without_stats, duration_unresolved_fights, fighters_all_career_stats_zero.

Filtros arbitrarios de fecha/división en Streamlit deben operar sobre granularidad de combate/participación y reagregar; no promediar tasas de vistas resumen. Rankings ordenados en consultas consumidoras, con mínimo configurable de combates y exclusión de tasas NULL. Comparación por fighter_id, no nombre. No duplicar filas al unir dimensiones.

## 6. Métricas normativas

Nombres de salida de ambas vistas resumen: `fights`, `wins`, `losses`, `draws`, `no_contests`, `stats_fights`, `timed_stats_fights`, `win_pct`, `sig_str_accuracy_pct`, `sig_str_defense_pct`, `slpm`, `sapm`, `td_accuracy_pct`, `td_defense_pct`, `td_per_15`, `sub_attempts_per_15`, `control_pct`, `finish_win_pct`. Conteos BIGINT, tasas DOUBLE nullable. No redondear en SQL.

Todos los resultados cuentan, incluso sin estadísticas. win_pct = 100*wins/(wins+losses+draws). finish_win_pct = 100*victorias con method IN ('KO/TKO','TKO - Doctor''s Stoppage','Submission')/wins; incluir detención médica como TKO es una decisión aprobada conjuntamente. No incluir DQ ni Other. stats_fights cuenta fight_stats_available TRUE. timed_stats_fights además exige duration_unresolved FALSE y fight_duration_seconds > 0.

En las fórmulas siguientes S(x) es SUM(x) sobre stats_fights; T(x) es SUM(x) sobre timed_stats_fights. Usar NULLIF(denominador,0), no COALESCE de tasas a cero. Numerador y denominador usan idéntico filtro. Sin observaciones elegibles, devolver NULL.

| Métrica | Fórmula |
|---|---|
| sig_str_accuracy_pct | 100*S(total_sig_landed)/S(total_sig_atmp) |
| sig_str_defense_pct | 100*(1-S(opponent_total_sig_landed)/S(opponent_total_sig_atmp)) |
| slpm | 60*T(total_sig_landed)/T(fight_duration_seconds) |
| sapm | 60*T(opponent_total_sig_landed)/T(fight_duration_seconds) |
| td_accuracy_pct | 100*S(total_td_success)/S(total_td_atmp) |
| td_defense_pct | 100*(1-S(opponent_total_td_success)/S(opponent_total_td_atmp)) |
| td_per_15 | 900*T(total_td_success)/T(fight_duration_seconds) |
| sub_attempts_per_15 | 900*T(total_sub_att)/T(fight_duration_seconds) |
| control_pct | 100*T(total_ctrl_seconds)/T(fight_duration_seconds) |

No recortar valores anómalos de control: documentar y reportar si exceden 100%; revisar antes de publicar. Las estadísticas en cero de carrera no excluyen automáticamente estadísticas del combate. No interpretar intentos de sumisión como sumisiones exitosas.

## 7. Publicación y seguridad

Construir en archivo temporal en el mismo directorio del destino, crear DDL, cargar dimensiones antes de hechos, crear vistas y validar. Cerrar conexión y asegurar que no queda WAL pendiente antes de os.replace. Ante excepción conservar archivo anterior y limpiar temporales propios. No borrar ni sobrescribir el destino antes de validar. No ejecutar con otro escritor o con Streamlit abierto durante sustitución; no se promete atomicidad frente a caída física o concurrencia. Impedir que destino coincida con entradas. No subir bases, WAL ni Parquet a Git; comprobar git check-ignore. Streamlit conecta read_only=True.

## 8. Aceptación y pruebas

Snapshot actual: 11238 wins, 11238 losses, 170 draw, 236 no_contest en participaciones; 11109 combates con estadísticas, 332 sin ellas, 0 duraciones no resueltas, 754 perfiles con estadísticas de carrera en cero. 4124 participantes distintos. Validar dinámicamente con entradas y manifiesto; cifras de referencia solo para ejecución real auditada. Validar dos esquinas por combate, reciprocidad de oponentes, resultados, hashes, atributos de esquina y acumulados exactos, claves, fechas y categoría, nulos y conteos de vistas. Comparar sumas propias contra MASTER y rivales contra esquina opuesta. Pruebas de tasas ponderadas, denominador cero, duración cero/nula, no contest, perfiles sin participación, filtros y anomalías. Probar manifiesto alterado, huérfanos, duplicados, fallos de vistas y publicación con versión previa, reconstrucción lógica reproducible (no exigir igualdad binaria de DuckDB). Verificar entradas intactas por SHA-256. Pytest completo y Ruff de archivos nuevos; notebook definitivo y evidencia de ejecución real. No declarar aprobación conjunta hasta confirmación de ambos.

## 9. Coordinación

TRANSFORMED integrado mediante PR #14 (5dc48f1); SERVING v1.0 integrado mediante PR #15 (f2cd25e). Publicar esta revisión en base compartida antes de integrar implementaciones. Ramas feature/serving y feature/serving-analytics desde el mismo commit. Integrar en integration/serving, no fusionar ramas individuales a develop antes de pruebas conjuntas. Dashboard MVP: Overview, Fighter Explorer, Fighter Comparison, Rankings, Events & Divisions, Data Quality. Sin predicciones. Las interfaces y decisiones nuevas de este documento requieren revisión conjunta antes de programar.

## 10. Revisión v1.1 — nulabilidad y disponibilidad

Conservar nulos en acumulados, tiempos, rounds, método, título y nombres descriptivos. Las claves, fecha de evento, categoría original, resultado, linaje e indicadores obligatorios siguen siendo requisitos de SERVING; rechazar entradas que no permitan construir sus dimensiones o relaciones. No imputar. Los 44 acumulados deben ser no negativos cuando estén presentes; comparar landed/attempted y derribos cuando ambos estén presentes. all_fight_stats_zero exige los 44 presentes e iguales a cero. fight_stats_available exige rounds_fought positivo, los 44 presentes y no todos cero. El CHECK de fact_fight solo impone condiciones necesarias; el validador Python comprueba la regla completa antes de cargar y la conciliación verifica los valores persistidos. Un tiempo no interpretable conserva NULL y duración no resuelta. Los conteos de títulos cuentan únicamente TRUE; método NULL no cuenta como finalización. Las vistas conservan nombres y granularidad; los filtros de elegibilidad no cambian. Metadatos SERVING 1.1; manifiesto TRANSFORMED 1.0.
