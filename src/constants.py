"""Shared defaults for the Capital Flow pipeline."""

from __future__ import annotations

DEFAULT_TICKERS: tuple[str, ...] = ("AAPL", "META", "GOOGL", "NVDA", "MSFT")
DEFAULT_FORECAST_HORIZON_WEEKS: int = 13
DEFAULT_FORECAST_HORIZON_DAYS: int = 65  # ~13 trading weeks
DEFAULT_HISTORY_WEEKS: int = 13
FUTURE_FORECAST_START: str = "2026-05-26"
FUTURE_CONTEXT_YEARS: float = 5.0
