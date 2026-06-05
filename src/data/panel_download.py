"""Download OHLCV panel into ``data/stock_panel.csv`` (no parent-repo dependency)."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import pandas as pd

from src._paths import DEFAULT_PANEL_CSV
from src.constants import DEFAULT_TICKERS


def download_panel(
    tickers: Sequence[str] = DEFAULT_TICKERS,
    *,
    years: int = 5,
    out_path: Path | str | None = None,
) -> Path:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise ImportError("pip install yfinance") from exc

    period = f"{max(1, years)}y"
    frames: list[pd.DataFrame] = []
    for sym in tickers:
        sym = sym.upper().strip()
        hist = yf.Ticker(sym).history(period=period, interval="1d")
        if hist.empty:
            print(f"Warning: no history for {sym}")
            continue
        for idx, row in hist.iterrows():
            day = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)[:10]
            frames.append(
                {
                    "ticker": sym,
                    "date": day,
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "volume": float(row["Volume"]),
                }
            )

    if not frames:
        raise RuntimeError("No rows downloaded — check tickers and network.")

    df = pd.DataFrame(frames).sort_values(["ticker", "date"])
    path = Path(out_path) if out_path else DEFAULT_PANEL_CSV
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Wrote {len(df)} rows → {path}")
    return path
