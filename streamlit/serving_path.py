"""Resolve the database independently of the working directory."""

from pathlib import Path


def resolve_serving_db(app_dir: Path | None = None) -> Path:
    directory = Path(app_dir or Path(__file__).resolve().parent).resolve()
    local = directory / "serving.db"
    pipeline = directory.parent / "Modelado_de_Datos" / "serving.db"
    if local.is_file():
        return local
    if pipeline.is_file():
        return pipeline
    return local
