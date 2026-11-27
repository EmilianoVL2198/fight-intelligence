
# Fight Intelligence — Data Quality

## 1. Descripción

La auditoría de calidad de datos forma parte de la
Fase 03 — RAW Layer del proyecto Fight Intelligence.

Su objetivo es verificar la integridad, estructura,
completitud y consistencia de los datasets originales
antes de continuar con las siguientes etapas del
pipeline de ingeniería de datos.

La auditoría se realiza bajo un enfoque de solo lectura,
sin modificar, eliminar o imputar registros originales.

## 2. Datasets evaluados

| Dataset | Registros | Columnas | Llave natural |
|---|---:|---:|---|
| master.csv | 11441 | 93 | fight_id |
| fighter.csv | 4581 | 16 | fighter_id |

Los archivos se encuentran en:

`Ingesta_de_Datos/Datasets_raw/`

## 3. Implementación

Las funciones de auditoría se encuentran en:

`Utilidades/quality.py`

El módulo contiene 13 funciones reutilizables.

| Función | Responsabilidad |
|---|---|
| get_dimensions | Obtener dimensiones |
| validate_dimensions | Validar dimensiones esperadas |
| validate_columns | Verificar columnas requeridas |
| validate_natural_key | Validar llaves naturales |
| count_duplicates | Detectar filas duplicadas |
| get_missing_values | Identificar valores faltantes |
| calculate_completeness | Calcular completitud |
| detect_all_zero_rows | Detectar estadísticas en cero |
| calculate_sha256 | Calcular huellas SHA-256 |
| validate_foreign_key | Validar integridad referencial |
| validate_winner_consistency | Validar participantes y ganador |
| detect_same_fighter | Detectar participantes idénticos |
| validate_result_consistency | Validar resultado y ganador |

## 4. Integridad de archivos

Se utiliza el algoritmo SHA-256 para detectar cambios
en el contenido de los archivos originales.

### master.csv

- Tamaño: 6281342 bytes.
- SHA-256:

`2fbfe9a0590d856c5598dcc88677789b217efe0e451c39b6f6e8eb57f6117d46`

### fighter.csv

- Tamaño: 450138 bytes.
- SHA-256:

`f07996c627bea1c53d66dc640302b2622c45373af652436f951fbda9493670ee`

Ambas huellas coinciden con las registradas durante
la auditoría inicial.

Estas huellas permiten verificar cambios respecto
a la referencia registrada, pero no certifican
por sí mismas la autenticidad de la fuente original.

## 5. Validación estructural

| Indicador | master | fighter |
|---|---:|---:|
| Dimensiones correctas | Sí | Sí |
| Columnas requeridas faltantes | 0 | 0 |
| Llaves naturales nulas | 0 | 0 |
| Llaves naturales vacías | 0 | 0 |
| Llaves naturales duplicadas | 0 | 0 |
| Filas duplicadas | 0 | 0 |
| Identificadores únicos | 11441 | 4581 |

La validación estructural comprende las dimensiones
y las columnas esenciales del proyecto, no la
totalidad de los tipos de datos del esquema.

## 6. Completitud

| Indicador | master | fighter |
|---|---:|---:|
| Celdas totales | 1064013 | 73296 |
| Celdas faltantes | 24852 | 5888 |
| Celdas presentes | 1039161 | 67408 |
| Completitud | 97.66% | 91.97% |

### Principales valores faltantes en master.csv

| Columna | Porcentaje faltante |
|---|---:|
| bonuses | 79.45% |
| b_fighter_nick_name | 32.63% |
| r_fighter_nick_name | 30.50% |
| event_location | 22.91% |
| b_reach_inches | 20.48% |
| r_reach_inches | 11.51% |

### Valores faltantes en fighter.csv

| Columna | Porcentaje faltante |
|---|---:|
| fighter_nick_name | 44.29% |
| reach_inches | 43.48% |
| stance | 19.58% |
| dob | 11.13% |
| height | 8.12% |
| weight_lbs | 1.92% |

La completitud mide la presencia de información,
pero no garantiza su exactitud o validez.

Los valores numéricos iguales a cero no se
consideran automáticamente como datos faltantes.

## 7. Anomalías estadísticas

Se evaluaron 44 columnas de estadísticas acumuladas
correspondientes a ambos participantes.

| Indicador | Cantidad |
|---|---:|
| Combates evaluados | 11441 |
| Estadísticas completamente en cero | 332 |
| Asaltos registrados en cero | 330 |
| Ambas condiciones | 330 |
| Solo estadísticas en cero | 2 |
| Solo asaltos en cero | 0 |
| Sin ninguna de estas condiciones | 11109 |

