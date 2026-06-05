"""Export scored monthly news to ``src/storage/data/news/{TICKER}/``."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from src._paths import NEWS_DIR
from src.data.alpha_vantage_client import fetch_news_historical_monthly
from src.data.news_scoring import aggregate_monthly, score_article


def export_scored_news(
    ticker: str,
    *,
    years: float = 2.0,
    out_dir: Path | None = None,
    limit_per_month: int = 200,
    max_api_calls: int | None = 24,
) -> tuple[dict[str, Path], int]:
    sym = ticker.upper().strip()
    root = out_dir or NEWS_DIR / sym
    root.mkdir(parents=True, exist_ok=True)

    articles, api_calls = fetch_news_historical_monthly(
        sym,
        years=years,
        limit_per_month=limit_per_month,
        use_cache=True,
        max_api_calls=max_api_calls,
    )

    scored = [score_article(a, ticker=sym) for a in articles]
    monthly = aggregate_monthly(scored)

    tag = f"{int(years)}y" if years == int(years) else f"{years}y"
    articles_path = root / f"articles_monthly_{tag}.csv"
    monthly_path = root / f"monthly_sentiment_{tag}.csv"
    summary_path = root / f"monthly_sentiment_{tag}.json"

    _write_articles_csv(articles_path, scored, ticker=sym)
    _write_monthly_csv(monthly_path, monthly)
    summary_path.write_text(
        json.dumps({"ticker": sym, "years": years, "monthly": monthly}, indent=2),
        encoding="utf-8",
    )

    return {
        "articles_csv": articles_path,
        "monthly_csv": monthly_path,
        "monthly_json": summary_path,
    }, api_calls


def _write_articles_csv(path: Path, rows: list[dict[str, Any]], *, ticker: str) -> None:
    fields = [
        "ticker",
        "date",
        "month",
        "sentiment",
        "sentiment_numeric",
        "sentiment_confidence",
        "scoring_method",
        "ticker_sentiment_label",
        "ticker_sentiment_score",
        "overall_sentiment_label",
        "overall_sentiment_score",
        "title",
        "source",
        "url",
        "summary",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({"ticker": ticker, **row})


def _write_monthly_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
