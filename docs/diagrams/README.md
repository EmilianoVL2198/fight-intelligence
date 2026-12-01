# Diagramas técnicos

Fuentes Mermaid y DOT editables. Los PDF vectoriales correspondientes están en `docs/report/figures/`. Revisar contra la integración definitiva.

## 01_pipeline
```mermaid
flowchart TD
 A["master.csv / fighter.csv"] --> B["RAW · run_ingestion"]
 B --> C["base_datos.db · raw_master / raw_fighter / ingestion_metadata"]
 C --> D["EXTRACTED · run_extraction"]
 D --> E["extracted.db · extracted_master / extracted_fighter / extraction_metadata / cdc_changes"]
 E --> F["TRANSFORMED · run_transformation"]
 F --> G["master.parquet / fighter.parquet / transformation_manifest.json"]
 G --> H["SERVING · build_serving"]
 H --> I["serving.db · dimensiones, hechos y siete vistas"]
 I --> J["PRESENTATION · Streamlit / Plotly"]

 E --> X["CDC JSON y log JSONL"]
 G --> Y["Linaje JSON, log, bitácoras y calidad CSV"]
 G --> Z["Copias transformed_master / fighter.parquet"]
 I --> P["streamlit/serving.db · copia portable"]
 P --> J
```

## 02_modelo_dimensional
```mermaid
erDiagram
 DIM_DATE ||--o{ DIM_EVENT : event_date
 DIM_DATE ||--o{ FACT_FIGHT : event_date
 DIM_EVENT ||--o{ FACT_FIGHT : event_id
 DIM_WEIGHT_CLASS ||--o{ FACT_FIGHT : weight_class
 DIM_FIGHTER ||--o{ FACT_FIGHT : r_fighter_id
 DIM_FIGHTER ||--o{ FACT_FIGHT : b_fighter_id
 DIM_FIGHTER |o--o{ FACT_FIGHT : winner_id
 FACT_FIGHT ||--o{ FACT_FIGHTER_PERFORMANCE : fight_id
 DIM_FIGHTER ||--o{ FACT_FIGHTER_PERFORMANCE : fighter_id
 DIM_FIGHTER ||--o{ FACT_FIGHTER_PERFORMANCE : opponent_id
 DIM_DATE {
  DATE event_date PK
 }
 DIM_EVENT {
  VARCHAR event_id PK
  DATE event_date FK
 }
 DIM_WEIGHT_CLASS {
  VARCHAR weight_class PK
 }
 DIM_FIGHTER {
  VARCHAR fighter_id PK
 }
 FACT_FIGHT {
  VARCHAR fight_id PK
  VARCHAR event_id FK
  DATE event_date FK
  VARCHAR weight_class FK
  VARCHAR r_fighter_id FK
  VARCHAR b_fighter_id FK
  VARCHAR winner_id FK
 }
 FACT_FIGHTER_PERFORMANCE {
  VARCHAR fight_id PK, FK
  VARCHAR fighter_id PK, FK
  VARCHAR opponent_id FK
 }
 SERVING_METADATA {
  VARCHAR dataset PK
 }
```

## 03_extraccion_cdc
```mermaid
flowchart TD
 A["RAW: lectura de ambos datasets y metadatos"] --> B["BEGIN IMMEDIATE en EXTRACTED"]
 B --> C["Por dataset: snapshot anterior y clave natural"]
 C --> D["add_row_hashes: SHA-256; verificar hashes anteriores"]
 D --> E["detect_changes y validate_change_set"]
 E --> F["INSERT / UPDATE / DELETE / UNCHANGED"]
 F --> G["register_extraction y persist_cdc_changes"]
 G --> H["apply_snapshot_changes y validate_snapshot"]
 H --> I{"Ambos datasets e integridad FK válidos?"}
 I -->|Sí| J["COMMIT: extracted.db"]
 I -->|No| K["ROLLBACK de la transacción"]
 C -. "Eliminación total no autorizada" .-> K
 D -. "Error de integridad" .-> K
 H -. "Excepción" .-> K

 J --> X["academic_exports · CDC JSON y log JSONL"]
```

## 04_transformacion
```mermaid
flowchart TD
 A["extracted.db · snapshots y metadatos"] --> B["read_extracted"]
 B --> C["transform_master"]
 B --> D["transform_fighter"]
 C --> E["validate_output: esquema y claves"]
 D --> E
 E --> F["Orden por clave natural y validate_references"]
 F --> G["Parquet temporal · PyArrow / Snappy"]
 G --> H["Lectura de retorno y assert_frame_equal"]
 H --> I["Manifiesto: SHA-256, dimensiones, calidad y origen"]
 I --> J["Respaldar archivos existentes"]
 J --> K["os.replace: Parquet y manifiesto al final"]
 K --> L["Processed: tres archivos publicados"]
 K -. "Excepción controlada" .-> M["Restaurar archivos reemplazados"]

 L --> X["academic_lineage / bitacora / quality"]
 L --> Y["academic_compatibility · copias Parquet"]
```

## 05_dashboard
```mermaid
flowchart TD
 A["app.py · navigation"] --> B{"Modo explícito"}
 B -->|DEMO| C["DemoProvider · datos sintéticos"]
 B -->|SERVING| D["DuckDBProvider · subprocess"]
 E["Modelado_de_Datos/serving.db"] -->|Solo lectura| D
 D --> F["Arrow IPC · validación de columnas y tipos"]
 C --> G["DataProvider.read · whitelist y validate_frame"]
 F --> G
 G --> H["DataFrame independiente"]
 H --> I["Overview / Fighter Explorer / Fighter Comparison"]
 H --> J["Rankings / Events & Divisions / Data Quality"]
 I --> K["Streamlit y Plotly"]
 J --> K
 D -. "Error de lectura" .-> L["Mensaje de error; sin fallback automático"]

 P["streamlit/serving.db · prioridad local"] --> D
```

## 06_publicacion_serving
```mermaid
flowchart TD
 A["Parquet y manifiesto"] --> B["read_sources · verificar entradas"]
 B --> C["build_dimensions / build_facts"]
 C --> D["validate_model y serving_metadata"]
 D --> E["candidate.db temporal · DDL e INSERT BY NAME"]
 E --> F["create_analytics_views y CHECKPOINT"]
 F --> G["Reabrir candidato en solo lectura"]
 G --> H["validate_persisted / validate_views / control_pct"]
 H --> I["Verificar WAL y fuentes sin cambios"]
 I --> J{"Validaciones aprobadas?"}
 J -->|Sí| K["os.replace · serving.db"]
 J -->|No| L["No publicar; conservar destino anterior"]
 H -. "Excepción" .-> L
 B -. "Excepción" .-> L

 K --> P["Copia portable streamlit/serving.db"]
```
