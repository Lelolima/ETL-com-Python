"""Data processing utilities"""
import pandas as pd
from typing import Dict

def calculate_moving_average(data: pd.DataFrame, window: int = 5) -> pd.Series:
    """Calculate moving average of index values"""
    return data['index_value'].rolling(window=window).mean()

def calculate_statistics(data: pd.DataFrame) -> Dict[str, float | None]:
    """Calculate statistics only for numeric observations; no data is not zero."""
    keys = ("daily_change", "avg_value", "min_value", "max_value")
    if data.empty:
        return dict.fromkeys(keys)
    valid = data.loc[data["index_value"].notna()]
    values = valid["index_value"]
    if values.empty:
        return dict.fromkeys(keys)
    variation = valid["variation"].iloc[-1]
    return dict(zip(keys, (
        None if pd.isna(variation) else float(variation),
        float(values.mean()),
        float(values.min()),
        float(values.max()),
    )))
