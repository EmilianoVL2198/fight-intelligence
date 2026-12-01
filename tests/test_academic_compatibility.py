import json

import pytest

from Utilidades import quality, utils
from Utilidades.academic_compatibility import export_compatibility


@pytest.fixture
def artifacts(tmp_path):
    processed = tmp_path / "Transformacion_de_Datos" / "Processed"
    processed.mkdir(parents=True)
    datasets = {}
    for name in ("master", "fighter"):
        source = processed / f"{name}.parquet"
        source.write_bytes(name.encode())
        datasets[name] = {"sha256": quality.calculate_sha256(source)}
    (processed / "transformation_manifest.json").write_text(
        json.dumps({"datasets": datasets})
    )
    (tmp_path / "Codes").mkdir()
    (tmp_path / "Codes" / "SERVING.ipynb").write_text("{}")
    return tmp_path, processed


def test_aliases(artifacts):
    root, processed = artifacts
    result = export_compatibility(root)
    assert len(result) == 3
    assert export_compatibility(root) == result
    assert (processed / "master.parquet").read_bytes() == b"master"
    for path, digest in result.items():
        assert quality.calculate_sha256(root / path) == digest


def test_manifest_mismatch(artifacts):
    root, processed = artifacts
    (processed / "fighter.parquet").write_bytes(b"changed")
    with pytest.raises(ValueError):
        export_compatibility(root)
    assert not (processed / "transformed_master.parquet").exists()


def test_existing_conflict(artifacts):
    root, processed = artifacts
    target = processed / "transformed_fighter.parquet"
    target.write_bytes(b"different")
    with pytest.raises(FileExistsError):
        export_compatibility(root)
    assert target.read_bytes() == b"different"


def test_facade():
    for name in utils.__all__:
        assert getattr(utils, name) is getattr(quality, name)
