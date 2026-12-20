"""Check that the figures quoted in the README and the notebook come from the reports.

The findings in README.md and the text of notebooks/findings.ipynb are written
by hand from reports/summary.md and reports/history.md, so a refresh with new data can leave them
stale. Each dollar amount, percentage and large count in the README's "First
findings" section and in the notebook's markdown cells must match the report:

- exactly (``$117,500`` and ``117,500`` in a table);
- or, for a whole percentage, as the report percentage rounded half up
  (``27%`` for ``27.4%``, ``55%`` for ``54.5%``);
- or, for an amount rounded to the thousand, within $500 of a report value
  (``about $71,000`` for ``71,100``).

Figures that come from elsewhere are listed in ``NOT_IN_REPORT`` with the
reason. Usage: ``python scripts/check_readme_numbers.py [README] [REPORT] [NOTEBOOK]``;
by default both reports count.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

#: Figures quoted in the README that no report table holds, with the reason.
NOT_IN_REPORT = {
    "$35.00": "an example template range seen in the raw data (software engineers)",
    "$91.35": "an example template range seen in the raw data (software engineers)",
    "$101": "daily rate of Ontario contract requisitions seen in the raw data (limitations)",
    "$62,000": "annual equivalent of the $30.00 hourly template example (notebook)",
    "$145,000": "annual equivalent of the $69.74 hourly template example (notebook)",
    "$100": "hourly pay written in an example job title (title audit finding)",
}

ROOT = Path(__file__).resolve().parents[1]
REPORTS = (ROOT / "reports" / "summary.md", ROOT / "reports" / "history.md")

NUMBER = re.compile(r"\$\d{1,3}(?:,\d{3})+|\$\d+(?:\.\d+)?|\b\d+(?:\.\d+)?%|\b\d{1,3}(?:,\d{3})+\b")


def _without_images(text: str) -> str:
    return re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)


def findings_section(readme: str) -> str:
    """The "First findings" section, without image alt texts."""
    start = readme.index("## First findings")
    end = readme.index("\n## ", start + 1)
    return _without_images(readme[start:end])


def notebook_text(notebook: str) -> str:
    """The markdown cells of a notebook (its JSON source), without image alt texts."""
    cells = json.loads(notebook)["cells"]
    return _without_images(
        "\n\n".join("".join(cell["source"]) for cell in cells if cell["cell_type"] == "markdown")
    )


def quoted_numbers(text: str) -> list[str]:
    """Distinct figures in order of appearance."""
    return list(dict.fromkeys(NUMBER.findall(text)))


def _value(token: str) -> float:
    return float(token.lstrip("$").rstrip("%").replace(",", ""))


def is_supported(figure: str, report: str) -> bool:
    bare = figure.lstrip("$")
    if re.search(rf"(?<![\d.,]){re.escape(bare)}(?![\d,]|\.\d)", report):
        return True
    if figure.endswith("%") and "." not in figure:
        wanted = int(figure[:-1])
        percentages = re.findall(r"(\d+(?:\.\d+)?)%", report)
        return any(math.floor(float(p) + 0.5) == wanted for p in percentages)
    if figure.startswith("$") and bare.endswith(",000"):
        wanted = _value(figure)
        values = (_value(t) for t in re.findall(r"\d{1,3}(?:,\d{3})+", report))
        return any(abs(v - wanted) <= 500 for v in values)
    return False


def unsupported_in(text: str, report: str) -> list[str]:
    """Figures in ``text`` that the report does not support."""
    return [
        figure
        for figure in quoted_numbers(text)
        if figure not in NOT_IN_REPORT and not is_supported(figure, report)
    ]


def unsupported(readme: str, report: str) -> list[str]:
    return unsupported_in(findings_section(readme), report)


def committed_reports() -> str:
    """The text of both generated reports."""
    return "\n".join(path.read_text(encoding="utf-8") for path in REPORTS)


def main(argv: list[str]) -> int:
    readme_path, report_path, notebook_path = [
        *map(Path, argv),
        *(ROOT / "README.md", None, ROOT / "notebooks" / "findings.ipynb")[len(argv) :],
    ]
    readme = readme_path.read_text(encoding="utf-8")
    notebook = notebook_path.read_text(encoding="utf-8")
    report = report_path.read_text(encoding="utf-8") if report_path else committed_reports()
    failed = False
    for name, text in (
        ("README", findings_section(readme)),
        ("notebook", notebook_text(notebook)),
    ):
        missing = unsupported_in(text, report)
        checked = len(quoted_numbers(text))
        if missing:
            failed = True
            listed = ", ".join(missing)
            print(f"{len(missing)} of {checked} {name} figures are not in the report: {listed}")
        else:
            print(f"All {checked} {name} figures match the report")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
