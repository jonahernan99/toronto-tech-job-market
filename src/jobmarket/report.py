"""Render analysis results as a Markdown report."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date

from jobmarket.analysis import Table

ATTRIBUTION = (
    "Contains information licensed under the "
    "[Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). "
    "Source: [Job Postings Advertised on Canada's National Job Bank Website]"
    "(https://open.canada.ca/data/en/dataset/ea639e28-c0fc-48bf-b5dd-b8899bd43072), "
    "Employment and Social Development Canada."
)


def _cell(value: object, column: str) -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        if column.endswith("_pct") or column == "pct":
            return f"{value:.1f}%"
        if value.is_integer():
            return f"{int(value):,}"
        return f"{value:,.2f}"
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}"
    return str(value).replace("|", "\\|")


#: Column-name words written in capitals in table headers.
ACRONYMS = {"ai": "AI", "ml": "ML", "noc": "NOC", "q1": "Q1", "q3": "Q3"}


def _header(column: str) -> str:
    """``toronto_pct`` -> ``Toronto %``, keeping acronyms: ``ai_ml_pct`` -> ``AI/ML %``."""
    words = [ACRONYMS.get(word, word) for word in column.replace("_pct", "_%").split("_")]
    text = " ".join(words).replace("AI ML", "AI/ML")
    return text[:1].upper() + text[1:]


def render_table(table: Table, figure: str | None = None) -> str:
    lines = [f"## {table.title}", ""]
    if table.notes:
        lines += [f"_{table.notes}_", ""]
    if figure is not None:
        lines += [f"![{table.title}]({figure})", ""]
    if not table.rows:
        return "\n".join([*lines, "No rows."])
    lines.append("| " + " | ".join(_header(c) for c in table.columns) + " |")
    lines.append(
        "| "
        + " | ".join(
            "---:" if isinstance(value, int | float) and not isinstance(value, bool) else "---"
            for value in table.rows[0]
        )
        + " |"
    )
    for values in table.rows:
        cells = (_cell(v, c) for v, c in zip(values, table.columns, strict=True))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


SUMMARY_TITLE = "Toronto Tech Job Market: SQL Analysis Report"
HISTORY_TITLE = "Toronto Tech Job Market: Four Years of Postings"


def render_report(
    tables: Sequence[Table],
    *,
    title: str = SUMMARY_TITLE,
    command: str = "report",
    queries: str = "analysis",
    generated: date | None = None,
    figures: Mapping[str, str] | None = None,
) -> str:
    """Render every table, with the data attribution the licence requires.

    ``figures`` maps a table name to an image path, relative to the report,
    shown above that table. ``command`` and ``queries`` say which subcommand and
    which folder of SQL files the tables come from.
    """
    figures = figures or {}
    generated = generated or date.today()
    parts = [
        f"# {title}",
        "",
        f"Generated on {generated.isoformat()} by `jobmarket {command}` from the queries in "
        f"[`src/jobmarket/sql/{queries}`](../src/jobmarket/sql/{queries}). Salaries are in CAD.",
        "",
    ]
    for table in tables:
        parts += [render_table(table, figures.get(table.name)), ""]
    parts += ["---", "", ATTRIBUTION, ""]
    return "\n".join(parts)
