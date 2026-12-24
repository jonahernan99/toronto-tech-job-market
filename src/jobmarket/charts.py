"""Static PNG charts for the Markdown report.

Each chart is drawn from an analysis table, so the numbers on the chart and in
the table beside it always agree. Styling follows a validated categorical
palette (blue for the Toronto Region, orange for the comparison series),
hairline grids, one value axis per chart, and a legend plus direct labels so
identity never depends on color alone. Requires the ``charts`` extra.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from jobmarket.analysis import Table

TORONTO = "#2a78d6"  # categorical slot 1
COMPARISON = "#eb6834"  # categorical slot 2
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"


def _rows(table: Table) -> list[dict]:
    return [dict(zip(table.columns, values, strict=True)) for values in table.rows]


def _style(ax, *, value_axis: str) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK_SECONDARY, labelsize=9, length=0)
    ax.grid(axis=value_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _finish(fig, ax, title: str, subtitle: str, path: Path, *, tight_bbox: bool = False) -> Path:
    """Add the title and subtitle and save; ``tight_bbox`` keeps a legend outside the axes."""
    ax.set_title(title, loc="left", color=INK, fontsize=12, fontweight="bold", pad=24)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, color=INK_SECONDARY, fontsize=9)
    fig.tight_layout()
    extra = {"bbox_inches": "tight", "pad_inches": 0.2} if tight_bbox else {}
    fig.savefig(path, dpi=150, facecolor=SURFACE, **extra)
    return path


def salary_by_family(table: Table, path: Path) -> Path:
    import matplotlib.pyplot as plt

    rows = sorted(_rows(table), key=lambda r: r["toronto_median"] or 0)
    families = [r["family"] for r in rows]
    toronto = [(r["toronto_median"] or 0) / 1000 for r in rows]
    rest = [(r["rest_of_canada_median"] or 0) / 1000 for r in rows]
    positions = range(len(rows))
    height = 0.36

    fig, ax = plt.subplots(figsize=(8, 4.6), facecolor=SURFACE)
    _style(ax, value_axis="x")
    bars_t = ax.barh(
        [p + height / 2 + 0.02 for p in positions],
        toronto,
        height,
        color=TORONTO,
        label="Toronto Region",
    )
    bars_r = ax.barh(
        [p - height / 2 - 0.02 for p in positions],
        rest,
        height,
        color=COMPARISON,
        label="Rest of Canada",
    )
    for bars in (bars_t, bars_r):
        ax.bar_label(
            bars,
            labels=[f"${b.get_width():.0f}k" for b in bars],
            padding=4,
            color=INK_SECONDARY,
            fontsize=8,
        )
    ax.set_yticks(list(positions), families, color=INK)
    ax.set_xlabel("Median annual salary (CAD, thousands)", color=MUTED, fontsize=9)
    ax.set_xlim(0, max(toronto + rest) * 1.15)
    ax.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=INK_SECONDARY)
    return _finish(
        fig,
        ax,
        "Advertised salaries are higher in Toronto",
        "All postings, including external job boards' repeated ranges; median per posting",
        path,
    )


def monthly_trend(table: Table, path: Path) -> Path:
    import matplotlib.pyplot as plt

    rows = _rows(table)
    months = [r["month"] for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4), facecolor=SURFACE)
    _style(ax, value_axis="y")
    for column, color, label in (
        ("canada_postings", COMPARISON, "Canada"),
        ("toronto_postings", TORONTO, "Toronto Region"),
    ):
        values = [r[column] for r in rows]
        ax.plot(months, values, color=color, linewidth=2, marker="o", markersize=5, label=label)
        ax.annotate(
            f"{label}: {values[-1]:,}",
            (len(months) - 1, values[-1]),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            color=INK_SECONDARY,
            fontsize=8,
        )
    ax.set_ylim(0, max(r["canada_postings"] for r in rows) * 1.15)
    ax.set_ylabel("Distinct tech postings", color=MUTED, fontsize=9)
    ax.set_xlim(-0.5, len(months) + 1.5)
    ax.tick_params(axis="x", rotation=45)
    ax.legend(loc="lower left", frameon=False, fontsize=9, labelcolor=INK_SECONDARY)
    return _finish(
        fig,
        ax,
        "Monthly tech postings on Job Bank",
        "Toronto Region vs. all of Canada, distinct postings per monthly file",
        path,
    )


def education(table: Table, path: Path) -> Path:
    import matplotlib.pyplot as plt

    rows = list(reversed(_rows(table)))  # barh draws upwards: lowest level ends up on top
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(rows) + 1.6), facecolor=SURFACE)
    _style(ax, value_axis="x")
    bars = ax.barh([r["education"] for r in rows], [r["pct"] for r in rows], 0.6, color=TORONTO)
    ax.bar_label(
        bars, labels=[f"{r['pct']:.0f}%" for r in rows], padding=4, color=INK_SECONDARY, fontsize=8
    )
    ax.tick_params(axis="y", colors=INK)
    ax.set_xlabel(
        "Share of Toronto Region tech postings stating education (%)", color=MUTED, fontsize=9
    )
    ax.set_xlim(0, max(r["pct"] for r in rows) * 1.15)
    return _finish(
        fig,
        ax,
        "Education asked for in Toronto tech postings",
        "Direct employer postings only, ordered from lowest to highest level",
        path,
    )


def salary_by_experience(table: Table, path: Path) -> Path:
    import matplotlib.pyplot as plt

    rows = list(reversed(_rows(table)))  # least experience ends up on top
    positions = range(len(rows))
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(rows) + 1.6), facecolor=SURFACE)
    _style(ax, value_axis="x")
    for y, r in zip(positions, rows, strict=True):
        ax.plot(
            [r["p25"] / 1000, r["p75"] / 1000],
            [y, y],
            color=TORONTO,
            linewidth=6,
            alpha=0.3,
            solid_capstyle="round",
        )
        ax.plot(r["median"] / 1000, y, "o", color=TORONTO, markersize=8)
        ax.annotate(
            f"${r['median'] / 1000:.0f}k",
            (r["p75"] / 1000, y),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            color=INK_SECONDARY,
            fontsize=8,
        )
    ax.set_yticks(list(positions), [r["experience"] for r in rows], color=INK)
    ax.set_xlabel(
        "Annual salary (CAD, thousands): dot = median, bar = middle half of postings",
        color=MUTED,
        fontsize=9,
    )
    ax.set_xlim(
        min(r["p25"] for r in rows) / 1000 * 0.85, max(r["p75"] for r in rows) / 1000 * 1.12
    )
    return _finish(
        fig,
        ax,
        "Pay rises with the experience asked for",
        "Toronto Region tech postings published directly by employers",
        path,
    )


#: Display names for economic regions whose official name hides the city.
REGION_LABELS = {"Lower Mainland–Southwest Region": "Vancouver (Lower Mainland)"}


def region_label(region: str) -> str:
    return REGION_LABELS.get(region, region.removesuffix(" Region"))


def _dumbbell(rows, labels, *, focus, other, count, focus_name, other_name, title, subtitle, path):
    """One row per category: a ``focus`` median (blue, labelled) joined to an ``other`` median.

    Rows are drawn top to bottom in the order given; missing medians are skipped.
    """
    import matplotlib.pyplot as plt

    rows, labels = list(reversed(rows)), list(reversed(labels))
    positions = list(range(len(rows)))
    fig, ax = plt.subplots(figsize=(8, 0.55 * len(rows) + 1.8), facecolor=SURFACE)
    _style(ax, value_axis="x")
    for y, r in zip(positions, rows, strict=True):
        values = [v / 1000 for v in (r[focus], r[other]) if v is not None]
        if len(values) == 2:
            ax.plot(values, [y, y], color=AXIS, linewidth=2, zorder=1)
        if r[other] is not None:
            ax.plot(r[other] / 1000, y, "o", color=COMPARISON, markersize=8, zorder=2)
        if r[focus] is not None:
            ax.plot(r[focus] / 1000, y, "o", color=TORONTO, markersize=8, zorder=3)
            ax.annotate(
                f"${r[focus] / 1000:.0f}k ({r[count]:,})",
                (min(values), y),
                xytext=(-8, 0),
                textcoords="offset points",
                ha="right",
                va="center",
                color=INK_SECONDARY,
                fontsize=8,
            )
    ax.set_yticks(positions, labels, color=INK)
    medians = [v for r in rows for v in (r[focus], r[other]) if v is not None]
    ax.set_xlim(min(medians) / 1000 - 22, max(medians) / 1000 + 4)
    ax.set_xlabel("Median annual salary (CAD, thousands)", color=MUTED, fontsize=9)
    ax.plot([], [], "o", color=TORONTO, label=focus_name)
    ax.plot([], [], "o", color=COMPARISON, label=other_name)
    # Below the axis, so it never covers the bottom row.
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
        ncol=2,
        frameon=False,
        fontsize=9,
        labelcolor=INK_SECONDARY,
    )
    return _finish(fig, ax, title, subtitle, path, tight_bbox=True)


def tech_hubs(table: Table, path: Path) -> Path:
    rows = _rows(table)
    return _dumbbell(
        rows,
        [f"{region_label(r['region'])}  ({r['postings']:,})" for r in rows],
        focus="median_direct",
        other="median_all",
        count="direct_salaries",
        focus_name="Direct employer postings (salaries counted)",
        other_name="All postings",
        title="Toronto leads in postings; its lead in direct pay is small",
        subtitle="The eight regions with the most distinct tech postings (count in brackets)",
        path=path,
    )


def title_levels(table: Table, path: Path) -> Path:
    rows = _rows(table)
    return _dumbbell(
        rows,
        [f"{r['level']}  ({r['postings']:,})" for r in rows],
        focus="median_non_template",
        other="median_all",
        count="non_template_postings",
        focus_name="Without template ranges (postings counted)",
        other_name="All postings",
        title="Template ranges hide the pay gap between levels",
        subtitle="Toronto tech postings from external job boards, by level word in the title",
        path=path,
    )


def _paired_shares(rows, labels, *, xlabel, title, subtitle, path):
    """One row per category: Toronto's share (blue) above the rest of Canada's (orange).

    Rows are drawn top to bottom in the order given, each bar labelled with its percentage.
    """
    import matplotlib.pyplot as plt

    rows, labels = list(reversed(rows)), list(reversed(labels))
    positions = range(len(rows))
    height = 0.36
    fig, ax = plt.subplots(figsize=(9, 0.48 * len(rows) + 1.8), facecolor=SURFACE)
    _style(ax, value_axis="x")
    for offset, column, color, label in (
        (height / 2 + 0.02, "toronto_pct", TORONTO, "Toronto Region"),
        (-height / 2 - 0.02, "rest_pct", COMPARISON, "Rest of Canada"),
    ):
        bars = ax.barh(
            [p + offset for p in positions],
            [r[column] or 0 for r in rows],
            height,
            color=color,
            label=label,
        )
        ax.bar_label(
            bars,
            labels=[f"{b.get_width():.0f}%" for b in bars],
            padding=4,
            color=INK_SECONDARY,
            fontsize=8,
        )
    ax.set_yticks(list(positions), labels, color=INK, fontsize=8)
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    ax.set_xlim(0, max(max(r["toronto_pct"] or 0, r["rest_pct"] or 0) for r in rows) * 1.15)
    ax.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=INK_SECONDARY)
    return _finish(fig, ax, title, subtitle, path)


def direct_industries(table: Table, path: Path) -> Path:
    rows = _rows(table)  # largest Toronto industry first
    return _paired_shares(
        rows,
        [r["industry"] for r in rows],
        xlabel="Share of direct employer tech postings with an industry (%)",
        title="Who posts tech jobs on Job Bank directly",
        subtitle="Industry (NAICS sector) of direct employer postings; ten largest in Toronto",
        path=path,
    )


def specialties(table: Table, path: Path) -> Path:
    rows = _rows(table)
    return _paired_shares(
        rows,
        [r["specialty"] for r in rows],
        xlabel="Share of job board tech postings (%)",
        title="Toronto titles name cloud, AI and QA more often; elsewhere, IT support",
        subtitle="Specialty named in the employer's title, external job board postings",
        path=path,
    )


def direct_family_gaps(table: Table, path: Path) -> Path | None:
    """One row per family: the gap as a dot, its 95% interval as a bar, and a line at zero.

    Families with too few salaries for an interval are left out; with none left, no chart.
    """
    import matplotlib.pyplot as plt

    rows = [r for r in _rows(table) if r["gap"] is not None]
    if not rows:
        return None
    rows.sort(key=lambda r: r["gap"])  # the axis draws upwards: largest gap on top
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(rows) + 1.8), facecolor=SURFACE)
    _style(ax, value_axis="x")
    ax.axvline(0, color=INK_SECONDARY, linewidth=1, zorder=1)
    for y, r in enumerate(rows):
        # Filled dots exclude zero; hollow ones do not, so the reading is not color alone.
        clear = r["interval_low"] > 0 or r["interval_high"] < 0
        ax.plot(
            [r["interval_low"] / 1000, r["interval_high"] / 1000],
            [y, y],
            color=TORONTO,
            linewidth=6,
            alpha=0.3,
            solid_capstyle="round",
            zorder=2,
        )
        ax.plot(
            r["gap"] / 1000,
            y,
            "o",
            markersize=8,
            markeredgewidth=2,
            markeredgecolor=TORONTO,
            markerfacecolor=TORONTO if clear else SURFACE,
            zorder=3,
        )
        ax.annotate(
            f"{r['gap'] / 1000:+.1f}k".replace("+", "+$").replace("-", "\u2212$"),
            (r["interval_high"] / 1000, y),
            xytext=(10, 0),
            textcoords="offset points",
            va="center",
            color=INK_SECONDARY,
            fontsize=8,
        )
    ax.set_yticks(
        range(len(rows)),
        [f"{r['family']}  ({r['toronto_salaries']:,} vs. {r['rest_salaries']:,})" for r in rows],
        color=INK,
    )
    ax.set_ylim(-0.6, len(rows) - 0.4)
    low = min(r["interval_low"] for r in rows) / 1000
    high = max(r["interval_high"] for r in rows) / 1000
    ax.set_xlim(min(low, 0) - 1.5, max(high, 0) + 4)
    ax.set_xlabel(
        "Toronto median minus rest of Canada (CAD, thousands): dot = gap, bar = 95% interval",
        color=MUTED,
        fontsize=9,
    )
    clear = [r["family"].lower() for r in rows if r["interval_low"] > 0]
    title = (
        f"Toronto clearly pays more only in {' and '.join(clear)}"
        if clear
        else "No family clearly pays more in Toronto in direct postings"
    )
    return _finish(
        fig,
        ax,
        title,
        "Direct employer postings (salaries in brackets); hollow dots: the interval includes zero",
        path,
        tight_bbox=True,
    )


def history_monthly(table: Table, path: Path) -> Path:
    """Two stacked panels with their own scale: direct postings above, job boards below."""
    import matplotlib.pyplot as plt

    rows = _rows(table)
    months = [r["month"] for r in rows]
    fig, axes = plt.subplots(2, 1, figsize=(9, 6.4), sharex=True, facecolor=SURFACE)
    for ax, source in (
        (axes[0], "direct"),
        (axes[1], "job_board"),
    ):
        _style(ax, value_axis="y")
        for place, color, label in (
            ("canada", COMPARISON, "Canada"),
            ("toronto", TORONTO, "Toronto Region"),
        ):
            values = [r[f"{source}_{place}"] for r in rows]
            ax.plot(range(len(rows)), values, color=color, linewidth=2, label=label)
            ax.annotate(
                f"{values[-1]:,}",
                (len(rows) - 1, values[-1]),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                color=INK_SECONDARY,
                fontsize=8,
            )
        ax.set_ylim(0, max(r[f"{source}_canada"] for r in rows) * 1.12)
        ax.set_ylabel("Tech postings per month", color=MUTED, fontsize=9)
    ticks = [i for i, month in enumerate(months) if month.endswith(("-01", "-07"))]
    axes[1].set_xticks(ticks, [months[i] for i in ticks])
    axes[1].set_xlim(-0.5, len(rows) + 2)
    axes[0].legend(loc="upper right", frameon=False, fontsize=9, labelcolor=INK_SECONDARY)
    axes[1].set_title("Copied from external job boards", loc="left", color=INK, fontsize=10)
    return _finish(
        fig,
        axes[0],
        "Tech postings on Job Bank since 2023, by source",
        "Posted by employers directly (distinct postings per monthly file; scales differ)",
        path,
    )


def history_experience(table: Table, path: Path) -> Path:
    """Share of direct postings asking for under 2 years: tech against other occupations."""
    import matplotlib.pyplot as plt

    rows = _rows(table)
    positions = range(len(rows))
    fig, ax = plt.subplots(figsize=(8, 4), facecolor=SURFACE)
    _style(ax, value_axis="y")
    for column, color, label in (
        ("other_occupations_under_2_years_pct", COMPARISON, "All other occupations"),
        ("under_2_years_pct", TORONTO, "Tech occupations"),
    ):
        values = [r[column] or 0 for r in rows]
        ax.plot(positions, values, color=color, linewidth=2, marker="o", markersize=8, label=label)
        for x, value in zip(positions, values, strict=True):
            ax.annotate(
                f"{value:.0f}%",
                (x, value),
                xytext=(0, 9),
                textcoords="offset points",
                ha="center",
                color=INK_SECONDARY,
                fontsize=8,
            )
    ax.set_xticks(list(positions), [f"Year {r['year']}" for r in rows])
    ax.set_xlim(-0.4, len(rows) - 0.6)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Postings asking for under 2 years (%)", color=MUTED, fontsize=9)
    ax.legend(loc="lower left", frameon=False, fontsize=9, labelcolor=INK_SECONDARY)
    return _finish(
        fig,
        ax,
        "Direct postings open to people with little experience",
        "Share asking for less than 2 years of experience, Canada, direct employer postings",
        path,
    )


def _event_position(day, months: list[str]) -> float | None:
    """Where a date falls on an axis of monthly points, between the months it lies in."""
    import calendar

    key = day.strftime("%Y-%m")
    if key not in months:
        return None
    length = calendar.monthrange(day.year, day.month)[1]
    return months.index(key) + (day.day - 1) / length


def direct_levels(table: Table, path: Path) -> Path:
    """Small multiples: each series with its fitted level, and the rule changes as lines."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter

    from jobmarket.timeline import load_events

    rows = _rows(table)
    months = [r["month"] for r in rows]
    panels = (
        ("tech", "Tech occupations, Canada"),
        ("toronto_tech", "Tech occupations, Toronto Region"),
        ("other", "All other occupations, Canada"),
    )
    fig, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True, facecolor=SURFACE)
    events = [(e.number, _event_position(e.day, months)) for e in load_events()]
    events = [(number, x) for number, x in events if x is not None]
    for ax, (column, name) in zip(axes, panels, strict=True):
        _style(ax, value_axis="y")
        for _, x in events:
            ax.axvline(x, color=AXIS, linewidth=1, linestyle=(0, (3, 3)), zorder=0)
        counts = [r[column] for r in rows]
        levels = [r[f"{column}_level"] for r in rows]
        ax.plot(range(len(rows)), counts, color=TORONTO, linewidth=2, label="Postings per month")
        ax.step(
            range(len(rows)),
            levels,
            where="mid",
            color=COMPARISON,
            linewidth=2,
            label="Fitted level",
        )
        ax.set_ylim(0, max(counts) * 1.25)
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.text(0.01, 0.95, name, transform=ax.transAxes, color=INK, fontsize=10, va="top")
        ax.set_ylabel("Direct postings", color=MUTED, fontsize=9)
    for number, x in events:
        axes[0].text(
            x,
            0.95,
            str(number),
            transform=axes[0].get_xaxis_transform(),
            ha="center",
            va="top",
            color=INK_SECONDARY,
            fontsize=8,
            bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1},
        )
    ticks = [i for i, month in enumerate(months) if month.endswith(("-01", "-07"))]
    axes[-1].set_xticks(ticks, [months[i] for i in ticks])
    axes[-1].set_xlim(-0.5, len(rows) - 0.5)
    axes[-1].legend(loc="lower left", frameon=False, fontsize=9, labelcolor=INK_SECONDARY)
    return _finish(
        fig,
        axes[0],
        "Direct postings moved down in steps",
        "Distinct postings per month; dashed lines: federal rule changes, numbered as in the "
        "rule-change table",
        path,
    )


