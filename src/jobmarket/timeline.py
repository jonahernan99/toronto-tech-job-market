"""Breaks in monthly direct postings, set against dated federal rule changes.

Employers who want to hire a temporary foreign worker through a Labour Market
Impact Assessment (LMIA) must first advertise the job on Job Bank, for four
weeks in the high-wage stream and eight in the low-wage stream. Some direct
postings are those ads, so rule changes to the Temporary Foreign Worker Program
and to the Express Entry points for job offers could move direct postings.

``data/policy_events.csv`` lists the changes checked, each with its date in
force (or of announcement, when it says so) and the Government of Canada page
it comes from. The tables put each break found by :mod:`jobmarket.breaks`
beside the rule changes of the three months before it. Lining up in time is
not proof: the data cannot tell which ads were placed for an LMIA, and other
things changed in the same months.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date
from importlib import resources

import duckdb

from jobmarket.analysis import Table
from jobmarket.breaks import STABILITY_SIZES, Break, find_breaks, is_stable

#: Rule changes this many months before a break month, or in it, are listed beside it.
LOOKBACK_MONTHS = 3


@dataclass(frozen=True)
class Event:
    number: int
    day: date
    program: str
    change: str
    source: str


def load_events() -> list[Event]:
    """The bundled rule changes, numbered in date order from 1."""
    text = resources.files("jobmarket").joinpath("data/policy_events.csv").read_text("utf-8")
    rows = sorted(csv.DictReader(io.StringIO(text)), key=lambda r: r["date"])
    for r in rows:
        if None in r:  # DictReader puts the fields after the last header here.
            raise ValueError(f"policy_events.csv: extra fields on {r['date']}; quote commas")
    return [
        Event(
            number=i,
            day=date.fromisoformat(r["date"]),
            program=r["program"],
            change=r["change"],
            source=r["source"],
        )
        for i, r in enumerate(rows, start=1)
    ]


#: (column, label, filter on ``postings``) for each monthly series examined.
SERIES = (
    ("tech", "Direct tech postings, Canada", "not is_external and is_tech"),
    (
        "toronto_tech",
        "Direct tech postings, Toronto Region",
        "not is_external and is_tech and is_toronto",
    ),
    ("other", "Direct postings, all other occupations", "not is_external and not is_tech"),
    (
        "teer_0_1",
        "Direct postings, TEER 0-1 (management, university)",
        "not is_external and substr(noc_code, 2, 1) in ('0', '1')",
    ),
    (
        "teer_2_3",
        "Direct postings, TEER 2-3 (college, apprenticeship)",
        "not is_external and substr(noc_code, 2, 1) in ('2', '3')",
    ),
    (
        "teer_4_5",
        "Direct postings, TEER 4-5 (high school, on-the-job training)",
        "not is_external and substr(noc_code, 2, 1) in ('4', '5')",
    ),
    ("job_board_tech", "Job board tech postings, Canada (for contrast)", "is_external and is_tech"),
)

#: Series drawn in the chart, with their fitted levels.
CHART_SERIES = ("tech", "toronto_tech", "other")


def monthly_series(con: duckdb.DuckDBPyConnection) -> tuple[list[date], dict[str, list[int]]]:
    """Distinct postings per monthly file for every series in ``SERIES``."""
    columns = ",\n    ".join(
        f"count(distinct posting_key) filter (where {condition}) as {name}"
        for name, _, condition in SERIES
    )
    relation = con.sql(
        f"select source_month,\n    {columns}\nfrom postings\ngroup by source_month\n"
        "order by source_month"
    )
    rows = relation.fetchall()
    months = [r[0] for r in rows]
    return months, {name: [r[i] for r in rows] for i, (name, _, _) in enumerate(SERIES, 1)}


def _month(day: date) -> str:
    return day.strftime("%b %Y")


def _months_between(earlier: date, later: date) -> int:
    return (later.year - earlier.year) * 12 + later.month - earlier.month


def events_before(month: date, events: list[Event]) -> list[Event]:
    """Rule changes dated in ``month`` or the ``LOOKBACK_MONTHS`` months before it."""
    return [e for e in events if 0 <= _months_between(e.day, month) <= LOOKBACK_MONTHS]


def fitted_levels(counts: list[int], breaks: list[Break]) -> list[float]:
    """The flat level of the stretch each month falls in."""
    edges = [0, *(b.index for b in breaks), len(counts)]
    levels: list[float] = []
    for start, end in zip(edges[:-1], edges[1:], strict=True):
        stretch = counts[start:end]
        levels += [round(sum(stretch) / len(stretch), 1)] * len(stretch)
    return levels


def timeline_tables(con: duckdb.DuckDBPyConnection) -> list[Table]:
    """The rule changes, the breaks beside them, and the monthly levels for the chart."""
    events = load_events()
    months, series = monthly_series(con)
    # A month without postings has no log; such a series is too thin for levels anyway.
    breaks = {
        name: find_breaks(counts) if min(counts) > 0 else [] for name, counts in series.items()
    }

    event_rows = [
        (e.number, e.day.isoformat(), e.program, e.change, f"[canada.ca]({e.source})")
        for e in events
    ]
    break_rows = []
    for name, label, _ in SERIES:
        for b in breaks[name]:
            low, high = _month(months[b.low]), _month(months[b.high])
            nearby = events_before(months[b.index], events)
            break_rows.append(
                (
                    label,
                    _month(months[b.index]),
                    low if low == high else f"{low} to {high}",
                    round(b.before),
                    round(b.after),
                    round(b.change_pct, 1),
                    "yes" if is_stable(series[name], b) else "no",
                    ", ".join(str(e.number) for e in nearby) or "none",
                )
            )
    level_columns = {name: fitted_levels(series[name], breaks[name]) for name in CHART_SERIES}
    level_rows = [
        (
            months[i].strftime("%Y-%m"),
            *(v for name in CHART_SERIES for v in (series[name][i], level_columns[name][i])),
        )
        for i in range(len(months))
    ]
    return [
        Table(
            name="10_policy_dates",
            title="Federal rule changes checked against direct postings",
            notes=(
                "Employers must advertise on Job Bank before applying for a Labour Market Impact "
                "Assessment (LMIA) to hire a temporary foreign worker, so these changes could "
                "move direct postings. Dates are when each change took effect, or when it was "
                "announced where the change says so."
            ),
            columns=("number", "date", "program", "change", "source"),
            rows=event_rows,
        ),
        Table(
            name="11_direct_breaks",
            title="When direct postings moved to a new level",
            notes=(
                "Breaks found by optimal segmentation of log monthly counts, with the number of "
                "breaks chosen by BIC and stretches of at least three months "
                "(src/jobmarket/breaks.py). Levels are average postings per month before and "
                "after. The likely range is a rough guide: months where the break fits nearly "
                "as well. Stable: a break within a month of it is found whatever the shortest "
                f"stretch allowed, from {STABILITY_SIZES[0]} to {STABILITY_SIZES[-1]} months. "
                f"Rule changes lists the numbers of the table above dated in the break "
                f"month or the {LOOKBACK_MONTHS} months before it. Lining up in time does not "
                "show cause: the data cannot tell which ads were placed for an LMIA."
            ),
            columns=(
                "series",
                "break_month",
                "likely_range",
                "per_month_before",
                "per_month_after",
                "change_pct",
                "stable",
                "rule_changes",
            ),
            rows=break_rows,
        ),
        Table(
            name="12_direct_levels",
            title="Direct postings per month and their fitted levels",
            notes=(
                "Distinct direct postings per monthly file, with the flat level of the stretch "
                "each month falls in."
            ),
            columns=(
                "month",
                *(c for name in CHART_SERIES for c in (name, f"{name}_level")),
            ),
            rows=level_rows,
        ),
    ]
