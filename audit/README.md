# Title audit of occupation codes

Job Bank assigns the NOC code of postings copied from job boards; employers do
not choose it. This folder checks how often that code puts a posting that is
not a tech job into the tech occupations the analysis counts.

- `title_audit.csv`: 300 Toronto Region tech postings with the title the
  employer wrote, drawn with `jobmarket audit-sample --n 300` from the
  December 2025 to November 2026 data, each labelled by hand.
- `summary.json`: `jobmarket audit-summary --labels audit/title_audit.csv`.

## Sample

Only job board postings keep the employer's title, so the audit covers them
(4,742 of the 5,894 distinct Toronto tech postings). Direct postings show Job
Bank's standard title for the code, which always matches it. Postings are
ordered by an MD5 hash of their key with a fixed salt and the first 300 are
taken: a simple random sample that is the same on every rebuild of the same
months.

## Labels

Each posting is labelled from its title alone:

| Label | Reason | Meaning | Examples |
|---|---|---|---|
| `tech` | | Building, testing, running, securing or supporting software, systems, networks or data, including systems analysis and the management of that work. Actuaries and statisticians count, since the analysis includes their occupation group. | Azure Data Engineer, RQ6 - Software Developer - Senior, Technical Business Analyst |
| `not_tech` | `ai_training_gig` | Remote ads recruiting experts in another field to write or rate training data for AI models, recognisable by "Fully Remote", "Upto $X hr", "PhD - ... Specialist" or annotation work | Cosmology Specialist - Fully Remote \| Upto $100 hr, Image Annotation Specialist |
| `not_tech` | `other_occupation` | Another occupation | Talent Acquisition Specialist, AP Specialist, Tactical Mobile Security Guard |
| `unclear` | | The title does not say enough | Engineer, Administrator, Security Specialist, PLC Programmer |

`unclear` titles count in the denominator but not as errors, so the share of
non-tech postings is a lower bound: some unclear titles are likely not tech
either.

## Result

64 of the 300 sampled postings (21.3%, 95% Wilson interval 17.1% to 26.3%)
are not tech jobs, and 26 more are unclear. Almost all of them are coded
21222, *information systems specialists*: 59 of its 112 sampled postings
(53%, 44% to 62%). The code seems to catch titles ending in "Specialist"
whatever the field. Every other code is nearly clean: 5 errors in the other
188 sampled postings.

Of the 64, 28 are AI training gigs and 36 other occupations (human resources,
payroll, customer service, sales, security guards).

## A check on the title specialty rules

The specialty table of the report gives each job board title one specialty
from word rules ([`specialties.py`](../src/jobmarket/specialties.py)). These
labels are its only check (`audit-summary` prints it, `summary.json` keeps it
under `title_rules`):

| Rule result | Sampled postings | Not tech | Tech | Unclear |
|---|---:|---:|---:|---:|
| Names a tech specialty | 206 | 5 (2.4%) | 190 | 11 |
| Names no specialty | 66 | 31 (47%) | 20 | 15 |
| AI training gig | 28 | 28 | 0 | 0 |

The gig rule finds all 28 labelled gigs and flags nothing else. The rules were
written after these titles were labelled and with them in view, so the
agreement is optimistic: a fresh sample would measure it fairly.

## Limits

- One person labelled the titles, with no second rater, so the label error
  itself is not measured.
- 300 postings give a tight interval overall but wide ones for small codes.
- The sample is from one 12-month window; the share may change when Job Bank
  changes how it codes postings.
