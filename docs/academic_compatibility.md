# Compatibilidad académica (propuesta A5)

`Utilidades.utils` reexporta las funciones públicas de calidad sin duplicar lógica.
Ejecutar `python -m Utilidades.academic_compatibility` desde la raíz para generar
los dos alias Parquet y `Codes/MODELADO.ipynb`. Los Parquet se verifican contra
el manifiesto; las copias se verifican por SHA-256. No se reemplazan alias distintos.
Los alias son productos de entrega, no entradas del pipeline. Regenerarlos después
de aprobar cualquier actualización de los originales; revisar y retirar copias
obsoletas antes de ejecutar el comando. La publicación no es atómica como conjunto.
El notebook conserva las salidas existentes: copiarlo no equivale a ejecutarlo.
La separación RAW/EXTRACTED y la aceptación de los alias quedan pendientes de
revisión conjunta. No se modifica el contrato funcional ni las dependencias.
