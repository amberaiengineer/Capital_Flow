"""
Alpha Vantage REST client for monthly news ingestion.

Set ``ALPHA_VANTAGE_API_KEY`` or ``Alpha_Vantage_API_KEY`` in ``keys.py``
(project root ``Capital_Flow/`` or parent directory).
"""

from __future__ import annotations

import importlib.util
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterator, Optional

from dotenv import load_dotenv

from src._paths import AV_CACHE_DIR, PROJECT_ROOT

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT.parent / ".env")

AV_BASE_URL = "https://www.alphavantage.co/query"
_DEFAULT_DELAY_SEC = 12.5


def _bootstrap_from_keys() -> None:
    if os.getenv("ALPHA_VANTAGE_API_KEY", "").strip():
        return
    for keys_path in (PROJECT_ROOT / "keys.py", PROJECT_ROOT.parent / "keys.py"):
        if not keys_path.is_file():
            continue
        spec = importlib.util.spec_from_file_location("_time_agents_keys", keys_path)
        if spec is None or spec.loader is None:
            continue
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for attr in ("ALPHA_VANTAGE_API_KEY", "ALPHAVANTAGE_API_KEY", "Alpha_Vantage_API_KEY"):
            val = (getattr(mod, attr, None) or "").strip()
            if val:
                os.environ.setdefault("ALPHA_VANTAGE_API_KEY", val)
                return


_bootstrap_from_keys()


def alpha_vantage_api_key() -> str:
    return (
        os.getenv("ALPHA_VANTAGE_API_KEY", "").strip()
        or os.getenv("ALPHAVANTAGE_API_KEY", "").strip()
    )


def _request_delay_sec() -> float:
    raw = os.getenv("ALPHA_VANTAGE_REQUEST_DELAY_SEC", "").strip()
    if raw:
        try:
            return max(0.0, float(raw))
        except ValueError:
            pass
    return _DEFAULT_DELAY_SEC


_last_request_at: float = 0.0


def _throttle() -> None:
    global _last_request_at
    delay = _request_delay_sec()
    if delay <= 0:
        return
    elapsed = time.monotonic() - _last_request_at
    if elapsed < delay:
        time.sleep(delay - elapsed)
    _last_request_at = time.monotonic()


def _av_error_message(payload: dict[str, Any]) -> Optional[str]:
    for key in ("Error Message", "Information", "Note"):
        msg = payload.get(key)
        if isinstance(msg, str) and msg.strip():
            return msg.strip()
    return None


def av_query(
    function: str,
    *,
    apikey: Optional[str] = None,
    max_retries: int = 2,
    **params: str,
) -> dict[str, Any]:
    key = (apikey or alpha_vantage_api_key()).strip()
    if not key:
        raise ValueError(
            "Alpha Vantage API key missing. Set ALPHA_VANTAGE_API_KEY env var "
            "or Alpha_Vantage_API_KEY in keys.py."
        )

    q: dict[str, str] = {"function": function, "apikey": key, **{k: str(v) for k, v in params.items()}}
    url = f"{AV_BASE_URL}?{urllib.parse.urlencode(q)}"

    last_err: Optional[str] = None
    for attempt in range(max_retries + 1):
        _throttle()
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            raise ValueError(f"Alpha Vantage HTTP {exc.code}: {exc.reason}") from exc
        except urllib.error.URLError as exc:
            raise ValueError(f"Alpha Vantage request failed: {exc.reason}") from exc

        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("Alpha Vantage returned non-object JSON")

        err = _av_error_message(payload)
        if err:
            last_err = err
            if "call frequency" in err.lower() or "rate limit" in err.lower():
                if attempt < max_retries:
                    time.sleep(_request_delay_sec() * (attempt + 1))
                    continue
            raise ValueError(f"Alpha Vantage API: {err}")
        return payload

    raise ValueError(f"Alpha Vantage API: {last_err or 'unknown error'}")


def _cache_dir() -> Path:
    raw = os.getenv("ALPHA_VANTAGE_CACHE_DIR", "").strip()
    root = Path(raw) if raw else AV_CACHE_DIR
    if not root.is_absolute():
        root = PROJECT_ROOT / root
    root.mkdir(parents=True, exist_ok=True)
    return root


def _av_time(d: date, *, end_of_day: bool = False) -> str:
    hhmm = "2359" if end_of_day else "0000"
    return f"{d.year:04d}{d.month:02d}{d.day:02d}T{hhmm}"


def _month_start(year: int, month: int) -> date:
    return date(year, month, 1)


def _month_end(year: int, month: int) -> date:
    if month == 12:
        return date(year, 12, 31)
    return _month_start(year, month + 1) - timedelta(days=1)


def iter_calendar_months(*, years: float = 2.0, end: Optional[date] = None) -> Iterator[tuple[date, date]]:
    end_d = end or date.today()
    n_months = max(1, int(round(years * 12)))
    y, m = end_d.year, end_d.month
    windows: list[tuple[date, date]] = []
    for _ in range(n_months):
        windows.append((_month_start(y, m), min(_month_end(y, m), end_d)))
        m -= 1
        if m < 1:
            m = 12
            y -= 1
    for start, stop in reversed(windows):
        yield start, stop


