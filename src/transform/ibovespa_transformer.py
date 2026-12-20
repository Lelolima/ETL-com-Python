"""Normalize market observations without inventing values or event times."""

from collections.abc import Mapping
from datetime import UTC, datetime
from math import isfinite

import pandas as pd


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return value if isfinite(value) else None
    except OverflowError:
        return None


def _observed_time(value):
    if not isinstance(value, str):
        return pd.NaT
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.utcoffset() is not None:
            return pd.Timestamp(parsed.astimezone(UTC))
    except (ValueError, OverflowError):
        pass
    return pd.NaT


class IbovespaTransformer:
    def transform_market_data(self, raw_data, *, ingested_at=None):
        """Return no observation when the index value is missing or invalid."""
        columns = ["index_value", "variation", "volume", "observed_at", "ingested_at"]
        if not isinstance(raw_data, Mapping):
            return pd.DataFrame(columns=columns)
        value = _number(raw_data.get("value"))
        if value is None:
            return pd.DataFrame(columns=columns)

        if ingested_at is None:
            ingested_at = datetime.now(UTC)
        if ingested_at.utcoffset() is None:
            raise ValueError("ingested_at must have a timezone")
        return pd.DataFrame([{
            "index_value": value,
            "variation": _number(raw_data.get("variation")),
            "volume": _number(raw_data.get("volume")),
            "observed_at": _observed_time(raw_data.get("timestamp")),
            "ingested_at": pd.Timestamp(ingested_at.astimezone(UTC)),
        }], columns=columns)
