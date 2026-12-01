from .demo_data import build_demo
from .provider import DataProvider


class DemoProvider(DataProvider):
    def __init__(self):
        self._frames = build_demo()

    def _load(self, view):
        return self._frames[view]
