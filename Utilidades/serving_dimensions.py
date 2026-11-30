"""Pure dimension builders; preserve source labels and nullable values."""
import re

import pandas as pd

DIVISIONS = frozenset([
    'Lightweight', 'Welterweight', 'Middleweight', 'Featherweight', 'Heavyweight',
    'Bantamweight', 'Light Heavyweight', 'Flyweight', "Women's Strawweight",
    "Women's Flyweight", "Women's Bantamweight", "Women's Featherweight",
    "Women's Atomweight", 'Open Weight', 'Catch Weight', 'Super Heavyweight',
])


def classify_weight(label: str) -> tuple[str | None, str]:
    if label in DIVISIONS:
        return label, 'exact'
    for pattern in (r'(?:WEC|Strikeforce) (.+)', r'Ultimate Fighter [0-9]+ (.+) Tournament'):
        match = re.fullmatch(pattern, label)
        if match and match[1] in DIVISIONS:
            return match[1], 'mapped'
    return None, 'unresolved'


def build_dimensions(master: pd.DataFrame, fighter: pd.DataFrame) -> dict[str, pd.DataFrame]:
    dates = master[['event_date']].drop_duplicates().sort_values('event_date').reset_index(drop=True)
    for name in ('year', 'quarter', 'month', 'day'):
        dates[name] = getattr(dates.event_date.dt, name)
    events = master[['event_id', 'event_name', 'event_date', 'event_location']].drop_duplicates()
    if events.event_id.duplicated().any():
        raise ValueError('Conflicting event attributes')
    weights = master[['weight_class']].drop_duplicates().sort_values('weight_class').reset_index(drop=True)
    weights[['division', 'classification_status']] = pd.DataFrame([classify_weight(x) for x in weights.weight_class], index=weights.index)
    return {'dim_date': dates, 'dim_event': events.sort_values('event_id').reset_index(drop=True),
            'dim_weight_class': weights, 'dim_fighter': fighter.sort_values('fighter_id').reset_index(drop=True).copy()}
