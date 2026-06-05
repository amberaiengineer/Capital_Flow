"""Panel validation checks."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class ValidationReport:
    ok: bool
    n_rows: int
    n_tickers: int
    warnings: list[str] = field(default_factory=list)


def validate_panel(df: pd.DataFrame, *, min_rows_per_ticker: int = 120) -> ValidationReport:
    warnings: list[str] = []
    required = {"ticker", "date", "close"}
    missing = required - set(df.columns)
    if missing:
        return ValidationReport(False, len(df), 0, [f"Missing columns: {sorted(missing)}"])

    n_tickers = df["ticker"].nunique()
    for t, g in df.groupby("ticker"):
        if len(g) < min_rows_per_ticker:
            warnings.append(f"{t}: only {len(g)} rows (min {min_rows_per_ticker})")
        if g["close"].isna().any():
            warnings.append(f"{t}: missing close values")

    ok = not any("only" in w for w in warnings)
    return ValidationReport(ok=ok, n_rows=len(df), n_tickers=n_tickers, warnings=warnings)
