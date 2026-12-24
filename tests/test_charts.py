import sys

import pytest

from jobmarket.analysis import Table
from jobmarket.charts import CHARTS, render_charts
from jobmarket.cli import EXIT_OK, main
from jobmarket.report import render_report

pytest.importorskip("matplotlib")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

GAP_COLUMNS = (
    "family",
    "toronto_salaries",
    "rest_salaries",
    "gap",
    "interval_low",
    "interval_high",
    "toronto_is",
)
TOO_FEW = ("Security", 4, 62, None, None, None, "too few salaries")

TABLES = [
    Table(
        "21_direct_family_gaps",
        "Gaps",
        "",
        GAP_COLUMNS,
        [
            ("Software", 195, 422, 7500, 1300, 11300, "higher"),
            ("Web", 92, 278, -2700, -4700, 600, "not distinguishable"),
            TOO_FEW,
        ],
    ),
    Table(
        "03_salary_by_family",
        "Salaries",
        "",
        ("family", "toronto_postings", "toronto_median", "rest_postings", "rest_of_canada_median"),
        [("Software", 10, 117500.0, 12, 92500.0), ("Data", 5, 103700.0, 4, None)],
    ),
    Table(
        "05_monthly_trend",
        "Trend",
        "",
        ("month", "toronto_postings", "canada_postings", "toronto_share_pct"),
        [("2026-09", 365, 874, 41.8), ("2026-10", 326, 836, 39.0)],
    ),
    Table(
        "06_toronto_education",
        "Education",
        "",
        ("education", "postings", "pct"),
        [("High school", 5, 20.0), ("Bachelor's degree", 20, 80.0)],
    ),
    Table(
        "09_toronto_salary_by_experience",
        "Experience",
        "",
        ("experience", "postings", "p25", "median", "p75"),
        [
            ("None", 62, 61300.0, 66800.0, 80000.0),
            ("5 years or more", 143, 95000.0, 109200.0, 132300.0),
        ],
    ),
    Table(
        "12_tech_hubs",
        "Hubs",
        "",
        (
            "region",
            "province",
            "postings",
            "direct_pct",
            "median_all",
            "direct_salaries",
            "median_direct",
        ),
        [
            ("Toronto Region", "Ontario", 5074, 16.5, 99600.0, 836, 80000.0),
            (
                "Lower Mainland–Southwest Region",
                "British Columbia",
                1250,
                35.6,
                83700.0,
                445,
                76800.0,
            ),
            ("Halifax Region", "Nova Scotia", 273, 12.5, 94300.0, 0, None),
        ],
    ),
    Table(
        "13_direct_industries",
        "Industries",
        "",
        (
            "industry",
            "toronto_postings",
            "toronto_pct",
            "toronto_median",
            "rest_postings",
            "rest_pct",
        ),
        [
            ("Professional, scientific and technical services", 392, 46.7, 87500.0, 884, 46.5),
            ("Finance and insurance", 39, 4.6, 84600.0, 17, 0.9),
        ],
    ),
    Table(
        "15_toronto_salary_by_title_level",
        "Levels",
        "",
        (
            "level",
            "postings",
            "template_pct",
            "median_all",
            "non_template_postings",
            "median_non_template",
        ),
        [
            ("Intern or co-op", 10, 100.0, 100000.0, 0, None),
            ("Senior", 902, 41.7, 103700.0, 526, 119900.0),
        ],
    ),
    Table(
        "17_specialties",
        "Specialties",
        "",
        ("specialty", "toronto_postings", "toronto_pct", "rest_pct", "toronto_median"),
        [
            ("Data", 493, 10.6, 8.3, 120000.0),
            ("No specialty word", 1154, 24.7, 38.0, 72500.0),
            ("AI training gig", 322, 6.9, 0.1, 124800.0),
        ],
    ),
    Table(
        "05_direct_experience",
        "Experience by year",
        "",
        ("year", "under_2_years_pct", "other_occupations_under_2_years_pct"),
        [("to Nov 2025", 50.8, 73.7), ("to Nov 2026", 39.9, None)],
    ),
    Table(
        "09_monthly",
        "Monthly by source",
        "",
        ("month", "direct_canada", "direct_toronto", "job_board_canada", "job_board_toronto"),
        [("2025-12", 226, 83, 709, 465), ("2026-01", 216, 71, 955, 517)],
    ),
    Table(
        "12_direct_levels",
        "Levels",
        "",
        (
            "month",
            "tech",
            "tech_level",
            "toronto_tech",
            "toronto_tech_level",
            "other",
            "other_level",
        ),
        [
            ("2024-11", 626, 640.0, 254, 260.0, 21690, 26000.0),
            ("2024-12", 419, 409.0, 186, 180.0, 18339, 18600.0),
        ],
    ),
    Table("01_overview", "Overview", "", ("rows",), [(1,)]),  # no chart for this table
]


