# Toronto Tech Job Market

[![CI](https://github.com/jonahernan99/toronto-tech-job-market/actions/workflows/ci.yml/badge.svg)](https://github.com/jonahernan99/toronto-tech-job-market/actions/workflows/ci.yml)
[![Dashboard](https://img.shields.io/badge/dashboard-live-2a78d6)](https://jonahernan99.github.io/toronto-tech-job-market/)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)
![SQL](https://img.shields.io/badge/SQL-DuckDB-FFF000)
![License](https://img.shields.io/badge/license-MIT-green)

**What does the tech job market in Toronto look like in official government data?**
A reproducible SQL analysis of a year of postings from Canada's National Job
Bank: which tech occupations are hiring, what they pay, and how demand changes
month to month. Four years of files (3.95 million rows) separate real trends
from changes in the data's sources.

> **Try it:** the [interactive dashboard](https://jonahernan99.github.io/toronto-tech-job-market/)
> compares Toronto with the rest of Canada or with another tech hub, such as
> Vancouver, Montréal or Ottawa, by occupation family, source and period.
>
> **Not technical?** Start with
> [`notebooks/findings.ipynb`](notebooks/findings.ipynb): nine questions a job
> seeker would ask, answered in plain words with charts.

## Interactive dashboard

[![Dashboard: tiles with Toronto and rest-of-Canada postings and median salaries, a monthly trend chart and salaries by family](docs/dashboard.png)](https://jonahernan99.github.io/toronto-tech-job-market/)

The [dashboard](https://jonahernan99.github.io/toronto-tech-job-market/) is a
static page on GitHub Pages with no server. `jobmarket export` writes one row
per tech posting and economic region (13,638 rows for 12,195 postings, no
employer names) to
[`dashboard/data/tech_postings.csv`](dashboard/data/tech_postings.csv), and the
page computes every count and median from that file in the browser, with the
same rules as the SQL report. Its numbers were checked against
[`reports/summary.md`](reports/summary.md); for example, direct software
postings give $95,000 in Toronto and $90,000 elsewhere in both.

- Filter by period, occupation family and source (direct employer postings or
  external job boards). Filters are kept in the URL, so a view can be shared as
  a link, for example
  [data jobs, direct postings only](https://jonahernan99.github.io/toronto-tech-job-market/?family=Data&source=Direct+employer).
- Compare Toronto with the rest of Canada or with one of the seven next largest
  tech regions, for example
  [Vancouver, direct postings only](https://jonahernan99.github.io/toronto-tech-job-market/?source=Direct+employer&compare=Lower+Mainland%E2%80%93Southwest+Region).
  For the rest of Canada, an ad listed in several regions counts once.
- Choosing a family breaks salaries down by occupation.
- Salaries by experience and the education asked for come from direct employer
  postings, the only ones that report requirements.
- Every chart has hover and keyboard tooltips and a table view, and the page
  follows the system's light or dark mode.
- The extract is [documented](dashboard/data/README.md) and can be downloaded
  for use in a spreadsheet or BI tool.

## First findings

From the 12 monthly files for December 2025 to November 2026 (618,074 rows,
12,195 distinct tech postings, 5,894 of them in the Toronto Region). The full
tables are in [`reports/summary.md`](reports/summary.md). Findings 14 to 17
compare four years, from January 2023, with the tables in
[`reports/history.md`](reports/history.md).

1. **Toronto holds about half of Canada's tech postings on Job Bank:** 54% of
   software postings and 54% of data postings are in the Toronto Region.
2. **Advertised salaries are higher in Toronto, but by less than the headline
   numbers suggest.** Across all postings, the median is higher in every tech
   family:

   ![Median salary by tech family, Toronto Region vs. rest of Canada](reports/figures/salary_by_family.png)

   | Family | Toronto | Rest of Canada |
   | --- | ---: | ---: |
   | Software | $120,000 | $93,600 |
   | Security | $106,200 | $97,000 |
   | Data | $103,700 | $89,400 |
   | IT & systems | $96,900 | $81,100 |
   | Web | $83,200 | $72,800 |
   | Networks & support | $75,900 | $69,200 |

   Many of these salaries come from external job boards that reuse one wide
   range per occupation (finding 6). Counting only postings that employers
   publish on Job Bank themselves, Toronto clearly pays more in just two of
   the six families: data ($92,500 vs. $80,000) and software ($97,500 vs.
   $90,000). These groups are small (28 to 237 salaries per family in
   Toronto), so each gap has a 95% bootstrap interval, and for the other four
   it includes zero. That covers web, where Toronto's median is *lower*
   ($65,500 vs. $68,300): the difference could be chance.

   ![Direct salary gap by tech family, Toronto minus the rest of Canada, with 95% intervals](reports/figures/direct_family_gaps.png)

3. **The most advertised Toronto roles** are information systems specialists
   (1,750 postings), software developers (1,171), software engineers (696) and
   data scientists (477). The first is inflated: about half of its job board
   postings are not tech jobs (finding 12).
4. **Toronto's share dropped in the second half of the period,** from 50–59%
   between December and May to 35–46% between June and November (35% in
   November, the lowest month). This is not a seasonal pattern, and it comes
   almost entirely from job board postings (finding 15).

   ![Monthly tech postings, Toronto Region vs. Canada](reports/figures/monthly_trend.png)
5. **Most postings ask for a degree and some experience.** Of the Toronto tech
   postings that state requirements, half ask for a bachelor's degree, and
   about a quarter each ask for 1 to 2 years and for 2 to 3 years of
   experience (24%).
6. **More than a quarter of salaries are templates, not offers.** 22 wide
   ranges, such as $30.00 to $69.74 an hour for data scientists or $35.00 to
   $91.35 for software engineers, almost all tied to a single occupation,
   cover 29% of Toronto tech postings with a salary. All of them come from
   external job boards and repeat across months and job titles; none appears
   in a direct employer posting. A range that wide says little about what one
   job pays, and its midpoint is what enters the median.
7. **Pay rises with the experience asked for.** In direct employer postings,
   the median goes from about $61,000 to $71,500 for roles asking up to 2
   years, to $93,200 for 3 to 5 years and $108,500 for 5 years or more.

   ![Salary by experience asked for in Toronto Region tech postings](reports/figures/salary_by_experience.png)
8. **Toronto has four times the tech postings of any other region, and no
   other hub clearly pays more.** Vancouver (1,267 postings) and Montréal (900)
   follow Toronto's 5,894. In direct employer postings Toronto's median is
   $80,000. Ottawa's is higher ($84,200), but it rests on 84 salaries and the
   95% interval of the gap runs from $2,500 less to $14,300 more. Kitchener–Waterloo
   cannot be told apart from Toronto either. Vancouver, Montréal, Calgary,
   Edmonton and Montérégie pay less, by $3,500 to $8,200. Only 14% of
   Toronto's postings are direct, so its all-postings median ($101,900, the
   highest) mostly reflects external job boards. Salaries are not adjusted for
   the cost of living.

   ![Median salaries in the eight largest tech regions, all postings vs. direct employer postings](reports/figures/tech_hubs.png)
9. **Direct postings come mostly from professional services, not finance.**
   Only employers posting on Job Bank themselves state an industry. In
   Toronto, 46% of those tech postings come from professional, scientific and
   technical services, the sector that includes IT consulting and computer
   systems design, and 12% from information and cultural industries. Finance
   and insurance, a major tech employer in Toronto, accounts for 4%: 36
   postings in a year. Employers that recruit through their own career sites
   are largely missing, one more reason to read these figures as a sample.

   ![Industries of direct employer tech postings, Toronto Region vs. rest of Canada](reports/figures/direct_industries.png)
10. **Most tech postings are full time and permanent, but Toronto has more
    part-time ads.** 88% of Toronto postings are full time, against 94%
    elsewhere. Of the 645 part-time Toronto postings, 636 come from external
    job boards and 523 are for information systems specialists. Among direct
    postings, 94% of Toronto roles are permanent; elsewhere term or contract
    roles are twice as common (11.9% vs. 5.7%).
11. **Template ranges hide the pay gap between levels.** External job board
    postings keep the title the employer wrote, so their level words can be
    read. Across all of them, the median moves little with the level: $93,300
    for intern or co-op titles, $103,700 for lead and manager titles and
    $111,200 for senior ones. Most of those intern and lead postings use
    template ranges (66% and 68%). Without the template ranges, senior titles
    pay $123,300, lead titles $120,000, manager titles $118,700, titles with no
    level word $103,800, and intern or co-op titles $72,600. The level words
    come from simple rules over titles (see
    [`15_toronto_salary_by_title_level.sql`](src/jobmarket/sql/analysis/15_toronto_salary_by_title_level.sql)),
    and the junior and intermediate groups are too small to read (17 and 19
    postings without template ranges).

    ![Median salary by level word in Toronto tech titles, all postings vs. without template ranges](reports/figures/title_levels.png)
12. **About one in five job board "tech" postings is not a tech job.** Job
    Bank, not the employer, codes the occupation of postings copied from job
    boards. In a random sample of 300 Toronto ones, labelled by hand from the
    employer's title ([`audit/`](audit/README.md)), 64 are other occupations:
    21% (95% interval 17% to 26%), a lower bound since 26 more titles are
    unclear. They are talent acquisition, payroll and customer service
    specialists, a mobile security guard, and 28 remote ads recruiting experts
    to write or rate AI training data ("Cosmology Specialist - Fully Remote |
    Upto $100 hr"). 59 of the 64 are coded information systems specialists,
    where 53% of sampled postings are not tech jobs (44% to 62%), or roughly
    718 to 1,018 of the code's 1,651 Toronto job board postings. Every other
    code is nearly clean (3% of 188 sampled postings). Counts suffer more than
    salaries: the AI gigs' hourly rates annualize to $135,200 and the other
    occupations pay $65,300, so in the sample the IT & systems postings that
    are tech jobs have a median of $97,200 against $92,600 for the rest.
13. **Toronto job board titles ask for cloud, AI and QA more often.** The
    employer's title names a specialty the occupation code does not
    ([`specialties.py`](src/jobmarket/specialties.py): ordered patterns, one
    specialty per title). In Toronto, 5.8% of job board tech postings name AI
    or machine learning against 2.9% in the rest of Canada, 7.3% cloud or
    DevOps against 4.3%, and 5.0% QA against 1.5%; the rest of Canada names IT
    support more often (10.2% against 4.4%). AI titles did not grow during the
    year: between 2.5% and 6.5% of Canada's titled tech postings each month,
    lowest from August to October. Over four years they did, from 0.5% of them
    in 2023 to 4.5% in the latest year, though the job boards in the data
    changed in between. Pay barely separates the specialties: most
    Toronto medians sit at $120,000, partly because 448 job board postings give
    exactly $10,000 a month; IT support ($80,000) and titles naming no
    specialty ($72,500) are the exceptions. The rules agree with the hand
    labels of the title audit: they flag all 28 AI training gigs, 6.9% of
    Toronto's titled tech postings and almost none elsewhere, and a title
    naming a specialty is another occupation in 5 of 206 sampled postings.
    The rules were written with that sample in view, so this check is
    optimistic.

   ![Specialty named in employer titles, Toronto Region vs. rest of Canada](reports/figures/specialties.png)

14. **Employers post far fewer tech jobs on Job Bank than two years ago.**
    Direct postings averaged 736 tech ads a month in the year to November 2024
    and 225 in the year to November 2026: a fall of about 70%, against 34% for
    all other occupations. Every tech family fell, from 41% in security to 81%
    in web. Tech is not alone: business, finance and administration fell 63%.
    Part of this may be employers leaving Job Bank, or changes in the federal
    programs that require advertising there, rather than less hiring; the data
    cannot separate them.

    ![Tech postings per month since 2023, posted by employers directly and copied from job boards](reports/figures/history_monthly.png)
15. **Sudden jumps in job board postings are changes of source, not of the
    market.** In April 2025, job board postings for all occupations fell 54% in
    Ontario and 47% in British Columbia in one month (tech ones 78% and 83%),
    while employers' direct postings there fell 5%. Toronto's share of tech
    postings follows these jumps: it rose between the two halves of 2023, did
    not move in 2024 and fell in 2025 and 2026, so there is no yearly cycle.
    Among direct postings it stayed between 32% and 41% until the latest six
    months (29%).
16. **Direct tech postings ask for more experience than before.** 60% were
    open to people with under 2 years of experience in the year to November
    2024, and 40% in the latest year. The share fell in all six families, for
    example from 49% to 27% in software and from 60% to 32% in data, and less
    in all other occupations (76% to 69%). With fewer postings as well, entry-level
    tech ads on Job Bank are much scarcer than two years ago.

    ![Share of direct postings asking for under 2 years of experience, tech and other occupations, by year](reports/figures/history_experience.png)
17. **The fall came in two waves, and only the first follows federal rule
    changes.** Breaks in the monthly counts, found by a segmentation that
    picks the number of steps itself ([`breaks.py`](src/jobmarket/breaks.py)),
    show direct tech postings dropping 37% in December 2024 and 30% in October
    2025; in the Toronto Region, 22% in September 2024, 40% in February 2025
    and 37% in October 2025. All other occupations, and each training level
    (TEER) on its own, also stepped down in November or December 2024, and most
    did again in September or October 2025. The first wave came after the
    autumn 2024 changes to the Temporary Foreign Worker Program: low-wage
    LMIAs refused in cities with unemployment of 6% or more from 26 September,
    and a high-wage threshold 20% above the median wage from 8 November.
    Employers must advertise on Job Bank before applying for an LMIA, so fewer
    applications mean fewer direct postings. The second wave matches no rule
    change on the
    [list checked](reports/history.md#federal-rule-changes-checked-against-direct-postings),
    and the end of Express Entry points for job offers on 25 March 2025 brought
    no stable break in direct tech postings. Matching dates are weak evidence:
    job board tech postings, which need no LMIA, fell 51% in April 2025, just
    after that Express Entry change, because Job Bank's sources changed. The
    data cannot tell which ads were placed for an LMIA.

    ![Direct postings per month with their fitted levels and the dates of federal rule changes](reports/figures/direct_levels.png)

These figures describe Job Bank, not the whole market (see
[Limitations](#limitations)). Salary ranges for some occupations are narrow,
which may reflect employers who must advertise on Job Bank, for example when
applying to hire through federal programs.

## How the numbers are counted

- **Rows vs. distinct postings.** Job Bank lists one row per work location, so
  15% of rows repeat an ad in another city. Analyses count distinct postings,
  matched by the standard and the employer's title, occupation, date, salary
  and terms. The employer's title keeps apart different ads that external
  boards post on the same day with the same template salary. The data has no
  employer name, so identical ads from different employers would merge too.
- **Plausible salaries only.** Some postings enter an hourly rate as a yearly
  salary or the reverse. Salaries whose implied hourly rate falls outside $12
  to $250 are excluded from salary statistics (0.4% of hourly and 1.4% of
  yearly salaries).
- **Medians, not averages,** with each posting counted once per region.
- **Intervals for salary gaps.** Differences between direct-posting medians
  carry a 95% bootstrap interval
  ([`uncertainty.py`](src/jobmarket/uncertainty.py)): both groups are resampled
  4,000 times, and a gap is called higher or lower only when the interval
  excludes zero. Postings are treated as independent. The data has no employer
  name, so several ads from one employer cannot be grouped, and the real
  uncertainty is somewhat larger.
- **Steps in monthly counts.** [`breaks.py`](src/jobmarket/breaks.py) fits
  each monthly series as flat stretches of at least three months, on a log
  scale so a halving counts the same at any size. The best split is found
  exactly for each number of breaks, and the Bayesian information criterion
  picks how many to keep. A break is called stable when a break within a month
  of it is still found with stretches of at least four, five or six months.
- **Part-time postings.** Most give an hourly rate without weekly hours, so
  their pay is annualized at 40 hours, a full-time equivalent. Leaving every
  part-time posting out changes no Toronto family median by more than $1,500;
  the largest change elsewhere is $3,700, for security roles outside Toronto
  (19 part-time postings).
- **Direct vs. external postings.** 86% of Toronto tech postings come from
  external job boards, which do not report education or experience and often
  reuse occupation-wide salary ranges. Salaries are shown for all postings and
  for direct employer postings alone, so the effect of those ranges is visible.

Tech means one of [15 NOC 2021 occupations](src/jobmarket/occupations.py),
from software developers and data scientists to user support technicians.

## Pipeline

```text
open.canada.ca CKAN API ──> jobmarket download ──> data/raw/YYYY-MM.csv
                                                        │
                    jobmarket build (DuckDB) <──────────┘
                            │
                            ├── raw_postings   all columns, headers normalized
                            ├── occupations    tech occupation reference table
                            └── postings       typed, cleaned SQL view
```

```bash
pip install -e ".[charts]"
jobmarket download --last 12      # about 0.5 GB of CSV files
jobmarket build                   # creates data/jobmarket.duckdb
jobmarket report                  # SQL analysis + charts in reports/ (needs the charts extra)
jobmarket export                  # dashboard/data/tech_postings.csv for the dashboard
```

When Job Bank publishes a new month, one command repeats all four steps on the
latest 12 months:

```bash
jobmarket refresh                 # download, build, report and export
```

The four-year comparison uses its own database and report:

```bash
jobmarket download --last 48      # every month since January 2023, about 3 GB
jobmarket build --db data/history.duckdb
jobmarket history                 # reports/history.md and its charts
```

open.canada.ca limits how many files can be downloaded in a short time. When it
answers "too many requests", the download waits as long as the site asks and
continues; files already downloaded are skipped.

`build --last 12` loads only the most recent files, so older months left in
`data/raw` do not stretch the analysis past a year. The figures quoted in this
README and in the notebook's text are written by hand from the report, so
[`scripts/check_readme_numbers.py`](scripts/check_readme_numbers.py) checks
each of them against the two generated reports (exact, or rounded as written), and
tests run it in CI: a refresh that changes a number fails until the README and
the notebook are updated.

To preview the dashboard locally, serve the folder (browsers block `fetch` on
`file://` pages) and open http://localhost:8000:

```bash
python -m http.server 8000 --directory dashboard
```

The plain-language notebook reads the same database. Install the `notebook`
extra and point it at the database if it is not in `data/`:

```bash
pip install -e ".[notebook]"
JOBMARKET_DB=data/jobmarket.duckdb jupyter nbconvert --to notebook --execute --inplace notebooks/findings.ipynb
```

Then query it with any DuckDB client:

```sql
select occupation_family, count(*) as postings, median(annual_salary) as median_salary
from postings
where is_tech and is_toronto
group by occupation_family
order by postings desc;
```

## Data quality issues handled

Real government data is messy. The pipeline deals with:

- **Three file formats:** most files are UTF-16, tab-separated text. June to
  September 2024 are comma-separated instead, two in UTF-8 and two in
  Windows-1252, with dates written `2024-06-07` and no row identifier. Each
  file's format is detected when it is loaded.
- **Sources that come and go:** which job boards feed Job Bank changes over the
  years (finding 15), so comparisons over several years use employers' direct
  postings, and job board counts are shown apart.
- **Columns change over time:** "Official Language" exists in recent months
  only, so files are combined by column name, not position.
- **Inconsistent headers:** one column is spelled `Economic  Region`, with two
  spaces.
- **Irregular file names** (`oct2026`, `sept2026`, `july2026`): months are found
  through the CKAN API instead of guessing URLs.
- **Missing values** written as `NA`, converted to SQL `NULL`.
- **Salaries in six units** (hour, day, week, bi-weekly, month, year),
  converted to an annual figure. Hourly pay uses the posting's weekly hours, or
  40 hours when none are given. The rules are documented in
  [`staging.sql`](src/jobmarket/sql/staging.sql).
- **Occupation filters:** a code prefix such as `212` would also match
  architects and urban planners, so tech occupations are listed explicitly.
- **Hourly rates labelled per day:** Ontario public-sector IT contract
  requisitions (employer titles starting "RQ" and a digit) that give an hourly
  rate pay mostly $55 to $100 an hour, median $86.90. Those labelled per day
  give $101 to $142, almost always exactly $101: $12.60 an hour for senior IT
  contractors, so the figure is an hourly rate or a placeholder, not a daily
  rate. Their per-day salaries are treated as implausible (317 rows, 237
  Toronto tech postings). A general floor at the minimum wage would not have
  worked: legitimate tipped and student rates in Quebec and Alberta fall
  between $12 and $15 an hour. Excluding them raised the Toronto IT & systems
  median from $94,800 to $96,900 and the software developers' median from
  $111,200 to $120,000.
- **Occupation codes that do not fit the title:** measured, not corrected.
  A hand-labelled sample of 300 Toronto job board postings
  ([`audit/`](audit/README.md)) finds 21% that are not tech jobs, almost all
  coded 21222. The labels cover a sample, so the other postings cannot be
  removed one by one; the report shows the share with its interval and the
  range of postings it implies (`jobmarket audit-sample`, `audit-summary`).
- **One salary repeated across occupations:** 448 Toronto job board tech
  postings, in 11 occupations, give exactly $10,000 a month ($120,000 a year),
  more than four times as often as the next repeated amount ($80 an hour).
  Unlike the template ranges it is not tied to one occupation, so it stays in
  the medians (without it the Toronto tech median moves by about $2,000); the
  specialty table shows how much of each specialty sits on it.

## Limitations

- **Job Bank is not the whole market.** Many tech employers post mainly on
  LinkedIn and their own career sites, so this data shows the market as seen
  on Job Bank and likely under-represents large tech companies.
- **No job descriptions.** The open data has titles and occupation codes but
  no description text, so skills cannot be extracted from it.
- **Telework is not usable:** the field is either "No" or missing in every row.
  The same goes for "Various Location", which is "No" everywhere.
- **Overlapping education labels:** "College/CEGEP" appears alongside longer
  labels for college programs of 3 months to 1 year and of 1 to 2 years, in
  every month. The source does not define how "College/CEGEP" differs from
  them, so the three are kept apart.
- **Requirements are partial:** education and experience are only reported by
  direct employer postings, about a third of all rows.
- **Template salary ranges:** about a third of external tech postings in
  Toronto reuse one wide range per occupation. They are kept, since they are
  real advertised ranges, but measured in a separate table and compared with
  direct postings. Why the boards use them cannot be determined from the data.
- **Ads listed in dozens of regions.** In November 2026 a few external job
  board ads, mostly "remote specialist" roles at $50 an hour, were listed in
  up to 74 of the 76 economic regions: 91.5% of that month's tech rows. Counts
  of distinct postings are barely affected, but each such ad counts once in
  every region it lists, and row counts are not comparable across months. The
  report tracks these ads in its own table.
- **Breaks are dates, not causes.** The step months come from a model of flat
  stretches that ignores slow trends and seasons, and the federal rule
  changes were checked only against their dates. Other rule changes, Job Bank
  site changes or the economy could explain the same steps.
- **Salary outliers exist** (for example, hourly rates entered as yearly). They
  are flagged with a documented rule and excluded from salary statistics, but a
  wrong salary inside the $12 to $250 hourly range cannot be detected.

## Roadmap

- [x] Download monthly files from the official API
- [x] DuckDB pipeline with a cleaned, typed `postings` view
- [x] Salary outlier rules and posting de-duplication across locations
- [x] SQL analysis: demand by occupation, salaries, education and experience, trends
- [x] `jobmarket report`: Markdown report generated from the SQL queries
- [x] Ordered education and experience levels with short labels
- [x] Charts in the generated report (salaries, monthly trend, education)
- [x] Check for repeated template salary ranges; salaries by experience and for direct postings
- [x] Notebook with written findings for a non-technical reader
- [x] Interactive dashboard on GitHub Pages, fed by a documented CSV extract
- [x] Comparison with Canada's other tech hubs
- [x] Industries of direct postings, schedule and permanence
- [x] Salary by level word in employer titles, with and without template ranges
- [x] Hand-labelled audit of occupation codes against employer titles
- [x] Specialty named in employer titles (AI, data, cloud...), checked against the audit
- [x] Bootstrap intervals for salary gaps between Toronto and other places
- [x] Four years of postings: trends in direct postings, source changes, experience asked for
- [x] Breaks in direct postings, dated against federal rule changes

## Development

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check .
pytest --cov=jobmarket
```

Tests use small synthetic files in the real format, so they run without
downloading anything.

## Data source and license

Data: [Job Postings Advertised on Canada's National Job Bank Website](https://open.canada.ca/data/en/dataset/ea639e28-c0fc-48bf-b5dd-b8899bd43072),
Employment and Social Development Canada.

Contains information licensed under the
[Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).

The code in this repository is released under the [MIT License](LICENSE). Raw
data files are not stored in the repository; the dashboard extract in
`dashboard/data/` is derived from them under the same licence.