Los 332 combates representan aproximadamente
el 2.90% del dataset.

### Casos excepcionales

Se identificaron dos combates con estadísticas
completamente en cero, pero con asaltos registrados:

- Richard Crunkilton vs. Nick Ertl.
- Mark Coleman vs. Kazuyuki Fujita.

Estos registros requieren una revisión particular.

No se ha determinado que los valores sean
incorrectos. Podrían representar limitaciones
en la disponibilidad de información estadística.

## 8. Integridad referencial

Se validaron las relaciones entre los identificadores
de master.csv y la llave fighter_id de fighter.csv.

| Llave foránea | Válidas | Nulas | Huérfanas |
|---|---:|---:|---:|
| r_fighter_id | 11441 | 0 | 0 |
| b_fighter_id | 11441 | 0 | 0 |
| winner_id | 11238 | 203 | 0 |

Se comprobaron 34120 referencias presentes,
sin encontrar identificadores huérfanos.

## 9. Reglas de negocio

Las reglas evaluadas incluyen:

- El ganador debe ser uno de los participantes.
- Los participantes deben ser distintos.
- El resultado win requiere un ganador.
- Los resultados draw y no_contest no deben
  tener un ganador asignado.
- Los estados desconocidos o nulos son inconsistentes.

No se detectaron inconsistencias entre los
11441 combates evaluados.

### Justificación de valores nulos

| Resultado | Cantidad | Ganadores nulos |
|---|---:|---:|
| win | 11238 | 0 |
| no_contest | 118 | 118 |
| draw | 85 | 85 |
| Total | 11441 | 203 |

Los 203 valores nulos de winner_id son coherentes
con las reglas de negocio evaluadas.

Por lo tanto, se recomienda conservarlos durante
las siguientes etapas del pipeline.

## 10. Pruebas unitarias

Las pruebas automatizadas se encuentran en:

`tests/test_quality.py`

Se utilizan datos sintéticos para evaluar casos
válidos, inválidos y condiciones excepcionales,
sin depender de los datasets originales.

| Grupo de pruebas | Aprobadas |
|---|---:|
| Estructura y llaves naturales | 11 |
| Completitud y estadísticas | 11 |
| Integridad SHA-256 | 7 |
| Integridad referencial y reglas de negocio | 25 |
| Total | 54 |

Resultado registrado: 54 pruebas aprobadas.

### Ejecutar las pruebas

```bash
python -m pytest tests/test_quality.py -v
```

### Verificar calidad del código

```bash
python -m ruff check Utilidades/quality.py tests/test_quality.py
python -m ruff format --check Utilidades/quality.py tests/test_quality.py
```

## 11. Reproducibilidad

El notebook de auditoría se encuentra en:

`Codes/AUDITORIA_RAW.ipynb`

Para reproducir la auditoría:

1. Activar el entorno virtual del proyecto.
2. Verificar la instalación de las dependencias.
3. Confirmar la disponibilidad de los datasets RAW.
4. Abrir el notebook en Visual Studio Code.
5. Seleccionar el kernel del entorno virtual.
6. Ejecutar todas las celdas en orden.

Las rutas se gestionan mediante pathlib y
Utilidades/config.py, evitando rutas absolutas
específicas de un equipo.

## 12. Resumen de validaciones

| Validación | Estado |
|---|---|
| Integridad SHA-256 | APROBADO |
| Estructura de datasets | APROBADO |
| Llaves naturales | APROBADO |
| Ausencia de filas duplicadas | APROBADO |
| Integridad referencial | APROBADO |
| Reglas de negocio | APROBADO |

Resultado: 6 de 6 grupos de validaciones aprobados.

## 13. Recomendaciones

- Preservar los archivos originales de la capa RAW.
- Mantener las huellas SHA-256 de referencia.
- Conservar los valores nulos justificados de winner_id.
- Evaluar estrategias de tratamiento de datos faltantes.
- Investigar los 332 combates con estadísticas en cero.
- Revisar los dos casos estadísticos excepcionales.
- Reutilizar las funciones de calidad en el pipeline.
- Ejecutar las pruebas unitarias ante nuevos cambios.
- Documentar las decisiones de transformación.

Estas recomendaciones deberán ser evaluadas
por el equipo antes de su implementación.

## 14. Conclusión

Los datasets presentan condiciones favorables de
integridad estructural, referencial y lógica para
continuar con las siguientes etapas del proyecto.

Sin embargo, los valores faltantes y las anomalías
estadísticas identificadas requieren atención antes
de utilizar determinados atributos en análisis
o modelos predictivos.

La auditoría establece una referencia reproducible
de calidad y preserva los datos originales,
sin aplicar modificaciones, eliminaciones
ni imputaciones.
