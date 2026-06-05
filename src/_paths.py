"""Paths relative to project root (parent of ``src/``)."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STORAGE_DIR = Path(__file__).resolve().parent / "storage"
DATA_DIR = STORAGE_DIR / "data"
SIMULATIONS_DIR = STORAGE_DIR / "simulations"
OUTPUT_DIR = STORAGE_DIR / "output"
NEWS_DIR = DATA_DIR / "news"
AV_CACHE_DIR = DATA_DIR / "cache" / "alpha_vantage"
DEFAULT_PANEL_CSV = DATA_DIR / "stock_panel.csv"
