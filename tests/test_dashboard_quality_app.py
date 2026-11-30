from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "streamlit" / "app.py"


def test_quality_page():
    app = AppTest.from_file(str(APP)).run(timeout=30)
    app.sidebar.radio[1].set_value("Data Quality").run(timeout=30)
    assert not app.exception
    assert not app.error
    assert app.header[0].value == "Data Quality"
    assert len(app.metric) == 8
    assert app.metric[0].value == "3"
    app.selectbox[0].set_value("Unresolved duration").run(timeout=30)
    assert not app.exception
    assert not app.error
    assert any("1 matching fights" in item.value for item in app.caption)
