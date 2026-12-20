import csv
import datetime

import pytest
from conftest import HEADER, row, write_month

from jobmarket.database import ID_COLUMN, RawFormat, build_database, detect_format


def values(con, sql):
    return [r[0] if len(r) == 1 else r for r in con.sql(sql).fetchall()]


def salary(con, posting_id):
    return con.sql(
        f"select annual_salary from postings where posting_id = '{posting_id}'"
    ).fetchall()[0][0]


def test_loads_every_month_and_tags_the_source_month(month_files):
    con = build_database(month_files)
    assert values(con, "select count(*) from postings") == [9]
    assert values(con, "select distinct source_month from postings order by 1") == [
        datetime.date(2025, 11, 1),
        datetime.date(2026, 10, 1),
    ]


def test_columns_added_in_newer_months_are_null_in_older_ones(month_files):
    con = build_database(month_files)
    language = dict(
        con.sql(
            'select "WIC Job Location Snapshot ID", "Official Language" from raw_postings '
            """where "WIC Job Location Snapshot ID" in ('1', '9')"""
        ).fetchall()
    )
    assert language == {"1": "English", "9": None}


def test_double_space_header_is_normalized(month_files):
    con = build_database(month_files)
    assert values(con, "select economic_region from postings where posting_id = '1'") == [
        "Toronto Region"
    ]


@pytest.mark.parametrize(
    ("posting_id", "expected"),
    [
        ("1", 30 * 37.5 * 52),  # hourly, with weekly hours from the posting
        ("2", 20 * 40 * 52),  # hourly, hours missing: assume 40 per week
        ("3", 100_000),  # yearly range: midpoint
        ("4", 5000 * 12),
        ("6", 200 * 260),
        ("7", 1000 * 52),
        ("8", 2000 * 26),
    ],
)
def test_salaries_are_annualized(month_files, posting_id, expected):
    assert salary(build_database(month_files), posting_id) == pytest.approx(expected)


def test_missing_salary_stays_null(month_files):
    assert salary(build_database(month_files), "5") is None


def test_tech_and_toronto_flags(month_files):
    con = build_database(month_files)
    flags = dict(
        (r[0], r[1:])
        for r in con.sql(
            "select posting_id, is_tech, occupation_family, is_toronto from postings"
        ).fetchall()
    )
    assert flags["1"] == (True, "Software", True)
    assert flags["2"] == (False, None, False)  # retail, Ottawa
    assert flags["3"] == (True, "Data", True)
    assert flags["9"] == (False, None, True)  # 21200 is architects, not tech


def test_types_and_na_handling(month_files):
    con = build_database(month_files)
    first = con.sql(
        "select first_posting_date, vacancies, education, is_external from postings "
        "where posting_id = '8'"
    ).fetchall()[0]
    assert first == (datetime.date(2026, 10, 2), 1, None, True)


def test_writes_a_database_file(month_files, tmp_path):
    path = tmp_path / "jobs.duckdb"
    build_database(month_files, path).close()
    assert path.exists()


def test_rejects_badly_named_files(tmp_path):
    path = write_month(tmp_path / "october.csv", [row("1")])
    with pytest.raises(ValueError, match="YYYY-MM"):
        build_database([path])


def test_rejects_files_missing_required_columns(tmp_path):
    path = tmp_path / "2026-10.csv"
    header = [column for column in HEADER if column != "Salary Per"]
    path.write_text("\t".join(header) + "\n", encoding="utf-16")
    with pytest.raises(ValueError, match="Salary Per"):
        build_database([path])


def test_requires_at_least_one_file():
    with pytest.raises(ValueError, match="No raw files"):
        build_database([])


def build_one_month(tmp_path, rows):
    return build_database([write_month(tmp_path / "2026-10.csv", rows)])


def plausibility(con):
    return dict(con.sql("select posting_id, salary_is_plausible from postings").fetchall())


def test_salary_plausibility_catches_swapped_units(tmp_path):
    con = build_one_month(
        tmp_path,
        [
            row("ok"),  # 30 $/h
            row("hourly-as-yearly", per="Year", low="25", high="25"),  # $25 a year
            row("yearly-as-hourly", per="Hour", low="95000", high="95000"),
            row("missing", per="NA", low="NA", high="NA"),
        ],
    )
    assert plausibility(con) == {
        "ok": True,
        "hourly-as-yearly": False,
        "yearly-as-hourly": False,
        "missing": None,
    }


def test_daily_rates_of_rq_contract_requisitions_are_implausible(tmp_path):
    con = build_one_month(
        tmp_path,
        [
            row("rq-day", per="Day", low="101", high="101", original_title="RQ6 - Architect"),
            row("rq-hour", per="Hour", low="87", high="87", original_title="RQ3 - Sr. Developer"),
            row("other-day", per="Day", low="400", high="400", original_title="IT consultant"),
            row("word-rq", per="Day", low="400", high="400", original_title="RQA analyst"),
        ],
    )
    assert plausibility(con) == {
        "rq-day": False,
        "rq-hour": True,
        "other-day": True,
        "word-rq": True,
    }


@pytest.mark.parametrize(
    ("rate", "plausible"), [("11.99", False), ("12", True), ("250", True), ("250.5", False)]
)
def test_salary_plausibility_bounds(tmp_path, rate, plausible):
    con = build_one_month(
        tmp_path, [row("1", low=rate, high=rate, hours_per="NA", hours_low="NA", hours_high="NA")]
    )
    assert plausibility(con) == {"1": plausible}


