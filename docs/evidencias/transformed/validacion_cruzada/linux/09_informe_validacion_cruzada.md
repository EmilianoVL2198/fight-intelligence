# Fight Intelligence — Combat Sports Analytics

## Informe de validación independiente de TRANSFORMED

### 1. Identificación

- Responsable: Jhonatan Enrique Díaz Campos.
- Colaborador: Emiliano Villalobos Luevano.
- Fecha: 29 de noviembre de 2026.
- Rama: integration/transformed.
- Commit: 477160fe490cc708522a06270a91e31228c9f475.
- Contrato de transformación: versión 1.0.

### 2. Objetivo

Validar de manera independiente la implementación integrada
de MASTER, FIGHTER y el orquestador de transformación en
Linux Mint, comprobando el cumplimiento del contrato,
la integridad de los datos y la reproducibilidad del pipeline.

### 3. Entorno de ejecución

- Sistema operativo: Linux Mint 22.3 Zena.
- Arquitectura: x86_64.
- Python: 3.12.3.
- Pandas: 3.1.1.
- PyArrow: 26.0.1.
- SQLite: 3.45.1.
- Pytest: 9.2.0.
- Ruff: 0.17.6.
- nbclient: 0.11.0.
- nbformat: 5.11.1.
- ipykernel: 7.4.0.

### 4. Metodología

Se verificó la sincronización de la rama de integración,
la incorporación de ambas implementaciones y la limpieza
del árbol de trabajo.

Posteriormente se ejecutaron Ruff y la totalidad de las
pruebas automatizadas.

Las bases RAW y EXTRACTED se reconstruyeron a partir
de los CSV originales previamente verificados mediante
SHA-256.

Se ejecutó una copia del notebook TRANSFORMACION.ipynb
con EXECUTE_FULL=True y PUBLISH_PRODUCTION=False.

Finalmente, se realizaron dos ejecuciones independientes
del pipeline en directorios temporales y se compararon
exactamente los DataFrames obtenidos.

### 5. Resultados de calidad del código

- Ruff check: aprobado.
- Ruff format: siete archivos aprobados.
- Pytest: 358 de 358 pruebas aprobadas.
- Tiempo de Pytest: 14.70 segundos.
- Tiempo total de ejecución del notebook: 45.43 segundos.

La revisión de Ruff se limitó a los siete archivos
correspondientes a TRANSFORMED.

### 6. Resultados de transformación

MASTER:

- Entrada: 11441 registros y 94 columnas.
- Salida: 11441 registros y 107 columnas.
- Columnas derivadas: 13.
- Registros eliminados: 0.
- Duraciones no resueltas: 0.
- Combates con estadísticas en cero: 332.
- Combates con estadísticas disponibles: 11109.
- Estadísticas de carrera en cero, esquina roja: 264.
- Estadísticas de carrera en cero, esquina azul: 427.

FIGHTER:

- Entrada: 4581 registros y 17 columnas.
- Salida: 4581 registros y 21 columnas.
- Columnas derivadas: 4.
- Registros eliminados: 0.
- Peleadores con estadísticas de carrera en cero: 754.

Los indicadores coinciden con los valores esperados.
Se conservaron los 16022 registros de ambos datasets.

### 7. Integridad y trazabilidad

La base EXTRACTED presentó la siguiente huella SHA-256
antes y después de la transformación:

55886fb3ff9584716160bf3d010f63f8d184d14698dd596260e4d4249a8d3e24

También se comprobó la preservación de RAW, los CSV
originales y el notebook versionado.

No se generaron archivos Parquet en el directorio
de producción.

### 8. Reproducibilidad

Dos ejecuciones independientes produjeron DataFrames
exactamente iguales, incluyendo sus tipos de datos
y los hashes de linaje local.

Las huellas lógicas obtenidas fueron:

MASTER:
6c7b9511e14187b80416f202a86e453e954d0823c16a21668cff3ccc1b44f325

FIGHTER:
f33c31ca96d50150e634d6924f63ee5c1ab4c765bed633fde5c4b7d3b21da77f

Estas huellas excluyen row_hash para permitir una
comparación del contenido de negocio entre equipos.

### 9. Observaciones y limitaciones

La ausencia inicial de las bases SQLite fue consecuencia
de su exclusión intencional del control de versiones.
Ambas bases se reconstruyeron correctamente.

Se instaló nbclient únicamente en el entorno local,
sin modificar los archivos de dependencias del proyecto.

La copia ejecutada del notebook incorporó una celda
adicional para exportar el manifiesto como evidencia.
El notebook original permaneció intacto.

Las advertencias relacionadas con el kernel temporal,
el transporte TCP de Jupyter y su finalización no
impidieron completar las validaciones.

El equipo había identificado previamente diferencias
CRLF/LF en 406 registros de MASTER. Esta validación
no volvió a cuantificar esas diferencias entre equipos.

No se exige igualdad binaria entre los archivos de
distintos entornos cuando existen diferencias de origen
o linaje local.

La equivalencia lógica completa entre macOS y Linux Mint
permanece pendiente de comparación de huellas.

Los tiempos de ejecución son observaciones locales,
no resultados de un benchmark controlado.

### 10. Conclusión y aprobación técnica

La implementación integrada de TRANSFORMED cumplió
todos los criterios evaluados en Linux Mint.

Se verificó la conservación de registros, la integridad
de las fuentes, la persistencia temporal en Parquet,
la reproducibilidad lógica local y la coincidencia
de los indicadores de calidad.

No se detectaron defectos de implementación durante
las validaciones realizadas.

DICTAMEN TÉCNICO LOCAL: APROBADO.

La aprobación conjunta queda condicionada a la
comparación de las huellas lógicas con Emiliano
y a la revisión final del equipo.

No se realizaron modificaciones al código integrado,
commits adicionales ni fusiones hacia develop o main.

Responsable de la validación:
Jhonatan Enrique Díaz Campos.
