"""Check that the figures quoted in the README's findings come from the generated report.

The findings in README.md are written by hand from reports/summary.md, so a
refresh with new data can leave them stale. Each dollar amount, percentage and
large count in the "First findings" section must match the report:

- exactly (``$117,500`` and ``117,500`` in a table);
- or, for a whole percentage, as the report percentage rounded half up
  (``27%`` for ``27.4%``, ``55%`` for ``54.5%``);
- or, for an amount rounded to the thousand, within $500 of a report value
  (``about $71,000`` for ``71,100``).

Figures that come from elsewhere are listed in ``NOT_IN_REPORT`` with the
reason. Usage: ``python scripts/check_readme_numbers.py [README] [REPORT]``.
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

#: Figures quoted in the README that no report table holds, with the reason.
NOT_IN_REPORT = {
    "$35.00": "an example template range seen in the raw data (software engineers)",
    "$91.35": "an example template range seen in the raw data (software engineers)",
    "$3,300": "difference between two report medians (Toronto 80,000, Vancouver 76,700)",
    "$7,000": "difference between two report medians (Toronto 80,000, Montreal 73,000)",
}

NUMBER = re.compile(r"\$\d{1,3}(?:,\d{3})+|\$\d+(?:\.\d+)?|\b\d+(?:\.\d+)?%|\b\d{1,3}(?:,\d{3})+\b")


def findings_section(readme: str) -> str:
    """The "First findings" section, without image alt texts."""
    start = readme.index("## First findings")
    end = readme.index("\n## ", start + 1)
    return re.sub(r"!\[[^\]]*\]\([^)]*\)", "", readme[start:end])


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


def unsupported(readme: str, report: str) -> list[str]:
    return [
        figure
        for figure in quoted_numbers(findings_section(readme))
        if figure not in NOT_IN_REPORT and not is_supported(figure, report)
    ]


def main(argv: list[str]) -> int:
    readme = Path(argv[0] if argv else "README.md").read_text(encoding="utf-8")
    report = Path(argv[1] if len(argv) > 1 else "reports/summary.md").read_text(encoding="utf-8")
    missing = unsupported(readme, report)
    checked = len(quoted_numbers(findings_section(readme)))
    if missing:
        listed = ", ".join(missing)
        print(f"{len(missing)} of {checked} README figures are not in the report: {listed}")
        return 1
    print(f"All {checked} README figures match the report")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
