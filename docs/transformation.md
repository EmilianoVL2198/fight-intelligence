# Fight Intelligence — TRANSFORMED

Contrato v1.0. Rama `feature/transformation`. Estado: validación independiente de FIGHTER completada; integración MASTER pendiente.

## Implementación

`transformation_common.py` contiene conversiones nullable y validación de entradas. `transformation.py` lee SQLite en modo solo lectura, comprueba hashes CDC y metadatos recientes, transforma FIGHTER y delega MASTER mediante importación diferida. Valida esquemas, claves, hashes y referencias; ordena por clave natural y publica Parquet Snappy y manifiesto JSON al final. No modifica RAW ni EXTRACTED.

## Evidencias reportadas

En el entorno del desarrollador A: 4,581 peleadores, 21 columnas, 754 indicadores de estadísticas de carrera en cero, roundtrip Parquet aprobado (580.03 KiB), EXTRACTED sin cambios. Suite de 235 pruebas aprobadas en 0.83 s y Ruff dirigido limpio. Evidencias en `evidencias/transformed/`.

## Validación ampliada

Las pruebas nuevas utilizan SQLite temporal y un doble explícito de MASTER. Comprueban corrupción, referencias, esquema, reconstrucción, manifiesto y rollback controlado. El doble no valida reglas deportivas. En el entorno de preparación (Pandas 2.2.3, sin PyArrow) se obtuvieron 30 pruebas aprobadas y 5 omitidas en los dos archivos ampliados/nuevos. Pendiente ejecución en entorno oficial y con MASTER real.

```bash
python -m pytest -q
python -m ruff check Utilidades/transformation.py Utilidades/transformation_common.py tests/test_transformation.py tests/test_transformation_common.py tests/test_transformation_integration.py
```

Notebook `Codes/TRANSFORMACION.ipynb`: por defecto valida FIGHTER sin publicar resultados definitivos. Activar `EXECUTE_FULL` tras integrar MASTER; `PUBLISH_PRODUCTION` únicamente cuando se autorice publicar en PROCESSED_DIR. Comparar contenido lógico, no timestamps del manifiesto.

## Limitaciones

Rollback ante excepciones controladas, no atomicidad multiarchivo frente a caída abrupta. Un escritor; consumidores deben verificar hashes. Los indicadores de cero no prueban ausencia real de actividad. No se certifica todavía la semántica de MASTER ni la ejecución completa en el entorno oficial.
