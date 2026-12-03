"""Small, dependency-free statistics helpers."""
from __future__ import annotations

import math
import random
from typing import Sequence


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _mean(xs: Sequence[bool]) -> float:
    return sum(xs) / len(xs)


def bootstrap_diff(a: Sequence[bool], b: Sequence[bool], n_boot: int = 2000,
                   seed: int = 0) -> tuple[float, float, float]:
    """Difference in proportions (a - b) with a 95% bootstrap interval."""
    if not a or not b:
        return (float("nan"),) * 3
    rng = random.Random(seed)
    diff = _mean(a) - _mean(b)
    boots = []
    for _ in range(n_boot):
        sa = [a[rng.randrange(len(a))] for _ in range(len(a))]
        sb = [b[rng.randrange(len(b))] for _ in range(len(b))]
        boots.append(_mean(sa) - _mean(sb))
    boots.sort()
    return diff, boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot) - 1]


def permutation_p(a: Sequence[bool], b: Sequence[bool], n_perm: int = 5000,
                  seed: int = 0) -> float:
    """Two-sided permutation test for a difference in proportions."""
    if not a or not b:
        return float("nan")
    rng = random.Random(seed)
    observed = abs(_mean(a) - _mean(b))
    pool = list(a) + list(b)
    na = len(a)
    hits = 0
    for _ in range(n_perm):
        rng.shuffle(pool)
        if abs(_mean(pool[:na]) - _mean(pool[na:])) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (n_perm + 1)
