"""Download OHLCV panel into ``src/storage/data/stock_panel.csv``."""

from __future__ import annotations

import argparse
from pathlib import Path

from src._paths import DEFAULT_PANEL_CSV
from src.constants import DEFAULT_TICKERS
from src.data.panel_download import download_panel


def main() -> int:
    parser = argparse.ArgumentParser(description="Download OHLCV panel via yfinance.")
    parser.add_argument("--tickers", nargs="+", default=list(DEFAULT_TICKERS))
    parser.add_argument("--years", type=int, default=5)
    parser.add_argument("--out", type=Path, default=DEFAULT_PANEL_CSV)
    args = parser.parse_args()
    download_panel(args.tickers, years=args.years, out_path=args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
