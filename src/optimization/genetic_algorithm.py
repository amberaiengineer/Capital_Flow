"""Simple genetic algorithm for long-only portfolio weights."""

from __future__ import annotations

import random
from dataclasses import dataclass

import pandas as pd

from src.optimization.constraints import PortfolioConstraints
from src.optimization.fitness import sharpe_ratio


@dataclass
class GeneticOptimizer:
    population_size: int = 40
    generations: int = 60
    mutation_rate: float = 0.15
    seed: int | None = 42

    def __post_init__(self) -> None:
        if self.seed is not None:
            random.seed(self.seed)


def optimize_weights(
    price_matrix: pd.DataFrame,
    *,
    constraints: PortfolioConstraints | None = None,
    optimizer: GeneticOptimizer | None = None,
) -> dict[str, float]:
    """
    Maximize Sharpe ratio over random weight vectors.
    ``price_matrix``: columns are tickers, index is dates.
    """
    if price_matrix.shape[1] < 1:
        raise ValueError("Need at least one ticker column")
    cons = constraints or PortfolioConstraints()
    opt = optimizer or GeneticOptimizer()
    tickers = list(price_matrix.columns)
    n = len(tickers)
    rets = price_matrix.pct_change().dropna()
    if rets.empty:
        equal = 1.0 / n
        return {t: equal for t in tickers}

    def fitness(w: list[float]) -> float:
        wn = cons.clip_and_normalize(w)
        port = (rets.values * wn).sum(axis=1)
        return sharpe_ratio(pd.Series(port, index=rets.index))

    def random_individual() -> list[float]:
        raw = [random.random() for _ in range(n)]
        return cons.clip_and_normalize(raw)

    population = [random_individual() for _ in range(opt.population_size)]
    best = max(population, key=fitness)

    for _ in range(opt.generations):
        scored = sorted(((fitness(ind), ind) for ind in population), reverse=True)
        elites = [ind for _, ind in scored[: max(2, opt.population_size // 5)]]
        next_gen = elites[:]
        while len(next_gen) < opt.population_size:
            a, b = random.sample(elites, 2)
            child = [(x + y) / 2 for x, y in zip(a, b)]
            if random.random() < opt.mutation_rate:
                i = random.randrange(n)
                child[i] = random.random()
            next_gen.append(cons.clip_and_normalize(child))
        population = next_gen
        gen_best = max(population, key=fitness)
        if fitness(gen_best) > fitness(best):
            best = gen_best

    wn = cons.clip_and_normalize(best)
    return {t: float(w) for t, w in zip(tickers, wn)}
