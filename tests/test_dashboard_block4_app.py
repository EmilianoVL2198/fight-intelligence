from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "streamlit" / "app.py"


@pytest.mark.parametrize("page", ["Rankings", "Events & Divisions"])
def test_block4_page(page):
    app = AppTest.from_file(str(APP)).run(timeout=30)
    app.sidebar.radio[1].set_value(page).run(timeout=30)
    assert not app.exception
    assert not app.error
    assert app.header[0].value == page


def test_rankings_empty():
    app = AppTest.from_file(str(APP)).run(timeout=30)
    app.sidebar.radio[1].set_value("Rankings").run(timeout=30)
    app.number_input[0].set_value(3).run(timeout=30)
    assert not app.exception
    assert not app.error
    assert any("No fighters meet" in item.value for item in app.info)
