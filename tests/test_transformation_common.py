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
