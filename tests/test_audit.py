import csv
import json

import pytest
from conftest import row, write_month

from jobmarket import audit
from jobmarket.cli import EXIT_ERROR, EXIT_OK, main
from jobmarket.database import build_database


@pytest.fixture
def titled_month(tmp_path):
    rows = [
        row("1", external="1", original_title="Senior Data Engineer", noc="21211"),
        row("2", external="1", original_title="Payroll Specialist", noc="21222"),
        row("3", external="1", original_title="Mobile Security Guard"),
        row("4", external="1", original_title="Backend Developer"),
        # Not sampled: a direct posting (no employer title), another region, a non-tech code.
        row("5"),
        row("6", external="1", original_title="DevOps Engineer", region="Ottawa Region"),
        row("7", external="1", original_title="Cashier", noc="65100"),
    ]
    return write_month(tmp_path / "2026-10.csv", rows)


def test_sample_takes_titled_toronto_tech_postings_in_a_fixed_order(titled_month):
    con = build_database([titled_month])
    rows = audit.draw_sample(con, 10)
    assert sorted(r["title"] for r in rows) == [
        "Backend Developer",
        "Mobile Security Guard",
        "Payroll Specialist",
        "Senior Data Engineer",
    ]
    assert audit.draw_sample(con, 10) == rows
    assert [r["posting_key"] for r in audit.draw_sample(con, 2)] == [
        r["posting_key"] for r in rows[:2]
    ]
    other = audit.draw_sample(con, 10, salt="other")
    assert sorted(r["posting_key"] for r in other) == sorted(r["posting_key"] for r in rows)
    assert rows[0]["source_month"] == "2026-10"
    with pytest.raises(ValueError):
        audit.draw_sample(con, 0)


def _labelled(tmp_path, rows):
    path = tmp_path / "labels.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=audit.SAMPLE_COLUMNS)
        writer.writeheader()
        for i, (family, noc, label, reason, *title) in enumerate(rows):
            writer.writerow(
                {
                    "posting_key": f"k{i}",
                    "source_month": "2026-10",
                    "noc_code": noc,
                    "occupation_family": family,
                    "title": title[0] if title else f"title {i}",
                    "label": label,
                    "reason": reason,
                }
            )
    return path


ROWS = [
    ("IT & systems", "21222", "not_tech", "other_occupation"),
    ("IT & systems", "21222", "not_tech", "ai_training_gig"),
    ("IT & systems", "21222", "tech", ""),
    ("Software", "21232", "tech", ""),
    ("Software", "21232", "unclear", ""),
]


def test_summary_counts_shares_with_intervals(tmp_path):
    summary = audit.summarize(audit.read_labels(_labelled(tmp_path, ROWS)))
    overall = summary["overall"]
    assert (overall["postings"], overall["tech"], overall["not_tech"], overall["unclear"]) == (
        5,
        2,
        2,
        1,
    )
    assert overall["not_tech_share"] == 0.4
    low, high = overall["not_tech_interval"]
    assert low < 0.4 < high
    assert summary["reasons"] == {"ai_training_gig": 1, "other_occupation": 1}
    assert list(summary["by_family"]) == ["IT & systems", "Software"]
    assert summary["by_family"]["IT & systems"]["not_tech_share"] == pytest.approx(0.6667)
    assert summary["by_noc"]["21232"]["not_tech"] == 0


def test_title_rules_are_checked_against_the_labels(tmp_path):
    rows = [
        (
            "IT & systems",
            "21222",
            "not_tech",
            "ai_training_gig",
            "Cosmology Specialist | Upto $9 hr",
        ),
        ("IT & systems", "21222", "not_tech", "ai_training_gig", "Benchmark Consultant"),
        ("IT & systems", "21222", "tech", "", "Data Annotation Engineer"),
        ("IT & systems", "21222", "not_tech", "other_occupation", "Payroll Specialist"),
        ("Software", "21232", "tech", "", "Senior Java Developer"),
        ("Software", "21232", "unclear", "", "Consultant"),
    ]
    rules = audit.summarize(audit.read_labels(_labelled(tmp_path, rows)))["title_rules"]
    assert rules["ai_training_gig"] == {
        "labelled": 2,
        "flagged": 2,
        "both": 1,
        "missed": ["Benchmark Consultant"],
        "flagged_not_labelled": ["Data Annotation Engineer"],
    }
    by_rule = rules["by_rule"]
    assert list(by_rule) == ["Tech specialty named", "No specialty word", "AI training gig"]
    assert (
        by_rule["Tech specialty named"]["postings"],
        by_rule["Tech specialty named"]["tech"],
    ) == (
        1,
        1,
    )
    named = by_rule["No specialty word"]
    assert (named["postings"], named["not_tech"], named["unclear"]) == (3, 2, 1)


