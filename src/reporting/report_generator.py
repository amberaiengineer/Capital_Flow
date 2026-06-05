"""Markdown investment report assembly."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.evaluation.backtesting import BacktestResult
from src.forecasting.forecast_pipeline import ForecastResult
from src.reporting.sentiment import TickerSentiment


@dataclass
class InvestmentReport:
    title: str
    executive_summary: str
    sections: dict[str, str] = field(default_factory=dict)
    markdown: str = ""


def build_report(
    *,
    tickers: list[str],
    forecast: ForecastResult | None,
    backtest: BacktestResult | None,
    benchmark: dict[str, Any] | None,
    sentiments: dict[str, list[TickerSentiment]] | None = None,
) -> InvestmentReport:
    sections: dict[str, str] = {}

    if forecast and forecast.forecasts:
        lines = ["## Forecast outlook (TimesFM)", ""]
        for tf in forecast.forecasts:
            last = tf.predictions[-1] if tf.predictions else float("nan")
            lines.append(
                f"- **{tf.ticker}**: {len(tf.predictions)}-step horizon from {tf.context_end}; "
                f"terminal forecast ≈ ${last:.2f}"
            )
        sections["forecast"] = "\n".join(lines)

    if backtest:
        w = ", ".join(f"{k} {v:.1%}" for k, v in backtest.weights.items())
        sections["portfolio"] = (
            f"## Optimized portfolio\n\n"
            f"Weights: {w}\n\n"
            f"- Sharpe: {backtest.sharpe_ratio}\n"
            f"- Max drawdown: {backtest.max_drawdown_pct}%\n"
            f"- CAGR: {backtest.cagr_pct}%\n"
        )

    if benchmark:
        opt = benchmark.get("optimized", {})
        eq = benchmark.get("equal_weight", {})
        sections["benchmark"] = (
            f"## Benchmark vs equal weight\n\n"
            f"| Strategy | Final $100 | Sharpe | CAGR |\n"
            f"|----------|------------|--------|------|\n"
            f"| Optimized | {opt.get('final_value')} | {opt.get('sharpe')} | {opt.get('cagr_pct')}% |\n"
            f"| Equal weight | {eq.get('final_value')} | {eq.get('sharpe')} | {eq.get('cagr_pct')}% |\n"
        )

    if sentiments:
        lines = ["## Sentiment snapshot", ""]
        for t in tickers:
            rows = sentiments.get(t, [])
            if not rows:
                continue
            tail = rows[-3:]
            bits = ", ".join(f"{r.month}: {r.net_sentiment}" for r in tail)
            lines.append(f"- **{t}**: {bits}")
        sections["sentiment"] = "\n".join(lines)

    summary_parts = []
    if backtest:
        summary_parts.append(
            f"Optimized {len(tickers)}-name portfolio Sharpe {backtest.sharpe_ratio} "
            f"over {len(backtest.equity_curve)} trading days."
        )
    if forecast:
        summary_parts.append(f"TimesFM horizons generated for {len(forecast.forecasts)} names.")

    body = "\n\n".join(sections.values())
    md = f"# Investment report — {', '.join(tickers)}\n\n" + "\n".join(summary_parts) + "\n\n" + body

    return InvestmentReport(
        title=f"Investment report — {', '.join(tickers)}",
        executive_summary=" ".join(summary_parts) or "No sections generated.",
        sections=sections,
        markdown=md.strip() + "\n",
    )
