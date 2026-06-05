"""Compare TimesFM vs Nexus exports → HTML."""

from __future__ import annotations

import argparse
from pathlib import Path

from src._paths import OUTPUT_DIR, SIMULATIONS_DIR
from src.evaluation.comparison_html import write_comparison_html


def main() -> int:
    parser = argparse.ArgumentParser(description="Write forecast comparison HTML.")
    parser.add_argument(
        "--timesfm-csv",
        type=Path,
        default=SIMULATIONS_DIR / "timesfm_baseline.csv",
    )
    parser.add_argument(
        "--nexus-no-context-csv",
        type=Path,
        default=SIMULATIONS_DIR / "forecast_simulation_no_context.csv",
    )
    parser.add_argument(
        "--nexus-with-news-csv",
        type=Path,
        default=SIMULATIONS_DIR / "aapl_forecast_with_context.csv",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=OUTPUT_DIR / "timesfm_nexus_comparison.html",
    )
    parser.add_argument("--horizons-weeks", nargs="*", type=int, default=None)
    parser.add_argument("--tickers", nargs="*", default=None)
    args = parser.parse_args()
    horizons = tuple(args.horizons_weeks) if args.horizons_weeks else None
    tickers = tuple(t.upper() for t in args.tickers) if args.tickers else None
    return write_comparison_html(
        timesfm_csv=args.timesfm_csv,
        nexus_no_news_csv=args.nexus_no_context_csv,
        nexus_with_news_csv=args.nexus_with_news_csv,
        out_html=args.out,
        horizons_weeks=horizons,
        tickers=tickers,
    )


if __name__ == "__main__":
    raise SystemExit(main())
