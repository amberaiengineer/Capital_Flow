"""End-to-end pipeline orchestration."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.constants import DEFAULT_FORECAST_HORIZON_DAYS, DEFAULT_TICKERS
from src._paths import OUTPUT_DIR
from src.agents.data_agent import DataAgent
from src.agents.evaluation_agent import EvaluationAgent
from src.agents.explain_agent import ExplainAgent
from src.agents.forecast_agent import ForecastAgent
from src.agents.optimization_agent import OptimizationAgent
from src.exceptions import PipelineValidationError


@dataclass
class PipelineConfig:
    tickers: tuple[str, ...] = DEFAULT_TICKERS
    horizon_days: int = DEFAULT_FORECAST_HORIZON_DAYS
    backtest_years: float = 5.0
    panel_path: Path | None = None
    output_dir: Path = field(default_factory=lambda: OUTPUT_DIR)
    run_forecast: bool = False
    write_report: bool = True


@dataclass
class PipelineResult:
    data_validation_ok: bool
    weights: dict[str, float]
    evaluation: dict[str, Any]
    forecast: dict[str, Any] | None
    report_path: Path | None


def run_pipeline(config: PipelineConfig | None = None) -> PipelineResult:
    cfg = config or PipelineConfig()
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    tickers = list(cfg.tickers)

    data_out = DataAgent().run(tickers, panel_path=cfg.panel_path)
    if not data_out.validation.ok:
        warnings = "; ".join(data_out.validation.warnings) or "panel validation failed"
        raise PipelineValidationError(warnings)

    opt_out = OptimizationAgent().run(
        data_out.panel,
        tickers,
        features=data_out.features,
    )
    eval_out = EvaluationAgent().run(data_out.panel, opt_out.weights, years=cfg.backtest_years)

    forecast_payload: dict[str, Any] | None = None
    forecast_out = None
    if cfg.run_forecast:
        forecast_out = ForecastAgent().run(
            tickers,
            horizon_days=cfg.horizon_days,
            panel=data_out.panel,
        )
        forecast_payload = {
            "horizon_days": forecast_out.result.horizon_days,
            "forecasts": [
                {
                    "ticker": f.ticker,
                    "context_end": f.context_end,
                    "predictions": f.predictions,
                }
                for f in forecast_out.result.forecasts
            ],
        }

    report_path: Path | None = None
    if cfg.write_report:
        explain = ExplainAgent().run(
            tickers,
            forecast=forecast_out,
            evaluation=eval_out,
        )
        report_path = cfg.output_dir / "investment_report.md"
        ExplainAgent().write_markdown(explain, report_path)

    summary = {
        "weights": opt_out.weights,
        "backtest": {
            "sharpe": eval_out.backtest.sharpe_ratio,
            "max_drawdown_pct": eval_out.backtest.max_drawdown_pct,
            "cagr_pct": eval_out.backtest.cagr_pct,
        },
        "benchmark": eval_out.benchmark,
    }
    (cfg.output_dir / "pipeline_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    return PipelineResult(
        data_validation_ok=data_out.validation.ok,
        weights=opt_out.weights,
        evaluation=summary,
        forecast=forecast_payload,
        report_path=report_path,
    )
