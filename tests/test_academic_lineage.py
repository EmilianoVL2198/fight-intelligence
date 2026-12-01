import hashlib
import json
import sqlite3

import pytest

from Utilidades import academic_lineage as lineage


@pytest.fixture
def artifacts(tmp_path, monkeypatch):
    db = tmp_path / "extracted.db"
    manifest = {
        "contract_version": "1.0",
        "created_at": "2026-01-01T00:00:00Z",
        "datasets": {},
    }
    with sqlite3.connect(db) as con:
        con.execute(
            "CREATE TABLE extraction_metadata (target_table, extraction_id, status, source_sha256, current_count)"
        )
        for index, name in enumerate(("master", "fighter"), 1):
            con.execute(f"CREATE TABLE extracted_{name} (id)")
            con.execute(f"INSERT INTO extracted_{name} VALUES (1)")
            con.execute(
                "INSERT INTO extraction_metadata VALUES (?, ?, 'SUCCESS', ?, 1)",
                (f"extracted_{name}", index, "a" * 64),
            )
            path = tmp_path / f"{name}.parquet"
            path.write_bytes(name.encode())
            manifest["datasets"][name] = {
                "rows": 1,
                "columns": 2,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "extraction_id": index,
                "source_sha256": "a" * 64,
                "quality": {},
            }
    (tmp_path / "transformation_manifest.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(lineage, "_parquet_shape", lambda path: (1, 2))
    return db, tmp_path, tmp_path / "logs"


def test_export(artifacts):
    db, _processed, logs = artifacts
    before = db.read_bytes()
    result = lineage.export_lineage(*artifacts)
    assert sorted(result.values()) == [1, 1, 2]
    files = {p.name: p.read_bytes() for p in logs.iterdir()}
    assert len(files["transformacion_log.jsonl"].splitlines()) == 2
    assert (
        json.loads(files["lineage_transformed_master.json"])["natural_key"]
        == "fight_id"
    )
    lineage.export_lineage(*artifacts)
    assert files == {p.name: p.read_bytes() for p in logs.iterdir()}
    assert db.read_bytes() == before


def test_corrupt_parquet(artifacts):
    _, processed, logs = artifacts
    (processed / "master.parquet").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="artifact mismatch"):
        lineage.export_lineage(*artifacts)
    assert not logs.exists()


def test_metadata_mismatch(artifacts):
    db, _, logs = artifacts
    with sqlite3.connect(db) as con:
        con.execute("UPDATE extraction_metadata SET current_count = 2")
    with pytest.raises(ValueError, match="metadata mismatch"):
        lineage.export_lineage(*artifacts)
    assert not logs.exists()


def test_shape_mismatch(artifacts, monkeypatch):
    monkeypatch.setattr(lineage, "_parquet_shape", lambda path: (2, 2))
    with pytest.raises(ValueError, match="artifact mismatch"):
        lineage.export_lineage(*artifacts)


def test_real_parquet_shape(tmp_path):
    pa = pytest.importorskip("pyarrow")
    pq = pytest.importorskip("pyarrow.parquet")
    path = tmp_path / "actual.parquet"
    pq.write_table(pa.table({"id": [1, 2], "row_hash": ["a", "b"]}), path)
    assert lineage._parquet_shape(path) == (2, 2)
