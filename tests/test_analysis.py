import pytest
from conftest import row, write_month

from jobmarket.analysis import load_queries, run_analysis
from jobmarket.database import build_database


@pytest.fixture
def con(tmp_path):
    rows = [
        # The same software ad in Toronto and Mississauga (both Toronto Region) and Ottawa.
        row("1", city="Toronto"),
        row("2", city="Mississauga"),
        row("3", city="Ottawa", region="Ottawa Region"),
        # A data scientist in Toronto at $100,000 a year.
        row("4", noc="21211", per="Year", low="100000", high="100000"),
        # A software ad with a yearly salary entered as $25: implausible.
        row("5", per="Year", low="25", high="25"),
        # Not tech.
        row("6", noc="64100"),
    ]
    return build_database([write_month(tmp_path / "2026-10.csv", rows)])


def by_name(tables):
    return {table.name: table for table in tables}


def as_dicts(table):
    return [dict(zip(table.columns, values, strict=True)) for values in table.rows]


def test_every_query_has_a_title_and_notes():
    queries = load_queries()
    assert [q.name[:2] for q in queries] == [f"{i:02d}" for i in range(1, 19)]
    for query in queries:
        assert query.title and query.title != query.name
        assert query.notes


def test_overview_counts_rows_and_distinct_postings(con):
    (overview,) = as_dicts(by_name(run_analysis(con))["01_overview"])
    assert overview == {
        "months": 1,
        "rows": 6,
        "postings": 4,  # rows 1-3 are one ad
        "tech_rows": 5,
        "tech_postings": 3,
        "toronto_tech_rows": 4,
        "toronto_tech_postings": 3,
    }


def test_toronto_share_by_family(con):
    software = next(
        r
        for r in as_dicts(by_name(run_analysis(con))["02_toronto_share_by_family"])
        if r["family"] == "Software"
    )
    assert software == {
        "family": "Software",
        "canada_postings": 2,
        "toronto_postings": 2,
        "toronto_share_pct": 100.0,
    }


def test_salary_medians_skip_implausible_salaries_and_repeated_ads(con):
    salaries = {r["family"]: r for r in as_dicts(by_name(run_analysis(con))["03_salary_by_family"])}
    # Software in Toronto: the repeated ad counts once (30 $/h x 37.5 h x 52 = 58,500);
    # the $25 "yearly" salary is excluded.
    assert salaries["Software"]["toronto_postings"] == 1
    assert salaries["Software"]["toronto_median"] == 58500
    assert salaries["Software"]["rest_postings"] == 1  # the Ottawa copy
    assert salaries["Data"]["toronto_median"] == 100000


def test_salary_quality_counts_implausible_rows(con):
    quality = {r["pay_unit"]: r for r in as_dicts(by_name(run_analysis(con))["08_salary_quality"])}
    assert quality["Year"]["implausible"] == 1
    assert quality["Hour"]["implausible"] == 0


def test_all_queries_run_on_the_fixture(month_files):
    tables = run_analysis(build_database(month_files))
    assert len(tables) == 18
    assert all(table.columns for table in tables)


def test_education_and_experience_tables_are_ordered_by_level(tmp_path):
    rows = [
        row("1", education="Bachelor's degree", experience="5 years or more"),
        row(
            "2",
            education="Secondary (high) school graduation certificate",
            low="31",
            high="31",
            experience="No experience",
        ),
        row(
            "3",
            education="Master's degree",
            low="32",
            high="32",
            experience="2 years to less than 3 years",
        ),
    ]
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    assert [r[0] for r in tables["06_toronto_education"].rows] == [
        "High school",
        "Bachelor's degree",
        "Master's degree",
    ]
    assert [r[0] for r in tables["07_toronto_experience"].rows] == [
        "None",
        "2 to 3 years",
        "5 years or more",
    ]


