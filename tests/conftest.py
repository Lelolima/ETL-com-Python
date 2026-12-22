import json
import os
from pathlib import Path

import pytest
import requests

FIXTURES = Path(__file__).parent / "fixtures"


def pytest_configure(config):
    config.addinivalue_line("markers", "network: acessa APIs reais; só roda com ETL_NETWORK_TESTS=1")


def pytest_collection_modifyitems(config, items):
    if os.getenv("ETL_NETWORK_TESTS") == "1":
        return
    skip = pytest.mark.skip(reason="teste de rede real é opt-in: defina ETL_NETWORK_TESTS=1")
    for item in items:
        if "network" in item.keywords:
            item.add_marker(skip)


class FakeResponse:
    def __init__(self, status_code=200, text=""):
        self.status_code = status_code
        self.text = text

    def json(self):
        return json.loads(self.text)


class FakeSession:
    """Substitui requests.Session: devolve, em ordem, respostas gravadas ou exceções."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        outcome = self.outcomes.pop(0) if len(self.outcomes) > 1 else self.outcomes[0]
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


def fixture_response(name, status_code=200):
    return FakeResponse(status_code, (FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def no_sleep():
    delays = []
    return delays, delays.append


__all__ = ["FakeResponse", "FakeSession", "fixture_response", "requests"]
