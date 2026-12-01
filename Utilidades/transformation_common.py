"""Strict, nullable conversions for the TRANSFORMED layer."""

import re

import numpy as np
import pandas as pd


def normalize_text(series):
    result = series.astype("string").str.replace("\r\n", "\n", regex=False)
    result = result.str.replace("\r", "\n", regex=False)
    return result.mask(result.str.strip().eq(""))


def reject(series, invalid):
    if invalid.fillna(False).any():
        raise ValueError(
            f"{series.name}: invalid values {series[invalid.fillna(False)].head().tolist()}"
        )


def numeric(series, *, integer=False, positive=False, percentage=False):
    text = normalize_text(series)
    values = pd.to_numeric(text, errors="coerce").astype("Float64")
    bad = text.notna() & (values.isna() | ~np.isfinite(values))
    bad |= values.lt(0) | (values.eq(0) if positive else False)
    if percentage:
        bad |= values.gt(100)
    if integer:
        bad |= values.mod(1).ne(0)
    reject(series, bad)
    return values.astype("Int64" if integer else "Float64")


def dates(series):
    text = normalize_text(series)
    values = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    reject(
        series,
        text.notna() & (values.isna() | ~text.str.fullmatch(r"\d{4}-\d{2}-\d{2}")),
    )
    return values.astype("datetime64[ns]")


def height_cm(series):
    text = normalize_text(series)
    parts = text.str.extract(r"""^\s*(\d+)'\s*(\d+)"\s*$""")
    feet = pd.to_numeric(parts[0], errors="coerce")
    inches = pd.to_numeric(parts[1], errors="coerce")
    values = (feet * 12 + inches) * 2.54
    reject(series, text.notna() & (values.isna() | inches.gt(11) | values.le(0)))
    return values.astype("Float64")


def validate_input(frame, columns, key):
    if not frame.columns.is_unique or set(frame.columns) != set(columns):
        raise ValueError("Invalid snapshot columns")
    for column in frame:
        if not frame[column].map(lambda v: isinstance(v, str)).all():
            raise ValueError(f"{column}: expected TEXT")
    if frame[key].str.strip().eq("").any() or frame[key].duplicated().any():
        raise ValueError(f"{key}: invalid natural key")
    if not frame["row_hash"].map(lambda v: bool(re.fullmatch("[0-9a-f]{64}", v))).all():
        raise ValueError("Invalid row_hash")


def all_zero(frame, columns):
    selected = frame[columns]
    return (
        selected.notna().all(axis=1) & selected.eq(0).fillna(False).all(axis=1)
    ).astype("boolean")
