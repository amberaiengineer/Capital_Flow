"""EvaluationAgent — backtest and benchmark metrics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from src.evaluation.backtesting import BacktestResult, run_backtest
from src.evaluation.benchmark import compare_to_equal_weight


@dataclass
class EvaluationOutput:
    backtest: BacktestResult
    benchmark: dict[str, Any]


class EvaluationAgent:
    def run(
        self,
        panel: pd.DataFrame,
        weights: dict[str, float],
        *,
        years: float = 5.0,
    ) -> EvaluationOutput:
        tickers = list(weights.keys())
        backtest = run_backtest(panel, weights, years=years)
        benchmark = compare_to_equal_weight(panel, tickers, weights, years=years)
        return EvaluationOutput(backtest=backtest, benchmark=benchmark)
