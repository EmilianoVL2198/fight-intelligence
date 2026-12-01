"""Export dataset-level lineage from the published transformation manifest."""

import hashlib
import json
import os
import sqlite3
import tempfile
from pathlib import Path

from .config import EXTRACTED_DB, PROCESSED_DIR, TRANSFORMATION_LOGS


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parquet_shape(path):
    import pyarrow.parquet as pq

    metadata = pq.read_metadata(path)
    return metadata.num_rows, metadata.num_columns


def export_lineage(
    extracted_db=EXTRACTED_DB,
    processed_dir=PROCESSED_DIR,
    logs_dir=TRANSFORMATION_LOGS,
):
    """Validate published artifacts and export deterministic academic records."""
    processed_dir, logs_dir = Path(processed_dir), Path(logs_dir)
    manifest_path = processed_dir / "transformation_manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    if manifest["contract_version"] != "1.0":
        raise ValueError("Unsupported transformation contract")
    if set(manifest["datasets"]) != {"master", "fighter"}:
        raise ValueError("Unexpected datasets")
    records = []
    with sqlite3.connect(
        Path(extracted_db).resolve().as_uri() + "?mode=ro", uri=True
    ) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("BEGIN")
        for name, key in (("master", "fight_id"), ("fighter", "fighter_id")):
            item = manifest["datasets"][name]
            table = f"extracted_{name}"
            meta = connection.execute(
                "SELECT * FROM extraction_metadata WHERE target_table = ? "
                "ORDER BY extraction_id DESC LIMIT 1",
                (table,),
            ).fetchone()
            if meta is None or (
                meta["status"] != "SUCCESS"
                or meta["extraction_id"] != item["extraction_id"]
                or meta["source_sha256"] != item["source_sha256"]
                or meta["current_count"] != item["rows"]
            ):
                raise ValueError(f"{name}: extraction metadata mismatch")
            count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            path = processed_dir / f"{name}.parquet"
            if (
                count != item["rows"]
                or _digest(path) != item["sha256"]
                or _parquet_shape(path) != (item["rows"], item["columns"])
            ):
                raise ValueError(f"{name}: published artifact mismatch")
            records.append(
                {
                    "dataset": name,
                    "contract_version": manifest["contract_version"],
                    "created_at": manifest["created_at"],
                    "source": {
                        "layer": "EXTRACTED",
                        "table": table,
                        "extraction_id": item["extraction_id"],
                        "original_csv_sha256": item["source_sha256"],
                        "rows": count,
                    },
                    "target": {
                        "layer": "TRANSFORMED",
                        "file": path.name,
                        "rows": item["rows"],
                        "columns": item["columns"],
                        "sha256": item["sha256"],
                    },
                    "natural_key": key,
                    "row_lineage_column": "row_hash",
                    "quality": item["quality"],
                    "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                    "status": "SUCCESS",
                }
            )
    if manifest_path.read_bytes() != manifest_bytes:
        raise ValueError("Manifest changed during export")
    outputs = {
        f"lineage_transformed_{r['dataset']}.json": json.dumps(
            r, ensure_ascii=False, indent=2, sort_keys=True
        )
        + "\n"
        for r in records
    }
    outputs["transformacion_log.jsonl"] = "".join(
        json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in records
    )
    logs_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=logs_dir) as tmp:
        stage = Path(tmp)
        for name, content in outputs.items():
            (stage / name).write_text(content, encoding="utf-8")
        for name in outputs:
            os.replace(stage / name, logs_dir / name)
    return {name: 2 if name.endswith("jsonl") else 1 for name in outputs}


if __name__ == "__main__":
    print(json.dumps(export_lineage(), indent=2))