def test_salary_by_experience_uses_direct_postings_in_level_order(tmp_path):
    rows = [
        row("1", experience="5 years or more", low="60", high="60"),
        row("2", experience="No experience", low="30", high="30"),
        row("3", experience="No experience", low="32", high="32", title="junior developer"),
        # External postings do not report experience, so they are left out.
        row("4", external="1", low="90", high="90"),
    ]
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    experience = as_dicts(tables["09_toronto_salary_by_experience"])
    assert [r["experience"] for r in experience] == ["None", "5 years or more"]
    assert experience[0]["postings"] == 2
    assert experience[0]["median"] == 60500  # 31 $/h x 37.5 h x 52 = 60,450, rounded to $100
    assert experience[1]["median"] == 117000


def test_repeated_wide_ranges_are_counted_by_source(tmp_path):
    rows = []
    # 20 external postings sharing one wide range: a repeated template.
    rows += [
        row(f"w{i}", noc="21211", low="30", high="69.74", external="1", title=f"data scientist {i}")
        for i in range(20)
    ]
    # 19 postings sharing another wide range: below the threshold.
    rows += [
        row(f"n{i}", low="28", high="60", external="1", title=f"developer {i}") for i in range(19)
    ]
    # 20 postings at one round value: repeated, but not a wide range.
    rows += [row(f"r{i}", low="50", high="50", title=f"engineer {i}") for i in range(20)]
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    repeated = {r["source"]: r for r in as_dicts(tables["10_repeated_salary_ranges"])}
    assert repeated["External job boards"]["postings_with_salary"] == 39
    assert repeated["External job boards"]["in_repeated_ranges"] == 20
    assert repeated["Direct employer postings"]["in_repeated_ranges"] == 0
    assert repeated["All"] == {
        "source": "All",
        "postings_with_salary": 59,
        "in_repeated_ranges": 20,
        "repeated_pct": 33.9,
    }


def test_direct_salary_by_family_leaves_out_external_postings(tmp_path):
    rows = [
        row("1"),  # direct, Toronto: 58,500
        row("2", external="1", per="Year", low="150000", high="150000", title="lead developer"),
        row("3", region="Ottawa Region", city="Ottawa", low="40", high="40", title="developer"),
    ]
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    (software,) = as_dicts(tables["11_direct_salary_by_family"])
    assert software == {
        "family": "Software",
        "toronto_postings": 1,
        "toronto_median": 58500,
        "rest_postings": 1,
        "rest_of_canada_median": 78000,
    }


def test_tech_hubs_ranks_regions_and_splits_direct_salaries(tmp_path):
    rows = [
        # Toronto: the same ad in two cities counts once, plus an external posting.
        row("1", city="Toronto"),  # direct, 58,500
        row("2", city="Mississauga"),
        row("3", external="1", per="Year", low="150000", high="150000", title="lead"),
        # The same ad also listed in Ottawa counts once there too.
        row("4", region="Ottawa Region", city="Ottawa"),
        row("5", region="Ottawa Region", city="Ottawa", per="Year", low="25", high="25", title="x"),
    ]
    # Seven more regions with one posting each; the last one alphabetically drops out.
    for i, name in enumerate("ABCDEFG"):
        rows.append(row(f"r{i}", region=f"Region {name}", city=name, title=f"dev {name}"))
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    hubs = as_dicts(tables["12_tech_hubs"])

    assert len(hubs) == 8
    assert [hub["region"] for hub in hubs[:3]] == ["Ottawa Region", "Toronto Region", "Region A"]
    assert "Region G" not in {hub["region"] for hub in hubs}
    toronto = hubs[1]
    assert toronto["postings"] == 2
    assert toronto["direct_pct"] == 50.0
    assert toronto["median_all"] == 104300  # midpoint of 58,500 and 150,000, rounded to $100
    assert (toronto["direct_salaries"], toronto["median_direct"]) == (1, 58500)
    ottawa = hubs[0]
    # The $25 "yearly" salary is implausible and left out of both medians.
    assert (ottawa["postings"], ottawa["direct_salaries"], ottawa["median_direct"]) == (2, 1, 58500)


