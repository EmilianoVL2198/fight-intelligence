"""Filter official event rows and fight details without changing their grain."""

import pandas as pd


def filter_events(frame, start, end):
    dates = pd.to_datetime(frame["event_date"]).dt.normalize()
    return frame.loc[dates.between(pd.Timestamp(start), pd.Timestamp(end))].copy()


def event_fights(frame, event_id):
    return frame.loc[frame["event_id"].eq(event_id)].copy()
