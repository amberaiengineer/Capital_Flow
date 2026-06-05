"""Multi-ticker horizon forecasting via TimesFM."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from src.data.ingestion import load_ticker_closes
from src.forecasting.timesfm_service import TimesFMService


@dataclass
class ForecastRequest:
    tickers: tuple[str, ...]
    horizon_days: int
    panel: pd.DataFrame | None = None
    as_of: str | None = None  # YYYY-MM-DD; forecast steps after this date


@dataclass
class TickerForecast:
    ticker: str
    context_end: str
    predictions: list[float]


@dataclass
class ForecastResult:
    horizon_days: int
    forecasts: list[TickerForecast] = field(default_factory=list)


def run_forecast(
    request: ForecastRequest,
    *,
    service: TimesFMService | None = None,
) -> ForecastResult:
    svc = service or TimesFMService()
    out: list[TickerForecast] = []

    for ticker in request.tickers:
        closes = load_ticker_closes(ticker, panel=request.panel)
        if request.as_of:
            as_of = pd.Timestamp(request.as_of)
            ctx = closes[closes.index <= as_of]
        else:
            ctx = closes
        if ctx.empty:
            raise ValueError(f"No history for {ticker}")
        context = ctx.astype(float).tolist()
        preds = svc.forecast(context, request.horizon_days)
        out.append(
            TickerForecast(
                ticker=ticker,
                context_end=str(ctx.index[-1].date()),
                predictions=preds,
            )
        )

    return ForecastResult(horizon_days=request.horizon_days, forecasts=out)
