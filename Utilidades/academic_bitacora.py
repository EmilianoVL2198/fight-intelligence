"""Export documented transformation rules, not per-row execution events."""

import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .config import PROCESSED_DIR, REPORTS_DIR

COMMON = (
    (
        "01",
        "Llave natural y row_hash",
        "Conservar valores como texto",
        "Mantener identidad y trazabilidad",
        "Sin eliminar registros",
    ),
    (
        "02",
        "Texto no identificador",
        "Normalizar CRLF/CR a LF; blancos a nulos",
        "Homogeneizar texto y representar ausencia",
        "Sin imputación",
    ),
    (
        "03",
        "Variables numéricas",
        "Convertir a tipos numéricos anulables y validar dominio",
        "Permitir cálculos sin aceptar valores inválidos",
        "Rechazo de valores fuera de dominio",
    ),
    (
        "04",
        "Fechas",
        "Interpretar formato ISO YYYY-MM-DD",
        "Permitir análisis temporal",
        "Fechas tipificadas",
    ),
    (
        "05",
        "Altura, peso y alcance",
        "Derivar cm, kg y cm; factores 2.54 y 0.45359237",
        "Comparar medidas en unidades homogéneas",
        "Conservar columnas originales",
    ),
)
RULES = {
    "master": COMMON
    + (
        (
            "06",
            "Variables booleanas",
            "Convertir texto 0/1 a booleano anulable",
            "Representar indicadores explícitos",
            "Rechazo de otros valores",
        ),
        (
            "07",
            "finish_time",
            "Derivar finish_time_seconds",
            "Expresar tiempo en segundos",
            "Conservar texto original",
        ),
        (
            "08",
            "time_format, finish_round, finish_time_seconds",
            "Derivar fight_duration_seconds según formato histórico",
            "Evitar asumir asaltos uniformes",
            "duration_unresolved identifica ausencia de duración",
        ),
        (
            "09",
            "Estadísticas del combate",
            "Derivar all_fight_stats_zero y fight_stats_available",
            "Distinguir disponibilidad sin eliminar combates",
            "Disponibilidad exige asaltos positivos, estadísticas completas y no todas cero",
        ),
        (
            "10",
            "Estadísticas de carrera roja y azul",
            "Derivar r_all_career_stats_zero y b_all_career_stats_zero",
            "Identificar perfiles con estadísticas en cero",
            "No imputar estadísticas",
        ),
    ),
    "fighter": COMMON
    + (
        (
            "06",
            "Estadísticas de carrera",
            "Derivar all_career_stats_zero",
            "Identificar perfiles con estadísticas completas en cero",
            "No imputar estadísticas",
        ),
    ),
}
FIELDS = (
    "regla",
    "campos",
    "transformacion",
    "justificacion",
    "efecto_esperado",
    "contract_version",
    "extraction_id",
    "manifest_sha256",
)


def export_bitacoras(processed_dir=PROCESSED_DIR, reports_dir=REPORTS_DIR):
    """Bind rule catalogs to the verified published artifacts."""
    processed_dir, reports_dir = Path(processed_dir), Path(reports_dir)
    path = processed_dir / "transformation_manifest.json"
    raw = path.read_bytes()
    manifest = json.loads(raw)
    if manifest["contract_version"] != "1.0" or set(manifest["datasets"]) != set(RULES):
        raise ValueError("Unexpected transformation contract or datasets")
    digest = hashlib.sha256(raw).hexdigest()
    for name in RULES:
        item = manifest["datasets"][name]
        actual = hashlib.sha256(
            (processed_dir / f"{name}.parquet").read_bytes()
        ).hexdigest()
        if actual != item["sha256"]:
            raise ValueError(f"{name}: parquet hash mismatch")
    reports_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    with TemporaryDirectory(dir=reports_dir) as temp:
        stage = Path(temp)
        for name, rules in RULES.items():
            filename = f"bitacora_transformed_{name}.csv"
            with (stage / filename).open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(FIELDS)
                for rule in rules:
                    writer.writerow(
                        (
                            *rule,
                            manifest["contract_version"],
                            manifest["datasets"][name]["extraction_id"],
                            digest,
                        )
                    )
            counts[filename] = len(rules)
        if path.read_bytes() != raw:
            raise ValueError("Manifest changed during export")
        for filename in counts:
            (stage / filename).replace(reports_dir / filename)
    return counts


if __name__ == "__main__":
    print(json.dumps(export_bitacoras(), indent=2))
