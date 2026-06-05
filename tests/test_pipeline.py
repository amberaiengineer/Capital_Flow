"""Pipeline orchestration tests."""

from __future__ import annotations

import pandas as pd
import pytest

from src.exceptions import PipelineValidationError
from src.orchestrator.pipeline import PipelineConfig, run_pipeline


def test_pipeline_aborts_on_invalid_panel(tmp_path) -> None:
    thin = pd.DataFrame(
        {
            "ticker": ["AAPL"] * 5,
            "date": pd.bdate_range("2024-01-01", periods=5),
            "close": [100.0] * 5,
        }
    )
    panel_path = tmp_path / "panel.csv"
    thin.to_csv(panel_path, index=False)

    with pytest.raises(PipelineValidationError):
        run_pipeline(
            PipelineConfig(
                tickers=("AAPL",),
                panel_path=panel_path,
                write_report=False,
            )
        )
