"""Common read-only consumer interface."""

from abc import ABC, abstractmethod

import pandas as pd

from .contract import SCHEMAS, validate_frame


class DataProvider(ABC):
    @abstractmethod
    def _load(self, view: str) -> pd.DataFrame:
        """Load a whitelisted view."""

    def read(self, view: str) -> pd.DataFrame:
        if view not in SCHEMAS:
            raise ValueError(f"Unknown view: {view}")
        frame = self._load(view)
        validate_frame(view, frame)
        return frame.copy(deep=True)
