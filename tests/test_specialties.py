import duckdb
import pytest
from conftest import row, write_month

from jobmarket.database import build_database
from jobmarket.specialties import (
    AI_TRAINING_GIG,
    NAMES,
    NO_SPECIALTY,
    SPECIALTIES,
    classify,
    specialty_sql,
)

# Real employer titles from Job Bank postings, with the specialty each should get.
EXAMPLES = [
    ("Cosmology Specialist - Fully Remote | Upto $100 hr", AI_TRAINING_GIG),
    ("Remote Physics Specialist Up to $43 hr", AI_TRAINING_GIG),
    ("Philosophy PhD - Benchmark Specialist", AI_TRAINING_GIG),
    ("Legal Expert - Sanctions Specialist", AI_TRAINING_GIG),
    ("Network Engineer - Data Annotation", AI_TRAINING_GIG),
    ("Executive Communication Specialist - Fortune 500", AI_TRAINING_GIG),
    ("Mobile Security Guard", NO_SPECIALTY),
    ("Applied Machine Learning Scientist I", "AI and machine learning"),
    ("Azure AI & Data Platform Engineer", "AI and machine learning"),
    ("Machine Learning Data Engineer", "AI and machine learning"),  # AI wins over data
    ("Senior Endpoint Security Operations Analyst", "Security"),
    ("Cybersecurity Security Architect", "Security"),
    ("analyste SOC (Sr.) - Ville de Québec", "Security"),
    ("Senior SoC Design Engineer & Tech Lead", "General software and engineering"),
    ("Full Stack Developer (Global Security)", "Web and full stack"),
    ("Quality Analyst (Mobile Testing)", "QA and testing"),  # QA wins over mobile
    ("RQ8 - Systems Testing QA Specialist - Senior", "QA and testing"),
    ("Azure Data Engineer (ADF, Databricks, Spark SQL)", "Data"),
    ("RQ5 - Sr. Business Intelligence Specialist", "Data"),
    ("Senior Site Reliability Engineer", "Cloud and DevOps"),
    ("Senior Android Developer", "Mobile"),
    ("RQ4 - Sr. Software Developer - Full Stack", "Web and full stack"),
    ("Angular Developer", "Web and full stack"),
    ("SAP Functional Consultant", "Enterprise platforms"),
    ("Software Developer (Cobol Mainframe)", "Enterprise platforms"),
    ("PLC Programmer - Conveyor Systems", "Embedded and automation"),
    ("Sr. Technical Business Systems Analyst", "Business and systems analysis"),
    ("IT Support Specialist", "IT support and networks"),
    ("technicien en informatique", "IT support and networks"),
    ("Senior IT Developer", "General software and engineering"),
    ("d veloppeur Java", "General software and engineering"),
    ("Senior Software Engineer (Python)", "General software and engineering"),
    ("Technical Analyst Specialist", NO_SPECIALTY),
    ("Behavioural Support Specialist_FT-Perm", NO_SPECIALTY),
]


@pytest.mark.parametrize(("title", "specialty"), EXAMPLES)
def test_classify(title, specialty):
    assert classify(title) == specialty


def test_word_boundaries_treat_accented_letters_like_duckdb():
    # DuckDB's \b is ASCII-only: in "biosébi" the final "bi" stands alone after "é".
    assert classify("BioSébi") == "Data"
    assert classify("Biostatistician") == NO_SPECIALTY


def test_sql_matches_python_on_every_example():
    con = duckdb.connect()
    con.execute("create table titles (title varchar)")
    titles = [title for title, _ in EXAMPLES] + ["BioSébi", "Biostatistician"]
    con.executemany("insert into titles values (?)", [(t,) for t in titles])
    rows = con.sql(f"select title, {specialty_sql('lower(title)')} from titles").fetchall()
    assert {title: specialty for title, specialty in rows} == {t: classify(t) for t in titles}


def test_names_list_each_specialty_once_with_the_fallback_last():
    assert NAMES[0] == AI_TRAINING_GIG
    assert NAMES[-1] == NO_SPECIALTY
    assert len(NAMES) == len(set(NAMES)) == len({name for name, _ in SPECIALTIES})


def test_specialty_sql_rejects_quotes(monkeypatch):
    from jobmarket import specialties

    monkeypatch.setattr(specialties, "SPECIALTIES", (("Bad", "o'brien"),))
    with pytest.raises(ValueError, match="quote"):
        specialties.specialty_sql("t")


def test_postings_view_has_the_specialty_of_tech_job_board_titles(tmp_path):
    rows = [
        row("1", external="1", original_title="Senior Data Engineer"),
        row("2", external="1", original_title="Chef de partie"),
        row("3", external="1", original_title="Data Clerk", noc="14100"),  # not tech
        row("4"),  # direct posting: no employer title
    ]
    con = build_database([write_month(tmp_path / "2026-10.csv", rows)])
    found = dict(con.sql("select posting_id, title_specialty from postings").fetchall())
    assert found == {"1": "Data", "2": NO_SPECIALTY, "3": None, "4": None}
