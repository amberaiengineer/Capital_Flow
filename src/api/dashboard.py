"""Aggregate pipeline outputs for the dashboard UI."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

import pandas as pd

from src._paths import DEFAULT_PANEL_CSV
from src.api.dashboard_cache import (
    REPORT_PATH,
    SUMMARY_PATH,
    TIMESFM_CSV,
    NEXUS_NO_CTX_CSV,
    NEXUS_WITH_CTX_CSV,
    get_cached_payload,
    invalidate_dashboard_cache,
    source_fingerprint,
    store_payload,
)
from src.api.dashboard_forecast import (
    _downsample_series,
    _extended_price_matrix_for_mode,
    _load_sim_groups,
    _normalize_weights,
    _portfolio_forecast_curve,
    _portfolio_historical_curve,
    _ticker_forecasts,
)
from src.constants import (
    DEFAULT_FORECAST_HORIZON_WEEKS,
    DEFAULT_TICKERS,
    FUTURE_FORECAST_START,
)
from src.evaluation.backtesting import run_backtest
from src.reporting.sentiment import load_ticker_sentiment

# Re-export for routes.py
__all__ = [
    "build_dashboard_payload",
    "invalidate_dashboard_cache",
    "_load_close_matrix",
]


def _load_summary() -> dict[str, Any]:
    if not SUMMARY_PATH.is_file():
        return {}
    return json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))


def _load_report_markdown() -> str:
    if not REPORT_PATH.is_file():
        return ""
    return REPORT_PATH.read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def _load_close_matrix() -> pd.DataFrame | None:
    if not DEFAULT_PANEL_CSV.is_file():
        return None
    panel = pd.read_csv(DEFAULT_PANEL_CSV, parse_dates=["date"])
    panel["ticker"] = panel["ticker"].astype(str).str.upper()
    matrix = panel.pivot_table(index="date", columns="ticker", values="close").sort_index()
    return matrix


def _equity_curve(weights: dict[str, float], *, years: float = 5.0) -> list[dict[str, Any]]:
    matrix = _load_close_matrix()
    if matrix is None or not weights:
        return []
    tickers = [t for t in weights if t in matrix.columns]
    if not tickers:
        return []
    panel = matrix[tickers].reset_index()
    panel = panel.melt(id_vars="date", value_vars=tickers, var_name="ticker", value_name="close")
    panel = panel.dropna(subset=["close"])
    try:
        result = run_backtest(panel, {t: weights[t] for t in tickers}, years=years)
    except ValueError:
        return []
    return _downsample_series(result.equity_curve, max_points=120)


def _forecast_informed_weights(
    forecasts: dict[str, dict[str, Any]],
    matrix: pd.DataFrame | None,
    mode: str,
    *,
    fallback: dict[str, float],
) -> dict[str, float]:
    if matrix is None:
        return fallback
    from src.optimization.genetic_algorithm import optimize_weights

    price_matrix = _extended_price_matrix_for_mode(forecasts, matrix, mode)
    if price_matrix.shape[0] < 30 or price_matrix.shape[1] < 1:
        return fallback
    try:
        return _normalize_weights(optimize_weights(price_matrix))
    except ValueError:
        return fallback


def _build_dashboard_payload_uncached() -> dict[str, Any]:
    summary = _load_summary()
    weights = summary.get("weights") or {}
    benchmark = summary.get("benchmark") or {}
    backtest = summary.get("backtest") or {}
    equal = benchmark.get("equal_weight") or {}
    optimized = benchmark.get("optimized") or {}

    current_weights = _normalize_weights(
        equal.get("weights") or {t: 1.0 / len(DEFAULT_TICKERS) for t in DEFAULT_TICKERS}
    )
    recommended_weights = _normalize_weights(weights or optimized.get("weights") or current_weights)

    empty_bench = {
        "weights": current_weights,
        "sharpe": 0.0,
        "max_drawdown_pct": 0.0,
        "cagr_pct": 0.0,
        "final_value": 100.0,
    }
    optimized = optimized or empty_bench
    equal = equal or {**empty_bench, "weights": current_weights}

    matrix = _load_close_matrix()
    equity = _equity_curve(recommended_weights)
    timesfm_groups = _load_sim_groups(TIMESFM_CSV)
    nexus_no_ctx = _load_sim_groups(NEXUS_NO_CTX_CSV, validation_only=True)
    nexus_with_ctx = _load_sim_groups(NEXUS_WITH_CTX_CSV, validation_only=True)

    tickers = list(DEFAULT_TICKERS)
    forecasts = {
        t: _ticker_forecasts(
            t,
            matrix=matrix,
            timesfm_groups=timesfm_groups,
            nexus_no_ctx=nexus_no_ctx,
            nexus_with_ctx=nexus_with_ctx,
        )
        for t in tickers
    }

    recommended_current = _forecast_informed_weights(
        forecasts,
        matrix,
        "current",
        fallback=recommended_weights,
    )
    recommended_future = _forecast_informed_weights(
        forecasts,
        matrix,
        "future",
        fallback=recommended_weights,
    )

    forecast_anchor, forecast_curve = _portfolio_forecast_curve(
        recommended_weights,
        timesfm_groups=timesfm_groups,
    )
    historical_curve = (
        _downsample_series(
            _portfolio_historical_curve(
                recommended_weights,
                matrix=matrix,
                anchor=forecast_anchor,
            ),
            max_points=52,
        )
        if matrix is not None
        else []
    )

    sentiments: dict[str, list[dict[str, Any]]] = {}
    for t in tickers:
        rows = load_ticker_sentiment(t)
        sentiments[t] = [
            {
                "month": r.month,
                "net_sentiment": r.net_sentiment,
                "article_count": r.article_count,
            }
            for r in rows[-6:]
        ]

    updated = SUMMARY_PATH.stat().st_mtime if SUMMARY_PATH.is_file() else None
    last_updated = (
        datetime.fromtimestamp(updated, tz=timezone.utc).strftime("%Y-%m-%d")
        if updated
        else datetime.now(tz=timezone.utc).strftime("%Y-%m-%d")
    )

    return {
        "title": "Capital Flow — AI Portfolio Advisor",
        "last_updated": last_updated,
        "horizon_weeks": DEFAULT_FORECAST_HORIZON_WEEKS,
        "future_forecast_start": FUTURE_FORECAST_START,
        "tickers": tickers,
        "current_allocation": current_weights,
        "recommended_allocation": recommended_weights,
        "recommended_allocation_current": recommended_current,
        "recommended_allocation_future": recommended_future,
        "outlook": {
            "expected_cagr_pct": backtest.get("cagr_pct"),
            "expected_risk_sharpe": backtest.get("sharpe"),
            "max_drawdown_pct": backtest.get("max_drawdown_pct"),
            "forecast_start": forecast_anchor,
            "historical_curve": historical_curve,
            "forecast_curve": forecast_curve,
        },
        "forecasts": forecasts,
        "explanation": {
            "markdown": _load_report_markdown(),
            "sentiments": sentiments,
        },
        "backtesting": {
            "optimized": optimized,
            "equal_weight": equal,
            "equity_curve": equity,
        },
    }


def build_dashboard_payload(*, force: bool = False) -> dict[str, Any]:
    fingerprint = source_fingerprint()
    if not force:
        cached = get_cached_payload(fingerprint)
        if cached is not None:
            return cached

    return store_payload(_build_dashboard_payload_uncached(), fingerprint)
