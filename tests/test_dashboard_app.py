from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "streamlit" / "app.py"


def test_demo_overview():
    app = AppTest.from_file(str(APP)).run(timeout=30)
    assert not app.exception
    assert not app.error
    assert app.warning
    assert len(app.metric) == 7
    assert app.metric[0].value == "3"


def test_navigation():
    app = AppTest.from_file(str(APP)).run(timeout=30)
    app.sidebar.radio[1].set_value("Rankings").run(timeout=30)
    assert not app.exception
    assert app.header[0].value == "Rankings"


def test_empty_filter():
    app = AppTest.from_file(str(APP)).run(timeout=30)
    app.checkbox[0].uncheck().run(timeout=30)
    app.multiselect[0].set_value([]).run(timeout=30)
    assert not app.exception
    assert not app.error
    assert any("No fights match" in item.value for item in app.info)
