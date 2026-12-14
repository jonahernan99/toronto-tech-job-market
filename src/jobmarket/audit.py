"""Audit of occupation codes: does a "tech" posting's title describe a tech job?

The analysis counts a posting as tech when its NOC code is one of the tech
occupations (``jobmarket.occupations``). For job board postings that code is
assigned by Job Bank, not by the employer, and some titles show it going
wrong: "talent acquisition specialist" and "payroll specialist" coded as
information systems specialists, "mobile security guard" as a software
developer.

To measure how often, a random sample of Toronto Region tech postings is
labelled by hand from the title the employer wrote. Only job board postings
keep that title, so the audit covers them; direct postings show Job Bank's
standard title, which always matches the code. The sample is the first ``n``
postings ordered by a hash of their key, so it is the same on every rebuild
of the same months, and anyone can draw it again.

Labels:

- ``tech``: the title describes work in one of the tech occupations;
- ``not_tech``: it describes another occupation, with ``reason``
  ``ai_training_gig`` for remote ads recruiting experts to rate or write
  training data for AI models ("pharmacology specialist - fully remote |
  upto $120 hr"), and ``other_occupation`` otherwise;
- ``unclear``: the title alone does not tell ("specialist", "consultant").

Shares come with Wilson score intervals, which stay inside 0 to 1 and behave
well for small counts.

The labels also check the title specialty rules (``jobmarket.specialties``):
how many hand-labelled AI training gigs the gig rule finds, and how often a
title that names a tech specialty, or none, is a tech job. The rules were
written after this sample was labelled, with its titles in view, so their
agreement here is an optimistic estimate.
"""

from __future__ import annotations

import csv
import math
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import duckdb

from jobmarket.specialties import AI_TRAINING_GIG, NO_SPECIALTY, classify

LABELS = ("tech", "not_tech", "unclear")
REASONS = ("ai_training_gig", "other_occupation")
SAMPLE_COLUMNS = (
    "posting_key",
    "source_month",
    "noc_code",
    "occupation_family",
    "title",
    "label",
    "reason",
)
#: Changing the salt draws a different sample.
SALT = "title-audit"

SAMPLE_SQL = """
with toronto as (
    select *
    from postings
    where is_tech and is_toronto and original_title is not null
    qualify row_number() over (partition by posting_key order by posting_id) = 1
)
select
    posting_key,
    strftime(source_month, '%Y-%m') as source_month,
    noc_code,
    occupation_family,
    original_title as title
from toronto
order by md5(posting_key || ?), posting_key
limit ?
"""


@dataclass(frozen=True)
class Labelled:
    posting_key: str
    noc_code: str
    family: str
    title: str
    label: str
    reason: str


def draw_sample(con: duckdb.DuckDBPyConnection, n: int, *, salt: str = SALT) -> list[dict]:
    """``n`` titled Toronto Region tech postings, one row per posting, in hash order."""
    if n < 1:
        raise ValueError("n must be at least 1")
    cursor = con.execute(SAMPLE_SQL, [salt, n])
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]


def write_sample(rows: Iterable[dict], path: str | Path) -> int:
    """Write the sample with empty ``label`` and ``reason`` columns to fill in."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SAMPLE_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "label": "", "reason": ""})
            count += 1
    return count


def read_labels(path: str | Path) -> list[Labelled]:
    """Read a labelled sample, rejecting missing or unknown labels."""
    with Path(path).open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    labelled = []
    for line, row in enumerate(rows, start=2):
        label, reason = row["label"].strip(), row["reason"].strip()
        if label not in LABELS:
            raise ValueError(f"{path}:{line}: label must be one of {', '.join(LABELS)}")
        if (label == "not_tech") != (reason in REASONS):
            raise ValueError(
                f"{path}:{line}: not_tech needs a reason ({', '.join(REASONS)}), other labels none"
            )
        labelled.append(
            Labelled(
                row["posting_key"],
                row["noc_code"],
                row["occupation_family"],
                row["title"],
                label,
                reason,
            )
        )
    return labelled


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a proportion."""
    if total == 0:
        return (0.0, 1.0)
    p = successes / total
    centre = p + z * z / (2 * total)
    spread = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    denominator = 1 + z * z / total
    # With no or all successes the bound is exactly 0 or 1; computed, rounding moves it a hair.
    low = 0.0 if successes == 0 else (centre - spread) / denominator
    high = 1.0 if successes == total else (centre + spread) / denominator
    return (low, high)


def _share(rows: Sequence[Labelled]) -> dict:
    counts = Counter(row.label for row in rows)
    total = len(rows)
    low, high = wilson(counts["not_tech"], total)
    return {
        "postings": total,
        "tech": counts["tech"],
        "not_tech": counts["not_tech"],
        "unclear": counts["unclear"],
        "not_tech_share": round(counts["not_tech"] / total, 4) if total else None,
        "not_tech_interval": [round(low, 4), round(high, 4)],
    }


def summarize(rows: Sequence[Labelled]) -> dict:
    """Share of sampled postings that are not tech jobs, overall, by family and by NOC code."""
    if not rows:
        raise ValueError("No labelled postings")

    def grouped(key) -> dict:
        groups: dict[str, list[Labelled]] = {}
        for row in rows:
            groups.setdefault(key(row), []).append(row)
        ordered = sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))
        return {name: _share(members) for name, members in ordered}

    reasons = Counter(row.reason for row in rows if row.label == "not_tech")
    return {
        "overall": _share(rows),
        "reasons": {reason: reasons[reason] for reason in REASONS},
        "by_family": grouped(lambda row: row.family),
        "by_noc": grouped(lambda row: row.noc_code),
        "title_rules": title_rules(rows),
    }