def test_direct_industries_cover_direct_postings_with_an_industry(tmp_path):
    services = "Professional, scientific and technical services"
    rows = [
        row("1", industry=services),  # 58,500
        row("2", industry=services, per="Year", low="90000", high="90000", title="senior"),
        row("3", industry="Finance and insurance", title="bank developer"),
        row("4", industry="NA", title="no industry"),
        row("5", external="1", industry=services, title="board ad"),  # external: left out
        row("6", region="Ottawa Region", city="Ottawa", industry="Retail trade", title="retail"),
    ]
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    industries = as_dicts(tables["13_direct_industries"])

    assert [i["industry"] for i in industries] == [
        services,
        "Finance and insurance",
        "Retail trade",
    ]
    first = industries[0]
    assert (first["toronto_postings"], first["toronto_pct"]) == (2, round(200 / 3, 1))
    assert first["toronto_median"] == 74300  # median of 58,500 and 90,000, rounded to $100
    assert (industries[2]["rest_postings"], industries[2]["rest_pct"]) == (1, 100.0)


def test_employment_terms_split_schedule_and_permanence(tmp_path):
    rows = [
        row("1"),
        row("2", employment_type="Part time", external="1", title="part time"),
        row("3", employment_term="Term or contract", title="contract"),
        row("4", employment_type="NA", employment_term="NA", external="1", title="unstated"),
        row("5", region="Ottawa Region", city="Ottawa", title="ottawa"),
    ]
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    terms = {(t["measure"], t["value"]): t for t in as_dicts(tables["14_employment_terms"])}

    schedule = terms[("Schedule", "Full time")]
    assert (schedule["toronto_postings"], schedule["toronto_pct"]) == (2, 50.0)
    assert terms[("Schedule", "Part time")]["toronto_postings"] == 1
    assert terms[("Schedule", "Not stated")]["toronto_postings"] == 1
    # Permanence counts direct postings only: rows 1 and 3 in Toronto.
    permanent = terms[("Permanence (direct postings)", "Permanent employment")]
    assert (permanent["toronto_postings"], permanent["toronto_pct"]) == (1, 50.0)
    assert (permanent["rest_postings"], permanent["rest_pct"]) == (1, 100.0)
    assert ("Permanence (direct postings)", "Not stated") not in terms


def test_title_levels_split_template_ranges_from_individual_salaries(tmp_path):
    def ad(posting_id, original, low, high=None, external="1"):
        return row(
            posting_id,
            per="Year",
            low=str(low),
            high=str(high or low),
            external=external,
            title=f"title {posting_id}",
            original_title=original,
        )

    # One wide range used by 20 postings is a template, whatever the title says.
    rows = [ad(f"t{i}", "Senior Developer", 60000, 140000) for i in range(10)]
    rows += [ad(f"i{i}", "Software Intern", 60000, 140000) for i in range(10)]
    rows += [
        ad("s1", "Sr. Software Engineer", 120000),
        ad("s2", "Senior Engineer", 130000),
        ad("j1", "Junior Developer", 70000),
        ad("m1", "Senior Engineering Manager", 110000),  # manager beats senior
        ad("l1", "Tech Lead", 125000),
        ad("n1", "Software Developer", 90000),
        ad("n2", "Student Lifecycle Analyst", 80000),  # "student" alone is not a level
        ad("d1", "NA", 50000, external="0"),  # direct postings have no original title
    ]
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    levels = {r["level"]: r for r in as_dicts(tables["15_toronto_salary_by_title_level"])}

    assert list(levels) == [
        "Intern or co-op",
        "Junior",
        "Senior",
        "Lead or principal",
        "Manager or director",
        "No level word",
    ]
    assert levels["Intern or co-op"] == {
        "level": "Intern or co-op",
        "postings": 10,
        "template_pct": 100.0,
        "median_all": 100000,
        "non_template_postings": 0,
        "median_non_template": None,
    }
    senior = levels["Senior"]
    assert (senior["postings"], senior["template_pct"], senior["median_all"]) == (12, 83.3, 100000)
    assert (senior["non_template_postings"], senior["median_non_template"]) == (2, 125000)
    assert levels["Manager or director"]["median_non_template"] == 110000
    assert levels["No level word"]["median_non_template"] == 85000


