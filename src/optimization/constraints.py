"""Portfolio constraints for the genetic optimizer."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PortfolioConstraints:
    min_weight: float = 0.0
    max_weight: float = 1.0
    max_single_name: float = 0.4
    min_names: int = 1

    def clip_and_normalize(self, weights: list[float]) -> list[float]:
        w = [max(self.min_weight, min(self.max_weight, x)) for x in weights]
        total = sum(w) or 1.0
        w = [x / total for x in w]
        capped = [min(x, self.max_single_name) for x in w]
        total = sum(capped) or 1.0
        return [x / total for x in capped]
