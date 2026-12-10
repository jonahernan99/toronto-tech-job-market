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
        for i, (family, noc, label, reason) in enumerate(rows):
            writer.writerow(
                {
                    "posting_key": f"k{i}",
                    "source_month": "2026-10",
                    "noc_code": noc,
                    "occupation_family": family,
                    "title": f"title {i}",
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
    assert json.loads(out.read_text(encoding="utf-8"))["overall"]["not_tech"] == 2

    assert main(["audit-sample", "--db", str(tmp_path / "none.duckdb"), "--out", "x"]) == (
        EXIT_ERROR
    )
