"""Check portable database resolution without opening a database."""

from serving_path import resolve_serving_db


def test_local_database_priority(tmp_path):
    app = tmp_path / "streamlit"
    app.mkdir()
    pipeline = tmp_path / "Modelado_de_Datos"
    pipeline.mkdir()
    (pipeline / "serving.db").touch()
    (app / "serving.db").touch()
    assert resolve_serving_db(app) == app / "serving.db"


def test_pipeline_database_fallback(tmp_path):
    app = tmp_path / "streamlit"
    app.mkdir()
    pipeline = tmp_path / "Modelado_de_Datos"
    pipeline.mkdir()
    (pipeline / "serving.db").touch()
    assert resolve_serving_db(app) == pipeline / "serving.db"


def test_missing_database_and_independent_cwd(tmp_path, monkeypatch):
    app = tmp_path / "streamlit"
    app.mkdir()
    monkeypatch.chdir(tmp_path)
    assert resolve_serving_db(app) == app / "serving.db"