#: How ``title_rules`` groups the specialties ``classify`` gives.
RULE_GROUPS = ("Tech specialty named", NO_SPECIALTY, AI_TRAINING_GIG)


def _rule_group(title: str) -> str:
    specialty = classify(title)
    return specialty if specialty in (NO_SPECIALTY, AI_TRAINING_GIG) else RULE_GROUPS[0]


def title_rules(rows: Sequence[Labelled]) -> dict:
    """Agreement of the title specialty rules with the hand labels."""
    flagged = {row.posting_key for row in rows if classify(row.title) == AI_TRAINING_GIG}
    labelled = {row.posting_key for row in rows if row.reason == "ai_training_gig"}
    by_group = {
        group: _share([row for row in rows if _rule_group(row.title) == group])
        for group in RULE_GROUPS
    }
    return {
        "ai_training_gig": {
            "labelled": len(labelled),
            "flagged": len(flagged),
            "both": len(flagged & labelled),
            "missed": [row.title for row in rows if row.posting_key in labelled - flagged],
            "flagged_not_labelled": [
                row.title for row in rows if row.posting_key in flagged - labelled
            ],
        },
        "by_rule": {group: share for group, share in by_group.items() if share["postings"]},
    }


#: The code where the audit finds most errors, shown on its own in the report.
WORST_CODE = "21222"

POPULATION_SQL = """
with toronto as (
    select *
    from postings
    where is_tech and is_toronto and original_title is not null
    qualify row_number() over (partition by posting_key order by posting_id) = 1
)
select occupation_family, noc_code = ? as is_worst, count(*)
from toronto
group by all
"""

SALARY_SQL = """
with toronto as (
    select *
    from postings
    where is_tech and is_toronto and original_title is not null
    qualify row_number() over (partition by posting_key order by posting_id) = 1
),
labelled as (
    select t.*, a.label, a.reason
    from toronto as t
    join title_audit as a using (posting_key)
),
grouped as (
    select 'All sampled' as sample, 1 as sample_order, * from labelled
    union all
    select 'IT & systems', 2, * from labelled where occupation_family = 'IT & systems'
),
kinds as (
    select sample, sample_order, label, 'all' as kind, annual_salary, salary_is_plausible
    from grouped
    union all
    select sample, sample_order, label, reason, annual_salary, salary_is_plausible
    from grouped
    where label = 'not_tech'
)
select
    sample,
    case
        when kind = 'all' then label
        else label || ': ' || replace(kind, '_', ' ')
    end as label,
    count(*) as postings,
    count(*) filter (where salary_is_plausible) as with_salary,
    round(median(annual_salary) filter (where salary_is_plausible), -2) as median_salary
from kinds
group by sample, sample_order, label, kind
order by sample_order, label, kind
"""


def report_tables(con: duckdb.DuckDBPyConnection, rows: Sequence[Labelled]) -> list:
    """The audit as two report tables: shares with population estimates, and salaries."""
    from jobmarket.analysis import Table

    population: Counter[str] = Counter()
    for family, is_worst, count in con.execute(POPULATION_SQL, [WORST_CODE]).fetchall():
        population["All tech codes"] += count
        population[family] += count
        population[f"NOC {WORST_CODE}" if is_worst else "Other codes"] += count

    groups: dict[str, list[Labelled]] = {"All tech codes": list(rows)}
    for family in sorted({r.family for r in rows}, key=lambda f: -sum(r.family == f for r in rows)):
        groups[family] = [r for r in rows if r.family == family]
    groups[f"NOC {WORST_CODE}"] = [r for r in rows if r.noc_code == WORST_CODE]
    groups["Other codes"] = [r for r in rows if r.noc_code != WORST_CODE]

    share_rows = []
    for name, members in groups.items():
        share = _share(members)
        low, high = share["not_tech_interval"]
        size = population[name]
        share_rows.append(
            (
                name,
                size,
                share["postings"],
                share["not_tech"],
                share["unclear"],
                round(100 * share["not_tech_share"], 1) if members else None,
                round(100 * low, 1),
                round(100 * high, 1),
                round(size * low),
                round(size * high),
            )
        )
    shares = Table(
        name="17_title_audit",
        title="Title audit: sampled Toronto job board tech postings that are not tech jobs",
        notes=(
            "A hash-ordered random sample of Toronto Region tech postings with an employer "
            "title, labelled by hand (audit/README.md). Not tech: another occupation or an AI "
            "training gig. Unclear titles count as postings but not as errors, so the share is "
            "a lower bound. Intervals are 95% Wilson intervals; the estimated range applies "
            "them to all job board postings of the group, one row per posting."
        ),
        columns=(
            "group",
            "job_board_postings",
            "sampled",
            "not_tech",
            "unclear",
            "not_tech_pct",
            "interval_low_pct",
            "interval_high_pct",
            "estimated_not_tech_low",
            "estimated_not_tech_high",
        ),
        rows=share_rows,
    )

    con.execute(
        "create or replace temp table title_audit "
        "(posting_key varchar, label varchar, reason varchar)"
    )
    con.executemany(
        "insert into title_audit values (?, ?, ?)",
        [(r.posting_key, r.label, r.reason) for r in rows],
    )
    relation = con.sql(SALARY_SQL)
    salaries = Table(
        name="18_title_audit_salaries",
        title="Title audit: median salary of the sampled postings by label (CAD)",
        notes=(
            "Plausible salaries of the sampled postings, as annual figures; hourly rates are "
            "annualized at the stated hours or 40 a week, which overstates part-time gigs. "
            "Medians rounded to the nearest $100."
        ),
        columns=tuple(relation.columns),
        rows=relation.fetchall(),
    )
    return [shares, salaries]
