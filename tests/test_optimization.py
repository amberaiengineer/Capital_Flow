"""Portfolio optimization tests."""

from __future__ import annotations

import pandas as pd

from src.agents.optimization_agent import OptimizationAgent, _volatility_adjusted_weights
from src.optimization.constraints import PortfolioConstraints
from src.optimization.genetic_algorithm import optimize_weights


def _sample_panel() -> pd.DataFrame:
    dates = pd.bdate_range("2020-01-01", periods=200)
    rows = []
    for ticker, drift in [("AAPL", 0.001), ("MSFT", 0.0005)]:
        price = 100.0
        for date in dates:
            rows.append({"ticker": ticker, "date": date, "close": price})
            price *= 1 + drift
    return pd.DataFrame(rows)


def test_optimize_weights_stays_normalized() -> None:
    panel = _sample_panel()
    pivot = panel.pivot_table(index="date", columns="ticker", values="close").sort_index()
    weights = optimize_weights(pivot, constraints=PortfolioConstraints(max_weight=0.6))
    assert abs(sum(weights.values()) - 1.0) < 1e-6
    assert all(w >= 0 for w in weights.values())


def test_volatility_adjusted_weights_stay_normalized() -> None:
    weights = {"AAPL": 0.6, "MSFT": 0.4}
    features = {
        "AAPL": pd.DataFrame({"volatility_21d": [0.02]}),
        "MSFT": pd.DataFrame({"volatility_21d": [0.04]}),
    }
    adjusted = _volatility_adjusted_weights(weights, features)
    assert abs(sum(adjusted.values()) - 1.0) < 1e-6
    assert adjusted["AAPL"] > weights["AAPL"]


def test_optimization_agent_accepts_features() -> None:
    panel = _sample_panel()
    features = {
        ticker: pd.DataFrame({"volatility_21d": [0.02]})
        for ticker in panel["ticker"].unique()
    }
    out = OptimizationAgent().run(panel, ["AAPL", "MSFT"], features=features)
    assert abs(sum(out.weights.values()) - 1.0) < 1e-6
