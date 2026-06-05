"""Fitness functions for portfolio optimization."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.evaluation.metrics import cagr as cagr_metric
from src.evaluation.metrics import max_drawdown as max_drawdown_metric
from src.evaluation.metrics import sharpe as sharpe_metric


def sharpe_ratio(returns: pd.Series, *, risk_free: float = 0.0, periods_per_year: int = 252) -> float:
    if returns.empty or returns.std() == 0:
        return 0.0
    excess = returns - risk_free / periods_per_year
    return sharpe_metric(excess.tolist(), periods_per_year=periods_per_year)


def portfolio_returns(
    price_matrix: pd.DataFrame,
    weights: dict[str, float],
) -> pd.Series:
    """Daily portfolio return from close matrix (columns = tickers) and weights."""
    rets = price_matrix.pct_change().dropna()
    w = np.array([weights.get(c, 0.0) for c in rets.columns])
    if w.sum() == 0:
        w = np.ones(len(w)) / len(w)
    else:
        w = w / w.sum()
    return (rets * w).sum(axis=1)


def max_drawdown(equity_curve: pd.Series) -> float:
    if equity_curve.empty:
        return 0.0
    return max_drawdown_metric(equity_curve.tolist())


def cagr(equity_curve: pd.Series, periods_per_year: int = 252) -> float:
    if equity_curve.empty:
        return 0.0
    return cagr_metric(equity_curve.tolist(), periods_per_year=periods_per_year)
