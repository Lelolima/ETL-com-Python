"""Synthetic, offline scenario: two observations followed by no new data."""

from datetime import timedelta


class DemoIbovespaClient:
    def __init__(self, clock):
        started_at = clock()
        self.records = iter((
            {"value": 100000, "variation": 0, "volume": 0,
             "timestamp": (started_at - timedelta(minutes=1)).isoformat()},
            {"value": 102000, "variation": 2, "volume": 200,
             "timestamp": started_at.isoformat()},
            {},
        ))

    def fetch_ibovespa_data(self):
        return next(self.records, {})
