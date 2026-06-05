"""Backtest and metrics tests."""

from __future__ import annotations

import pandas as pd

from src.evaluation.backtesting import run_backtest
from src.evaluation.metrics import cagr, max_drawdown, sharpe
from src.optimization.fitness import sharpe_ratio


def _sample_panel() -> pd.DataFrame:
    dates = pd.bdate_range("2020-01-01", periods=300)
    rows = []
    for ticker in ("AAPL", "MSFT"):
        price = 100.0
        for date in dates:
            rows.append({"ticker": ticker, "date": date, "close": price})
            price *= 1.0005
    return pd.DataFrame(rows)


def test_run_backtest_returns_positive_cagr_for_uptrend() -> None:
    panel = _sample_panel()
    weights = {"AAPL": 0.5, "MSFT": 0.5}
    result = run_backtest(panel, weights, years=1.0)
    assert result.cagr_pct > 0
    assert result.sharpe_ratio >= 0
    assert len(result.equity_curve) > 0


def test_sharpe_helpers_agree() -> None:
    returns = pd.Series([0.01, -0.005, 0.008, 0.002, -0.001])
    assert abs(sharpe_ratio(returns) - sharpe(returns.tolist())) < 1e-6


def test_drawdown_and_cagr_helpers() -> None:
    equity = [100.0, 110.0, 105.0, 120.0]
    assert max_drawdown(equity) < 0
    assert cagr(equity, periods_per_year=4) > 0
