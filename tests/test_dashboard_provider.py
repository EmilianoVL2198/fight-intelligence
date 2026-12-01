import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from data_access.demo_provider import DemoProvider
from data_access.duckdb_provider import DuckDBProvider


def test_unknown_view():
    with pytest.raises(ValueError):
        DemoProvider().read("not_a_view")


def test_copy():
    provider = DemoProvider()
    frame = provider.read("vw_data_quality")
    frame.loc[0, "fights"] = 999
    assert provider.read("vw_data_quality").loc[0, "fights"] == 3


def test_missing_db(tmp_path):
    with pytest.raises(FileNotFoundError):
        DuckDBProvider(tmp_path / "missing.db").read("vw_data_quality")
