# Exportaciones académicas TRANSFORMED (A2)

Ejecutar desde la raíz: `python -m Utilidades.academic_lineage`.
Requiere EXTRACTED y los Parquet y manifiesto publicados por `run_transformation`.
Valida metadatos de la última extracción, conteos, dimensiones y SHA-256 de
los Parquet. Consulta SQLite en solo lectura. Ejecutar sin otros escritores.

Genera dos JSON de lineage por dataset y `transformacion_log.jsonl` con dos
registros del manifiesto vigente, no un historial acumulativo de ejecuciones.
La fecha corresponde a la publicación original; no se inventan duraciones ni
fallos. `source_sha256` del manifiesto corresponde al CSV original, no a SQLite.
El lineage es por dataset; la referencia por fila es la columna `row_hash`
conservada por el pipeline. Este exportador no revalida cada hash de fila.
Las salidas son deterministas para los mismos insumos y se excluyen de Git.
La sustitución es individual, no una transacción atómica conjunta.
No cambia contratos, nombres de Parquet ni dependencias.
