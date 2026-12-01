from pathlib import Path

# Raíz del proyecto
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# RAW
RAW_DIR = PROJECT_ROOT / "Ingesta_de_Datos" / "Datasets_raw"
RAW_DB = PROJECT_ROOT / "Ingesta_de_Datos" / "Base_de_datos" / "base_datos.db"

# EXTRACTED
EXTRACTED_DIR = PROJECT_ROOT / "Extraccion_de_Datos"

EXTRACTED_DB = EXTRACTED_DIR / "Base_de_datos" / "extracted.db"

EXTRACTION_LOGS = EXTRACTED_DIR / "Logs"

# TRANSFORMED
PROCESSED_DIR = PROJECT_ROOT / "Transformacion_de_Datos" / "Processed"
TRANSFORMATION_LOGS = PROJECT_ROOT / "Transformacion_de_Datos" / "Logs"
REPORTS_DIR = PROJECT_ROOT / "Transformacion_de_Datos" / "Reportes"

# SERVING
SERVING_DB = PROJECT_ROOT / "Modelado_de_Datos" / "serving.db"

# Fuentes originales
MASTER_CSV = RAW_DIR / "master.csv"
FIGHTER_CSV = RAW_DIR / "fighter.csv"

# Aplicación
STREAMLIT_DIR = PROJECT_ROOT / "streamlit"