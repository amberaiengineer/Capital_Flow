"""Dashboard payload caching (memory + fingerprinted disk)."""

from __future__ import annotations

import json
from typing import Any

from src._paths import DEFAULT_PANEL_CSV, NEWS_DIR, OUTPUT_DIR, SIMULATIONS_DIR
from src.constants import DEFAULT_TICKERS

SUMMARY_PATH = OUTPUT_DIR / "pipeline_summary.json"
REPORT_PATH = OUTPUT_DIR / "investment_report.md"
TIMESFM_CSV = SIMULATIONS_DIR / "timesfm_baseline.csv"
NEXUS_NO_CTX_CSV = SIMULATIONS_DIR / "forecast_simulation_no_context.csv"
NEXUS_WITH_CTX_CSV = SIMULATIONS_DIR / "aapl_forecast_with_context.csv"
DISK_CACHE_PATH = OUTPUT_DIR / "dashboard_cache.json"
DISK_CACHE_FP_PATH = OUTPUT_DIR / "dashboard_cache.fp"
DASHBOARD_SCHEMA_VERSION = 4

_SOURCE_PATHS = (
    SUMMARY_PATH,
    REPORT_PATH,
    DEFAULT_PANEL_CSV,
    TIMESFM_CSV,
    NEXUS_NO_CTX_CSV,
    NEXUS_WITH_CTX_CSV,
)

_memory_cache: dict[str, Any] | None = None
_memory_fingerprint: tuple[float, ...] | None = None


def invalidate_dashboard_cache() -> None:
    global _memory_cache, _memory_fingerprint
    _memory_cache = None
    _memory_fingerprint = None
    for path in (DISK_CACHE_PATH, DISK_CACHE_FP_PATH):
        if path.is_file():
            path.unlink()


def source_fingerprint() -> tuple[float, ...]:
    base = tuple(path.stat().st_mtime if path.is_file() else 0.0 for path in _SOURCE_PATHS)
    news = tuple(
        (NEWS_DIR / ticker / "monthly_sentiment_2y.csv").stat().st_mtime
        if (NEWS_DIR / ticker / "monthly_sentiment_2y.csv").is_file()
        else 0.0
        for ticker in DEFAULT_TICKERS
    )
    return (float(DASHBOARD_SCHEMA_VERSION), *base, *news)


def load_disk_cache(fingerprint: tuple[float, ...]) -> dict[str, Any] | None:
    if not DISK_CACHE_PATH.is_file() or not DISK_CACHE_FP_PATH.is_file():
        return None
    try:
        saved_fp = tuple(float(x) for x in DISK_CACHE_FP_PATH.read_text(encoding="utf-8").split(","))
        if saved_fp != fingerprint:
            return None
        return json.loads(DISK_CACHE_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def write_disk_cache(payload: dict[str, Any], fingerprint: tuple[float, ...]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DISK_CACHE_PATH.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    DISK_CACHE_FP_PATH.write_text(",".join(str(v) for v in fingerprint), encoding="utf-8")


def get_cached_payload(fingerprint: tuple[float, ...]) -> dict[str, Any] | None:
    global _memory_cache, _memory_fingerprint
    if _memory_cache is not None and _memory_fingerprint == fingerprint:
        return _memory_cache
    disk = load_disk_cache(fingerprint)
    if disk is not None:
        _memory_cache = disk
        _memory_fingerprint = fingerprint
        return disk
    return None


def store_payload(payload: dict[str, Any], fingerprint: tuple[float, ...]) -> dict[str, Any]:
    global _memory_cache, _memory_fingerprint
    _memory_cache = payload
    _memory_fingerprint = fingerprint
    write_disk_cache(payload, fingerprint)
    return payload
