"""Panel validation tests."""

from __future__ import annotations

import pandas as pd

from src.data.validation import validate_panel


def test_validate_panel_ok_for_sufficient_history() -> None:
    dates = pd.bdate_range("2020-01-01", periods=150)
    df = pd.DataFrame(
        {
            "ticker": ["AAPL"] * len(dates),
            "date": dates,
            "close": [100.0 + i for i in range(len(dates))],
        }
    )
    report = validate_panel(df)
    assert report.ok
    assert report.n_tickers == 1
    assert not report.warnings


def test_validate_panel_fails_on_missing_columns() -> None:
    report = validate_panel(pd.DataFrame({"ticker": ["AAPL"], "date": ["2024-01-01"]}))
    assert not report.ok
    assert any("Missing columns" in w for w in report.warnings)


def test_validate_panel_warns_on_thin_history() -> None:
    df = pd.DataFrame(
        {
            "ticker": ["AAPL"] * 10,
            "date": [f"2024-01-{i + 1:02d}" for i in range(10)],
            "close": [100.0] * 10,
        }
    )
    report = validate_panel(df, min_rows_per_ticker=120)
    assert not report.ok
    assert any("only 10 rows" in w for w in report.warnings)
