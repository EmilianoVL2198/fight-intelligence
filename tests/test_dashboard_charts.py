"""Regression tests for chart semantics."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "streamlit"))
from components.charts import GRAY, GREEN, count_chart, donut_chart


def test_single_month_is_categorical():
    fig = count_chart(pd.Series([3], index=["2025-01"]), "Month")
    assert fig.layout.xaxis.type == "category"
    assert list(fig.data[0].x) == ["2025-01"]
    assert fig.layout.yaxis.dtick == 1


def test_horizontal_counts():
    fig = count_chart(pd.Series([2, 1], index=["A", "B"]), "Class", horizontal=True)
    assert fig.data[0].orientation == "h"
    assert list(fig.data[0].x) == [2, 1]
    assert fig.layout.yaxis.autorange == "reversed"


def test_coverage_donut():
    fig = donut_chart(
        pd.Series([1, 2], index=["Available", "Unavailable"]),
        {"Available": GREEN, "Unavailable": GRAY},
        "33.3%",
    )
    assert list(fig.data[0].values) == [1, 2]
    assert fig.layout.annotations[0].text == "33.3%"


def test_empty_count_chart():
    fig = count_chart(pd.Series(dtype="int64"), "Method", horizontal=True)
    assert len(fig.data[0].x) == 0


def test_dense_month_axis_preserves_all_counts():
    series = pd.Series(range(1, 37), index=pd.date_range("2020-01-01", periods=36, freq="MS").strftime("%Y-%m"))
    fig = count_chart(series, "Month")
    assert list(fig.data[0].y) == list(series)
    assert len(fig.layout.xaxis.tickvals) <= 12