def test_wilson_interval_matches_the_formula():
    low, high = audit.wilson(2, 5)
    assert (round(low, 4), round(high, 4)) == (0.1176, 0.7693)
    assert audit.wilson(0, 0) == (0.0, 1.0)
    for total in range(1, 40):
        low, high = audit.wilson(0, total)
        assert low == 0.0 and 0 < high < 1
        low, high = audit.wilson(total, total)
        assert 0 < low < 1 and high == 1.0


@pytest.mark.parametrize(
    ("label", "reason"),
    [("", ""), ("maybe", ""), ("not_tech", ""), ("tech", "ai_training_gig")],
)
def test_bad_labels_are_rejected(tmp_path, label, reason):
    path = _labelled(tmp_path, [("Software", "21232", label, reason)])
    with pytest.raises(ValueError):
        audit.read_labels(path)


def test_cli_draws_a_sample_and_summarizes_labels(titled_month, tmp_path, capsys):
    db = tmp_path / "jobs.duckdb"
    build_database([titled_month], db).close()
    sample = tmp_path / "audit" / "sample.csv"
    assert main(["audit-sample", "--db", str(db), "--n", "3", "--out", str(sample)]) == EXIT_OK
    with sample.open(encoding="utf-8", newline="") as handle:
        drawn = list(csv.DictReader(handle))
    assert len(drawn) == 3 and all(r["label"] == "" for r in drawn)
    assert "Wrote 3 postings" in capsys.readouterr().out

    out = tmp_path / "summary.json"
    labels = _labelled(tmp_path, ROWS)
    assert main(["audit-summary", "--labels", str(labels), "--out", str(out)]) == EXIT_OK
    printed = capsys.readouterr().out
    assert "2 of 5 sampled postings are not tech jobs: 40.0% (95% CI 11.8% to 76.9%)" in printed
    assert "Title rules: the AI training gig rule flags 0 of 1 labelled gigs" in printed
    assert json.loads(out.read_text(encoding="utf-8"))["overall"]["not_tech"] == 2

    assert main(["audit-sample", "--db", str(tmp_path / "none.duckdb"), "--out", "x"]) == (
        EXIT_ERROR
    )


def _label_sample(con, tmp_path, labels):
    """Draw the whole sample and label it in title order."""
    rows = sorted(audit.draw_sample(con, 10), key=lambda r: r["title"])
    path = tmp_path / "labelled.csv"
    audit.write_sample(rows, path)
    with path.open(encoding="utf-8", newline="") as handle:
        drawn = list(csv.DictReader(handle))
    for posting in drawn:
        posting["label"], posting["reason"] = labels[posting["title"]]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=audit.SAMPLE_COLUMNS)
        writer.writeheader()
        writer.writerows(drawn)
    return path


LABELS = {
    "Backend Developer": ("tech", ""),
    "Mobile Security Guard": ("not_tech", "other_occupation"),
    "Payroll Specialist": ("not_tech", "other_occupation"),
    "Senior Data Engineer": ("tech", ""),
}


def test_report_tables_estimate_counts_and_compare_salaries(titled_month, tmp_path):
    con = build_database([titled_month])
    labels = audit.read_labels(_label_sample(con, tmp_path, LABELS))
    shares, salaries = audit.report_tables(con, labels)
    by_group = {row[0]: row for row in shares.rows}
    assert list(by_group)[0] == "All tech codes"
    assert by_group["All tech codes"][1:6] == (4, 4, 2, 0, 50.0)
    low, high = audit.wilson(2, 4)
    assert by_group["All tech codes"][8:] == (round(4 * low), round(4 * high))
    assert by_group["NOC 21222"][1:4] == (1, 1, 1)
    assert by_group["Other codes"][1:4] == (3, 3, 1)
    medians = {(row[0], row[1]): row[4] for row in salaries.rows}
    # Every synthetic posting pays $30 an hour for 37.5 hours a week.
    assert medians[("All sampled", "tech")] == 58_500
    assert medians[("All sampled", "not_tech: other occupation")] == 58_500
    assert ("IT & systems", "not_tech") in medians


def test_report_includes_the_audit_when_the_labels_exist(titled_month, tmp_path):
    db = tmp_path / "jobs.duckdb"
    con = build_database([titled_month], db)
    labels = _label_sample(con, tmp_path, LABELS)
    con.close()
    out = tmp_path / "report.md"
    args = ["report", "--db", str(db), "--out", str(out), "--no-charts"]
    assert main([*args, "--audit", str(labels)]) == EXIT_OK
    assert "## Title audit: sampled Toronto job board tech postings" in out.read_text("utf-8")
    assert main([*args, "--audit", str(tmp_path / "missing.csv")]) == EXIT_OK
    assert "Title audit" not in out.read_text("utf-8")
