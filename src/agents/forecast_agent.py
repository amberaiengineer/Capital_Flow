"""ForecastAgent — TimesFM multi-horizon forecasts."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.forecasting.forecast_pipeline import ForecastRequest, ForecastResult, run_forecast
from src.forecasting.timesfm_service import TimesFMService


@dataclass
class ForecastAgentOutput:
    result: ForecastResult
    service_loaded: bool = True


class ForecastAgent:
    def __init__(self, *, service: TimesFMService | None = None) -> None:
        self._service = service

    def run(
        self,
        tickers: list[str],
        *,
        horizon_days: int,
        panel: pd.DataFrame,
        as_of: str | None = None,
    ) -> ForecastAgentOutput:
        req = ForecastRequest(
            tickers=tuple(tickers),
            horizon_days=horizon_days,
            panel=panel,
            as_of=as_of,
        )
        result = run_forecast(req, service=self._service)
        return ForecastAgentOutput(result=result)
