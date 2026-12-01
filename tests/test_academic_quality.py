import pandas as pd
import pytest

from Utilidades.academic_quality import compare_quality


@pytest.fixture
def frames():
    before = pd.DataFrame(
        {"id": ["a", "b"], "row_hash": ["x", "y"], "value": ["", "2"]}
    )
    after = before.assign(value=[None, 2], all_career_stats_zero=[False, True])
    return before, after


def test_completeness(frames):
    before, after = frames
    rows = compare_quality(before, after, "id")
    shared = next(
        row
        for row in rows
        if row["scope"] == "shared" and row["indicator"] == "missing_cells"
    )
    assert shared["before"] == shared["after"] == 1
    flag = next(row for row in rows if row["scope"] == "derived_flag")
    assert flag["before"] is None
    assert flag["after"] == 1


def test_reordered_rows(frames):
    before, after = frames
    assert compare_quality(before, after, "id") == compare_quality(
        before, after.iloc[::-1], "id"
    )


def test_changed_hash(frames):
    before, after = frames
    with pytest.raises(ValueError, match="Row hash"):
        compare_quality(before, after.assign(row_hash=["z", "y"]), "id")


def test_lost_row(frames):
    before, after = frames
    with pytest.raises(ValueError, match="Identity"):
        compare_quality(before, after.iloc[:1], "id")


def test_duplicate_key(frames):
    before, after = frames
    with pytest.raises(ValueError, match="natural key"):
        compare_quality(before, after.assign(id=["a", "a"]), "id")
