# Exportaciones académicas: EXTRACTED

Ejecutar desde la raíz: `python -m Utilidades.academic_exports`.
El módulo lee EXTRACTED en una transacción de solo lectura y concilia los
conteos de cambios efectivos con los metadatos persistidos. Genera dos JSON
por dataset (historial completo, agrupado por extracción) y un JSONL con una
línea por registro de extracción exitosa. UNCHANGED se conserva como conteo,
no como evento individual. No se inventan fallos, duraciones ni fechas.
Los resultados se regeneran, no se anexan, y se excluyen de Git.
Se preparan los tres archivos antes de publicarlos; el reemplazo es individual,
no una transacción atómica conjunta. No ejecutar simultáneamente con otra
exportación. Los productos deben incluirse en el paquete académico final.

Pruebas: `python -m pytest tests/test_academic_exports.py -q`.
