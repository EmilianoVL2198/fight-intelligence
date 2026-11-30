"""Pure filters at fight grain."""

import pandas as pd


def filter_fights(frame, start, end, categories):
    dates = pd.to_datetime(frame["event_date"])
    mask = dates.between(pd.Timestamp(start), pd.Timestamp(end))
    return frame.loc[mask & frame["weight_class"].isin(categories)].copy()
