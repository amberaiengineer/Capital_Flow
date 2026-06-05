"""Run the full agent pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

from src._paths import OUTPUT_DIR
from src.constants import DEFAULT_FORECAST_HORIZON_DAYS, DEFAULT_TICKERS
from src.exceptions import PipelineValidationError
from src.orchestrator.pipeline import PipelineConfig, run_pipeline


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Capital Flow pipeline.")
    parser.add_argument("--tickers", nargs="+", default=list(DEFAULT_TICKERS))
    parser.add_argument("--horizon-days", type=int, default=DEFAULT_FORECAST_HORIZON_DAYS)
    parser.add_argument("--backtest-years", type=float, default=5.0)
    parser.add_argument("--panel-csv", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument(
        "--with-forecast",
        action="store_true",
        help="Run TimesFM (loads model; can take minutes).",
    )
    parser.add_argument("--no-report", action="store_true")
    args = parser.parse_args()

    if args.with_forecast:
        from src.forecasting.deps import forecast_deps_error

        dep_error = forecast_deps_error()
        if dep_error:
            print(f"Cannot run --with-forecast:\n{dep_error}", file=__import__("sys").stderr)
            return 1

    try:
        result = run_pipeline(
            PipelineConfig(
                tickers=tuple(t.upper() for t in args.tickers),
                horizon_days=args.horizon_days,
                backtest_years=args.backtest_years,
                panel_path=args.panel_csv,
                output_dir=args.output_dir,
                run_forecast=args.with_forecast,
                write_report=not args.no_report,
            )
        )
    except PipelineValidationError as exc:
        print(f"Pipeline aborted: {exc}", file=__import__("sys").stderr)
        return 1

    print(f"Data validation OK: {result.data_validation_ok}")
    print(f"Weights: {result.weights}")
    print(f"Evaluation: {result.evaluation}")
    if result.report_path:
        print(f"Report: {result.report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
