"""Orchestration tests using synthetic snapshots and an explicit MASTER double."""

import json
import sqlite3
import sys
from types import ModuleType

import pandas as pd
import pytest

from Utilidades import transformation as t
from Utilidades.cdc import add_row_hashes


@pytest.fixture
def snapshot(tmp_path):
    path = tmp_path / "extracted.db"
    fighter = dict.fromkeys(t.FIGHTER_SCHEMA, "")
    fighter.update(dict.fromkeys(t.CAREER, "0"))
    fighters = pd.DataFrame([dict(fighter, fighter_id=k) for k in ("002", "001")])
    master = dict.fromkeys(t.MASTER_SCHEMA, "0")
    master.update(
        fight_id="F01",
        r_fighter_id="001",
        b_fighter_id="002",
        winner_id="001",
        result_status="win",
    )
    frames = {"master": pd.DataFrame([master]), "fighter": fighters}
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE extraction_metadata (extraction_id INTEGER, "
            "target_table TEXT, status TEXT, current_count INTEGER, source_sha256 TEXT)"
        )
        for i, (name, frame) in enumerate(frames.items(), 1):
            key = "fight_id" if name == "master" else "fighter_id"
            frame = add_row_hashes(frame.drop(columns="row_hash"), key)
            frame.to_sql(f"extracted_{name}", conn, index=False)
            conn.execute(
                "INSERT INTO extraction_metadata VALUES (?, ?, ?, ?, ?)",
                (i, f"extracted_{name}", "SUCCESS", len(frame), "a" * 64),
            )
    return path


@pytest.fixture
def master_double(monkeypatch):
    module = ModuleType("Utilidades.fight_transformation")

    def transform_master(source):
        # Only a schema-compatible double; not a test of sporting rules.
        output = {}
        for col, dtype in t.MASTER_OUTPUT.items():
            if dtype == "string":
                output[col] = source[col].astype(dtype)
            elif dtype == "boolean":
                output[col] = pd.Series(False, index=source.index, dtype=dtype)
            else:
                output[col] = pd.Series(
                    pd.NaT if dtype.startswith("datetime") else 0,
                    index=source.index,
                    dtype=dtype,
                )
        return pd.DataFrame(output).reset_index(drop=True)

    module.transform_master = transform_master
    monkeypatch.setitem(sys.modules, module.__name__, module)
    return module


def test_read_only(snapshot):
    before = t.digest(snapshot)
    frames, metadata = t.read_extracted(snapshot)
    assert len(frames["fighter"]) == 2
    assert metadata["master"]["extraction_id"] == 1
    assert t.digest(snapshot) == before


@pytest.mark.parametrize(
    "sql, message",
    [
        ("UPDATE extracted_fighter SET fighter_name='changed'", "hash mismatch"),
        ("UPDATE extraction_metadata SET status='FAILED'", "metadata mismatch"),
        ("UPDATE extraction_metadata SET current_count=99", "metadata mismatch"),
        ("DELETE FROM extraction_metadata", "metadata mismatch"),
    ],
)
def test_reject_corruption(snapshot, sql, message):
    with sqlite3.connect(snapshot) as conn:
        conn.execute(sql)
    with pytest.raises(ValueError, match=message):
        t.read_extracted(snapshot)


@pytest.mark.parametrize(
    "column,value",
    [
        ("r_fighter_id", "999"),
        ("b_fighter_id", "001"),
        ("winner_id", "999"),
        ("result_status", "draw"),
    ],
)
def test_reject_references(snapshot, column, value):
    frames, _ = t.read_extracted(snapshot)
    frames["master"][column] = value
    with pytest.raises(ValueError, match="references"):
        t.validate_references(frames["master"], frames["fighter"])


@pytest.mark.parametrize("damage", ["column", "dtype", "key", "hash", "index", "count"])
def test_reject_output(snapshot, damage):
    frames, _ = t.read_extracted(snapshot)
    source = frames["fighter"]
    output = t.transform_fighter(source)
    if damage == "column":
        output = output.drop(columns="height_cm")
    elif damage == "dtype":
        output["height_cm"] = output.height_cm.astype("float64")
    elif damage == "key":
        output.loc[0, "fighter_id"] = "999"
    elif damage == "hash":
        output.loc[0, "row_hash"] = "b" * 64
    elif damage == "index":
        output.index = [2, 3]
    else:
        output = output.iloc[:1]
    with pytest.raises(ValueError):
        t.validate_output(source, output, t.FIGHTER_OUTPUT, "fighter_id")


def test_pipeline_repeated(snapshot, master_double, tmp_path):
    pytest.importorskip("pyarrow")
    dest = tmp_path / "processed"
    before = t.digest(snapshot)
    first = t.run_transformation(snapshot, dest)
    saved = {
        name: pd.read_parquet(dest / f"{name}.parquet")
        for name in ("master", "fighter")
    }
    second = t.run_transformation(snapshot, dest)
    assert second == json.loads((dest / "transformation_manifest.json").read_text())
    assert first["contract_version"] == second["contract_version"] == "1.0"
    for name, frame in saved.items():
        pd.testing.assert_frame_equal(frame, pd.read_parquet(dest / f"{name}.parquet"))
        meta = second["datasets"][name]
        assert meta["rows"] == len(frame)
        assert meta["columns"] == len(frame.columns)
        assert meta["sha256"] == t.digest(dest / f"{name}.parquet")
        assert meta["source_sha256"] == "a" * 64
        assert meta["extraction_id"] == (1 if name == "master" else 2)
    assert second["datasets"]["fighter"]["quality"]["all_career_stats_zero"] == 2
    assert saved["fighter"].fighter_id.tolist() == ["001", "002"]
    assert t.digest(snapshot) == before


@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize("failure", ["fighter.parquet", "transformation_manifest.json"])
def test_pipeline_rollback(
    snapshot, master_double, tmp_path, monkeypatch, existing, failure
):
    pytest.importorskip("pyarrow")
    dest = tmp_path / "processed"
    dest.mkdir()
    (dest / "unrelated.txt").write_text("keep")
    if existing:
        t.run_transformation(snapshot, dest)
    before = {p.name: p.read_bytes() for p in dest.iterdir()}
    original = t.os.replace

    def fail(source, target):
        if source.name == failure and source.parent.name != "backup":
            raise OSError("simulated publication failure")
        return original(source, target)

    monkeypatch.setattr(t.os, "replace", fail)
    with pytest.raises(OSError, match="simulated"):
        t.run_transformation(snapshot, dest)
    assert before == {p.name: p.read_bytes() for p in dest.iterdir()}
