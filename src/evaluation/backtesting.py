"""Walk-forward portfolio backtest."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.evaluation.metrics import cagr, max_drawdown, sharpe
from src.optimization.fitness import portfolio_returns


@dataclass
class BacktestResult:
    tickers: list[str]
    weights: dict[str, float]
    equity_curve: list[dict[str, float | str]]
    sharpe_ratio: float
    max_drawdown_pct: float
    cagr_pct: float


def run_backtest(
    panel: pd.DataFrame,
    weights: dict[str, float],
    *,
    years: float = 5.0,
) -> BacktestResult:
    tickers = list(weights.keys())
    sub = panel[panel["ticker"].isin(tickers)].copy()
    sub["date"] = pd.to_datetime(sub["date"])
    end = sub["date"].max()
    start = end - pd.DateOffset(years=years)
    sub = sub[(sub["date"] >= start) & (sub["date"] <= end)]
    pivot = sub.pivot_table(index="date", columns="ticker", values="close").sort_index()
    pivot = pivot.dropna(how="all").ffill().dropna()
    if pivot.empty:
        raise ValueError("No overlapping price history for backtest")

    daily = portfolio_returns(pivot, weights)
    equity = (1 + daily).cumprod() * 100.0
    curve = [
        {"date": str(idx.date()), "portfolio_value": round(float(val), 2)}
        for idx, val in equity.items()
    ]

    return BacktestResult(
        tickers=tickers,
        weights=weights,
        equity_curve=curve,
        sharpe_ratio=round(sharpe(daily.tolist()), 4),
        max_drawdown_pct=round(max_drawdown(equity.tolist()) * 100, 2),
        cagr_pct=round(cagr(equity.tolist()) * 100, 2),
    )
