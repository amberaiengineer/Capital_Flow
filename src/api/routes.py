"""FastAPI routes for Capital Flow."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.dashboard import (
    _load_close_matrix,
    build_dashboard_payload,
    invalidate_dashboard_cache,
)
from src.constants import DEFAULT_FORECAST_HORIZON_DAYS, DEFAULT_TICKERS
from src.exceptions import PipelineValidationError

app = FastAPI(title="Capital Flow API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/dashboard")
def dashboard() -> JSONResponse:
    """Cached pipeline outputs + simulation forecasts for the UI."""
    payload = build_dashboard_payload()
    return JSONResponse(
        payload,
        headers={"Cache-Control": "private, max-age=60"},
    )


@app.post("/api/pipeline/run")
def pipeline_run(
    tickers: list[str] = Query(default=list(DEFAULT_TICKERS)),
    horizon_days: int = DEFAULT_FORECAST_HORIZON_DAYS,
    run_forecast: bool = False,
) -> dict[str, Any]:
    """
    Run Data → Optimize → Evaluate → (optional) Forecast → Explain.
    Set ``run_forecast=true`` to load TimesFM (slow, GPU-friendly).
    """
    from src.orchestrator.pipeline import PipelineConfig, run_pipeline

    try:
        result = run_pipeline(
            PipelineConfig(
                tickers=tuple(t.upper() for t in tickers),
                horizon_days=horizon_days,
                run_forecast=run_forecast,
            )
        )
    except PipelineValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    invalidate_dashboard_cache()
    _load_close_matrix.cache_clear()
    return {
        "data_ok": result.data_validation_ok,
        "weights": result.weights,
        "evaluation": result.evaluation,
        "forecast": result.forecast,
        "report_path": str(result.report_path) if result.report_path else None,
        "dashboard": build_dashboard_payload(force=True),
    }
