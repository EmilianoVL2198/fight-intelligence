"""Validación de exportaciones con una base temporal del esquema real."""

import json
import sqlite3
from contextlib import closing

import pytest

from Utilidades.academic_exports import export_extraction
from Utilidades.extraction import initialize_extracted_database, register_extraction


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "extracted.db"
    initialize_extracted_database(path)
    with closing(sqlite3.connect(path)) as connection, connection:
        for source in ("raw_master", "raw_fighter"):
            key = register_extraction(
                connection,
                source,
                {"ingestion_id": 1, "sha256": "a" * 64, "row_count": 1},
                0,
                1,
                {"INSERT": 1, "UPDATE": 0, "DELETE": 0, "UNCHANGED": 0},
            )
            connection.execute(
                "INSERT INTO cdc_changes (extraction_id, record_id, change_type, "
                "current_hash) VALUES (?, ?, 'INSERT', ?)",
                (key, "id1", "b" * 64),
            )
            register_extraction(
                connection,
                source,
                {"ingestion_id": 1, "sha256": "a" * 64, "row_count": 1},
                1,
                1,
                {"INSERT": 0, "UPDATE": 0, "DELETE": 0, "UNCHANGED": 1},
            )
    return path


def test_export(database, tmp_path):
    output = tmp_path / "logs"
    before = database.read_bytes()
    assert export_extraction(database, output) == {
        "cdc_master.json": 1,
        "cdc_fighter.json": 1,
        "extraccion_log.jsonl": 4,
    }
    files = {p.name: p.read_bytes() for p in output.iterdir()}
    for label in ("master", "fighter"):
        data = json.loads(files[f"cdc_{label}.json"])
        assert data["dataset"] == label
        assert data["extractions"][0]["changes"][0]["current_hash"] == "b" * 64
        assert data["extractions"][1]["changes"] == []
    assert len(files["extraccion_log.jsonl"].splitlines()) == 4
    export_extraction(database, output)
    assert files == {p.name: p.read_bytes() for p in output.iterdir()}
    assert database.read_bytes() == before


def test_missing_database(tmp_path):
    with pytest.raises(FileNotFoundError):
        export_extraction(tmp_path / "missing.db", tmp_path / "logs")


def test_inconsistent_counts(database, tmp_path):
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("DELETE FROM cdc_changes")
    output = tmp_path / "logs"
    with pytest.raises(ValueError, match="Conteos CDC"):
        export_extraction(database, output)
    assert not output.exists()
