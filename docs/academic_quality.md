# Calidad académica antes y después

Ejecutar `python -m Utilidades.academic_quality` después de publicar TRANSFORMED.
Se reutilizan `read_extracted` y las funciones de `quality.py`. Se comprueban
el contrato, metadatos de extracción, hashes de Parquet, dimensiones e indicadores
del manifiesto. Las llaves y row_hash se comparan por identidad, no por posición.
Los hashes de fila se conservan, no se recalculan sobre valores transformados.

Los CSV distinguen alcance global, columnas compartidas y columnas derivadas.
Los valores faltantes incluyen nulos y cadenas vacías o en blanco. Una celda
vacía en la columna before significa no aplicable, no cero. La completitud
compartida no demuestra igualdad de todos los valores individuales.
Los indicadores de calidad derivados cuentan valores verdaderos.
Los CSV se preparan antes de publicar, pero el reemplazo es individual.
Ejecutar sin escritores concurrentes sobre los artefactos fuente.
