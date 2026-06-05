"""Benchmark optimized portfolio vs equal weight."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.evaluation.backtesting import run_backtest


def compare_to_equal_weight(
    panel: pd.DataFrame,
    tickers: list[str],
    optimized_weights: dict[str, float],
    *,
    years: float = 5.0,
) -> dict[str, Any]:
    eq_w = {t: 1.0 / len(tickers) for t in tickers}
    optimized = run_backtest(panel, optimized_weights, years=years)
    equal = run_backtest(panel, eq_w, years=years)
    return {
        "optimized": {
            "weights": optimized.weights,
            "sharpe": optimized.sharpe_ratio,
            "max_drawdown_pct": optimized.max_drawdown_pct,
            "cagr_pct": optimized.cagr_pct,
            "final_value": optimized.equity_curve[-1]["portfolio_value"] if optimized.equity_curve else 100,
        },
        "equal_weight": {
            "weights": eq_w,
            "sharpe": equal.sharpe_ratio,
            "max_drawdown_pct": equal.max_drawdown_pct,
            "cagr_pct": equal.cagr_pct,
            "final_value": equal.equity_curve[-1]["portfolio_value"] if equal.equity_curve else 100,
        },
    }