def test_every_charted_table_produces_a_png(tmp_path):
    written = render_charts(TABLES, tmp_path / "figures")
    assert set(written) == set(CHARTS)
    for path in written.values():
        assert path.read_bytes()[:8] == PNG_SIGNATURE


def test_rule_change_dates_fall_between_their_months():
    from datetime import date

    from jobmarket.charts import _event_position

    months = ["2024-11", "2024-12"]
    assert _event_position(date(2024, 12, 1), months) == 1.0
    assert _event_position(date(2024, 11, 16), months) == pytest.approx(0.5)
    assert _event_position(date(2025, 3, 25), months) is None


def test_region_labels_name_the_city():
    from jobmarket.charts import region_label

    assert region_label("Lower Mainland–Southwest Region") == "Vancouver (Lower Mainland)"
    assert region_label("Ottawa Region") == "Ottawa"


def test_empty_tables_are_skipped(tmp_path):
    empty = Table("05_monthly_trend", "Trend", "", ("month",), [])
    assert render_charts([empty], tmp_path) == {}


def test_report_embeds_figures_above_their_tables():
    text = render_report(TABLES, figures={"05_monthly_trend": "figures/monthly_trend.png"})
    heading = text.index("## Trend")
    image = text.index("![Trend](figures/monthly_trend.png)")
    table = text.index("| Month |")
    assert heading < image < table


def test_report_command_writes_charts(month_files, tmp_path, capsys):
    db = tmp_path / "jobs.duckdb"
    assert main(["build", "--raw", str(month_files[0].parent), "--db", str(db)]) == EXIT_OK
    out = tmp_path / "reports" / "summary.md"
    assert main(["report", "--db", str(db), "--out", str(out)]) == EXIT_OK
    # The fixture has no education or experience data: salary, trend and hub charts are drawn.
    assert "and 3 charts" in capsys.readouterr().out
    assert (tmp_path / "reports" / "figures" / "salary_by_family.png").exists()
    assert "![" in out.read_text(encoding="utf-8")


def test_report_command_without_charts(month_files, tmp_path, capsys):
    db = tmp_path / "jobs.duckdb"
    main(["build", "--raw", str(month_files[0].parent), "--db", str(db)])
    out = tmp_path / "reports" / "summary.md"
    assert main(["report", "--db", str(db), "--out", str(out), "--no-charts"]) == EXIT_OK
    assert not (tmp_path / "reports" / "figures").exists()


def test_missing_matplotlib_only_skips_charts(month_files, tmp_path, capsys, monkeypatch):
    db = tmp_path / "jobs.duckdb"
    main(["build", "--raw", str(month_files[0].parent), "--db", str(db)])
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    out = tmp_path / "reports" / "summary.md"
    assert main(["report", "--db", str(db), "--out", str(out)]) == EXIT_OK
    captured = capsys.readouterr()
    assert "skipping charts" in captured.err
    assert "and 0 charts" in captured.out


def test_no_gap_chart_when_every_family_has_too_few_salaries(tmp_path):
    table = Table("21_direct_family_gaps", "Gaps", "", GAP_COLUMNS, [TOO_FEW])
    assert render_charts([table], tmp_path) == {}
    assert list(tmp_path.iterdir()) == []
