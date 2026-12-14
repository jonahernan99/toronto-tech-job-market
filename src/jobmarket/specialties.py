"""Tech specialty named in an employer's job title.

Job Bank postings carry no description text, but postings from external job
boards keep the title the employer wrote ("Azure Data Engineer (ADF,
Databricks)", "PLC Programmer - Conveyor Systems"). The NOC code says which
occupation a posting was classified under; the title says which specialty the
employer asked for. Each title gets the first specialty, in the order below,
whose pattern it matches, so a "Machine Learning Data Engineer" counts as AI
and a "Mobile QA Tester" as QA. Titles that match none are "No specialty
word": generic titles ("Technical Analyst Specialist") and the non-tech
titles found by the title audit.

Two rules come before the specialties:

- **AI training gig**: platforms that hire experts to train AI models post
  titles with a pay rate and a fixed form ("Cosmology Specialist - Fully
  Remote | Upto $100 hr", "Philosophy PhD - Benchmark Specialist", "Legal
  Expert - Sanctions Specialist"). The hand-labelled title audit is the check
  on this rule (see ``audit`` and the README).
- **Security guards** are coded under tech occupations in a few postings;
  without this rule "Mobile Security Guard" would count as mobile or security
  work.

Patterns are regular expressions matched against the lower-cased title, in
the syntax shared by Python and DuckDB (RE2): no look-arounds. Titles come
with accents lost in the source ("d veloppeur", "donn es"), so French words
match on the letters that survive.
"""

from __future__ import annotations

import re

NO_SPECIALTY = "No specialty word"
AI_TRAINING_GIG = "AI training gig"

#: (name, pattern), checked in this order; the first match wins.
SPECIALTIES: tuple[tuple[str, str], ...] = (
    (
        AI_TRAINING_GIG,
        r"(up ?to|upto) \$ ?\d|- fully remote|\bphd\b|\bexpert - |annotat"
        r"|fortune 500|domain specialist",
    ),
    (NO_SPECIALTY, r"\bguard\b|\bpatrol\b"),
    (
        "AI and machine learning",
        r"\bai\b|\ba\.i\.|artificial intelligence|machine learning|\bml\b|mlops"
        r"|deep learning|\bllms?\b|\bnlp\b|computer vision|generative|\bgenai\b"
        r"|intelligence artificielle|apprentissage automatique",
    ),
    (
        "Security",
        r"cyber|information security|\binfosec\b|security (analyst|architect|engineer"
        r"|specialist|operations|consultant|developer|manager|officer|advisor|lead)"
        r"|(cloud|application|network|data|it|product|endpoint|ot) security"
        r"|\bsoc (analyst|administrator)|analyste soc|security operations centre"
        r"|penetration|\biam\b|identity and access|s.curit. (informatique|de l)",
    ),
    (
        "QA and testing",
        r"\bqa\b|\bqe\b|quality assurance|\btest(ing|er|eur|s)?\b|\bsdet\b"
        r"|assurance qualit|quality analyst|quality engineer",
    ),
    (
        "Data",
        r"\bdata\b|donn.es|analytics|\bbi\b|business intelligence|database|\bdba\b"
        r"|\betl\b|power bi|tableau|big data|snowflake|databricks",
    ),
    (
        "Cloud and DevOps",
        r"cloud|\baws\b|azure|\bgcp\b|devops|devsecops|\bsre\b|site reliability"
        r"|platform engineer|kubernetes|infrastructure",
    ),
    ("Mobile", r"mobile|\bios\b|android|react native|flutter|\bkotlin\b|\bswift\b"),
    (
        "Web and full stack",
        r"full[- ]?stack|front[- ]?end|\bweb\b|\breact\b|angular|\bvue\b|javascript"
        r"|typescript|\bnode|\bphp\b|wordpress|shopify|\bui\b",
    ),
    (
        "Enterprise platforms",
        r"\bsap\b|salesforce|dynamics|servicenow|workday|oracle|\berp\b|\bcrm\b"
        r"|guidewire|sharepoint|mainframe|cobol|peoplesoft|netsuite|\bpega\b",
    ),
    (
        "Embedded and automation",
        r"\bplc\b|embedded|firmware|\bfpga\b|automation engineer|controls engineer"
        r"|scada|robotic|automatisation",
    ),
    (
        "Business and systems analysis",
        r"business analyst|business systems? analyst|systems? analyst"
        r"|analyste d.affaires|analyste en informatique|functional analyst"
        r"|product owner",
    ),
    (
        "IT support and networks",
        r"help ?desk|service desk|desktop support|technical support|it support"
        r"|application support|production support|support (analyst|engineer|technician)"
        r"|technician|technicien|network|r.seau|systems? administrator|sysadmin"
        r"|administrateur (de )?syst|telecom|\bit (specialist|analyst|technician"
        r"|administrator|coordinator|officer)",
    ),
    (
        "General software and engineering",
        r"develop|d.velopp|software|programm|engineer|ing.nieur|\bjava\b|python"
        r"|\.net\b|c#|c\+\+|golang|\bruby\b|scala|back[- ]?end|architect",
    ),
)

#: Specialty names in table order, ending with the fallback.
NAMES: tuple[str, ...] = tuple(
    dict.fromkeys([name for name, _ in SPECIALTIES if name != NO_SPECIALTY] + [NO_SPECIALTY])
)

# re.ASCII: DuckDB's \b treats accented letters as non-word characters, and so must Python.
_COMPILED = [(name, re.compile(pattern, re.ASCII)) for name, pattern in SPECIALTIES]


def classify(title: str) -> str:
    """The specialty a job title names, or ``NO_SPECIALTY``."""
    text = title.lower()
    for name, pattern in _COMPILED:
        if pattern.search(text):
            return name
    return NO_SPECIALTY


def specialty_sql(title: str) -> str:
    """A SQL CASE expression giving the specialty of the lower-cased ``title`` expression."""
    branches = []
    for name, pattern in SPECIALTIES:
        if "'" in pattern or "'" in name:
            raise ValueError(f"quote in specialty rule {name!r}")
        branches.append(f"when regexp_matches({title}, '{pattern}') then '{name}'")
    return "case " + " ".join(branches) + f" else '{NO_SPECIALTY}' end"
