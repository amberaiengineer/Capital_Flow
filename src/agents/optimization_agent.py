"""OptimizationAgent — genetic portfolio weights."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.optimization.constraints import PortfolioConstraints
from src.optimization.genetic_algorithm import GeneticOptimizer, optimize_weights


@dataclass
class OptimizationOutput:
    weights: dict[str, float]
    price_matrix: pd.DataFrame


def _volatility_adjusted_weights(
    weights: dict[str, float],
    features: dict[str, pd.DataFrame],
    *,
    blend: float = 0.25,
) -> dict[str, float]:
    """Blend GA weights with inverse-volatility weights from engineered features."""
    inv_vol: dict[str, float] = {}
    for ticker in weights:
        frame = features.get(ticker)
        if frame is None or frame.empty or "volatility_21d" not in frame.columns:
            inv_vol[ticker] = 1.0
            continue
        vol = frame["volatility_21d"].iloc[-1]
        inv_vol[ticker] = 1.0 / max(float(vol), 1e-6) if pd.notna(vol) else 1.0

    total_inv = sum(inv_vol.values())
    if total_inv <= 0:
        return weights

    vol_weights = {t: inv_vol[t] / total_inv for t in weights}
    blended = {
        t: (1.0 - blend) * weights[t] + blend * vol_weights[t]
        for t in weights
    }
    total = sum(blended.values())
    return {t: blended[t] / total for t in blended}


class OptimizationAgent:
    def __init__(
        self,
        *,
        constraints: PortfolioConstraints | None = None,
        optimizer: GeneticOptimizer | None = None,
    ) -> None:
        self._constraints = constraints
        self._optimizer = optimizer

    def run(
        self,
        panel: pd.DataFrame,
        tickers: list[str],
        *,
        features: dict[str, pd.DataFrame] | None = None,
    ) -> OptimizationOutput:
        sub = panel[panel["ticker"].isin(tickers)].copy()
        sub["date"] = pd.to_datetime(sub["date"])
        pivot = sub.pivot_table(index="date", columns="ticker", values="close").sort_index()
        pivot = pivot.dropna(how="all").ffill().dropna()
        weights = optimize_weights(
            pivot,
            constraints=self._constraints,
            optimizer=self._optimizer,
        )
        if features:
            weights = _volatility_adjusted_weights(weights, features)
        return OptimizationOutput(weights=weights, price_matrix=pivot)
