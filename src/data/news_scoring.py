"""Bullish / bearish scoring for Alpha Vantage (or heuristic) news articles."""

from __future__ import annotations

import re
from typing import Any, Literal

SentimentLabel = Literal["bullish", "bearish", "neutral"]

_BULLISH_AV = frozenset(
    {"bullish", "somewhat-bullish", "somewhat bullish", "positive"}
)
_BEARISH_AV = frozenset(
    {"bearish", "somewhat-bearish", "somewhat bearish", "negative"}
)

_BULLISH_KW = re.compile(
    r"\b(surge|surges|soar|rally|record high|beats?|beat estimates|upgrade|upgraded|"
    r"partnership|launch|launches|growth|outperform|buy rating|raises? target|"
    r"strong demand|milestone|wins?|approval)\b",
    re.I,
)
_BEARISH_KW = re.compile(
    r"\b(plunge|plunges|sink|sinks|fall|falls|fell|slump|slumps|miss(es|ed)?|"
    r"lawsuit|sued|antitrust|fine|penalt|downgrade|cuts? target|weak guidance|"
    r"layoff|recall|investigation|probe|decline|loss of share)\b",
    re.I,
)


def _norm_av_label(label: str) -> SentimentLabel:
    s = (label or "").strip().lower().replace("_", "-")
    if s in _BULLISH_AV:
        return "bullish"
    if s in _BEARISH_AV:
        return "bearish"
    return "neutral"


def score_from_label_and_value(
    *,
    label: str = "",
    score: float | None = None,
    title: str = "",
    summary: str = "",
) -> tuple[SentimentLabel, float, str]:
    """Return ``(sentiment, confidence, method)``."""
    if label:
        sent = _norm_av_label(label)
        conf = abs(score) if score is not None else 0.55
        if sent != "neutral":
            return sent, min(1.0, max(0.35, conf)), "alpha_vantage_label"
        if score is not None and abs(score) >= 0.05:
            sent = "bullish" if score > 0 else "bearish"
            return sent, min(1.0, abs(score)), "alpha_vantage_score"

    if score is not None and abs(score) >= 0.08:
        sent = "bullish" if score > 0 else "bearish"
        return sent, min(1.0, abs(score)), "alpha_vantage_score"

    text = f"{title} {summary}".strip()
    bull = len(_BULLISH_KW.findall(text))
    bear = len(_BEARISH_KW.findall(text))
    if bull > bear and bull > 0:
        return "bullish", min(0.75, 0.35 + 0.1 * bull), "keyword_heuristic"
    if bear > bull and bear > 0:
        return "bearish", min(0.75, 0.35 + 0.1 * bear), "keyword_heuristic"
    return "neutral", 0.25, "keyword_heuristic"


def score_article(article: dict[str, Any], *, ticker: str = "AAPL") -> dict[str, Any]:
    """Add ``sentiment``, ``sentiment_score``, ``sentiment_confidence``, ``scoring_method``."""
    t_score = article.get("ticker_sentiment_score")
    t_label = str(article.get("ticker_sentiment_label") or "")
    o_score = article.get("overall_sentiment_score")
    o_label = str(article.get("overall_sentiment_label") or "")

    use_score: float | None = None
    use_label = ""
    method_hint = ""
    if t_label or t_score is not None:
        use_label = t_label
        use_score = float(t_score) if t_score is not None else None
        method_hint = "ticker"
    elif o_label or o_score is not None:
        use_label = o_label
        use_score = float(o_score) if o_score is not None else None
        method_hint = "overall"

    sent, conf, method = score_from_label_and_value(
        label=use_label,
        score=use_score,
        title=str(article.get("title") or ""),
        summary=str(article.get("summary") or ""),
    )
    if method_hint and method.startswith("alpha"):
        method = f"alpha_vantage_{method_hint}"

    out = dict(article)
    out["sentiment"] = sent
    out["sentiment_confidence"] = round(conf, 4)
    out["sentiment_numeric"] = round(
        use_score if use_score is not None else _sentiment_to_numeric(sent, conf), 4
    )
    out["scoring_method"] = method
    return out


def _sentiment_to_numeric(sent: SentimentLabel, conf: float) -> float:
    if sent == "bullish":
        return conf
    if sent == "bearish":
        return -conf
    return 0.0


def aggregate_monthly(scored_articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One summary row per ``YYYY-MM``."""
    by_month: dict[str, list[dict[str, Any]]] = {}
    for art in scored_articles:
        month = str(art.get("month") or str(art.get("date", ""))[:7]).strip()
        if month:
            by_month.setdefault(month, []).append(art)

    rows: list[dict[str, Any]] = []
    for month in sorted(by_month):
        arts = by_month[month]
        bulls = sum(1 for a in arts if a.get("sentiment") == "bullish")
        bears = sum(1 for a in arts if a.get("sentiment") == "bearish")
        neut = sum(1 for a in arts if a.get("sentiment") == "neutral")
        nums = [float(a["sentiment_numeric"]) for a in arts if a.get("sentiment_numeric") is not None]
        avg = sum(nums) / len(nums) if nums else 0.0
        if avg > 0.08:
            net = "bullish"
        elif avg < -0.08:
            net = "bearish"
        else:
            net = "neutral"
        rows.append(
            {
                "month": month,
                "article_count": len(arts),
                "bullish_count": bulls,
                "bearish_count": bears,
                "neutral_count": neut,
                "avg_sentiment_score": round(avg, 4),
                "net_sentiment": net,
                "bullish_pct": round(100.0 * bulls / len(arts), 1) if arts else 0.0,
                "bearish_pct": round(100.0 * bears / len(arts), 1) if arts else 0.0,
            }
        )
    return rows