def fetch_news_sentiment(
    tickers: str,
    *,
    limit: int = 50,
    time_from: Optional[str] = None,
    time_to: Optional[str] = None,
    sort: str = "LATEST",
    apikey: Optional[str] = None,
    use_cache: bool = True,
) -> list[dict[str, Any]]:
    cache_path: Optional[Path] = None
    if use_cache and time_from and time_to:
        safe = tickers.upper().replace(",", "_")
        cache_path = _cache_dir() / f"news_{safe}_{time_from}_{time_to}_L{limit}.json"
        if cache_path.is_file():
            try:
                cached = json.loads(cache_path.read_text(encoding="utf-8"))
                if isinstance(cached, list):
                    return cached
            except (json.JSONDecodeError, OSError):
                pass

    params: dict[str, str] = {
        "tickers": tickers.upper(),
        "limit": str(max(1, min(limit, 1000))),
        "sort": sort,
    }
    if time_from:
        params["time_from"] = time_from
    if time_to:
        params["time_to"] = time_to

    payload = av_query("NEWS_SENTIMENT", apikey=apikey, **params)
    feed = payload.get("feed")
    if not isinstance(feed, list):
        return []

    sym = tickers.upper().split(",")[0].strip()
    articles: list[dict[str, Any]] = []
    for item in feed:
        if not isinstance(item, dict):
            continue
        articles.append(_parse_news_item(item, sym))
    if cache_path is not None:
        try:
            cache_path.write_text(json.dumps(articles, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
    return articles


def _parse_float(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _ticker_sentiment_fields(
    item: dict[str, Any], ticker: str
) -> tuple[Optional[float], Optional[str], Optional[float]]:
    rows = item.get("ticker_sentiment")
    if not isinstance(rows, list):
        return None, None, None
    want = ticker.upper()
    best_score: Optional[float] = None
    best_label: Optional[str] = None
    best_rel = -1.0
    for row in rows:
        if not isinstance(row, dict):
            continue
        if str(row.get("ticker") or "").upper() != want:
            continue
        rel = _parse_float(row.get("relevance_score")) or 0.0
        if rel >= best_rel:
            best_rel = rel
            best_score = _parse_float(row.get("ticker_sentiment_score"))
            best_label = str(row.get("ticker_sentiment_label") or "").strip() or None
    rel_out = best_rel if best_rel >= 0 else None
    return best_score, best_label, rel_out


def _parse_news_item(item: dict[str, Any], ticker: str) -> dict[str, Any]:
    tp = str(item.get("time_published") or "")
    day = f"{tp[0:4]}-{tp[4:6]}-{tp[6:8]}" if len(tp) >= 8 else ""
    t_score, t_label, t_rel = _ticker_sentiment_fields(item, ticker)
    return {
        "date": day,
        "month": day[:7] if len(day) >= 7 else "",
        "title": str(item.get("title") or "").strip(),
        "summary": str(item.get("summary") or "").strip(),
        "source": str(item.get("source") or "").strip(),
        "url": str(item.get("url") or "").strip(),
        "overall_sentiment_score": _parse_float(item.get("overall_sentiment_score")),
        "overall_sentiment_label": str(item.get("overall_sentiment_label") or "").strip(),
        "ticker_sentiment_score": t_score,
        "ticker_sentiment_label": t_label,
        "ticker_relevance_score": t_rel,
    }


def load_cached_news_articles(tickers: str, *, years: float = 2.0) -> list[dict[str, Any]]:
    sym = tickers.upper().replace(",", "_")
    cutoff = (date.today() - timedelta(days=int(years * 365.25))).strftime("%Y%m")
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for path in sorted(_cache_dir().glob(f"news_{sym}_*.json")):
        parts = path.stem.split("_")
        yyyymm = ""
        for part in parts:
            if len(part) >= 8 and part[:8].isdigit():
                yyyymm = part[:6]
                break
        if yyyymm and yyyymm < cutoff:
            continue
        try:
            batch = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if not isinstance(batch, list):
            continue
        for art in batch:
            if not isinstance(art, dict):
                continue
            key = (art.get("url") or art.get("title") or "").strip()
            if not key or key in seen:
                continue
            seen.add(key)
            merged.append(art)
    merged.sort(key=lambda a: (a.get("date") or "", a.get("title") or ""))
    return merged


def fetch_news_historical_monthly(
    tickers: str,
    *,
    years: float = 2.0,
    limit_per_month: int = 200,
    apikey: Optional[str] = None,
    use_cache: bool = True,
    max_api_calls: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """
    Fetch news month-by-month for the last ``years`` (one API call per calendar month).

    Skips months already cached on disk. Returns ``(articles, api_calls_made)``.
    """
    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    sym = tickers.upper().strip()
    cache_sym = sym.replace(",", "_")
    api_calls = 0

    for month_start, month_end in iter_calendar_months(years=years):
        time_from = _av_time(month_start)
        time_to = _av_time(month_end, end_of_day=True)
        cache_path = _cache_dir() / f"news_{cache_sym}_{time_from}_{time_to}_L{limit_per_month}.json"

        if use_cache and cache_path.is_file():
            try:
                batch = json.loads(cache_path.read_text(encoding="utf-8"))
                if not isinstance(batch, list):
                    batch = []
            except (json.JSONDecodeError, OSError):
                batch = []
        else:
            if max_api_calls is not None and api_calls >= max_api_calls:
                break
            try:
                batch = fetch_news_sentiment(
                    sym,
                    limit=limit_per_month,
                    time_from=time_from,
                    time_to=time_to,
                    sort="LATEST",
                    apikey=apikey,
                    use_cache=use_cache,
                )
                api_calls += 1
            except ValueError as exc:
                msg = str(exc).lower()
                if "rate limit" in msg or "requests per day" in msg:
                    break
                raise

        for art in batch:
            key = (art.get("url") or art.get("title") or "").strip()
            if not key or key in seen:
                continue
            seen.add(key)
            merged.append(art)

    for art in load_cached_news_articles(sym, years=years):
        key = (art.get("url") or art.get("title") or "").strip()
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(art)

    merged.sort(key=lambda a: (a.get("date") or "", a.get("title") or ""))
    return merged, api_calls
