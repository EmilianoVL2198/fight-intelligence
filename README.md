
# Fight Intelligence
### Combat Sports Analytics

![Status](https://img.shields.io/badge/Status-In%20Development-orange)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-yellow)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![License](https://img.shields.io/badge/License-MIT-green)

## Descripción

Fight Intelligence es un proyecto de Ingeniería de Datos
orientado al análisis del rendimiento técnico y competitivo
de peleadores de artes marciales mixtas (MMA).

El proyecto busca transformar datos históricos de combates
en información estructurada, confiable y accesible mediante
un pipeline reproducible y un tablero analítico interactivo.

## Pregunta de negocio

¿Qué patrones de rendimiento técnico están asociados con
la victoria en los combates de MMA y cómo pueden utilizarse
para comparar los perfiles competitivos de los peleadores?

## Objetivos

- Implementar un pipeline de Ingeniería de Datos.
- Garantizar la calidad y trazabilidad de la información.
- Construir un modelo dimensional para consultas analíticas.
- Identificar patrones históricos de rendimiento deportivo.
- Desarrollar un comparador interactivo de peleadores.
- Aplicar buenas prácticas de desarrollo colaborativo.

## Arquitectura propuesta y avance

```mermaid
flowchart LR
    A[CSV / Kaggle] --> B[RAW / SQLite]
    B --> C[EXTRACTED]
    C --> D[TRANSFORMED / Parquet]
    D --> E[SERVING / DuckDB]
    E --> F[Streamlit]
```

## Fuentes de datos

**UFC Datasets 1994–2026**

Fuente: [Kaggle](https://www.kaggle.com/datasets/neelagiriaditya/ufc-datasets-1994-2025)

Licencia declarada: CC0 - Public Domain.

| Dataset | Registros | Columnas |
|---|---:|---:|
| master.csv | 11,441 | 93 |
| fighter.csv | 4,581 | 16 |

Los archivos originales no se incluyen en el repositorio.
Se documentará su procedimiento de adquisición.

## Stack tecnológico

| Tecnología | Propósito |
|---|---|
| Python | Desarrollo del pipeline |
| Pandas | Procesamiento de datos |
| SQLite | Persistencia inicial |
| Apache Parquet | Almacenamiento columnar |
| DuckDB | Data Warehouse analítico |
| Streamlit | Aplicación interactiva |
| Plotly | Visualización |
| Pytest | Pruebas automatizadas |
| Ruff | Calidad del código |
| Git y GitHub | Control de versiones |

## Estructura del proyecto

```text
fight-intelligence/
├── Codes/
├── Utilidades/
├── Ingesta_de_Datos/
├── Extraccion_de_Datos/
├── Transformacion_de_Datos/
├── Modelado_de_Datos/
├── streamlit/
├── tests/
├── docs/
├── requirements.txt
├── requirements-lock.txt
├── .gitignore
└── README.md
```

## Instalación

Clonar el repositorio:

```bash
git clone https://github.com/EmilianoVL2198/fight-intelligence.git
cd fight-intelligence
```

Crear un entorno virtual:

```bash
python3 -m venv .venv
```

Activar en macOS o Linux:

```bash
source .venv/bin/activate
```

Activar en Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Instalar dependencias:

```bash
python -m pip install -r requirements.txt
```

## Ejecución de RAW y EXTRACTED

Colocar `master.csv` y `fighter.csv` en `Ingesta_de_Datos/Datasets_raw/`. Ejecutar `Codes/INGESTA.ipynb` para generar RAW y revisar `Codes/AUDITORIA_RAW.ipynb`. Utilizar el kernel del entorno virtual del proyecto.

En `Codes/EXTRACCION.ipynb`, activar `EXECUTE_EXTRACTION` únicamente cuando se desee escribir en EXTRACTED. Activar `EXECUTE_IDEMPOTENCY_TEST` para comprobar una segunda ejecución sin modificaciones de RAW. Mantener ambos controles en `False` cuando no se requieran escrituras. Cada extracción exitosa agrega metadatos incluso sin cambios efectivos.

```bash
python -m pytest -q
python -m ruff check Utilidades/extraction.py Utilidades/cdc.py tests/test_extraction.py tests/test_cdc.py
```

La integración reportó 226 pruebas aprobadas, 16,022 registros extraídos y cero cambios efectivos en la segunda ejecución. Consultar [informe de integración](docs/extracted_integration.md), [contrato de extracción](docs/extraction_contract.md) y [contrato CDC](docs/cdc_contract.md). La integración fue aprobada e incorporada a `develop` mediante el commit `e57d01b`.

## Ejecución de TRANSFORMED

Con EXTRACTED disponible, ejecutar `Codes/TRANSFORMACION.ipynb` con el kernel del entorno virtual. Activar `EXECUTE_FULL=True` y mantener `PUBLISH_PRODUCTION=False` para validar en un directorio temporal. Activar la publicación únicamente cuando se requiera generar los archivos de producción. Mantener ambos controles en `False` cuando no se requiera ejecutar el pipeline.

La integración del contrato v1.0 fue validada sobre `477160f` en macOS y Linux Mint: 358 pruebas aprobadas en cada equipo, MASTER de 11,441 × 107 y FIGHTER de 4,581 × 21, cero duraciones no resueltas y EXTRACTED intacto. Las huellas lógicas coinciden entre plataformas, excluyendo `row_hash` por diferencias de linaje; esto no implica igualdad binaria de Parquet.

Consultar el [contrato TRANSFORMED](docs/transformation_contract.md) y el [informe de integración](docs/transformed_integration.md). Ambos integrantes aprobaron el cierre; la fusión a `develop` está pendiente.

## Roadmap

- [x] Definición del problema de negocio.
- [x] Selección y auditoría de datasets.
- [x] Configuración del entorno colaborativo.
- [x] Ingesta de datos.
- [x] Auditoría de calidad RAW.
- [x] Extracción y control de cambios (validación técnica en rama de integración).
- [x] Aprobación conjunta e integración de EXTRACTED a develop.
- [x] Transformación y validación.
- [x] Aprobación conjunta de TRANSFORMED.
- [ ] Integración de TRANSFORMED a develop.
- [ ] Modelado dimensional.
- [ ] Desarrollo del tablero analítico.
- [ ] Pruebas y documentación.
- [ ] Publicación de la versión 1.0.0.

## Autores

- Emiliano Villalobos Luevano
- Jhonatan Enrique Diaz Campos

Licenciatura en Inteligencia Artificial y Ciencia de los Datos.

Proyecto académico de Ingeniería de Datos, 2026.

## Alcance

El proyecto tiene fines académicos y analíticos.
No pretende predecir resultados deportivos ni establecer
relaciones causales entre las estadísticas y las victorias.

## Licencia

El código del proyecto se distribuirá bajo la licencia MIT,
una vez confirmada por ambos autores.
Los datos conservan las condiciones de su fuente original.
