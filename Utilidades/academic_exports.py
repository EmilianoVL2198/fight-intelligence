"""Exportaciones académicas de EXTRACTED sin modificar sus fuentes."""

import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from Utilidades.config import EXTRACTED_DB, EXTRACTION_LOGS
from Utilidades.extraction import DATASET_CONFIG


def export_extraction(
    extracted_db: Path = EXTRACTED_DB,
    output_dir: Path = EXTRACTION_LOGS,
) -> dict[str, int]:
    """Exporta el historial persistido, no reconstruye eventos inexistentes."""
    if not extracted_db.is_file():
        raise FileNotFoundError(extracted_db)
    uri = f"{extracted_db.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("BEGIN")
        if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Integridad SQLite inválida")
        if connection.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Claves foráneas inválidas")
        metadata = [
            dict(row)
            for row in connection.execute(
                "SELECT * FROM extraction_metadata ORDER BY extraction_id"
            )
        ]
        changes = defaultdict(list)
        for row in connection.execute(
            "SELECT * FROM cdc_changes ORDER BY extraction_id, change_id"
        ):
            changes[row["extraction_id"]].append(dict(row))
    datasets = {source: [] for source in DATASET_CONFIG}
    for record in metadata:
        source = record["source_table"]
        if source not in datasets or record["status"] != "SUCCESS":
            raise ValueError("Metadatos de extracción inválidos")
        if record["target_table"] != DATASET_CONFIG[source]["target_table"]:
            raise ValueError("Tabla destino inválida")
        events = changes.pop(record["extraction_id"], [])
        counts = Counter(event["change_type"] for event in events)
        expected = {
            "INSERT": record["inserted_count"],
            "UPDATE": record["updated_count"],
            "DELETE": record["deleted_count"],
        }
        if counts != Counter(expected):
            raise ValueError("Conteos CDC no conciliados")
        datasets[source].append({"metadata": record, "changes": events})
    if changes or any(not runs for runs in datasets.values()):
        raise ValueError("Historial incompleto o huérfano")
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    with TemporaryDirectory(dir=output_dir) as temporary:
        stage = Path(temporary)
        for source, runs in datasets.items():
            label = source.removeprefix("raw_")
            name = f"cdc_{label}.json"
            payload = {"dataset": label, "extractions": runs}
            (stage / name).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
                + "\n",
                encoding="utf-8",
            )
            summary[name] = sum(len(run["changes"]) for run in runs)
        name = "extraccion_log.jsonl"
        (stage / name).write_text(
            "".join(
                json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n"
                for row in metadata
            ),
            encoding="utf-8",
        )
        summary[name] = len(metadata)
        for name in summary:
            (stage / name).replace(output_dir / name)
    return summary


if __name__ == "__main__":
    print(json.dumps(export_extraction(), indent=2))
