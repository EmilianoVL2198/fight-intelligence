from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "streamlit" / "app.py"


@pytest.mark.parametrize("page", ["Fighter Explorer", "Fighter Comparison"])
def test_fighter_page(page):
    app = AppTest.from_file(str(APP)).run(timeout=30)
    app.sidebar.radio[1].set_value(page).run(timeout=30)
    assert not app.exception
    assert not app.error
    assert app.header[0].value == page
