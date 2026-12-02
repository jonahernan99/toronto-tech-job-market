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
