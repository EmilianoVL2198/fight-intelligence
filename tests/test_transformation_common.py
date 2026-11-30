import pandas as pd
import pytest

from Utilidades import transformation_common as common


@pytest.mark.parametrize("value", ["-1", "inf", "abc", "NaN"])
def test_invalid_numeric(value):
    with pytest.raises(ValueError):
        common.numeric(pd.Series([value]))


def test_normalization():
    result = common.normalize_text(pd.Series(["a\r\nb", " ", "NA"]))
    assert result.iloc[0] == "a\nb"
    assert pd.isna(result.iloc[1])
    assert result.iloc[2] == "NA"


def test_height():
    assert common.height_cm(pd.Series(["5' 6\""])).iloc[0] == pytest.approx(167.64)


def test_invalid_date():
    with pytest.raises(ValueError):
        common.dates(pd.Series(["2020-02-30"]))


@pytest.mark.parametrize("value", ["101", "-0.1", "inf"])
def test_percentage_bounds(value):
    with pytest.raises(ValueError):
        common.numeric(pd.Series([value]), percentage=True)


@pytest.mark.parametrize("value", ["0", "-1"])
def test_positive_measure(value):
    with pytest.raises(ValueError):
        common.numeric(pd.Series([value]), positive=True)


def test_nullable_numbers():
    result = common.numeric(pd.Series(["0", "100", " "]), percentage=True)
    assert result.iloc[:2].tolist() == [0, 100]
    assert pd.isna(result.iloc[2])
    assert str(result.dtype) == "Float64"


def test_fractional_count():
    with pytest.raises(ValueError):
        common.numeric(pd.Series(["1.5"]), integer=True)


def test_zero_with_missing():
    frame = pd.DataFrame({"a": [0, 0, 1], "b": [0, None, 0]})
    assert common.all_zero(frame, ["a", "b"]).tolist() == [True, False, False]
