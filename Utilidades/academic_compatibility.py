"""Generate verified academic aliases without changing pipeline inputs."""

import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from Utilidades.config import PROJECT_ROOT
from Utilidades.quality import calculate_sha256


def export_compatibility(root: Path = PROJECT_ROOT) -> dict[str, str]:
    """Copy original artifacts; refuse to overwrite different existing aliases."""
    processed = root / "Transformacion_de_Datos" / "Processed"
    manifest = json.loads((processed / "transformation_manifest.json").read_text())
    pairs = []
    for name in ("master", "fighter"):
        source = processed / f"{name}.parquet"
        digest = calculate_sha256(source)
        if digest != manifest["datasets"][name]["sha256"]:
            raise ValueError(f"Manifest hash mismatch: {name}")
        pairs.append((source, processed / f"transformed_{name}.parquet", digest))
    source = root / "Codes" / "SERVING.ipynb"
    pairs.append((source, source.with_name("MODELADO.ipynb"), calculate_sha256(source)))
    for _, target, digest in pairs:
        if target.exists() and calculate_sha256(target) != digest:
            raise FileExistsError(f"Different academic alias already exists: {target}")
    result = {}
    for source, target, digest in pairs:
        if not target.exists():
            with TemporaryDirectory(dir=target.parent) as tmp:
                staged = Path(tmp) / target.name
                shutil.copyfile(source, staged)
                if calculate_sha256(staged) != digest:
                    raise ValueError(f"Copy hash mismatch: {source}")
                staged.replace(target)
        result[str(target.relative_to(root))] = digest
    return result


if __name__ == "__main__":
    print(json.dumps(export_compatibility(), indent=2))
