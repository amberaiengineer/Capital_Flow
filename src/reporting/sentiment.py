"""News sentiment summaries from ``data/news/{TICKER}/`` CSV exports."""

from __future__ import annotations

import csv
from dataclasses import dataclass

from src._paths import NEWS_DIR


@dataclass
class TickerSentiment:
    ticker: str
    month: str
    net_sentiment: str
    article_count: int


def load_ticker_sentiment(ticker: str, *, years: int = 2) -> list[TickerSentiment]:
    """
    Load ``data/news/{TICKER}/monthly_sentiment_{N}y.csv`` if present.
    Returns [] when no file exists (ExplainAgent still runs without news).
    """
    sym = ticker.upper()
    candidates = [
        NEWS_DIR / sym / f"monthly_sentiment_{years}y.csv",
        NEWS_DIR / sym / "monthly_sentiment.csv",
    ]
    path = next((p for p in candidates if p.is_file()), None)
    if path is None:
        return []

    out: list[TickerSentiment] = []
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.append(
                TickerSentiment(
                    ticker=sym,
                    month=str(row.get("month") or ""),
                    net_sentiment=str(row.get("net_sentiment") or "neutral"),
                    article_count=int(float(row.get("article_count") or 0)),
                )
            )
    return out
