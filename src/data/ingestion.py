"""Market data ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import pandas as pd

from src._paths import DEFAULT_PANEL_CSV


def load_panel(
    path: Path | str | None = None,
    *,
    auto_download: bool = False,
    download_tickers: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Load curated OHLCV panel CSV (ticker, date, open, high, low, close, volume)."""
    csv_path = Path(path) if path else DEFAULT_PANEL_CSV
    if not csv_path.is_file():
        if auto_download:
            from src.constants import DEFAULT_TICKERS
            from src.data.panel_download import download_panel

            download_panel(DEFAULT_TICKERS, out_path=csv_path)
        else:
            raise FileNotFoundError(
                f"Panel not found: {csv_path}. "
                "Run: python -m src.cli.bootstrap"
            )
    df = pd.read_csv(csv_path, parse_dates=["date"])
    df["ticker"] = df["ticker"].astype(str).str.upper()
    return df.sort_values(["ticker", "date"]).reset_index(drop=True)


def load_ticker_closes(
    ticker: str,
    *,
    panel: pd.DataFrame | None = None,
    panel_path: Path | str | None = None,
) -> pd.Series:
    """Return daily close series indexed by date for one symbol."""
    df = panel if panel is not None else load_panel(panel_path)
    sym = ticker.upper().strip()
    sub = df.loc[df["ticker"] == sym, ["date", "close"]].drop_duplicates("date")
    if sub.empty:
        raise ValueError(f"No rows for ticker {sym!r}")
    return sub.set_index("date")["close"].sort_index()


def filter_tickers(panel: pd.DataFrame, tickers: Sequence[str]) -> pd.DataFrame:
    want = {t.upper().strip() for t in tickers}
    return panel[panel["ticker"].isin(want)].copy()
