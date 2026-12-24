"""Months where a monthly series of posting counts moves to a new level.

The history report shows direct employer postings falling in steps rather than
sliding down. This module finds those steps objectively, so the months are not
picked by eye from a chart.

Method: the series is modelled as a few flat stretches. Counts are taken on a
log scale, so halving from 800 to 400 is the same size of step as halving from
80 to 40. For every number of breaks up to ``MAX_BREAKS`` the split with the
smallest squared error is found exactly, by dynamic programming over all
possible break months. The number of breaks is then chosen with the Bayesian
information criterion, which charges each extra break for the parameters it
adds, so a step has to explain a real share of the variation to be kept.

Each break also gets a likely range: the months where the same break, with the
others held in place, fits almost as well (log-likelihood within
``RANGE_LOGLIK`` of the best). It is a rough guide, not a confidence interval.

The shortest stretch allowed changes the answer when steps come close
together, so a break is called stable when the search finds a break within a
month of it for every shortest stretch in ``STABILITY_SIZES``.

Months are counted as flat stretches; slow trends inside a stretch, seasonal
patterns and changes in how Job Bank collects postings are not modelled. A
break says when a series changed level, not why.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

#: A ceiling high enough that, on four years of months, BIC and not the ceiling decides.
MAX_BREAKS = 6
#: Shortest flat stretch, in months, so one odd month cannot form its own level.
MIN_SIZE = 3
#: Shortest stretches tried when checking that a break does not depend on ``MIN_SIZE``.
STABILITY_SIZES = (3, 4, 5, 6)
#: Width of the likely range, in log-likelihood units.
RANGE_LOGLIK = 2.0


@dataclass(frozen=True)
class Break:
    """The series is at one level up to ``index - 1`` and at another from ``index``."""

    index: int
    low: int
    high: int
    before: float
    after: float

    @property
    def change_pct(self) -> float:
        return 100.0 * (self.after / self.before - 1.0)


class _Costs:
    """Squared error of fitting one mean to ``values[start:end]``, in constant time."""

    def __init__(self, values: Sequence[float]) -> None:
        self.sums = [0.0]
        self.squares = [0.0]
        for value in values:
            self.sums.append(self.sums[-1] + value)
            self.squares.append(self.squares[-1] + value * value)

    def __call__(self, start: int, end: int) -> float:
        total = self.sums[end] - self.sums[start]
        squares = self.squares[end] - self.squares[start]
        return max(squares - total * total / (end - start), 0.0)


def optimal_breaks(values: Sequence[float], breaks: int, min_size: int = MIN_SIZE) -> list[int]:
    """Break positions that split ``values`` into ``breaks + 1`` stretches with least error."""
    n = len(values)
    if (breaks + 1) * min_size > n:
        raise ValueError(f"{n} values cannot hold {breaks + 1} stretches of {min_size}")
    cost = _Costs(values)
    # best[k][end]: least error for values[:end] in k + 1 stretches; start[k][end]: last start.
    best = [[math.inf] * (n + 1) for _ in range(breaks + 1)]
    start = [[0] * (n + 1) for _ in range(breaks + 1)]
    for end in range(min_size, n + 1):
        best[0][end] = cost(0, end)
    for k in range(1, breaks + 1):
        for end in range((k + 1) * min_size, n + 1):
            for split in range(k * min_size, end - min_size + 1):
                error = best[k - 1][split] + cost(split, end)
                if error < best[k][end]:
                    best[k][end], start[k][end] = error, split
    positions, end = [], n
    for k in range(breaks, 0, -1):
        end = start[k][end]
        positions.append(end)
    return sorted(positions)


def _error(values: Sequence[float], positions: Sequence[int]) -> float:
    cost = _Costs(values)
    edges = [0, *positions, len(values)]
    return sum(cost(a, b) for a, b in zip(edges[:-1], edges[1:], strict=True))


def _log_likelihood(error: float, n: int) -> float:
    """Gaussian log-likelihood, up to a constant, with the variance estimated from the fit."""
    return -0.5 * n * math.log(max(error, 1e-12) / n)


def bic(values: Sequence[float], positions: Sequence[int]) -> float:
    """Each stretch has a mean and each break a position, plus one shared variance."""
    n = len(values)
    parameters = 2 * len(positions) + 2
    return -2 * _log_likelihood(_error(values, positions), n) + parameters * math.log(n)


def find_breaks(
    counts: Sequence[float], max_breaks: int = MAX_BREAKS, min_size: int = MIN_SIZE
) -> list[Break]:
    """The level changes in a series of positive counts, chosen by BIC on the log scale."""
    if any(count <= 0 for count in counts):
        raise ValueError("counts must be positive to be taken on a log scale")
    values = [math.log(count) for count in counts]
    n = len(values)
    candidates = [
        optimal_breaks(values, k, min_size)
        for k in range(max_breaks + 1)
        if (k + 1) * min_size <= n
    ]
    positions = min(candidates, key=lambda found: bic(values, found))
    edges = [0, *positions, n]
    found = []
    for i, position in enumerate(positions):
        before = counts[edges[i] : position]
        after = counts[position : edges[i + 2]]
        low, high = _likely_range(values, positions, i, min_size)
        found.append(
            Break(
                index=position,
                low=low,
                high=high,
                before=sum(before) / len(before),
                after=sum(after) / len(after),
            )
        )
    return found


def _likely_range(
    values: Sequence[float], positions: Sequence[int], i: int, min_size: int
) -> tuple[int, int]:
    """First and last position for break ``i`` that fit nearly as well as the best one."""
    n = len(values)
    best = _log_likelihood(_error(values, positions), n)
    first = (positions[i - 1] if i else 0) + min_size
    last = (positions[i + 1] if i + 1 < len(positions) else n) - min_size
    close = [
        position
        for position in range(first, last + 1)
        if best
        - _log_likelihood(_error(values, [*positions[:i], position, *positions[i + 1 :]]), n)
        <= RANGE_LOGLIK
    ]
    return min(close), max(close)


def is_stable(
    counts: Sequence[float], found: Break, sizes: Sequence[int] = STABILITY_SIZES
) -> bool:
    """Whether every shortest stretch in ``sizes`` finds a break within a month of ``found``."""
    return all(
        any(abs(other.index - found.index) <= 1 for other in find_breaks(counts, min_size=size))
        for size in sizes
        if size * 2 <= len(counts)
    )
