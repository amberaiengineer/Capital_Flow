"""Aggregate OHLCV + indicators into a feature frame per ticker."""

from __future__ import annotations

import pandas as pd

from src.data.indicators import macd, rolling_volatility, rsi


def build_feature_frame(ticker_df: pd.DataFrame) -> pd.DataFrame:
    """
    Expect columns: date, open, high, low, close, volume (single ticker, sorted by date).
    """
    df = ticker_df.sort_values("date").copy()
    close = df["close"].astype(float)
    df["return_1d"] = close.pct_change()
    df["rsi_14"] = rsi(close)
    df["volatility_21d"] = rolling_volatility(close)
    macd_df = macd(close)
    for col in macd_df.columns:
        df[col] = macd_df[col].values
    return df
