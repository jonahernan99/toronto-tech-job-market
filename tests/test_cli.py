from datetime import date

import pytest

from jobmarket import cli, sources
from jobmarket.cli import EXIT_ERROR, EXIT_OK, main
from jobmarket.sources import MonthlyFile


def test_build_prints_summary(month_files, tmp_path, capsys):
    db = tmp_path / "out" / "jobs.duckdb"
    assert main(["build", "--raw", str(month_files[0].parent), "--db", str(db)]) == EXIT_OK
    out = capsys.readouterr().out
    assert "Loaded 9 postings from 2 months" in out
    assert "Tech postings: 7 in Canada, 7 in the Toronto Region" in out
    assert db.exists()


def test_build_without_files_is_an_error(tmp_path, capsys):
    assert main(["build", "--raw", str(tmp_path)]) == EXIT_ERROR
    assert "no YYYY-MM.csv files" in capsys.readouterr().err


def test_download_fetches_only_the_last_n_months(monkeypatch, tmp_path, capsys):
    months = [MonthlyFile(date(2026, m, 1), f"https://example.org/{m}.csv") for m in (8, 9, 10)]
    downloaded = []
    monkeypatch.setattr(sources, "fetch_package", lambda: {"result": {"resources": []}})
    monkeypatch.setattr(sources, "parse_monthly_files", lambda package: months)
    monkeypatch.setattr(
        sources,
        "download",
        lambda file, dest, overwrite: downloaded.append(file.label) or dest / f"{file.label}.csv",
    )

    assert main(["download", "--last", "2", "--dest", str(tmp_path)]) == EXIT_OK
    assert downloaded == ["2026-09", "2026-10"]
    assert "2026-10" in capsys.readouterr().out


def test_network_errors_are_reported(monkeypatch, capsys):
    def offline():
        raise OSError("network is unreachable")

    monkeypatch.setattr(sources, "fetch_package", offline)
    assert main(["download"]) == EXIT_ERROR
    assert "network is unreachable" in capsys.readouterr().err


def test_last_must_be_positive():
    with pytest.raises(SystemExit):
        cli.main(["download", "--last", "0"])


def test_build_can_load_only_the_most_recent_months(month_files, tmp_path, capsys):
    db = tmp_path / "jobs.duckdb"
    args = ["build", "--raw", str(month_files[0].parent), "--db", str(db), "--last", "1"]
    assert main(args) == EXIT_OK
    out = capsys.readouterr().out
    assert "Months: 2026-10 to 2026-10" in out
    assert "from 1 months" in out


def test_refresh_downloads_builds_reports_and_exports(month_files, tmp_path, monkeypatch, capsys):
    raw = month_files[0].parent
    months = [MonthlyFile(date(2025, 11, 1), "u1"), MonthlyFile(date(2026, 10, 1), "u2")]
    monkeypatch.setattr(sources, "fetch_package", lambda: {"result": {"resources": []}})
    monkeypatch.setattr(sources, "parse_monthly_files", lambda package: months)
    monkeypatch.setattr(
        sources, "download", lambda file, dest, overwrite: dest / f"{file.label}.csv"
    )
    report, extract = tmp_path / "reports" / "summary.md", tmp_path / "dash" / "postings.csv"
    code = main(
        [
            "refresh",
            "--raw",
            str(raw),
            "--db",
            str(tmp_path / "jobs.duckdb"),
            "--report",
            str(report),
            "--extract",
            str(extract),
            "--no-charts",
        ]
    )
    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "Months: 2025-11 to 2026-10" in out
    assert out.index("Loaded") < out.index("Wrote 15 tables") < out.index("rows, one per tech")
    assert "Refreshed" in out
    assert report.exists() and extract.exists()


def test_refresh_stops_when_a_step_fails(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sources, "fetch_package", lambda: {"result": {"resources": []}})
    monkeypatch.setattr(sources, "parse_monthly_files", lambda package: [])
    code = main(["refresh", "--raw", str(tmp_path / "raw"), "--db", str(tmp_path / "x.duckdb")])
    assert code == EXIT_ERROR
    assert "no YYYY-MM.csv files" in capsys.readouterr().err
    assert not (tmp_path / "x.duckdb").exists()
