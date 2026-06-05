"""ExplainAgent — sentiment + markdown report."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.agents.evaluation_agent import EvaluationOutput
from src.agents.forecast_agent import ForecastAgentOutput
from src.reporting.report_generator import InvestmentReport, build_report
from src.reporting.sentiment import TickerSentiment, load_ticker_sentiment


@dataclass
class ExplainOutput:
    report: InvestmentReport
    sentiments: dict[str, list[TickerSentiment]]


class ExplainAgent:
    def run(
        self,
        tickers: list[str],
        *,
        forecast: ForecastAgentOutput | None = None,
        evaluation: EvaluationOutput | None = None,
    ) -> ExplainOutput:
        sentiments = {t: load_ticker_sentiment(t) for t in tickers}
        report = build_report(
            tickers=tickers,
            forecast=forecast.result if forecast else None,
            backtest=evaluation.backtest if evaluation else None,
            benchmark=evaluation.benchmark if evaluation else None,
            sentiments=sentiments,
        )
        return ExplainOutput(report=report, sentiments=sentiments)

    def write_markdown(self, output: ExplainOutput, path: Path | str) -> Path:
        p = Path(path)
        p.write_text(output.report.markdown, encoding="utf-8")
        return p