def test_wide_postings_flag_ads_listed_in_many_regions(tmp_path):
    regions = [f"Region {i}" for i in range(12)]
    rows = [row(f"w{i}", city=f"City {i}", region=name) for i, name in enumerate(regions)]
    rows += [row(f"n{i}", noc="21211", city=f"City {i}", region=regions[i]) for i in range(3)]
    october = write_month(tmp_path / "2026-10.csv", rows)
    september = write_month(tmp_path / "2026-09.csv", [row("s1")])
    tables = by_name(run_analysis(build_database([september, october])))
    (wide,) = as_dicts(tables["16_wide_postings"])  # September has none and is left out
    assert wide == {
        "month": "2026-10",
        "wide_postings": 1,
        "most_regions": 12,
        "wide_rows": 12,
        "tech_rows": 15,
        "wide_share_of_rows_pct": 80.0,
    }


def test_specialties_compare_toronto_with_the_rest_of_canada(tmp_path):
    def ad(posting_id, original, region="Toronto Region", per="Year", low="100000", high=None):
        return row(
            posting_id,
            per=per,
            low=low,
            high=high or low,
            external="1",
            region=region,
            title=f"title {posting_id}",
            original_title=original,
        )

    rows = [
        ad("d1", "Senior Data Engineer", low="130000"),
        ad("d2", "Data Analyst", low="90000"),
        ad("d3", "Data Analyst", per="Month", low="10000"),
        ad("m1", "Machine Learning Engineer", low="150000"),
        ad("g1", "Physics Specialist - Fully Remote | Upto $60 hr", per="Hour", low="60"),
        ad("n1", "Specialist", low="70000"),
        ad("o1", "Data Engineer", region="Ottawa Region"),
        ad("o2", "IT Support Specialist", region="Ottawa Region"),
        row("x1"),  # direct posting: no employer title, left out
    ]
    tables = by_name(run_analysis(build_database([write_month(tmp_path / "2026-10.csv", rows)])))
    found = {r["specialty"]: r for r in as_dicts(tables["17_specialties"])}

    # Named specialties by Toronto count, then gigs and titles naming none last.
    assert list(found) == [
        "Data",
        "AI and machine learning",
        "IT support and networks",
        "No specialty word",
        "AI training gig",
    ]
    data = found["Data"]
    assert (data["toronto_postings"], data["toronto_pct"], data["rest_pct"]) == (3, 50.0, 50.0)
    assert (data["toronto_salaries"], data["at_10k_month_pct"]) == (3, 33.3)
    assert (data["toronto_q1"], data["toronto_median"], data["toronto_q3"]) == (
        105000,
        120000,
        125000,
    )
    assert found["IT support and networks"]["toronto_postings"] == 0
    assert found["AI training gig"]["toronto_median"] == 117000  # $60 x 37.5 h x 52


def test_ai_titles_and_gigs_by_month(tmp_path):
    def ad(posting_id, original):
        return row(posting_id, external="1", title=f"t {posting_id}", original_title=original)

    october = [ad("1", "AI Engineer"), ad("2", "Java Developer"), ad("3", "Java Developer")]
    november = [ad("4", "Legal Expert - Sanctions Specialist"), ad("5", "Java Developer")]
    files = [
        write_month(tmp_path / "2026-10.csv", october),
        write_month(tmp_path / "2026-11.csv", november),
    ]
    months = as_dicts(by_name(run_analysis(build_database(files)))["18_ai_by_month"])
    assert months == [
        {
            "month": "2026-10",
            "titled_postings": 3,
            "ai_ml_postings": 1,
            "ai_ml_pct": 33.3,
            "gig_postings": 0,
            "gig_pct": 0.0,
        },
        {
            "month": "2026-11",
            "titled_postings": 2,
            "ai_ml_postings": 0,
            "ai_ml_pct": 0.0,
            "gig_postings": 1,
            "gig_pct": 50.0,
        },
    ]
