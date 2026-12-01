# Conciliación de resultados — TRANSFORMED

Proyecto: Fight Intelligence — Combat Sports Analytics
Fecha: 29 de noviembre de 2026
Responsable: Jhonatan Enrique Díaz Campos
Contrato: TRANSFORMED v1.0
Rama: integration/transformed
Commit: 477160fe490cc708522a06270a91e31228c9f475

## Resultados

| Indicador | Esperado | Obtenido | Estado |
|---|---:|---:|---|
| MASTER entrada | 11441 x 94 | 11441 x 94 | PASS |
| MASTER salida | 11441 x 107 | 11441 x 107 | PASS |
| FIGHTER entrada | 4581 x 17 | 4581 x 17 | PASS |
| FIGHTER salida | 4581 x 21 | 4581 x 21 | PASS |
| Registros eliminados | 0 | 0 | PASS |
| duration_unresolved | 0 | 0 | PASS |
| all_fight_stats_zero | 332 | 332 | PASS |
| fight_stats_available | 11109 | 11109 | PASS |
| r_all_career_stats_zero | 264 | 264 | PASS |
| b_all_career_stats_zero | 427 | 427 | PASS |
| all_career_stats_zero FIGHTER | 754 | 754 | PASS |
| Pruebas automatizadas | 358 | 358 | PASS |
| Archivos aprobados por Ruff | 7 | 7 | PASS |
| Reproducibilidad local | Correcta | Correcta | PASS |
| Preservación EXTRACTED | Correcta | Correcta | PASS |
| Publicación en producción | No | No | PASS |

## Huellas lógicas

MASTER:
6c7b9511e14187b80416f202a86e453e954d0823c16a21668cff3ccc1b44f325

FIGHTER:
f33c31ca96d50150e634d6924f63ee5c1ab4c765bed633fde5c4b7d3b21da77f

Las huellas lógicas excluyen únicamente row_hash y utilizan
un orden determinista por llave natural.

## Conclusión

Todos los criterios locales evaluados fueron aprobados.
La comparación de huellas lógicas entre Linux Mint y macOS
permanece pendiente de confirmación por Emiliano.
