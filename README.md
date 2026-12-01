# Fight Intelligence — Combat Sports Analytics

Proyecto académico de Fundamentos de Ingeniería de Datos, Universidad de Guadalajara, 2026. Estado: cierre técnico certificado en `a9b2b28db56680d07b8445c57b8a0cb592a40453`; documentación en conciliación para aprobación conjunta.

## Propósito

¿Qué patrones de rendimiento técnico están asociados con la victoria en los combates de MMA y cómo pueden utilizarse para comparar los perfiles competitivos de los peleadores?

El tablero está orientado a analistas deportivos y aficionados de MMA interesados en explorar resultados históricos, comparar perfiles y evaluar la disponibilidad de estadísticas. El alcance es descriptivo: no se realizan predicciones, entrenamiento de modelos ni inferencias causales.

## Fuentes

Fuente declarada en el repositorio: [UFC Datasets 1994–2026, Kaggle](https://www.kaggle.com/datasets/neelagiriaditya/ufc-datasets-1994-2025), licencia declarada CC0. La ficha de Kaggle consultada el 1 de diciembre de 2026 declara CC0 (Public Domain), fuente UFCStats.com y cobertura del 12 de noviembre de 1993 al 8 de agosto de 2026; actualización prevista trimestral. El número exacto de versión no es visible. La instantánea certificada se identifica por fecha de corte y SHA-256 de los CSV. La declaración CC0 no constituye una verificación jurídica independiente de los derechos de la fuente original.

- `master.csv`: `61e69306df626af77f8730b4e8a46306769c2c0ef5366a6bf51046f24dc1c741`
- `fighter.csv`: `5a55b4cacf0b7e6799f27fab6c001527f0db3c1fe8af14b13d6f550b58149882`

Evidencia: `docs/evidencias/procedencia/kaggle.png`.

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
| `Extraccion_de_Datos/` | Base EXTRACTED y exportaciones CDC |
| `Transformacion_de_Datos/` | Parquet, manifiesto, lineage y reportes académicos |
| `Modelado_de_Datos/` | Base analítica DuckDB |
| `streamlit/` | Aplicación, componentes, vistas y proveedores |
| `tests/` | Pruebas automatizadas |
| `docs/` | Contratos, evidencias, auditoría y reporte |

## Instalación en macOS y Linux

Se requiere acceso al repositorio privado, Python 3.12, Git y un editor con soporte Jupyter (por ejemplo, VS Code con extensiones Python y Jupyter). Ejecutar desde la raíz del proyecto. Para reproducir las exportaciones descritas, utilizar la rama publicada `integration/final-certification` como referencia técnica.

```bash
git clone https://github.com/EmilianoVL2198/fight-intelligence.git
cd fight-intelligence
git switch --track origin/integration/final-certification
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python --version
```

Si `python3.12` no está disponible con ese nombre, comprobar que `python3` corresponde a Python 3.12 antes de crear el entorno. Si ya existe la rama local, usar `git switch integration/final-certification` en lugar de crearla otra vez.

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
- **SERVING:** datos reales de `streamlit/serving.db` si existe, o de `Modelado_de_Datos/serving.db` como alternativa, consultados en solo lectura. El proveedor ejecuta DuckDB en un subproceso y valida columnas y tipos; no sustituye silenciosamente datos reales por sintéticos si hay errores.

| Sección | Utilidad |
|---|---|
| Overview | Actividad histórica, resultados y cobertura |
| Fighter Explorer | Perfil, métricas e historial individual |
| Fighter Comparison | Comparación de perfiles y enfrentamientos directos |
| Rankings | Ordenamiento de métricas con filtros y umbrales |
| Events & Divisions | Exploración de eventos y categorías |
| Data Quality | Cobertura, incidencias y conciliaciones |

Las vistas consumidas son `vw_fight_overview`, `vw_fighter_performance`, `vw_fighter_summary`, `vw_fighter_division_summary`, `vw_event_summary`, `vw_weight_class_summary` y `vw_data_quality`. Las métricas agregadas pertenecen a SERVING; el tablero presenta y filtra los resultados según el alcance disponible.

El rediseño Octagon Pro (`000e78d`) y la portabilidad (`e53b84e`) están incluidos en la base funcional. Para preparar la carpeta autónoma, en un equipo compatible y con SERVING publicado y cerrado:

```bash
cp Modelado_de_Datos/serving.db streamlit/serving.db
sha256sum Modelado_de_Datos/serving.db streamlit/serving.db
cd streamlit
python3.12 -m venv /tmp/fight-intelligence-app-venv
source /tmp/fight-intelligence-app-venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run app.py
```

En macOS usar `shasum -a 256` si no existe `sha256sum`. Comprobar que las huellas coincidan; para probar autonomía real, copiar toda la carpeta streamlit a una ubicación fuera del repositorio y repetir la instalación y ejecución allí. No incluir el entorno virtual en la entrega. La base local tiene prioridad; actualizarla después de reconstruir SERVING.

## Exportaciones académicas

Desde la raíz, después de publicar TRANSFORMED, sin escritores concurrentes:

```bash
python -m Utilidades.academic_exports
python -m Utilidades.academic_lineage
python -m Utilidades.academic_bitacora
python -m Utilidades.academic_quality
python -m Utilidades.academic_compatibility
```

| Módulo | Productos | Resultado local |
|---|---|---|
| [CDC](docs/academic_exports.md) | `Extraccion_de_Datos/Logs/cdc_{master,fighter}.json`, `extraccion_log.jsonl` | 11,441 y 4,581 cambios; 2 registros de extracción |
| [Lineage](docs/academic_lineage.md) | `Transformacion_de_Datos/Logs/lineage_transformed_{master,fighter}.json`, `transformacion_log.jsonl` | 1 registro por dataset; 2 líneas de log |
| [Bitácora](docs/academic_bitacora.md) | `Transformacion_de_Datos/Reportes/bitacora_transformed_{master,fighter}.csv` | 10 y 6 reglas |
| [Calidad](docs/academic_quality.md) | `Transformacion_de_Datos/Reportes/calidad_transformed_{master,fighter}.csv` | 25 y 21 indicadores |
| [Compatibilidad](docs/academic_compatibility.md) | `Transformacion_de_Datos/Processed/transformed_{master,fighter}.parquet`, `Codes/MODELADO.ipynb` | 3 copias idénticas por SHA-256 |

Las expresiones entre llaves en la tabla indican dos nombres de archivo, no un nombre literal. Los alias no son entradas del pipeline; si cambian los originales, revisar y retirar las copias obsoletas antes de regenerarlas. Copiar el notebook no equivale a ejecutarlo. La entrega certificada contiene MODELADO idéntico al SERVING ejecutado. `utils.py` reexporta 13 funciones de calidad sin duplicar implementación.

El log EXTRACTED reconstruye las extracciones exitosas persistidas; el log TRANSFORMED describe el manifiesto vigente, no un historial acumulativo. Las bitácoras documentan reglas y efectos esperados, no cambios individuales. No se inventan tiempos ni fallos. Los reemplazos de archivos no son atómicos como conjunto. Consultar [validación académica](docs/academic_validation.md).

## Pruebas y calidad

Los comandos siguientes permiten repetir la suite y el alcance Ruff de certificación si resulta necesario; no son un requisito para abrir el entregable ya construido.

En un equipo compatible con DuckDB:

```bash
python -m pytest -q
python -m ruff check Utilidades/academic_*.py Utilidades/utils.py tests/test_academic_*.py scripts/audit_serving.py
python -m ruff format --check Utilidades/academic_*.py Utilidades/utils.py tests/test_academic_*.py scripts/audit_serving.py
```

En el equipo Linux con incompatibilidad DuckDB se ejecutaron tres sesiones explícitas, excluyendo los cuatro módulos `test_serving*.py` y `test_dashboard_provider.py`. No ejecutar la suite completa en ese equipo sin resolver la incompatibilidad. Para las pruebas académicas:

```bash
python -m pytest tests/test_academic_*.py -v
ruff check Utilidades/academic_*.py Utilidades/utils.py tests/test_academic_*.py
ruff format --check Utilidades/academic_*.py Utilidades/utils.py tests/test_academic_*.py
```

| Evidencia | Resultado |
|---|---|
| A6, commit `aa930d4` | 20 académicas + 358 pipeline + 44 dashboard = 422 aprobadas, tres sesiones |
| Ruff académico | 11 archivos, sin errores ni cambios de formato |
| Reproducibilidad A6 | 13/13 productos; 18/18 huellas tras regresión |
| Portabilidad previa, `e53b84e` | 446 pruebas aprobadas en 13.16 s; evidencia de terminal de Emi |

La certificación final del commit `a9b2b28db56680d07b8445c57b8a0cb592a40453` registra 466 pruebas aprobadas en 13.20 s, 63/63 comprobaciones SERVING y 13/13 productos académicos reproducibles. La equivalencia lógica histórica de TRANSFORMED entre macOS y Linux excluye `row_hash` y no implica igualdad binaria. Ruff final aprobó el alcance de 12 archivos; no se afirma cobertura global.

## Limitaciones y entrega

- El análisis es histórico y descriptivo; no establece causalidad ni predice ganadores.
- Hay combates sin estadísticas y categorías originales sin clasificación definitiva. Los denominadores inválidos no deben interpretarse como métricas cero.
- DuckDB 2.0.1 produjo una instrucción ilegal en Linux Mint sobre Intel Core i5-3210M. La causa exacta no está confirmada. SERVING se certificó posteriormente en el equipo compatible de Emiliano; no se ha aprobado un cambio de versión.
- Los alias y exportaciones académicas están certificados; queda acordar su aceptación, la separación RAW/EXTRACTED y el modelo dimensional compartido. Consultar [auditoría de cumplimiento](docs/final_audit.md) para las acciones pendientes.
- El ZIP académico debe incluir los productos generados, notebooks ejecutados, aplicación portable y reporte PDF. Un `git archive` no constituye por sí solo la entrega. No incorporar esos productos a Git mediante `git add -f`.

## Colaboración y autores

- Emiliano Villalobos Luevano: ingesta, orquestación de extracción y transformación, transformación FIGHTER, SERVING y rediseño Octagon Pro y portabilidad.
- Jhonatan Enrique Díaz Campos: auditoría RAW, motor CDC, transformación MASTER, dashboard inicial y documentación final.

Integración, validación cruzada y aprobación académica son actividades conjuntas. Consultar [CONTRIBUTING.md](CONTRIBUTING.md). No realizar merges a `develop` o `main` desde la rama documental sin aprobación conjunta.

Licenciatura en Inteligencia Artificial y Ciencia de los Datos. La licencia del código se encuentra en `LICENSE`; los datos conservan las condiciones de su fuente original. La publicación definitiva queda sujeta a revisión conjunta.

## Certificación final

Se verificaron seis notebooks (67 celdas, 33.711 s), siete vistas, 206 archivos del inventario provisional y 80 del inventario de evidencias (sin contar el propio inventario). La base autónoma coincide con SERVING. Las diez capturas fueron comunicadas como revisadas; el registro automático conserva revisión manual pendiente. CSS/SVG sustituyen el banner PNG externo. No se realizó una segunda reconstrucción integral desde CSV. Pendientes: aprobación conjunta de diferencias de rúbrica y PDF, limpieza e inventario del ZIP oficial. El PDF de revisión ya fue inspeccionado; no se requiere repetir la certificación si se conserva la identidad técnica.
