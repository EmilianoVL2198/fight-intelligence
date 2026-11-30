# Integración de TRANSFORMED — contrato v1.0

Fecha de validación: 29 de noviembre de 2026.
Commit evaluado: `477160fe490cc708522a06270a91e31228c9f475`.
Estado: aceptación técnica y aprobación conjunta completadas; merge a `develop` pendiente.

## Resultados

| Indicador | macOS | Linux Mint |
|---|---:|---:|
| Pytest | 358/358 | 358/358 |
| MASTER | 11441 × 107 | 11441 × 107 |
| FIGHTER | 4581 × 21 | 4581 × 21 |
| Duraciones no resueltas | 0 | 0 |
| Combates con estadísticas disponibles | 11109 | 11109 |
| Combates con estadísticas en cero | 332 | 332 |
| Carrera en cero (roja / azul) | 264 / 427 | 264 / 427 |
| FIGHTER con carrera en cero | 754 | 754 |
| Reproducibilidad local | PASS | PASS |
| EXTRACTED intacto | PASS | PASS |

## Equivalencia lógica

Dos reconstrucciones temporales independientes por equipo; comparación exacta local de DataFrames. Para la comparación entre equipos se excluyó `row_hash`, se ordenó por clave natural, se conservaron nombres y orden de columnas, se serializaron nulos como null, fechas ISO y flotantes mediante `float.hex()`, y se calculó SHA-256 sobre JSON UTF-8 compacto.

- MASTER: `6c7b9511e14187b80416f202a86e453e954d0823c16a21668cff3ccc1b44f325` (coincide en ambos equipos).
- FIGHTER: `f33c31ca96d50150e634d6924f63ee5c1ab4c765bed633fde5c4b7d3b21da77f` (coincide en ambos equipos).

Se conservaron 16,022 registros. La coincidencia acredita el contenido serializado, no igualdad binaria de Parquet ni identidad de linaje. Las diferencias CRLF/LF identificadas previamente justifican excluir row_hash de esta comparación, no eliminarlo del pipeline. Los tiempos locales no constituyen un benchmark. La publicación multiarchivo no garantiza atomicidad ante caídas o concurrencia.

## Evidencias

- [macOS: huellas](evidencias/transformed/validacion_cruzada/macos/07_huellas_logicas.json) y [registro](evidencias/transformed/validacion_cruzada/macos/07_validacion_logica.txt).
- [Linux: huellas](evidencias/transformed/validacion_cruzada/linux/07_huellas_logicas.json) y [informe independiente](evidencias/transformed/validacion_cruzada/linux/09_informe_validacion_cruzada.md).

El informe independiente se conserva sin modificaciones: su observación de equivalencia pendiente corresponde al momento de su emisión y queda resuelta por la comparación posterior aquí documentada.

El registro original de entorno Linux `04c_entorno_preparado.txt` se conserva íntegro; contiene cinco espacios finales señalados por `git diff --cached --check`. Son una excepción documental de formato, no un fallo de ejecución.

## Cierre

Dictamen técnico: aprobado. Ambos integrantes confirmaron su aprobación del cierre. Pendiente fusionar `integration/transformed` hacia `develop`. SERVING queda fuera de este cierre.
