"""Run the SQL queries in ``sql/analysis`` and ``sql/history`` against the ``postings`` view.

Each query lives in its own ``.sql`` file so it can be read and run on its own
in any DuckDB client. The first comment line holds the title
(``-- Title: ...``) and the following comment lines describe the method.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import resources

import duckdb


@dataclass(frozen=True)
class Table:
    """The result of one analysis query."""

    name: str
    title: str
    notes: str
    columns: tuple[str, ...]
    rows: list[tuple]


@dataclass(frozen=True)
class Query:
    name: str
    title: str
    notes: str
    sql: str


def _parse(name: str, sql: str) -> Query:
    title, notes = name, []
    for line in sql.splitlines():
        if not line.startswith("--"):
            break
        text = line.removeprefix("--").strip()
        if text.startswith("Title:"):
            title = text.removeprefix("Title:").strip()
        elif text:
            notes.append(text)
    return Query(name=name, title=title, notes=" ".join(notes), sql=sql)


def load_queries(name: str = "analysis") -> list[Query]:
    """Load the bundled queries of ``sql/<name>`` in file-name order."""
    folder = resources.files("jobmarket").joinpath(f"sql/{name}")
    files = sorted(
        (entry for entry in folder.iterdir() if entry.name.endswith(".sql")),
        key=lambda entry: entry.name,
    )
    return [_parse(entry.name.removesuffix(".sql"), entry.read_text("utf-8")) for entry in files]


def _run(con: duckdb.DuckDBPyConnection, queries: list[Query]) -> list[Table]:
    tables = []
    for query in queries:
        relation = con.sql(query.sql)
        tables.append(
            Table(
                name=query.name,
                title=query.title,
                notes=query.notes,
                columns=tuple(relation.columns),
                rows=relation.fetchall(),
            )
        )
    return tables


def run_analysis(con: duckdb.DuckDBPyConnection) -> list[Table]:
    """Run every analysis query and return the results in order."""
    return _run(con, load_queries())


#: ``postings`` with its 12-month year, counted back from the latest month loaded.
HISTORY_VIEW = """
create or replace temp view history_postings as
with latest as (select max(source_month) as month from postings)
select
    p.*,
    date_diff('month', p.source_month, latest.month) as months_ago,
    months_ago // 12 as years_ago,
    'to ' || strftime(latest.month - to_months(12 * cast(years_ago as integer)), '%b %Y') as year
from postings as p, latest
"""


def run_history(con: duckdb.DuckDBPyConnection) -> list[Table]:
    """Run the multi-year queries; meaningful on a database built from several years."""
    con.execute(HISTORY_VIEW)
    return _run(con, load_queries("history"))
