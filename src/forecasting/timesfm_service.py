"""TimesFM 2.5 inference wrapper."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class TimesFMService:
    """Lazy-load TimesFM and run point forecasts."""

    max_context: int = 1024
    max_horizon: int = 256
    _model: Any = None

    def _ensure_model(self) -> Any:
        if self._model is not None:
            return self._model
        from src.forecasting.deps import forecast_deps_error

        msg = forecast_deps_error()
        if msg:
            raise RuntimeError(msg)
        import torch
        import timesfm

        torch.set_float32_matmul_precision("high")
        model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(
            "google/timesfm-2.5-200m-pytorch"
        )
        model.compile(
            timesfm.ForecastConfig(
                max_context=self.max_context,
                max_horizon=self.max_horizon,
                normalize_inputs=True,
                use_continuous_quantile_head=True,
                force_flip_invariance=True,
                infer_is_positive=True,
                fix_quantile_crossing=True,
            )
        )
        self._model = model
        return model

    def forecast(
        self,
        context: list[float] | np.ndarray,
        horizon: int,
    ) -> list[float]:
        model = self._ensure_model()
        arr = np.asarray(context, dtype=np.float64)
        point, _ = model.forecast(horizon=horizon, inputs=[arr])
        return [float(x) for x in point[0][:horizon]]
