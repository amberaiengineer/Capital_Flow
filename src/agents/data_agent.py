"""DataAgent — ingest, validate, and engineer features."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.data.feature_engineering import build_feature_frame
from src.data.ingestion import filter_tickers, load_panel
from src.data.validation import ValidationReport, validate_panel


@dataclass
class DataAgentOutput:
    panel: pd.DataFrame
    features: dict[str, pd.DataFrame]
    validation: ValidationReport


class DataAgent:
    def run(
        self,
        tickers: list[str],
        *,
        panel_path: Path | str | None = None,
    ) -> DataAgentOutput:
        panel = load_panel(panel_path)
        panel = filter_tickers(panel, tickers)
        report = validate_panel(panel)
        features: dict[str, pd.DataFrame] = {}
        for t in sorted(panel["ticker"].unique()):
            sub = panel.loc[panel["ticker"] == t].copy()
            features[t] = build_feature_frame(sub)
        return DataAgentOutput(panel=panel, features=features, validation=report)
