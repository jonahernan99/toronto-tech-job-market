"""Multi-year queries, on synthetic files whose answers are known."""

import pytest
from conftest import row, write_month

from jobmarket.analysis import HISTORY_VIEW, load_queries, run_history
from jobmarket.cli import EXIT_ERROR, EXIT_OK, main
from jobmarket.database import build_database

MONTHS = [f"{year}-{month:02d}" for year in (2024, 2025, 2026) for month in range(1, 13)]


def direct(month, number, **kwargs):
    return row(f"{month}-d{number}", title=f"direct {number}", **kwargs)


def board(month, number, **kwargs):
    kwargs = {"original_title": f"Developer {number}", **kwargs}
    return row(f"{month}-b{number}", title=f"board {number}", external="1", **kwargs)


def postings(month):
    """Four direct tech ads a month in 2024 and one in 2026; boards halve in March 2025."""
    year = int(month[:4])
    tech = {2024: 4, 2025: 2, 2026: 1}[year]
    # In 2024 three of the four ask for little experience, in 2026 none does.
    rows = [
        direct(
            month,
            i,
            experience="1 year to less than 2 years" if year < 2026 and i else "5 years or more",
        )
        for i in range(tech)
    ]
    rows += [direct(month, 10 + i, noc="64100", experience="No experience") for i in range(4)]
    boards = 8 if month < "2025-03" else 4
    rows += [
        board(month, i, region="Toronto Region" if i % 2 else "Ottawa Region", city="x")
        for i in range(boards)
    ]
    if year == 2026:
        rows.append(board(month, 99, original_title="Machine Learning Engineer"))
    return rows


@pytest.fixture(scope="module")
def raw(tmp_path_factory):
    folder = tmp_path_factory.mktemp("raw")
    for month in MONTHS:
        write_month(folder / f"{month}.csv", postings(month))
    return folder


@pytest.fixture(scope="module")
def tables(raw):
    con = build_database(sorted(raw.glob("*.csv")))
    return {
        t.name: [dict(zip(t.columns, values, strict=True)) for values in t.rows]
        for t in run_history(con)
    }


def test_every_history_query_has_a_title_and_notes():
    queries = load_queries("history")
    assert [q.name[:2] for q in queries] == [f"{i:02d}" for i in range(1, 10)]
    assert all(q.title != q.name and q.notes for q in queries)


def test_years_are_counted_back_from_the_latest_month(tmp_path):
    con = build_database(
        [
            write_month(tmp_path / f"{month}.csv", [row("1")])
            for month in ("2024-11", "2024-12", "2025-11", "2025-12", "2026-11")
        ]
    )
    con.execute(HISTORY_VIEW)
    years = con.sql(
        "select strftime(source_month, '%Y-%m'), year, years_ago from history_postings order by 1"
    ).fetchall()
    assert years == [
        ("2024-11", "to Nov 2024", 2),
        ("2024-12", "to Nov 2025", 1),
        ("2025-11", "to Nov 2025", 1),
        ("2025-12", "to Nov 2026", 0),
        ("2026-11", "to Nov 2026", 0),
    ]


def test_postings_per_month_by_source(tables):
    years = tables["01_postings_by_year"]
    assert [y["year"] for y in years] == ["to Dec 2024", "to Dec 2025", "to Dec 2026"]
    assert [y["months"] for y in years] == [12, 12, 12]
    assert [y["direct_tech"] for y in years] == [4, 2, 1]
    assert [y["direct_all"] for y in years] == [8, 6, 5]
    assert years[0]["job_board_tech"] == 8


def test_a_source_change_shows_as_a_break_direct_postings_do_not_share(tables):
    largest = tables["02_job_board_breaks"][0]
    assert (largest["month"], largest["province"]) == ("2025-03", "Ontario")
    assert largest["job_board_change_pct"] == -50.0
    assert largest["direct_change_pct"] == 0.0


def test_family_change_compares_with_two_years_earlier(tables):
    families = {r["family"]: r for r in tables["03_direct_by_family"]}
    assert families["All tech"]["change_pct"] == -75.0
    assert families["All other occupations"]["change_pct"] == 0.0
    assert list(families)[-2:] == ["All tech", "All other occupations"]


def test_experience_shares_compare_tech_with_other_occupations(tables):
    years = tables["05_direct_experience"]
    assert [y["under_2_years_pct"] for y in years] == [75.0, 50.0, 0.0]
    assert [y["from_3_years_pct"] for y in years] == [25.0, 50.0, 100.0]
    assert {y["other_occupations_under_2_years_pct"] for y in years} == {100.0}
    (software,) = tables["06_experience_by_family"]
    assert software["under_2_years_2_years_ago_pct"] == 75.0
    assert software["under_2_years_latest_pct"] == 0.0


def test_toronto_share_by_half_separates_sources(tables):
    halves = tables["07_toronto_share_by_half"]
    assert len(halves) == 6
    assert halves[0]["half_year"] == "first six months"
    assert halves[0]["toronto_job_board_pct"] == 50.0
    assert halves[0]["toronto_direct_pct"] == 100.0


def test_ai_titles_by_year(tables):
    assert [r["ai_ml_pct"] for r in tables["08_ai_titles_by_year"]] == [0.0, 0.0, 20.0]


def test_monthly_table_has_one_row_per_month(tables):
    assert [r["month"] for r in tables["09_monthly"]] == MONTHS


def test_history_command_writes_its_own_report(raw, tmp_path, capsys):
    db, out = tmp_path / "history.duckdb", tmp_path / "reports" / "history.md"
    assert main(["build", "--raw", str(raw), "--db", str(db)]) == EXIT_OK
    assert main(["history", "--db", str(db), "--out", str(out), "--no-charts"]) == EXIT_OK
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# Toronto Tech Job Market: Four Years of Postings")
    assert "`jobmarket history`" in text and "sql/history" in text
    assert "## Federal rule changes checked against direct postings" in text
    assert "## When direct postings moved to a new level" in text
    assert "Open Government Licence" in text


def test_history_needs_more_than_two_years(raw, tmp_path, capsys):
    db = tmp_path / "short.duckdb"
    assert main(["build", "--raw", str(raw), "--db", str(db), "--last", "24"]) == EXIT_OK
    assert main(["history", "--db", str(db), "--out", str(tmp_path / "h.md")]) == EXIT_ERROR
    assert "holds 24 months" in capsys.readouterr().err


def test_history_without_a_database_is_an_error(tmp_path, capsys):
    assert main(["history", "--db", str(tmp_path / "none.duckdb")]) == EXIT_ERROR
    assert "not found" in capsys.readouterr().err
