"""Command-line interface: jobmarket download, build, report, history, export and more."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

import duckdb

from jobmarket import audit, sources
from jobmarket.analysis import Table, run_analysis, run_history
from jobmarket.charts import render_charts
from jobmarket.database import apply_staging, build_database
from jobmarket.export import export_postings
from jobmarket.report import HISTORY_TITLE, render_report
from jobmarket.timeline import timeline_tables
from jobmarket.uncertainty import gap_tables

EXIT_OK = 0
EXIT_ERROR = 2
DEFAULT_AUDIT = Path("audit/title_audit.csv")


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jobmarket", description="Download and analyze Job Bank open data."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    download = commands.add_parser("download", help="Download the latest monthly files")
    download.add_argument(
        "--last", type=_positive_int, default=12, metavar="N", help="Most recent N months"
    )
    download.add_argument("--dest", type=Path, default=Path("data/raw"), help="Output folder")
    download.add_argument("--overwrite", action="store_true", help="Download existing files again")

    build = commands.add_parser("build", help="Load downloaded files into DuckDB")
    build.add_argument("--raw", type=Path, default=Path("data/raw"), help="Folder of YYYY-MM.csv")
    build.add_argument("--db", type=Path, default=Path("data/jobmarket.duckdb"), help="Database")
    build.add_argument(
        "--last",
        type=_positive_int,
        metavar="N",
        help="Load only the most recent N monthly files (default: all in the folder)",
    )

    report = commands.add_parser("report", help="Run the SQL analysis and write a Markdown report")
    report.add_argument("--db", type=Path, default=Path("data/jobmarket.duckdb"), help="Database")
    report.add_argument("--out", type=Path, default=Path("reports/summary.md"), help="Report file")
    report.add_argument("--no-charts", action="store_true", help="Skip the PNG charts")
    report.add_argument(
        "--audit",
        type=Path,
        default=DEFAULT_AUDIT,
        help=f"Labelled title audit added to the report if it exists (default: {DEFAULT_AUDIT})",
    )

    history = commands.add_parser(
        "history", help="Compare years, on a database built from several years of files"
    )
    history.add_argument("--db", type=Path, default=Path("data/history.duckdb"), help="Database")
    history.add_argument("--out", type=Path, default=Path("reports/history.md"), help="Report file")
    history.add_argument("--no-charts", action="store_true", help="Skip the PNG charts")

    export = commands.add_parser("export", help="Write one CSV row per tech posting")
    export.add_argument("--db", type=Path, default=Path("data/jobmarket.duckdb"), help="Database")
    export.add_argument(
        "--out", type=Path, default=Path("dashboard/data/tech_postings.csv"), help="CSV file"
    )

    refresh = commands.add_parser(
        "refresh",
        help="Download the latest months, rebuild, and regenerate the report and the extract",
    )
    refresh.add_argument(
        "--last", type=_positive_int, default=12, metavar="N", help="Most recent N months"
    )
    refresh.add_argument("--raw", type=Path, default=Path("data/raw"), help="Folder of YYYY-MM.csv")
    refresh.add_argument("--db", type=Path, default=Path("data/jobmarket.duckdb"), help="Database")
    refresh.add_argument(
        "--report", type=Path, default=Path("reports/summary.md"), help="Report file"
    )
    refresh.add_argument(
        "--extract",
        type=Path,
        default=Path("dashboard/data/tech_postings.csv"),
        help="Dashboard CSV file",
    )
    refresh.add_argument("--no-charts", action="store_true", help="Skip the PNG charts")

    sample = commands.add_parser(
        "audit-sample", help="Draw Toronto tech postings whose titles are labelled by hand"
    )
    sample.add_argument("--db", type=Path, default=Path("data/jobmarket.duckdb"), help="Database")
    sample.add_argument("--n", type=_positive_int, default=300, help="Postings to draw")
    sample.add_argument("--out", type=Path, required=True, help="CSV to fill in")

    summary = commands.add_parser(
        "audit-summary", help="Share of labelled postings that are not tech jobs"
    )
    summary.add_argument("--labels", type=Path, required=True, help="Labelled sample CSV")
    summary.add_argument("--out", type=Path, help="Write the summary as JSON")
    return parser


def _run_download(args: argparse.Namespace) -> int:
    files = sources.parse_monthly_files(sources.fetch_package())[-args.last :]
    for file in files:
        path = sources.download(file, args.dest, overwrite=args.overwrite)
        print(f"{file.label}  {path}", flush=True)
    return EXIT_OK


def _run_build(args: argparse.Namespace) -> int:
    files = sorted(args.raw.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].csv"))
    if not files:
        print(f"error: no YYYY-MM.csv files in {args.raw}", file=sys.stderr)
        return EXIT_ERROR
    if args.last is not None:
        files = files[-args.last :]
    print(f"Months: {files[0].stem} to {files[-1].stem}")
    args.db.parent.mkdir(parents=True, exist_ok=True)
    con = build_database(files, args.db)
    rows, months, tech, toronto_tech = con.sql(
        """
        select count(*), count(distinct source_month),
               count(*) filter (where is_tech),
               count(*) filter (where is_tech and is_toronto)
        from postings
        """
    ).fetchall()[0]
    con.close()
    print(f"Loaded {rows:,} postings from {months} months into {args.db}")
    print(f"Tech postings: {tech:,} in Canada, {toronto_tech:,} in the Toronto Region")
    return EXIT_OK


def _run_report(args: argparse.Namespace) -> int:
    if not args.db.exists():
        print(f"error: {args.db} not found; run `jobmarket build` first", file=sys.stderr)
        return EXIT_ERROR
    con = duckdb.connect(str(args.db))
    try:
        apply_staging(con)
        tables = run_analysis(con)
        if args.audit is not None and args.audit.exists():
            tables += audit.report_tables(con, audit.read_labels(args.audit))
        tables += gap_tables(con)
    finally:
        con.close()
    _write_report(tables, args.out, charts=not args.no_charts)
    return EXIT_OK


def _run_history(args: argparse.Namespace) -> int:
    if not args.db.exists():
        print(
            f"error: {args.db} not found; run `jobmarket build --db {args.db}` on several "
            "years of files first",
            file=sys.stderr,
        )
        return EXIT_ERROR
    con = duckdb.connect(str(args.db))
    try:
        apply_staging(con)
        ((months,),) = con.sql("select count(distinct source_month) from postings").fetchall()
        if months <= 24:
            print(
                f"error: {args.db} holds {months} months; the history compares the latest "
                "year with two years earlier and needs more than 24",
                file=sys.stderr,
            )
            return EXIT_ERROR
        tables = run_history(con) + timeline_tables(con)
    finally:
        con.close()
    _write_report(
        tables,
        args.out,
        charts=not args.no_charts,
        title=HISTORY_TITLE,
        command="history",
        queries="history",
    )
    return EXIT_OK


def _write_report(tables: list[Table], out: Path, *, charts: bool, **text: str) -> None:
    """Draw the charts next to ``out`` and write the Markdown report."""
    out.parent.mkdir(parents=True, exist_ok=True)
    figures: dict[str, str] = {}
    if charts:
        try:
            written = render_charts(tables, out.parent / "figures")
        except ImportError:
            print("warning: matplotlib is not installed, skipping charts", file=sys.stderr)
        else:
            figures = {name: f"figures/{path.name}" for name, path in written.items()}
    out.write_text(render_report(tables, figures=figures, **text), encoding="utf-8")
    print(f"Wrote {len(tables)} tables and {len(figures)} charts to {out}")


def _run_export(args: argparse.Namespace) -> int:
    if not args.db.exists():
        print(f"error: {args.db} not found; run `jobmarket build` first", file=sys.stderr)
        return EXIT_ERROR
    con = duckdb.connect(str(args.db))
    try:
        apply_staging(con)
        rows = export_postings(con, args.out)
    finally:
        con.close()
    print(f"Wrote {rows:,} rows, one per tech posting and economic region, to {args.out}")
    return EXIT_OK


def _run_refresh(args: argparse.Namespace) -> int:
    """Download, build from the same N most recent months, report and export, stopping on error.

    Older monthly files left in the raw folder are not loaded, so the analysis
    always covers exactly N months.
    """
    steps = [
        (_run_download, argparse.Namespace(last=args.last, dest=args.raw, overwrite=False)),
        (_run_build, argparse.Namespace(raw=args.raw, db=args.db, last=args.last)),
        (
            _run_report,
            argparse.Namespace(
                db=args.db, out=args.report, no_charts=args.no_charts, audit=DEFAULT_AUDIT
            ),
        ),
        (_run_export, argparse.Namespace(db=args.db, out=args.extract)),
    ]
    for step, step_args in steps:
        code = step(step_args)
        if code != EXIT_OK:
            return code
    print("Refreshed. Check the figures quoted in the README against the new report.")
    return EXIT_OK


def _run_audit_sample(args: argparse.Namespace) -> int:
    if not args.db.exists():
        print(f"error: {args.db} not found; run `jobmarket build` first", file=sys.stderr)
        return EXIT_ERROR
    con = duckdb.connect(str(args.db))
    try:
        apply_staging(con)
        rows = audit.draw_sample(con, args.n)
    finally:
        con.close()
    count = audit.write_sample(rows, args.out)
    print(f"Wrote {count} postings to {args.out}; fill in label and reason")
    return EXIT_OK


def _run_audit_summary(args: argparse.Namespace) -> int:
    summary = audit.summarize(audit.read_labels(args.labels))
    overall = summary["overall"]
    low, high = overall["not_tech_interval"]
    print(
        f"{overall['not_tech']} of {overall['postings']} sampled postings are not tech jobs: "
        f"{overall['not_tech_share']:.1%} (95% CI {low:.1%} to {high:.1%}); "
        f"{overall['unclear']} unclear"
    )
    print("Reasons:", ", ".join(f"{k} {v}" for k, v in summary["reasons"].items()))
    for title, key in (("By family", "by_family"), ("By NOC code", "by_noc")):
        print(f"{title}:")
        for name, share in summary[key].items():
            low, high = share["not_tech_interval"]
            print(
                f"  {name:<20} {share['not_tech']:>3}/{share['postings']:<3} not tech "
                f"({share['not_tech_share']:.0%}, {low:.0%} to {high:.0%})"
            )
    gigs = summary["title_rules"]["ai_training_gig"]
    print(
        f"Title rules: the AI training gig rule flags {gigs['both']} of {gigs['labelled']} "
        f"labelled gigs and {len(gigs['flagged_not_labelled'])} other postings"
    )
    for group, share in summary["title_rules"]["by_rule"].items():
        low, high = share["not_tech_interval"]
        print(
            f"  {group:<20} {share['not_tech']:>3}/{share['postings']:<3} not tech "
            f"({share['not_tech_share']:.0%}, {low:.0%} to {high:.0%})"
        )
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {
        "download": _run_download,
        "build": _run_build,
        "report": _run_report,
        "history": _run_history,
        "export": _run_export,
        "refresh": _run_refresh,
        "audit-sample": _run_audit_sample,
        "audit-summary": _run_audit_summary,
    }
    try:
        return handlers[args.command](args)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