#: Analysis table name -> (chart function, file name)
CHARTS = {
    "03_salary_by_family": (salary_by_family, "salary_by_family.png"),
    "05_monthly_trend": (monthly_trend, "monthly_trend.png"),
    "06_toronto_education": (education, "education.png"),
    "09_toronto_salary_by_experience": (salary_by_experience, "salary_by_experience.png"),
    "12_tech_hubs": (tech_hubs, "tech_hubs.png"),
    "13_direct_industries": (direct_industries, "direct_industries.png"),
    "15_toronto_salary_by_title_level": (title_levels, "title_levels.png"),
    "17_specialties": (specialties, "specialties.png"),
    "21_direct_family_gaps": (direct_family_gaps, "direct_family_gaps.png"),
    "05_direct_experience": (history_experience, "history_experience.png"),
    "09_monthly": (history_monthly, "history_monthly.png"),
    "12_direct_levels": (direct_levels, "direct_levels.png"),
}


def render_charts(tables: Sequence[Table], out_dir: str | Path) -> dict[str, Path]:
    """Draw every chart whose table is present and has rows; return name -> file."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    for table in tables:
        if table.name not in CHARTS or not table.rows:
            continue
        draw, filename = CHARTS[table.name]
        path = draw(table, out_dir / filename)
        plt.close("all")
        if path is not None:
            written[table.name] = path
    return written
