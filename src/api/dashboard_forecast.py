"""Forecast series builders for the dashboard UI."""

from __future__ import annotations

import csv
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.constants import (
    DEFAULT_FORECAST_HORIZON_DAYS,
    DEFAULT_FORECAST_HORIZON_WEEKS,
    DEFAULT_HISTORY_WEEKS,
    DEFAULT_TICKERS,
    FUTURE_CONTEXT_YEARS,
    FUTURE_FORECAST_START,
)
from src.evaluation.metrics import mape, mse

logger = logging.getLogger(__name__)


def _downsample_series(points: list[dict[str, Any]], *, max_points: int = 80) -> list[dict[str, Any]]:
    if len(points) <= max_points:
        return points
    step = max(1, len(points) // max_points)
    sampled = points[::step]
    if sampled[-1]["date"] != points[-1]["date"]:
        sampled = [*sampled, points[-1]]
    return sampled


def _load_sim_groups(
    path: Path,
    *,
    validation_only: bool = False,
) -> dict[tuple[str, int], list[dict[str, Any]]]:
    groups: dict[tuple[str, int], list[dict[str, Any]]] = {}
    if not path.is_file():
        return groups
    tickers = set(DEFAULT_TICKERS)
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["ticker"] not in tickers:
                continue
            if int(row["horizon_weeks"]) != DEFAULT_FORECAST_HORIZON_WEEKS:
                continue
            if validation_only and row.get("is_validation") not in ("True", "true", "1"):
                continue
            key = (row["ticker"], int(row["horizon_weeks"]))
            groups.setdefault(key, []).append(row)
    return groups


def _series_from_rows(
    rows: list[dict[str, Any]],
    *,
    date_col: str = "date",
    value_col: str,
    date_labels: list[str] | None = None,
) -> list[dict[str, Any]]:
    ordered = sorted(rows, key=lambda r: int(r.get("step") or 0))
    out: list[dict[str, Any]] = []
    for i, row in enumerate(ordered):
        raw = row.get(value_col)
        if raw in (None, ""):
            continue
        if date_labels and i < len(date_labels) and date_labels[i]:
            date = date_labels[i]
        else:
            date = row.get(date_col) or row.get("test_start") or f"step-{i}"
        out.append({"date": str(date), "value": float(raw)})
    return out


def _date_labels(rows: list[dict[str, Any]]) -> list[str]:
    ordered = sorted(rows, key=lambda r: int(r.get("step") or 0))
    return [str(r.get("date") or r.get("test_start") or f"step-{i}") for i, r in enumerate(ordered)]


def _pair_series(
    actual: list[dict[str, Any]],
    predicted: list[dict[str, Any]],
) -> tuple[list[float], list[float]]:
    pred_by_date = {p["date"]: float(p["value"]) for p in predicted}
    actual_vals: list[float] = []
    pred_vals: list[float] = []
    for point in actual:
        pred = pred_by_date.get(point["date"])
        if pred is None:
            continue
        actual_vals.append(float(point["value"]))
        pred_vals.append(pred)
    return actual_vals, pred_vals


def _model_metrics(
    actual: list[dict[str, Any]],
    predicted: list[dict[str, Any]],
) -> dict[str, Any]:
    actual_vals, pred_vals = _pair_series(actual, predicted)
    if not actual_vals:
        return {"mape": None, "mse": None, "n": 0}
    mape_val = mape(actual_vals, pred_vals)
    mse_val = mse(actual_vals, pred_vals)
    return {
        "mape": None if mape_val != mape_val else round(mape_val, 2),
        "mse": None if mse_val != mse_val else round(mse_val, 4),
        "n": len(actual_vals),
    }


def _forecast_anchor(*row_sets: list[dict[str, Any]]) -> str | None:
    for rows in row_sets:
        if not rows:
            continue
        ordered = sorted(rows, key=lambda r: int(r.get("step") or 0))
        for row in ordered:
            if row.get("test_start"):
                return str(row["test_start"])
            if row.get("date"):
                return str(row["date"])
    return None


def _history_trading_days(weeks: int) -> int:
    return weeks * 5


def _historical_closes(
    ticker: str,
    *,
    matrix: pd.DataFrame,
    anchor: str | None,
    history_weeks: int = DEFAULT_HISTORY_WEEKS,
    history_years: float | None = None,
) -> list[dict[str, Any]]:
    if ticker not in matrix.columns:
        return []
    closes = matrix[ticker].dropna()
    if closes.empty:
        return []

    if anchor:
        end = pd.Timestamp(anchor)
        hist = closes[closes.index < end]
    else:
        hist = closes.iloc[:-1]

    if history_years is not None:
        start = (hist.index.max() if not hist.empty else pd.Timestamp(anchor)) - pd.DateOffset(
            years=history_years
        )
        hist = hist[hist.index >= start]
    else:
        hist = hist.tail(_history_trading_days(history_weeks))

    return [{"date": str(idx.date()), "value": round(float(val), 2)} for idx, val in hist.items()]


def _context_closes(
    ticker: str,
    *,
    matrix: pd.DataFrame,
    cutoff: str,
    years: float = FUTURE_CONTEXT_YEARS,
) -> pd.Series:
    """Daily closes in ``[cutoff - years, cutoff)`` used to inform forward forecasts."""
    if ticker not in matrix.columns:
        return pd.Series(dtype=float)
    cutoff_ts = pd.Timestamp(cutoff)
    start = cutoff_ts - pd.DateOffset(years=years)
    s = matrix[ticker].dropna()
    return s[(s.index >= start) & (s.index < cutoff_ts)].sort_index()


def _forecast_from_context(
    context: pd.Series,
    future_dates: list[str],
) -> list[dict[str, Any]]:
    """5-year-informed drift forecast from daily log returns + linear log-trend."""
    if context.empty or not future_dates:
        return []

    prices = context.astype(float)
    log_prices = np.log(prices.values)
    daily_mu = float(np.mean(np.diff(log_prices))) if len(log_prices) > 1 else 0.0

    x = np.arange(len(log_prices))
    slope, intercept = np.polyfit(x, log_prices, 1)
    trend_mu = float(slope)

    # Blend long-run drift with recent 13-week momentum.
    recent = log_prices[-min(len(log_prices), _history_trading_days(DEFAULT_HISTORY_WEEKS)) :]
    recent_mu = float(np.mean(np.diff(recent))) if len(recent) > 1 else daily_mu
    mu = 0.5 * daily_mu + 0.3 * trend_mu + 0.2 * recent_mu

    value = float(prices.iloc[-1])
    out: list[dict[str, Any]] = []
    for date in future_dates:
        value *= float(np.exp(mu))
        out.append({"date": date, "value": round(value, 2)})
    return out


def _try_timesfm_forecast(context: pd.Series, horizon: int) -> tuple[list[float] | None, str | None]:
    try:
        from src.forecasting.timesfm_service import TimesFMService

        svc = TimesFMService()
        arr = context.astype(float).tolist()
        if len(arr) > svc.max_context:
            arr = arr[-svc.max_context :]
        return svc.forecast(arr, horizon), None
    except Exception as exc:
        message = f"TimesFM unavailable: {exc}"
        logger.warning(message)
        return None, message


def _points_from_values(dates: list[str], values: list[float]) -> list[dict[str, Any]]:
    return [
        {"date": d, "value": round(float(v), 2)}
        for d, v in zip(dates, values)
        if v == v
    ]


def _scale_forecast(
    forecast: list[dict[str, Any]],
    *,
    factor: float,
) -> list[dict[str, Any]]:
    if not forecast or factor <= 0:
        return forecast
    return [{"date": p["date"], "value": round(float(p["value"]) * factor, 2)} for p in forecast]


def _validation_scale_factor(
    validation: list[dict[str, Any]],
    base: list[dict[str, Any]],
) -> float:
    if not validation or not base:
        return 1.0
    v_last = float(validation[-1]["value"])
    b_last = float(base[-1]["value"])
    if abs(b_last) < 1e-12:
        return 1.0
    return v_last / b_last


def _future_business_dates(start: str, periods: int) -> list[str]:
    dates = pd.bdate_range(pd.Timestamp(start), periods=periods)
    return [str(d.date()) for d in dates]


def _extrapolate_forward(
    series: list[dict[str, Any]],
    future_dates: list[str],
    *,
    tail_steps: int = 8,
) -> list[dict[str, Any]]:
    """Project a forecast forward using the average step delta from the tail."""
    if not series or not future_dates:
        return []
    ordered = sorted(series, key=lambda p: p["date"])
    if len(ordered) < 2:
        base = float(ordered[-1]["value"])
        return [{"date": d, "value": round(base, 2)} for d in future_dates]

    tail = ordered[-tail_steps:]
    deltas = [
        float(tail[i + 1]["value"]) - float(tail[i]["value"])
        for i in range(len(tail) - 1)
    ]
    avg_delta = sum(deltas) / len(deltas)
    value = float(tail[-1]["value"])
    out: list[dict[str, Any]] = []
    for date in future_dates:
        value += avg_delta
        out.append({"date": date, "value": round(value, 2)})
    return out


def _panel_forward_actuals(
    ticker: str,
    *,
    matrix: pd.DataFrame,
    start: str,
) -> list[dict[str, Any]]:
    if ticker not in matrix.columns:
        return []
    start_ts = pd.Timestamp(start)
    fwd = matrix[ticker].dropna()
    fwd = fwd[fwd.index >= start_ts]
    return [{"date": str(idx.date()), "value": round(float(val), 2)} for idx, val in fwd.items()]


def _empty_metrics() -> dict[str, Any]:
    return {
        "timesfm": {"mape": None, "mse": None, "n": 0},
        "nexus_no_context": {"mape": None, "mse": None, "n": 0},
        "nexus_with_context": {"mape": None, "mse": None, "n": 0},
    }


def _ticker_forecasts_current(
    ticker: str,
    *,
    matrix: pd.DataFrame | None,
    timesfm_groups: dict[tuple[str, int], list[dict[str, Any]]],
    nexus_no_ctx: dict[tuple[str, int], list[dict[str, Any]]],
    nexus_with_ctx: dict[tuple[str, int], list[dict[str, Any]]],
    horizon_weeks: int = DEFAULT_FORECAST_HORIZON_WEEKS,
) -> dict[str, Any]:
    key = (ticker, horizon_weeks)
    tfm_rows = timesfm_groups.get(key, [])
    no_ctx_rows = nexus_no_ctx.get(key, [])
    with_ctx_rows = nexus_with_ctx.get(key, [])

    anchor = _forecast_anchor(tfm_rows, no_ctx_rows, with_ctx_rows)
    date_labels = _date_labels(no_ctx_rows or with_ctx_rows or tfm_rows)

    historical: list[dict[str, Any]] = []
    if matrix is not None:
        historical = _historical_closes(ticker, matrix=matrix, anchor=anchor)

    actual_rows = tfm_rows or no_ctx_rows or with_ctx_rows
    actual_forward = _series_from_rows(
        actual_rows, date_col="date", value_col="actual", date_labels=date_labels
    )
    if not actual_forward and tfm_rows:
        actual_forward = _series_from_rows(tfm_rows, value_col="actual", date_labels=date_labels)

    timesfm = _series_from_rows(tfm_rows, value_col="timesfm", date_labels=date_labels)
    nexus_no_context = _series_from_rows(no_ctx_rows, value_col="predicted", date_labels=date_labels)
    nexus_with_context = _series_from_rows(with_ctx_rows, value_col="predicted", date_labels=date_labels)

    return {
        "horizon_weeks": horizon_weeks,
        "forecast_start": anchor,
        "historical": _downsample_series(historical, max_points=52),
        "actual_forward": _downsample_series(actual_forward, max_points=52),
        "timesfm": _downsample_series(timesfm, max_points=52),
        "nexus_no_context": _downsample_series(nexus_no_context, max_points=52),
        "nexus_with_context": _downsample_series(nexus_with_context, max_points=52),
        "metrics": {
            "timesfm": _model_metrics(actual_forward, timesfm),
            "nexus_no_context": _model_metrics(actual_forward, nexus_no_context),
            "nexus_with_context": _model_metrics(actual_forward, nexus_with_context),
        },
        "mode": "current",
    }


def _ticker_forecasts_future(
    ticker: str,
    *,
    matrix: pd.DataFrame | None,
    timesfm_groups: dict[tuple[str, int], list[dict[str, Any]]],
    nexus_no_ctx: dict[tuple[str, int], list[dict[str, Any]]],
    nexus_with_ctx: dict[tuple[str, int], list[dict[str, Any]]],
    horizon_weeks: int = DEFAULT_FORECAST_HORIZON_WEEKS,
    forecast_start: str = FUTURE_FORECAST_START,
) -> dict[str, Any]:
    key = (ticker, horizon_weeks)
    tfm_rows = timesfm_groups.get(key, [])
    no_ctx_rows = nexus_no_ctx.get(key, [])
    with_ctx_rows = nexus_with_ctx.get(key, [])

    date_labels = _date_labels(no_ctx_rows or with_ctx_rows or tfm_rows)
    timesfm_validation = _series_from_rows(tfm_rows, value_col="timesfm", date_labels=date_labels)
    nexus_validation = _series_from_rows(no_ctx_rows, value_col="predicted", date_labels=date_labels)
    nexus_ctx_validation = _series_from_rows(with_ctx_rows, value_col="predicted", date_labels=date_labels)

    future_dates = _future_business_dates(forecast_start, DEFAULT_FORECAST_HORIZON_DAYS)

    historical: list[dict[str, Any]] = []
    actual_forward: list[dict[str, Any]] = []
    timesfm: list[dict[str, Any]] = []
    nexus_no_context: list[dict[str, Any]] = []
    nexus_with_context: list[dict[str, Any]] = []
    timesfm_source = "unavailable"
    timesfm_warning: str | None = None

    if matrix is not None:
        historical = _historical_closes(
            ticker,
            matrix=matrix,
            anchor=forecast_start,
            history_years=FUTURE_CONTEXT_YEARS,
        )
        actual_forward = _panel_forward_actuals(ticker, matrix=matrix, start=forecast_start)
        context = _context_closes(
            ticker,
            matrix=matrix,
            cutoff=forecast_start,
            years=FUTURE_CONTEXT_YEARS,
        )

        tfm_preds, timesfm_warning = _try_timesfm_forecast(context, len(future_dates))
        if tfm_preds:
            timesfm = _points_from_values(future_dates, tfm_preds)
            timesfm_source = "timesfm"
        else:
            timesfm = _forecast_from_context(context, future_dates)
            timesfm_source = "drift_fallback"

        nexus_no_context = _scale_forecast(
            timesfm,
            factor=_validation_scale_factor(nexus_validation, timesfm_validation),
        )
        if nexus_ctx_validation:
            nexus_with_context = _scale_forecast(
                timesfm,
                factor=_validation_scale_factor(nexus_ctx_validation, timesfm_validation),
            )
        else:
            nexus_with_context = []

    return {
        "horizon_weeks": horizon_weeks,
        "forecast_start": forecast_start,
        "context_years": FUTURE_CONTEXT_YEARS,
        "historical": _downsample_series(historical, max_points=120),
        "actual_forward": _downsample_series(actual_forward, max_points=52),
        "timesfm": _downsample_series(timesfm, max_points=52),
        "nexus_no_context": _downsample_series(nexus_no_context, max_points=52),
        "nexus_with_context": _downsample_series(nexus_with_context, max_points=52),
        "metrics": _empty_metrics(),
        "mode": "future",
        "timesfm_source": timesfm_source,
        "timesfm_warning": timesfm_warning,
    }


def _ticker_forecasts(
    ticker: str,
    *,
    matrix: pd.DataFrame | None,
    timesfm_groups: dict[tuple[str, int], list[dict[str, Any]]],
    nexus_no_ctx: dict[tuple[str, int], list[dict[str, Any]]],
    nexus_with_ctx: dict[tuple[str, int], list[dict[str, Any]]],
    horizon_weeks: int = DEFAULT_FORECAST_HORIZON_WEEKS,
) -> dict[str, Any]:
    return {
        "current": _ticker_forecasts_current(
            ticker,
            matrix=matrix,
            timesfm_groups=timesfm_groups,
            nexus_no_ctx=nexus_no_ctx,
            nexus_with_ctx=nexus_with_ctx,
            horizon_weeks=horizon_weeks,
        ),
        "future": _ticker_forecasts_future(
            ticker,
            matrix=matrix,
            timesfm_groups=timesfm_groups,
            nexus_no_ctx=nexus_no_ctx,
            nexus_with_ctx=nexus_with_ctx,
            horizon_weeks=horizon_weeks,
        ),
    }


def _portfolio_historical_curve(
    weights: dict[str, float],
    *,
    matrix: pd.DataFrame,
    anchor: str | None,
    history_weeks: int = DEFAULT_HISTORY_WEEKS,
) -> list[dict[str, Any]]:
    tickers = [t for t, w in weights.items() if w > 0 and t in matrix.columns]
    if not tickers:
        return []

    end = pd.Timestamp(anchor) if anchor else matrix.index.max()
    start = end - pd.Timedelta(days=history_weeks * 7 + 14)
    window = matrix.loc[(matrix.index >= start) & (matrix.index < end), tickers].dropna(how="all")
    if window.empty:
        return []

    w_series = pd.Series({t: weights[t] for t in tickers})
    blended = window.mul(w_series, axis=1).sum(axis=1) / w_series.sum()
    tail = blended.tail(_history_trading_days(history_weeks))
    return [{"date": str(idx.date()), "value": round(float(val), 2)} for idx, val in tail.items()]


def _portfolio_forecast_curve(
    weights: dict[str, float],
    *,
    timesfm_groups: dict[tuple[str, int], list[dict[str, Any]]],
    horizon_weeks: int = DEFAULT_FORECAST_HORIZON_WEEKS,
) -> tuple[str | None, list[dict[str, Any]]]:
    if not weights:
        return None, []

    series_by_ticker: dict[str, list[float]] = {}
    dates: list[str] = []
    anchor: str | None = None
    for ticker, weight in weights.items():
        if weight <= 0:
            continue
        rows = sorted(
            timesfm_groups.get((ticker, horizon_weeks), []),
            key=lambda r: int(r.get("step") or 0),
        )
        if not rows:
            continue
        vals = [float(r["timesfm"]) for r in rows if r.get("timesfm") not in (None, "")]
        if not vals:
            continue
        series_by_ticker[ticker] = vals
        if anchor is None:
            anchor = _forecast_anchor(rows)
        if not dates:
            dates = _date_labels(rows)

    if not series_by_ticker:
        return anchor, []

    max_len = max(len(v) for v in series_by_ticker.values())
    curve: list[dict[str, Any]] = []
    for i in range(max_len):
        total_w = 0.0
        blended = 0.0
        for ticker, vals in series_by_ticker.items():
            if i >= len(vals):
                continue
            w = weights[ticker]
            blended += vals[i] * w
            total_w += w
        if total_w <= 0:
            continue
        date = dates[i] if i < len(dates) else f"step-{i}"
        curve.append({"date": date, "value": round(blended / total_w, 2)})
    return anchor, _downsample_series(curve, max_points=52)


def _normalize_weights(raw: dict[str, float]) -> dict[str, float]:
    filtered = {t: float(raw.get(t, 0.0)) for t in DEFAULT_TICKERS}
    total = sum(filtered.values())
    if total <= 0:
        return {t: 1.0 / len(DEFAULT_TICKERS) for t in DEFAULT_TICKERS}
    return {t: v / total for t, v in filtered.items()}


def _extended_price_matrix_for_mode(
    forecasts: dict[str, dict[str, Any]],
    matrix: pd.DataFrame,
    mode: str,
) -> pd.DataFrame:
    """5y history through each mode's cutoff, extended with TimesFM 13w forecast path."""
    columns: dict[str, pd.Series] = {}
    for ticker in DEFAULT_TICKERS:
        bundle = forecasts.get(ticker, {}).get(mode)
        if not bundle:
            continue
        anchor = bundle.get("forecast_start")
        if not anchor:
            continue
        ctx = _context_closes(
            ticker,
            matrix=matrix,
            cutoff=str(anchor),
            years=FUTURE_CONTEXT_YEARS,
        )
        if ctx.empty:
            continue
        series = ctx.astype(float).copy()
        for point in bundle.get("timesfm") or []:
            series.loc[pd.Timestamp(point["date"])] = float(point["value"])
        columns[ticker] = series.sort_index()

    if not columns:
        return pd.DataFrame()
    return pd.DataFrame(columns).sort_index().ffill().dropna(how="all")
