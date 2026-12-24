"""Breaks in direct postings beside dated rule changes, on synthetic months."""

from datetime import date

import pytest
from conftest import row, write_month

from jobmarket.breaks import Break
from jobmarket.database import build_database
from jobmarket.timeline import (
    LOOKBACK_MONTHS,
    events_before,
    fitted_levels,
    load_events,
    timeline_tables,
)

MONTHS = [f"2024-{m:02d}" for m in range(1, 13)] + [f"2025-{m:02d}" for m in range(1, 5)]


def postings(month):
    """Six direct tech ads a month until August 2024, three from September; the rest flat."""
    tech = 6 if month < "2024-09" else 3
    rows = [row(f"{month}-t{i}", title=f"developer {i}") for i in range(tech)]
    rows += [row(f"{month}-s{i}", noc="64100", title=f"clerk {i}") for i in range(4)]
    rows += [row(f"{month}-e{i}", noc="72310", title=f"electrician {i}") for i in range(2)]
    rows += [row(f"{month}-m{i}", noc="00012", title=f"manager {i}") for i in range(2)]
    rows += [
        row(f"{month}-b{i}", external="1", title=f"board {i}", original_title=f"Dev {i}")
        for i in range(2)
    ]
    return rows


@pytest.fixture(scope="module")
def tables(tmp_path_factory):
    folder = tmp_path_factory.mktemp("raw")
    files = [write_month(folder / f"{m}.csv", postings(m)) for m in MONTHS]
    con = build_database(files)
    return {
        t.name: [dict(zip(t.columns, values, strict=True)) for values in t.rows]
        for t in timeline_tables(con)
    }


def test_events_are_numbered_in_date_order_with_official_sources():
    events = load_events()
    assert [e.number for e in events] == list(range(1, len(events) + 1))
    assert [e.day for e in events] == sorted(e.day for e in events)
    assert all(
        e.source.startswith(("https://www.canada.ca/", "https://search.open.canada.ca/"))
        for e in events
    )
    assert {e.program for e in events} == {"Temporary Foreign Worker Program", "Express Entry"}
    # A comma inside an unquoted URL would cut it short.
    assert "https://search.open.canada.ca/qpnotes/record/cic,IRCC-2025-QP-00004" in {
        e.source for e in events
    }


def test_an_unquoted_comma_is_an_error(monkeypatch):
    from jobmarket import timeline

    class Files:
        def joinpath(self, _):
            return self

        def read_text(self, _):
            return "date,program,change,source\n2025-01-01,X,a change,https://a.ca/x,y\n"

    monkeypatch.setattr(timeline.resources, "files", lambda _: Files())
    with pytest.raises(ValueError, match="quote commas"):
        load_events()


def test_rule_changes_count_from_the_lookback_window_up_to_the_break_month():
    events = load_events()
    numbers = [e.number for e in events_before(date(2024, 12, 1), events)]
    assert [e.day.isoformat() for e in events if e.number in numbers] == [
        "2024-09-03",
        "2024-09-26",
        "2024-11-08",
        "2024-12-23",
    ]
    assert LOOKBACK_MONTHS == 3
    assert events_before(date(2024, 5, 1), events) == []


def test_fitted_levels_are_the_mean_of_each_stretch():
    breaks = [Break(index=2, low=2, high=2, before=5, after=2)]
    assert fitted_levels([4, 6, 2, 2, 2], breaks) == [5.0, 5.0, 2.0, 2.0, 2.0]
    assert fitted_levels([1, 2, 3], []) == [2.0, 2.0, 2.0]


def test_the_policy_table_links_every_source(tables):
    rows = tables["10_policy_dates"]
    assert len(rows) == len(load_events())
    assert all(r["source"].startswith("[canada.ca](https://") for r in rows)


def test_only_the_series_that_stepped_has_a_break(tables):
    rows = tables["11_direct_breaks"]
    assert {r["series"] for r in rows} == {
        "Direct tech postings, Canada",
        "Direct tech postings, Toronto Region",
        "Direct postings, TEER 0-1 (management, university)",
    }
    tech = next(r for r in rows if r["series"] == "Direct tech postings, Canada")
    assert tech["break_month"] == tech["likely_range"] == "Sep 2024"
    assert (tech["per_month_before"], tech["per_month_after"]) == (6, 3)
    assert tech["change_pct"] == -50.0
    assert tech["stable"] == "yes"
    # Both September 2024 changes fall inside the window.
    assert tech["rule_changes"] == "1, 2"


def test_the_levels_table_has_one_row_per_month_with_counts_and_levels(tables):
    rows = tables["12_direct_levels"]
    assert [r["month"] for r in rows] == MONTHS
    assert rows[0]["tech"] == 6 and rows[0]["tech_level"] == 6
    assert rows[-1]["tech"] == 3 and rows[-1]["tech_level"] == 3
    assert {r["other_level"] for r in rows} == {8}
