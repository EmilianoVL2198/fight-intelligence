import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from data_access.contract import SCHEMAS, validate_frame
from data_access.demo_provider import DemoProvider


@pytest.mark.parametrize("view", SCHEMAS)
def test_contract(view):
    validate_frame(view, DemoProvider().read(view))


def test_missing_column():
    frame = DemoProvider().read("vw_fighter_summary").drop(columns="wins")
    with pytest.raises(ValueError):
        validate_frame("vw_fighter_summary", frame)
