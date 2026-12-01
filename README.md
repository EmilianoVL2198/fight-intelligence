# Fight Intelligence — Combat Sports Analytics

Proyecto académico de Fundamentos de Ingeniería de Datos, Universidad de Guadalajara, 2026. Estado: pipeline y dashboard integrados en `integration/final` (base documental `1af5d52`); revisión y entrega definitiva pendientes.

## Propósito

¿Qué patrones de rendimiento técnico están asociados con la victoria en los combates de MMA y cómo pueden utilizarse para comparar los perfiles competitivos de los peleadores?

El tablero está orientado a analistas deportivos interesados en explorar resultados históricos, comparar perfiles y evaluar la disponibilidad de estadísticas (usuario objetivo propuesto, pendiente de aprobación conjunta). El alcance es descriptivo: no se realizan predicciones, entrenamiento de modelos ni inferencias causales.

## Fuentes

Fuente declarada en el repositorio: [UFC Datasets 1994–2026, Kaggle](https://www.kaggle.com/datasets/neelagiriaditya/ufc-datasets-1994-2025), licencia declarada CC0. Verificar la versión y licencia de la descarga antes de redistribuirla.

| Archivo CSV | Granularidad | Filas de referencia | Columnas | Clave natural |
|---|---|---:|---:|---|
| master.csv | Combate | 11,441 | 93 | fight_id |
| fighter.csv | Peleador | 4,581 | 16 | fighter_id |

Descargar los archivos desde la fuente o utilizar las copias originales conservadas por el equipo. Colocarlos sin modificaciones en `Ingesta_de_Datos/Datasets_raw/`, con los nombres exactos de la tabla. No subir credenciales ni datos generados a Git. Las huellas físicas pueden variar por finales de línea; consultar el [contrato RAW](docs/data_contract.md) y la [validación cruzada](docs/transformed_integration.md).

## Arquitectura

```mermaid
flowchart LR
 A[CSV] --> B[RAW SQLite]
 B --> C[EXTRACTED SQLite y CDC]
 C --> D[TRANSFORMED Parquet y manifiesto]
 D --> E[SERVING DuckDB]
 E --> F[Streamlit y Plotly]
```

Cada capa consume los productos de la anterior. SQLite conserva datos y trazabilidad transaccional; Pandas permite normalizar y validar; PyArrow escribe Parquet columnar; DuckDB organiza hechos, dimensiones y métricas analíticas; Streamlit y Plotly presentan resultados interactivos. Pytest y Ruff verifican comportamiento y calidad del código; Git permite revisar cambios por ramas.

## Estructura

| Ruta | Responsabilidad |
|---|---|
| `Codes/` | Notebooks de ingesta, auditoría, CDC, extracción, transformación y SERVING |
| `Utilidades/` | Módulos especializados y configuración de rutas |
| `Ingesta_de_Datos/` | CSV originales y base RAW |
| `Extraccion_de_Datos/` | Base EXTRACTED y estructura de logs |
| `Transformacion_de_Datos/` | Parquet, manifiesto y estructura de reportes |
| `Modelado_de_Datos/` | Base analítica DuckDB |
| `streamlit/` | Aplicación, componentes, vistas y proveedores |
| `tests/` | Pruebas automatizadas |
| `docs/` | Contratos, evidencias, auditoría y reporte |

## Instalación en macOS y Linux

Se requiere acceso al repositorio privado, Python 3.12, Git y un editor con soporte Jupyter (por ejemplo, VS Code con extensiones Python y Jupyter). Ejecutar desde la raíz del proyecto. Para reproducir la base integrada, seleccionar la rama correspondiente; durante la revisión documental se utiliza `docs/final-documentation`.

```bash
git clone https://github.com/EmilianoVL2198/fight-intelligence.git
cd fight-intelligence
git switch --track origin/integration/final
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python --version
```

Si `python3.12` no está disponible con ese nombre, comprobar que `python3` corresponde a Python 3.12 antes de crear el entorno. Si ya existe la rama local, usar `git switch integration/final` en lugar de crearla otra vez.

Las versiones directas declaradas son Pandas 3.1.1, NumPy 2.5.5, PyArrow 26.0.1, DuckDB 2.0.1, Streamlit 1.67.0, Plotly 7.2.0, Kaggle 2.2.5, ipykernel 7.4.0, Pytest 9.2.0 y Ruff 0.17.6. `requirements-lock.txt` registra dependencias adicionales, incluidas algunas específicas de plataforma; no se garantiza que sea instalable sin cambios en todos los sistemas. No modificar las dependencias oficiales sin aprobación conjunta.

Seleccionar `.venv` como kernel de los notebooks. Los entornos comunicados son macOS con Python 3.12.9 y Linux Mint con Python 3.12.3. La ejecución completa de SERVING debe realizarse en un equipo compatible con DuckDB.

## Ejecución reproducible

Antes de reconstruir, cerrar Streamlit y otras conexiones a las bases, conservar copias de productos existentes si son necesarios y verificar los CSV. Los siguientes pasos generan o actualizan archivos locales ignorados por Git. Ejecutar en orden y detenerse si falla una validación.

### 1. RAW

Ejecutar `Codes/INGESTA.ipynb` con los CSV disponibles. El notebook llama a `run_ingestion()` de `Utilidades/ingestion.py`, genera `Ingesta_de_Datos/Base_de_datos/base_datos.db` y comprueba integridad y conteos. Ejecutar también `Codes/AUDITORIA_RAW.ipynb` para revisar calidad, claves, nulos y estadísticas.

### 2. EXTRACTED

Ejecutar `Codes/EXTRACCION.ipynb` con `EXECUTE_EXTRACTION = True`. Para comprobar idempotencia, activar `EXECUTE_IDEMPOTENCY_TEST = True` cuando RAW no haya cambiado. La salida es `Extraccion_de_Datos/Base_de_datos/extracted.db`, con snapshots, metadatos y cambios CDC. `Codes/CDC_DEMO.ipynb` complementa la demostración del mecanismo. Restaurar los controles a `False` cuando no se deseen escrituras.

Consultar [extracción](docs/extraction_contract.md), [CDC](docs/cdc_contract.md) e [integración EXTRACTED](docs/extracted_integration.md).

### 3. TRANSFORMED

Ejecutar `Codes/TRANSFORMACION.ipynb` con `EXECUTE_FULL = True`. Mantener `PUBLISH_PRODUCTION = False` para validar temporalmente; cambiarlo a `True` para generar los productos que consume SERVING. Se publican `master.parquet`, `fighter.parquet` y `transformation_manifest.json` en `Transformacion_de_Datos/Processed/`. Restaurar los controles a `False` cuando no se requiera ejecución.

La transformación conserva claves y registros, normaliza tipos y texto, deriva métricas y distingue nulos de ceros. Consultar [contrato v1.0](docs/transformation_contract.md) e [integración TRANSFORMED](docs/transformed_integration.md).

### 4. SERVING

En un equipo compatible, ejecutar `Codes/SERVING.ipynb` con `PUBLICAR = True`. El notebook llama a `build_serving()` de `Utilidades/serving.py`. El constructor verifica los productos TRANSFORMED, genera el modelo dimensional y publica `Modelado_de_Datos/serving.db` tras las validaciones. Restaurar `PUBLICAR = False` para consultar la base sin reconstruirla.

El modelo contiene `dim_date`, `dim_event`, `dim_weight_class`, `dim_fighter`, `fact_fight`, `fact_fighter_performance` y `serving_metadata`. Las tablas de hechos representan combates y participaciones individuales, respectivamente. Consultar [contrato v1.1](docs/serving_contract.md) y [DDL](docs/serving_schema.sql).

### Alternativa desde Python

Los siguientes comandos llaman a las funciones existentes con sus rutas predeterminadas. No sustituyen la entrega de notebooks ejecutados ni las auditorías de cada capa. Ejecutar uno por uno, revisar sus resultados y no continuar si falla alguno.

```bash
python -c 'from Utilidades.ingestion import run_ingestion; print(run_ingestion())'
python -c 'from Utilidades.extraction import run_extraction; print(run_extraction())'
python -c 'from Utilidades.transformation import run_transformation; print(run_transformation())'
python -c 'from Utilidades.serving import build_serving; print(build_serving())'
```

## Dashboard

Desde la raíz del proyecto, con el entorno activado:

```bash
python -m streamlit run streamlit/app.py
```

Seleccionar la fuente en el menú lateral:

- **DEMO:** datos sintéticos, sin necesidad de base DuckDB. No representan resultados académicos.
- **SERVING:** datos reales de `Modelado_de_Datos/serving.db`, consultados en solo lectura. El proveedor ejecuta DuckDB en un subproceso y valida columnas y tipos; no sustituye silenciosamente datos reales por sintéticos si hay errores.

| Sección | Utilidad |
|---|---|
| Overview | Actividad histórica, resultados y cobertura |
| Fighter Explorer | Perfil, métricas e historial individual |
| Fighter Comparison | Comparación de perfiles y enfrentamientos directos |
| Rankings | Ordenamiento de métricas con filtros y umbrales |
| Events & Divisions | Exploración de eventos y categorías |
| Data Quality | Cobertura, incidencias y conciliaciones |

Las vistas consumidas son `vw_fight_overview`, `vw_fighter_performance`, `vw_fighter_summary`, `vw_fighter_division_summary`, `vw_event_summary`, `vw_weight_class_summary` y `vw_data_quality`. Las métricas agregadas pertenecen a SERVING; el tablero presenta y filtra los resultados según el alcance disponible.

La guía describe el dashboard integrado en `1af5d52`, no el rediseño Octagon Pro todavía en revisión. La carpeta autónoma solicitada por el profesor sigue pendiente de preparación conjunta: el código actual utiliza `Utilidades/config.py` y la base de `Modelado_de_Datos/`.

## Pruebas y calidad

En un equipo compatible con DuckDB:

```bash
python -m pytest -q
python -m ruff check Utilidades/ streamlit/ tests/
python -m ruff format --check streamlit/ tests/test_dashboard_*.py
```

Para validar solamente el dashboard en modo sintético:

```bash
python -m pytest tests/test_dashboard_*.py -v
```

No se garantiza que todas las comprobaciones de estilo global pasen en el commit integrado sin una ejecución final. No aplicar correcciones automáticas sobre módulos compartidos desde la rama documental.

| Evidencia histórica | Resultado | Referencia |
|---|---|---|
| EXTRACTED | 16,022 registros y 226 pruebas aprobadas | `docs/extracted_integration.md` |
| TRANSFORMED | 358 pruebas, 11,441 × 107 y 4,581 × 21 | `docs/transformed_integration.md` y evidencias cruzadas |
| Dashboard DEMO | 43 pruebas aprobadas | Ejecución Linux del bloque 6, commit `0a7ed5d` |

La equivalencia lógica de TRANSFORMED entre macOS y Linux excluye `row_hash` por diferencias de linaje; no implica igualdad binaria de los archivos. Las 442 pruebas de integración y el tiempo de lectura de SERVING comunicados por el equipo requieren evidencia final antes de declararse resultados verificados en este README.

## Limitaciones y entrega

- El análisis es histórico y descriptivo; no establece causalidad ni predice ganadores.
- Hay combates sin estadísticas y categorías originales sin clasificación definitiva. Los denominadores inválidos no deben interpretarse como métricas cero.
- DuckDB 2.0.1 produjo una instrucción ilegal en Linux Mint sobre Intel Core i5-3210M. La causa exacta no está confirmada. Se prioriza validar SERVING en el equipo compatible de Emiliano; no se ha aprobado un cambio de versión.
- Los nombres y formatos de algunos productos difieren de los solicitados por el profesor. Consultar [auditoría de cumplimiento](docs/final_audit.md) para las acciones pendientes.
- El ZIP académico debe incluir los productos generados, notebooks ejecutados, aplicación portable y reporte PDF. Un `git archive` no constituye por sí solo la entrega. No incorporar esos productos a Git mediante `git add -f`.

## Colaboración y autores

- Emiliano Villalobos Luevano: ingesta, orquestación de extracción y transformación, transformación FIGHTER, SERVING y rediseño visual en curso.
- Jhonatan Enrique Diaz Campos: auditoría RAW, motor CDC, transformación MASTER, dashboard inicial y documentación final.

Integración, validación cruzada y aprobación académica son actividades conjuntas. Consultar [CONTRIBUTING.md](CONTRIBUTING.md). No realizar merges a `develop` o `main` desde la rama documental sin aprobación conjunta.

Licenciatura en Inteligencia Artificial y Ciencia de los Datos. La licencia del código se encuentra en `LICENSE`; los datos conservan las condiciones de su fuente original. La publicación definitiva queda sujeta a revisión conjunta.