def test_implied_hourly_uses_posted_weekly_hours(tmp_path):
    con = build_one_month(tmp_path, [row("1", per="Year", low="78000", high="78000")])  # 37.5 h
    assert con.sql("select implied_hourly from postings").fetchall()[0][0] == pytest.approx(40.0)


def test_same_ad_in_two_cities_shares_a_posting_key(tmp_path):
    con = build_one_month(
        tmp_path,
        [
            row("toronto", city="Toronto"),
            row("mississauga", city="Mississauga"),
            row("different-pay", city="Toronto", low="31", high="31"),
        ],
    )
    keys = dict(con.sql("select posting_id, posting_key from postings").fetchall())
    assert keys["toronto"] == keys["mississauga"]
    assert keys["toronto"] != keys["different-pay"]
    assert con.sql("select count(distinct posting_key) from postings").fetchall()[0][0] == 2


def test_external_ads_with_different_employer_titles_get_different_keys(tmp_path):
    # External boards reuse one salary range per occupation, so two different ads
    # can match on everything but the title the employer wrote.
    external = {"external": "1", "low": "30", "high": "69.74"}
    con = build_one_month(
        tmp_path,
        [
            row("lead", city="Toronto", original_title="Lead Business Systems Analyst", **external),
            row("sr", city="Toronto", original_title="Sr. Technical Business Analyst", **external),
            row(
                "lead-ottawa",
                city="Ottawa",
                original_title="lead business systems analyst",
                **external,
            ),
        ],
    )
    keys = dict(con.sql("select posting_id, posting_key from postings").fetchall())
    assert keys["lead"] != keys["sr"]
    assert keys["lead"] == keys["lead-ottawa"]  # same ad in another city, case ignored


def test_education_and_experience_get_short_labels_and_ranks(tmp_path):
    con = build_one_month(
        tmp_path,
        [
            row("1", education="Bachelor's degree", experience="5 years or more"),
            row("2", education="Secondary (high) school graduation certificate"),
            row("3", education="Some future label", experience="No experience"),
            row("4"),
        ],
    )
    levels = {
        r[0]: r[1:]
        for r in con.sql(
            "select posting_id, education_level, education_rank, experience_level, "
            "experience_rank from postings"
        ).fetchall()
    }
    assert levels["1"] == ("Bachelor's degree", 7, "5 years or more", 6)
    assert levels["2"] == ("High school", 1, None, None)
    assert levels["3"] == ("Some future label", 99, "None", 0)  # unknown labels sort last
    assert levels["4"] == (None, None, None, None)


def test_every_level_has_a_unique_rank():
    from jobmarket.levels import EDUCATION_LEVELS, EXPERIENCE_LEVELS

    for levels in (EDUCATION_LEVELS, EXPERIENCE_LEVELS):
        ranks = [rank for _, rank in levels.values()]
        assert len(ranks) == len(set(ranks))


def test_employer_titles_are_kept_apart_from_standard_titles(tmp_path):
    rows = [
        row("1", title="software developer", original_title="  Senior Backend Engineer "),
        row("2", title="software developer", original_title="NA"),
    ]
    con = build_database([write_month(tmp_path / "2026-10.csv", rows)])
    titles = con.sql(
        "select job_title, original_title from postings order by posting_id"
    ).fetchall()
    assert titles == [
        ("software developer", "Senior Backend Engineer"),
        ("software developer", None),
    ]


VANCOUVER = "Lower Mainland–Southwest Region"


def write_2024_month(path, rows, encoding):
    """The June to September 2024 format: commas, ISO dates and no row identifier."""
    drop = HEADER.index(ID_COLUMN)
    date = HEADER.index("First Posting Date")
    with path.open("w", encoding=encoding, newline="") as out:
        writer = csv.writer(out)
        writer.writerow([c for i, c in enumerate(HEADER) if i != drop])
        for values in rows:
            values = [*values[:date], values[date].replace("/", "-"), *values[date + 1 :]]
            writer.writerow([v for i, v in enumerate(values) if i != drop])
    return path


@pytest.mark.parametrize(
    ("encoding", "detected"), [("utf-8-sig", "utf-8-sig"), ("utf-8", "utf-8"), ("cp1252", "cp1252")]
)
def test_loads_the_comma_separated_months_of_2024(tmp_path, encoding, detected):
    quoted = 'developer, "senior"'
    odd = write_2024_month(
        tmp_path / "2024-07.csv",
        [row("x", region=VANCOUVER, title=quoted), row("y", region="Toronto Region")],
        encoding,
    )
    usual = write_month(tmp_path / "2026-10.csv", [row("1", region=VANCOUVER)])
    assert detect_format(odd) == RawFormat(detected, ",")
    assert detect_format(usual) == RawFormat("utf-16", "\t")

    con = build_database([odd, usual])
    assert values(
        con, "select economic_region from postings order by source_month, posting_id"
    ) == [
        VANCOUVER,
        "Toronto Region",
        VANCOUVER,
    ]
    rows = values(
        con,
        "select posting_id, job_title, first_posting_date, annual_salary from postings "
        "where source_month = '2024-07-01' order by posting_id",
    )
    ids = [r[0] for r in rows]
    assert len(set(ids)) == 2 and all(i.startswith("2024-07 row ") for i in ids)
    assert rows[0][1:] == (quoted, datetime.date(2026, 10, 2), pytest.approx(30 * 37.5 * 52))
    assert values(con, "select posting_id from postings where source_month > '2025-01-01'") == ["1"]
