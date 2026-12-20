"""Load monthly Job Bank files into DuckDB and expose a clean ``postings`` view."""

from __future__ import annotations

import codecs
import re
import shutil
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import duckdb

from jobmarket.levels import EDUCATION_LEVELS, EXPERIENCE_LEVELS
from jobmarket.occupations import TECH_OCCUPATIONS
from jobmarket.specialties import specialty_sql

#: Raw columns the staging view needs, after collapsing repeated whitespace
#: (the source spells one of them "Economic  Region", with two spaces).
REQUIRED_COLUMNS = (
    "WIC Job Location Snapshot ID",
    "Job Title",
    "Original Job Title",
    "NOC21 Code",
    "NOC21 Code Name",
    "External Indicator",
    "First Posting Date",
    "Vacancy Count",
    "Education LOS",
    "Experience Level",
    "NAICS",
    "Province/Territory",
    "City",
    "Economic Region",
    "Employment Type",
    "Employment Term",
    "Salary Per",
    "Salary Minimum",
    "Salary Maximum",
    "Hours Per",
    "Hours Minimum",
    "Hours Maximum",
)

#: Row identifier; the files for June to September 2024 were published without it.
ID_COLUMN = "WIC Job Location Snapshot ID"

_MONTH_FILE_RE = re.compile(r"^\d{4}-\d{2}\.csv$")


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


@dataclass(frozen=True)
class RawFormat:
    """How one monthly file is written."""

    encoding: str
    delimiter: str


UTF16_TABS = RawFormat("utf-16", "\t")


def detect_format(path: str | Path) -> RawFormat:
    """Tell the three formats Job Bank has published apart.

    Most months are UTF-16 with tabs. June to September 2024 are comma-separated:
    June and September in UTF-8, July and August in Windows-1252, where the en dash
    of "Lower Mainland–Southwest Region" is a byte that is not valid UTF-8.
    """
    with Path(path).open("rb") as file:
        start = file.read(4)
        if start.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            return UTF16_TABS
        if start.startswith(codecs.BOM_UTF8):
            return RawFormat("utf-8-sig", ",")
        file.seek(0)
        decoder = codecs.getincrementaldecoder("utf-8")()
        try:
            while chunk := file.read(1 << 20):
                decoder.decode(chunk)
            decoder.decode(b"", final=True)
        except UnicodeDecodeError:
            return RawFormat("cp1252", ",")
    return RawFormat("utf-8", ",")


def _as_utf8(path: Path, encoding: str, folder: Path) -> Path:
    """Copy ``path`` into ``folder`` as UTF-8, under the same name."""
    target = folder / path.name
    with (
        path.open(encoding=encoding, newline="") as source,
        target.open("w", encoding="utf-8", newline="") as out,
    ):
        shutil.copyfileobj(source, out)
    return target


def _import_raw(con: duckdb.DuckDBPyConnection, paths: Sequence[Path]) -> None:
    """Load every file into ``raw_import``, whatever its format, matching columns by name."""
    tabs, commas = [], []
    for path in paths:
        file_format = detect_format(path)
        if file_format == UTF16_TABS:
            tabs.append(path)
        else:
            commas.append((path, file_format.encoding))
    with tempfile.TemporaryDirectory() as folder:
        utf8 = [_as_utf8(path, encoding, Path(folder)) for path, encoding in commas]
        groups = [("utf-16", "\t", tabs), ("utf-8", ",", utf8)]
        selects, parameters = [], []
        for encoding, delimiter, files in groups:
            if files:
                selects.append(
                    f"""
                    select * from read_csv(
                        ?, encoding = '{encoding}', delim = '{delimiter}', header = true,
                        all_varchar = true, union_by_name = true, filename = 'source_file'
                    )
                    """
                )
                parameters.append([str(path) for path in files])
        con.execute(
            "create or replace temp table raw_import as " + " union all by name ".join(selects),
            parameters,
        )


def build_database(
    raw_files: Sequence[str | Path], database: str | Path = ":memory:"
) -> duckdb.DuckDBPyConnection:
    """Load ``YYYY-MM.csv`` files into DuckDB and create the ``postings`` view.

    Formats and columns change between months, so each file's format is
    detected and columns are combined by name rather than by position. Rows of
    files without a row identifier get one made of the month and a row number.
    """
    paths = [Path(path) for path in raw_files]
    if not paths:
        raise ValueError("No raw files given")
    badly_named = [path.name for path in paths if not _MONTH_FILE_RE.match(path.name)]
    if badly_named:
        raise ValueError(f"Raw files must be named YYYY-MM.csv: {', '.join(badly_named)}")

    con = duckdb.connect(str(database))
    _import_raw(con, paths)

    columns = con.sql("select * from raw_import limit 0").columns
    renamed = {" ".join(column.split()): column for column in columns}
    missing = [c for c in REQUIRED_COLUMNS if c not in renamed and c != ID_COLUMN]
    if missing:
        raise ValueError(f"Raw files are missing columns: {', '.join(missing)}")

    select_list = ", ".join(
        f"{_quote(old)} as {_quote(new)}" for new, old in renamed.items() if new != ID_COLUMN
    )
    published_id = _quote(renamed[ID_COLUMN]) if ID_COLUMN in renamed else "null"
    con.execute(
        f"""
        create or replace table raw_postings as
        select
            coalesce(
                {published_id},
                regexp_extract(source_file, '(\\d{{4}}-\\d{{2}})\\.csv$', 1) || ' row '
                    || lpad(cast(row_number() over () as varchar), 8, '0')
            ) as {_quote(ID_COLUMN)},
            {select_list}
        from raw_import
        """
    )
    con.execute("drop table raw_import")

    apply_staging(con)
    return con


def _load_reference_tables(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        "create or replace table occupations "
        "(noc_code varchar primary key, noc_name varchar, family varchar)"
    )
    con.executemany(
        "insert into occupations values (?, ?, ?)",
        [(code, name, family) for code, (name, family) in TECH_OCCUPATIONS.items()],
    )
    for table, levels in (
        ("education_levels", EDUCATION_LEVELS),
        ("experience_levels", EXPERIENCE_LEVELS),
    ):
        con.execute(
            f"create or replace table {table} "
            "(label varchar primary key, short_label varchar, rank integer)"
        )
        con.executemany(
            f"insert into {table} values (?, ?, ?)",
            [(label, short, rank) for label, (short, rank) in levels.items()],
        )


def apply_staging(con: duckdb.DuckDBPyConnection) -> None:
    """(Re)create reference tables and the ``postings`` view.

    Running it on a database built earlier gives it the current columns.
    """
    _load_reference_tables(con)
    staging = resources.files("jobmarket").joinpath("sql/staging.sql").read_text("utf-8")
    con.execute(staging.replace("{title_specialty}", specialty_sql("lower(a.original_title)")))
