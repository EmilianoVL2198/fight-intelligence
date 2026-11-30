import pandas as pd
import pytest

from Utilidades import transformation as t


def test_fighter():
    row = dict.fromkeys(t.FIGHTER_SCHEMA, "")
    row.update(fighter_id="001", row_hash="a" * 64, height="5' 6\"", weight_lbs="155")
    row.update(dict.fromkeys(t.CAREER, "0"))
    source = pd.DataFrame([row])
    result = t.transform_fighter(source)
    t.validate_output(source, result, t.FIGHTER_OUTPUT, "fighter_id")
    assert result.all_career_stats_zero.iloc[0]
    assert result.weight_kg.iloc[0] == pytest.approx(155 * 0.45359237)
    assert source.weight_lbs.iloc[0] == "155"


def test_publish_and_rollback(tmp_path, monkeypatch):
    pytest.importorskip("pyarrow")
    frames = {
        name: pd.DataFrame({"id": pd.Series(["001"], dtype="string")})
        for name in ("master", "fighter")
    }
    metadata = {
        name: {"extraction_id": 1, "source_sha256": "a" * 64} for name in frames
    }
    t.publish(frames, metadata, tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    replace = t.os.replace

    def fail(source, target):
        if source.name == "fighter.parquet" and source.parent.name != "backup":
            raise OSError("simulated failure")
        return replace(source, target)

    monkeypatch.setattr(t.os, "replace", fail)
    with pytest.raises(OSError):
        t.publish(frames, metadata, tmp_path)
    assert before == {p.name: p.read_bytes() for p in tmp_path.iterdir()}
