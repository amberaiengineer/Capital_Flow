"""Ingest monthly news sentiment via Alpha Vantage."""

from __future__ import annotations

import argparse
import sys

from src.constants import DEFAULT_TICKERS
from src.data.alpha_vantage_client import alpha_vantage_api_key, iter_calendar_months
from src.data.news_export import export_scored_news
from src._paths import AV_CACHE_DIR

MONTHS_2Y = len(list(iter_calendar_months(years=2.0)))


def _cached_months(ticker: str) -> int:
    sym = ticker.upper()
    return len(list(AV_CACHE_DIR.glob(f"news_{sym}_*.json")))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fetch 2y monthly news sentiment (Alpha Vantage) into src/storage/data/news/"
    )
    parser.add_argument(
        "tickers",
        nargs="*",
        default=list(DEFAULT_TICKERS),
        help=f"Tickers to ingest (default: {' '.join(DEFAULT_TICKERS)})",
    )
    parser.add_argument("--years", type=float, default=2.0)
    parser.add_argument(
        "--max-calls",
        type=int,
        default=24,
        help="Max new API calls this run (free tier: 25/day; default 24)",
    )
    parser.add_argument(
        "--export-only",
        action="store_true",
        help="Rebuild CSV/JSON from cache only (no API calls)",
    )
    args = parser.parse_args()

    if not args.export_only and not alpha_vantage_api_key():
        print(
            "Alpha Vantage API key missing. Set ALPHA_VANTAGE_API_KEY or add keys.py.",
            file=sys.stderr,
        )
        return 1

    tickers = [t.upper() for t in args.tickers]
    max_calls = 0 if args.export_only else args.max_calls
    remaining_budget = max_calls

    for ticker in tickers:
        cached = _cached_months(ticker)
        missing = max(0, MONTHS_2Y - cached)
        per_ticker = min(remaining_budget, missing) if max_calls else 0
        print(
            f"Ingesting {ticker} ({args.years}y, monthly) — "
            f"{cached}/{MONTHS_2Y} months cached, up to {per_ticker} new API call(s)..."
        )
        paths, used = export_scored_news(
            ticker, years=args.years, max_api_calls=per_ticker or (0 if max_calls == 0 else None)
        )
        remaining_budget = max(0, remaining_budget - used)
        for name, path in paths.items():
            print(f"  {name}: {path}")
        if used == 0 and missing > 0 and not args.export_only:
            print("  (daily API limit reached or budget exhausted — re-run tomorrow to continue)")

    print(f"Done — {len(tickers)} ticker(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
