import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "check_readme_numbers", ROOT / "scripts" / "check_readme_numbers.py"
)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REPORT = """
| Family | Toronto median | Toronto share % |
| --- | ---: | ---: |
| Software | 117,500 | 50.8% |
| Data | 71,100 | 54.5% |
"""


def readme(findings):
    return (
        f"# Title\n\nIntro with 999,999 rows.\n\n## First findings\n\n{findings}\n\n## Next\n\n$1"
    )


def test_exact_rounded_and_about_figures_are_supported():
    text = readme("Software pays $117,500, about $71,000 for data; 51% and 55% are in Toronto.")
    assert check.unsupported(text, REPORT) == []


def test_figures_missing_from_the_report_are_reported():
    text = readme("Software pays $120,000 and 60% are in Toronto; 117,500 is fine.")
    assert check.unsupported(text, REPORT) == ["$120,000", "60%"]


def test_only_the_findings_section_is_checked_and_images_are_skipped():
    text = readme("![Chart showing $5,000 and 12%](figure.png) Software pays $117,500.")
    assert check.quoted_numbers(check.findings_section(text)) == ["$117,500"]


def test_a_number_inside_a_longer_number_does_not_count():
    assert not check.is_supported("17,500", REPORT)
    assert not check.is_supported("$7,500", REPORT)


def test_listed_exceptions_need_no_report_value():
    text = readme("A template range of $35.00 to $91.35 an hour.")
    assert check.unsupported(text, REPORT) == []


def test_the_committed_readme_matches_the_committed_report():
    readme_text = (ROOT / "README.md").read_text(encoding="utf-8")
    report_text = (ROOT / "reports" / "summary.md").read_text(encoding="utf-8")
    assert check.unsupported(readme_text, report_text) == []


def test_notebook_markdown_is_checked_and_code_cells_are_ignored():
    import json

    notebook = json.dumps(
        {
            "cells": [
                {"cell_type": "markdown", "source": ["Software pays $117,500 ", "and 60% stay."]},
                {"cell_type": "code", "source": ["x = 123,456"]},
            ]
        }
    )
    text = check.notebook_text(notebook)
    assert check.quoted_numbers(text) == ["$117,500", "60%"]
    assert check.unsupported_in(text, REPORT) == ["60%"]


def test_the_committed_notebook_matches_the_committed_report():
    notebook = (ROOT / "notebooks" / "findings.ipynb").read_text(encoding="utf-8")
    report_text = (ROOT / "reports" / "summary.md").read_text(encoding="utf-8")
    assert check.unsupported_in(check.notebook_text(notebook), report_text) == []


def test_main_reports_each_document(capsys, tmp_path):
    import json

    readme_path, report_path, notebook_path = (
        tmp_path / "README.md",
        tmp_path / "summary.md",
        tmp_path / "findings.ipynb",
    )
    readme_path.write_text(readme("Software pays $117,500."), encoding="utf-8")
    report_path.write_text(REPORT, encoding="utf-8")
    notebook_path.write_text(
        json.dumps({"cells": [{"cell_type": "markdown", "source": ["It pays $1,234."]}]}),
        encoding="utf-8",
    )
    code = check.main([str(readme_path), str(report_path), str(notebook_path)])
    out = capsys.readouterr().out
    assert code == 1
    assert "All 1 README figures match the report" in out
    assert "1 of 1 notebook figures are not in the report: $1,234" in out
