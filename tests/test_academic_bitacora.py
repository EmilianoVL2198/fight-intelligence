import csv
import hashlib
import json

import pytest

from Utilidades.academic_bitacora import export_bitacoras


@pytest.fixture
def artifacts(tmp_path):
    processed = tmp_path / "processed"
    processed.mkdir()
    datasets = {}
    for index, name in enumerate(("master", "fighter"), 1):
        payload = name.encode()
        (processed / f"{name}.parquet").write_bytes(payload)
        datasets[name] = {
            "sha256": hashlib.sha256(payload).hexdigest(),
            "extraction_id": index,
        }
    (processed / "transformation_manifest.json").write_text(
        json.dumps({"contract_version": "1.0", "datasets": datasets})
    )
    return processed, tmp_path / "reports"


def test_export(artifacts):
    processed, reports = artifacts
    before = {p.name: p.read_bytes() for p in processed.iterdir()}
    counts = export_bitacoras(*artifacts)
    assert sorted(counts.values()) == [6, 10]
    for name, count in counts.items():
        with (reports / name).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == count
        assert len({row["regla"] for row in rows}) == count
        assert all(row["justificacion"] for row in rows)
    saved = {p.name: p.read_bytes() for p in reports.iterdir()}
    assert export_bitacoras(*artifacts) == counts
    assert saved == {p.name: p.read_bytes() for p in reports.iterdir()}
    assert before == {p.name: p.read_bytes() for p in processed.iterdir()}


def test_corrupt_artifact(artifacts):
    processed, reports = artifacts
    (processed / "master.parquet").write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        export_bitacoras(*artifacts)
    assert not reports.exists()


def test_wrong_contract(artifacts):
    processed, reports = artifacts
    path = processed / "transformation_manifest.json"
    manifest = json.loads(path.read_bytes())
    manifest["contract_version"] = "2.0"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="contract"):
        export_bitacoras(*artifacts)
    assert not reports.exists()
