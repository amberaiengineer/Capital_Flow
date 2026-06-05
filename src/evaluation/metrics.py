"""Forecast and portfolio metrics."""

from __future__ import annotations

import math
from typing import Sequence


def mape(actual: Sequence[float], predicted: Sequence[float]) -> float:
    pairs = [(a, p) for a, p in zip(actual, predicted) if abs(a) > 1e-12]
    if not pairs:
        return float("nan")
    return sum(abs((a - p) / a) for a, p in pairs) / len(pairs) * 100.0


def mse(actual: Sequence[float], predicted: Sequence[float]) -> float:
    pairs = [(a, p) for a, p in zip(actual, predicted)]
    if not pairs:
        return float("nan")
    return sum((a - p) ** 2 for a, p in pairs) / len(pairs)


def rmse(actual: Sequence[float], predicted: Sequence[float]) -> float:
    pairs = [(a, p) for a, p in zip(actual, predicted)]
    if not pairs:
        return float("nan")
    return math.sqrt(sum((a - p) ** 2 for a, p in pairs) / len(pairs))


def sharpe(daily_returns: Sequence[float], *, periods_per_year: int = 252) -> float:
    if not daily_returns:
        return 0.0
    mean = sum(daily_returns) / len(daily_returns)
    var = sum((r - mean) ** 2 for r in daily_returns) / max(len(daily_returns) - 1, 1)
    std = math.sqrt(var) if var > 0 else 0.0
    if std == 0:
        return 0.0
    return math.sqrt(periods_per_year) * mean / std


def max_drawdown(equity: Sequence[float]) -> float:
    if not equity:
        return 0.0
    peak = equity[0]
    worst = 0.0
    for v in equity:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1.0)
    return worst


def cagr(equity: Sequence[float], *, periods_per_year: int = 252) -> float:
    if len(equity) < 2 or equity[0] <= 0:
        return 0.0
    years = len(equity) / periods_per_year
    if years <= 0:
        return 0.0
    return (equity[-1] / equity[0]) ** (1 / years) - 1
