# Bitácoras académicas de transformación

Ejecutar `python -m Utilidades.academic_bitacora` después de TRANSFORMED.
Genera dos CSV UTF-8 en Reportes, con reglas agrupadas, justificación y efecto esperado.
Las reglas se basan en `transform_master`, `transform_fighter` y `transformation_common`.
Cada fila referencia el contrato 1.0, la extracción y el SHA-256 del manifiesto.
Se verifican las huellas de ambos Parquet antes de publicar. No se reejecuta la transformación.
No es un registro de eventos por fila ni mide cuántos valores cambiaron; A4 aborda calidad medida.
Las pruebas usan archivos sintéticos para verificar hashes y serialización, no Parquet reales.
La publicación usa reemplazos individuales, no una transacción conjunta. Ejecutar sin escritores concurrentes.
