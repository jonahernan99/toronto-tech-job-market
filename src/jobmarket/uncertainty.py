"""Bootstrap intervals for salary gaps between Toronto and other places.

The report compares medians of direct employer postings, and some of those
groups hold fewer than 100 salaries. These tables show how far each gap could
move with another sample of the same size: both groups are resampled with
replacement, the difference of medians is taken each time, and the middle 95%
of those differences is the interval.

The method treats postings as independent. The data has no employer name, so
several ads from one employer cannot be grouped; where that happens the true
uncertainty is larger than the interval shown.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from statistics import median

import duckdb

from jobmarket.analysis import Table

RESAMPLES = 4000
SEED = 2021
#: Groups smaller than this get no interval: resampling a handful of salaries says little.
MIN_SALARIES = 10

#: One salary per direct posting and region, as in the report's direct-salary tables.
DIRECT_SALARIES_SQL = """
select occupation_family, economic_region, is_toronto, posting_key, annual_salary
from postings
where is_tech and salary_is_plausible and not is_external
qualify row_number() over (
    partition by posting_key, {partition} order by posting_id
) = 1
order by posting_key, economic_region
"""

#: The regions of the tech hubs table: the eight with the most distinct tech postings.
HUBS_SQL = """
select economic_region
from postings
where is_tech and economic_region is not null
group by economic_region
order by count(distinct posting_key) desc, economic_region
limit 8
"""


def _quantile(ordered: Sequence[float], q: float) -> float:
    """Quantile of sorted values, interpolating between neighbours."""
    position = q * (len(ordered) - 1)
    below = int(position)
    above = min(below + 1, len(ordered) - 1)
    return ordered[below] + (ordered[above] - ordered[below]) * (position - below)


def median_gap_interval(
    first: Sequence[float],
    second: Sequence[float],
    *,
    resamples: int = RESAMPLES,
    seed: int = SEED,
    level: float = 0.95,
) -> tuple[float, float]:
    """Percentile bootstrap interval for ``median(first) - median(second)``."""
    if not first or not second:
        raise ValueError("Both groups need at least one value")
    rng = random.Random(seed)
    gaps = sorted(
        median(rng.choices(first, k=len(first))) - median(rng.choices(second, k=len(second)))
        for _ in range(resamples)
    )
    tail = (1 - level) / 2
    return _quantile(gaps, tail), _quantile(gaps, 1 - tail)


def _hundreds(value: float) -> int:
    return int(round(value, -2))


def _gap_row(name: str, first: list[float], second: list[float]) -> tuple:
    """Name, both counts, the gap and its interval, with a plain-words reading."""
    if min(len(first), len(second)) < MIN_SALARIES:
        return (name, len(first), len(second), None, None, None, "too few salaries")
    low, high = median_gap_interval(first, second)
    reading = "higher" if low > 0 else "lower" if high < 0 else "not distinguishable"
    gap = median(first) - median(second)
    return (
        name,
        len(first),
        len(second),
        _hundreds(gap),
        _hundreds(low),
        _hundreds(high),
        reading,
    )


def family_gaps(con: duckdb.DuckDBPyConnection) -> Table:
    """Toronto's median minus the rest of Canada's, by occupation family."""
    groups: dict[str, tuple[list[float], list[float]]] = {}
    rows = con.sql(DIRECT_SALARIES_SQL.format(partition="is_toronto")).fetchall()
    for family, _, is_toronto, _, salary in rows:
        toronto, rest = groups.setdefault(family, ([], []))
        (toronto if is_toronto else rest).append(salary)
    ordered = sorted(groups.items(), key=lambda item: (-len(item[1][0]), item[0]))
    return Table(
        name="21_direct_family_gaps",
        title="Direct salary gap by family, Toronto minus the rest of Canada (CAD)",
        notes=(
            "Difference between the two medians of the direct employer salary table, with a "
            f"95% bootstrap interval ({RESAMPLES:,} resamples of both groups). An interval "
            "that includes zero means these postings cannot tell which place pays more. "
            "Postings are treated as independent, so the real uncertainty is larger where one "
            "employer posted several ads. Rounded to the nearest $100."
        ),
        columns=(
            "family",
            "toronto_salaries",
            "rest_salaries",
            "gap",
            "interval_low",
            "interval_high",
            "toronto_is",
        ),
        rows=[_gap_row(family, *pair) for family, pair in ordered],
    )


def hub_gaps(con: duckdb.DuckDBPyConnection) -> Table:
    """Each other tech hub's direct median minus Toronto's."""
    salaries: dict[str, list[float]] = {}
    rows = con.sql(DIRECT_SALARIES_SQL.format(partition="economic_region")).fetchall()
    for _, region, _, _, salary in rows:
        salaries.setdefault(region, []).append(salary)
    toronto = salaries.get("Toronto Region", [])
    hubs = [region for (region,) in con.sql(HUBS_SQL).fetchall() if region != "Toronto Region"]
    return Table(
        name="22_direct_hub_gaps",
        title="Direct salary gap by tech hub, each region minus Toronto (CAD)",
        notes=(
            "Same method as the table above, for the regions of the tech hubs table. Families "
            "are pooled, so a gap also reflects a different mix of occupations. Salaries are "
            "not adjusted for the cost of living."
        ),
        columns=(
            "region",
            "region_salaries",
            "toronto_salaries",
            "gap",
            "interval_low",
            "interval_high",
            "region_is",
        ),
        rows=[_gap_row(region, salaries.get(region, []), toronto) for region in hubs],
    )


def gap_tables(con: duckdb.DuckDBPyConnection) -> list[Table]:
    """The salary gap tables of the report."""
    return [family_gaps(con), hub_gaps(con)]
