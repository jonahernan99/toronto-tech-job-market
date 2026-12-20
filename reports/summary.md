# Toronto Tech Job Market: SQL Analysis Report

Generated on 2026-12-20 by `jobmarket report` from the queries in [`src/jobmarket/sql/analysis`](../src/jobmarket/sql/analysis). Salaries are in CAD.

## Overview

_Rows are postings at one work location; distinct postings merge the same ad repeated in several cities (see posting_key in staging.sql)._

| Months | Rows | Postings | Tech rows | Tech postings | Toronto tech rows | Toronto tech postings |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 618,074 | 525,309 | 23,747 | 12,195 | 6,343 | 5,894 |

## Share of Canada's tech postings located in the Toronto Region

_Distinct postings per occupation family. An ad listed in Toronto and in another region counts in both._

| Family | Canada postings | Toronto postings | Toronto share % |
| --- | ---: | ---: | ---: |
| IT & systems | 4,042 | 2,080 | 51.5% |
| Software | 3,563 | 1,929 | 54.1% |
| Networks & support | 1,830 | 533 | 29.1% |
| Data | 1,304 | 701 | 53.8% |
| Web | 874 | 379 | 43.4% |
| Security | 582 | 272 | 46.7% |

## Median annual salary by family, Toronto Region vs. rest of Canada (CAD)

_Plausible salaries only, one row per posting and region so an ad repeated in many cities is not weighted several times. Rounded to the nearest $100._

![Median annual salary by family, Toronto Region vs. rest of Canada (CAD)](figures/salary_by_family.png)

| Family | Toronto postings | Toronto median | Rest postings | Rest of canada median |
| --- | ---: | ---: | ---: | ---: |
| IT & systems | 1,956 | 96,900 | 1,990 | 81,100 |
| Software | 1,788 | 120,000 | 1,644 | 93,600 |
| Data | 695 | 103,700 | 595 | 89,400 |
| Networks & support | 531 | 75,900 | 1,308 | 69,200 |
| Web | 376 | 83,200 | 503 | 72,800 |
| Security | 272 | 106,200 | 313 | 97,000 |

## Top tech occupations in the Toronto Region

_Distinct postings, with the salary range of those that state a plausible salary (25th, 50th and 75th percentiles, CAD, rounded to $100)._

| Occupation | Postings | With salary | P25 | Median | P75 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Information systems specialists | 1,750 | 1,626 | 65,000 | 97,200 | 124,800 |
| Software developers and programmers | 1,171 | 1,042 | 99,500 | 120,000 | 120,000 |
| Software engineers and designers | 696 | 684 | 115,000 | 122,800 | 131,400 |
| Data scientists | 477 | 471 | 98,400 | 103,700 | 108,200 |
| Business systems specialists | 330 | 330 | 93,300 | 95,900 | 96,900 |
| Web developers and programmers | 326 | 323 | 75,000 | 83,200 | 120,000 |
| Cybersecurity specialists | 272 | 272 | 101,900 | 106,200 | 106,200 |
| Computer network and web technicians | 213 | 212 | 65,900 | 77,000 | 120,000 |
| User support technicians | 199 | 198 | 57,300 | 66,400 | 72,000 |
| Database analysts and data administrators | 162 | 162 | 87,200 | 89,500 | 90,400 |

## Monthly tech postings, Toronto Region vs. Canada

_Distinct postings per monthly file._

![Monthly tech postings, Toronto Region vs. Canada](figures/monthly_trend.png)

| Month | Toronto postings | Canada postings | Toronto share % |
| --- | ---: | ---: | ---: |
| 2025-12 | 548 | 935 | 58.6% |
| 2026-01 | 588 | 1,171 | 50.2% |
| 2026-02 | 632 | 1,150 | 55.0% |
| 2026-03 | 703 | 1,306 | 53.8% |
| 2026-04 | 675 | 1,201 | 56.2% |
| 2026-05 | 464 | 921 | 50.4% |
| 2026-06 | 419 | 977 | 42.9% |
| 2026-07 | 342 | 886 | 38.6% |
| 2026-08 | 418 | 915 | 45.7% |
| 2026-09 | 438 | 999 | 43.8% |
| 2026-10 | 386 | 922 | 41.9% |
| 2026-11 | 281 | 812 | 34.6% |

## Education asked for in Toronto Region tech postings

_Only direct employer postings report education, so external postings are left out of the percentages. Levels are ordered from lowest to highest._

![Education asked for in Toronto Region tech postings](figures/education.png)

| Education | Postings | Pct |
| --- | ---: | ---: |
| No formal education | 6 | 0.7% |
| High school | 44 | 5.4% |
| Trades certificate | 6 | 0.7% |
| College, under 1 year | 11 | 1.4% |
| College, 1 to 2 years | 112 | 13.8% |
| College/CEGEP, length not stated | 194 | 24.0% |
| Bachelor's degree | 415 | 51.3% |
| Master's degree | 16 | 2.0% |
| Doctorate | 5 | 0.6% |

## Experience asked for in Toronto Region tech postings

_Only direct employer postings report experience, so external postings are left out of the percentages. Levels are ordered from least to most._

| Experience | Postings | Pct |
| --- | ---: | ---: |
| None | 55 | 6.8% |
| Under 7 months | 34 | 4.2% |
| 7 to 12 months | 61 | 7.5% |
| 1 to 2 years | 194 | 24.0% |
| 2 to 3 years | 191 | 23.6% |
| 3 to 5 years | 133 | 16.4% |
| 5 years or more | 141 | 17.4% |

## Salary data quality by pay unit (all postings)

_Rows whose implied hourly rate falls outside $12 to $250 are flagged as implausible and excluded from salary statistics._

| Pay unit | Rows | Implausible | Implausible % |
| --- | ---: | ---: | ---: |
| Hour | 517,477 | 1,888 | 0.4% |
| Year | 88,242 | 1,223 | 1.4% |
| Month | 4,383 | 348 | 7.9% |
| Bi-weekly | 2,447 | 168 | 6.9% |
| Day | 2,286 | 539 | 23.6% |
| Week | 2,226 | 147 | 6.6% |
| missing | 1,013 | 0 | 0.0% |

## Salary by experience asked for, Toronto Region tech postings (CAD)

_Only direct employer postings report experience, so this table covers them alone; their salaries are lower than those of external postings. Plausible salaries, one row per posting, percentiles rounded to the nearest $100._

![Salary by experience asked for, Toronto Region tech postings (CAD)](figures/salary_by_experience.png)

| Experience | Postings | P25 | Median | P75 |
| --- | ---: | ---: | ---: | ---: |
| None | 55 | 60,200 | 67,300 | 81,100 |
| Under 7 months | 34 | 56,900 | 61,000 | 73,900 |
| 7 to 12 months | 61 | 62,700 | 70,200 | 77,200 |
| 1 to 2 years | 194 | 65,000 | 71,500 | 83,700 |
| 2 to 3 years | 191 | 69,200 | 77,000 | 91,800 |
| 3 to 5 years | 132 | 80,700 | 93,200 | 104,900 |
| 5 years or more | 140 | 95,000 | 108,500 | 130,000 |

## Repeated wide salary ranges in Toronto Region tech postings

_A repeated wide range is a minimum and maximum that differ (for example $30.00 to $69.74 an hour) and appear in at least 20 distinct Toronto tech postings. In this data each one belongs to a single occupation, recurs across months and comes from external job boards, so they look like occupation-wide templates rather than individual offers. Round single values such as $50 an hour also repeat, but across many occupations, and are not counted here. Range midpoints drive the medians of external postings, which is why salaries are also shown for direct employer postings alone (next table)._

| Source | Postings with salary | In repeated ranges | Repeated % |
| --- | ---: | ---: | ---: |
| Direct employer postings | 806 | 0 | 0.0% |
| External job boards | 4,812 | 1,642 | 34.1% |
| All | 5,618 | 1,642 | 29.2% |

## Median annual salary by family, direct employer postings only (CAD)

_The same comparison as the salary table above, restricted to postings that employers publish on Job Bank themselves, where repeated template ranges are rare. Samples are smaller, so read differences of a few thousand dollars with care. Plausible salaries, one row per posting and region, rounded to $100._

| Family | Toronto postings | Toronto median | Rest postings | Rest of canada median |
| --- | ---: | ---: | ---: | ---: |
| Networks & support | 237 | 67,300 | 620 | 65,500 |
| Software | 195 | 97,500 | 422 | 90,000 |
| IT & systems | 158 | 87,800 | 345 | 83,100 |
| Data | 97 | 92,500 | 177 | 80,000 |
| Web | 92 | 65,500 | 278 | 68,300 |
| Security | 28 | 98,300 | 62 | 97,000 |

## Toronto compared with Canada's other tech hubs (CAD)

_The eight economic regions with the most distinct tech postings, chosen by that rule rather than by hand. A posting listed in two regions counts once in each. Salaries are shown for all postings and for direct employer postings alone, because external job boards' repeated template ranges raise the all-postings median. Direct samples outside Toronto are small, so read the counts. Plausible salaries, medians rounded to the nearest $100._

![Toronto compared with Canada's other tech hubs (CAD)](figures/tech_hubs.png)

| Region | Province | Postings | Direct % | Median all | Direct salaries | Median direct |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Toronto Region | Ontario | 5,894 | 13.7% | 101,900 | 806 | 80,000 |
| Lower Mainland–Southwest Region | British Columbia | 1,267 | 33.8% | 84,800 | 428 | 76,500 |
| Montréal Region | Québec | 900 | 21.9% | 90,000 | 197 | 73,000 |
| Calgary Region | Alberta | 413 | 34.9% | 82,000 | 144 | 74,600 |
| Montérégie Region | Québec | 329 | 13.4% | 64,500 | 44 | 72,300 |
| Ottawa Region | Ontario | 306 | 27.5% | 87,500 | 84 | 84,200 |
| Kitchener–Waterloo–Barrie Region | Ontario | 292 | 25.0% | 82,200 | 73 | 76,800 |
| Edmonton Region | Alberta | 288 | 41.7% | 77,700 | 120 | 71,800 |

## Industries of direct employer tech postings (CAD)

_Only employers posting on Job Bank themselves state their industry (NAICS sector), so this table covers direct postings alone. Shares are of direct tech postings with an industry in each region; the ten largest Toronto industries are shown. Salaries are medians of plausible salaries, rounded to $100. Large employers that recruit on their own sites, such as banks, are largely absent from Job Bank, which this table makes visible._

![Industries of direct employer tech postings (CAD)](figures/direct_industries.png)

| Industry | Toronto postings | Toronto % | Toronto median | Rest postings | Rest % |
| --- | ---: | ---: | ---: | ---: | ---: |
| Professional, scientific and technical services | 372 | 46.0% | 88,000 | 889 | 46.7% |
| Information and cultural industries | 94 | 11.6% | 85,600 | 126 | 6.6% |
| Wholesale trade | 47 | 5.8% | 67,300 | 73 | 3.8% |
| Manufacturing | 43 | 5.3% | 78,000 | 101 | 5.3% |
| Transportation and warehousing | 42 | 5.2% | 66,400 | 52 | 2.7% |
| Educational services | 41 | 5.1% | 65,500 | 66 | 3.5% |
| Finance and insurance | 36 | 4.4% | 83,000 | 23 | 1.2% |
| Employment services | 27 | 3.3% | 98,800 | 33 | 1.7% |
| Retail trade | 21 | 2.6% | 74,900 | 119 | 6.3% |
| Construction | 17 | 2.1% | 78,000 | 54 | 2.8% |

## Schedule and permanence of tech postings

_Schedule (full or part time) is reported by both sources and covers all postings; permanence (permanent, term or contract, ...) is reported only by direct employer postings. Shares are within each region and measure. Most part-time postings come from external job boards and give no weekly hours, so their pay is annualized at 40 hours, a full-time equivalent._

| Measure | Value | Toronto postings | Toronto % | Rest postings | Rest % |
| --- | --- | ---: | ---: | ---: | ---: |
| Schedule | Full time | 5,168 | 87.7% | 6,046 | 93.7% |
| Schedule | Part time | 645 | 10.9% | 209 | 3.2% |
| Schedule | Not stated | 76 | 1.3% | 170 | 2.6% |
| Schedule | Part time leading to full time | 5 | 0.1% | 26 | 0.4% |
| Permanence (direct postings) | Permanent employment | 757 | 93.7% | 1,669 | 87.7% |
| Permanence (direct postings) | Term or contract | 46 | 5.7% | 226 | 11.9% |
| Permanence (direct postings) | Seasonal employment | 4 | 0.5% | 3 | 0.2% |
| Permanence (direct postings) | Casual employment | 1 | 0.1% | 6 | 0.3% |

## Salary by seniority word in employer titles, Toronto Region tech postings (CAD)

_Only external job board postings keep the title the employer wrote, so this table covers them alone. Each title gets the most specific level word it contains, checked in this order: intern or co-op, junior, intermediate, manager or director, lead or principal, senior. Ambiguous words (associate, staff, architect) are not used. Template ranges are the repeated wide ranges of the repeated ranges table (at least 20 Toronto tech postings, minimum below maximum); they apply one range to a whole occupation whatever the level, so medians are shown with and without them. Plausible salaries, one row per posting, medians rounded to the nearest $100._

![Salary by seniority word in employer titles, Toronto Region tech postings (CAD)](figures/title_levels.png)

| Level | Postings | Template % | Median all | Non template postings | Median non template |
| --- | ---: | ---: | ---: | ---: | ---: |
| Intern or co-op | 71 | 66.2% | 93,300 | 24 | 72,600 |
| Junior | 17 | 0.0% | 75,000 | 17 | 75,000 |
| Intermediate | 24 | 20.8% | 114,700 | 19 | 116,900 |
| Senior | 910 | 48.7% | 111,200 | 467 | 123,300 |
| Lead or principal | 243 | 68.3% | 103,700 | 77 | 120,000 |
| Manager or director | 212 | 56.6% | 103,700 | 92 | 118,700 |
| No level word | 2,992 | 26.1% | 103,700 | 2,211 | 103,800 |

## Tech postings listed in ten or more economic regions, by month

_A data quality check. Almost every tech posting covers one to three of Canada's 76 economic regions; a few external job board ads are listed in dozens, one row per city, and inflate row counts (not distinct postings). Wide postings are ads in 10 or more regions; months without any are left out._

| Month | Wide postings | Most regions | Wide rows | Tech rows | Wide share of rows % |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2026-01 | 1 | 13 | 16 | 1,301 | 1.2% |
| 2026-07 | 1 | 65 | 287 | 1,225 | 23.4% |
| 2026-10 | 3 | 43 | 226 | 1,205 | 18.8% |
| 2026-11 | 14 | 74 | 10,014 | 10,941 | 91.5% |

## Specialty named in employer titles, Toronto Region vs. rest of Canada tech postings (CAD)

_Job board postings only, the ones that keep the employer's title. Each title gets one specialty from ordered patterns (jobmarket/specialties.py): AI training gigs and security guards first, then AI and machine learning, security, QA, data, cloud and DevOps, mobile, web, enterprise platforms, embedded, analysis, IT support and general software. A title naming a specialty is a tech job in all but 5 of 206 hand-labelled postings; one naming none is not in 31 of 66. Shares are of each area's job board tech postings. Salaries leave out template ranges (as in the seniority table) and implausible values; one row per posting, rounded to the nearest $100. Many medians land on $120,000: 448 Toronto job board postings, in 11 occupations, give exactly $10,000 a month, the most repeated single salary (the next, $80 an hour, appears 103 times). at_10k_month_pct shows how much of each specialty sits on that value; quartiles show the spread around it. AI training gig salaries are hourly rates annualized like every hourly posting (the weekly hours given, else 40); the gigs are paid by the hour and rarely full time, so they are not yearly earnings._

![Specialty named in employer titles, Toronto Region vs. rest of Canada tech postings (CAD)](figures/specialties.png)

| Specialty | Toronto postings | Toronto % | Rest % | Toronto salaries | At 10k month % | Toronto Q1 | Toronto median | Toronto Q3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| General software and engineering | 644 | 13.8% | 13.8% | 302 | 16.2% | 92,500 | 120,000 | 145,600 |
| Data | 493 | 10.6% | 8.3% | 201 | 28.9% | 95,300 | 120,000 | 135,000 |
| Web and full stack | 355 | 7.6% | 5.9% | 226 | 20.4% | 85,800 | 120,000 | 147,600 |
| Cloud and DevOps | 342 | 7.3% | 4.3% | 224 | 48.7% | 120,000 | 120,000 | 120,800 |
| AI and machine learning | 271 | 5.8% | 2.9% | 119 | 35.3% | 100,000 | 120,000 | 123,500 |
| QA and testing | 232 | 5.0% | 1.5% | 106 | 33.0% | 96,200 | 120,000 | 141,000 |
| Enterprise platforms | 206 | 4.4% | 3.1% | 129 | 29.5% | 94,000 | 120,000 | 125,000 |
| IT support and networks | 206 | 4.4% | 10.2% | 143 | 11.2% | 68,100 | 80,000 | 116,300 |
| Security | 177 | 3.8% | 4.1% | 91 | 17.6% | 91,400 | 115,000 | 135,200 |
| Business and systems analysis | 147 | 3.2% | 4.6% | 22 | 27.3% | 92,600 | 119,900 | 120,000 |
| Mobile | 75 | 1.6% | 1.7% | 39 | 48.7% | 104,200 | 120,000 | 120,000 |
| Embedded and automation | 42 | 0.9% | 1.5% | 37 | 5.4% | 100,200 | 109,400 | 111,800 |
| No specialty word | 1,154 | 24.7% | 38.0% | 875 | 0.6% | 53,900 | 72,500 | 105,600 |
| AI training gig | 322 | 6.9% | 0.1% | 321 | 0.0% | 72,800 | 124,800 | 166,400 |

## AI and machine learning titles and AI training gigs by month, Canada tech postings

_Job board tech postings with the employer's title, per monthly file, and how many name AI or machine learning (an AI engineer, a machine learning scientist) or are AI training gigs (remote experts paid by the hour to write or rate training data for AI models). See the specialty table for the rules._

| Month | Titled postings | AI/ML postings | AI/ML % | Gig postings | Gig % |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2025-12 | 627 | 41 | 6.5% | 0 | 0.0% |
| 2026-01 | 851 | 41 | 4.8% | 2 | 0.2% |
| 2026-02 | 858 | 40 | 4.7% | 0 | 0.0% |
| 2026-03 | 967 | 47 | 4.9% | 24 | 2.5% |
| 2026-04 | 885 | 54 | 6.1% | 39 | 4.4% |
| 2026-05 | 639 | 23 | 3.6% | 70 | 11.0% |
| 2026-06 | 664 | 32 | 4.8% | 49 | 7.4% |
| 2026-07 | 603 | 24 | 4.0% | 5 | 0.8% |
| 2026-08 | 629 | 18 | 2.9% | 61 | 9.7% |
| 2026-09 | 672 | 17 | 2.5% | 46 | 6.8% |
| 2026-10 | 625 | 21 | 3.4% | 21 | 3.4% |
| 2026-11 | 553 | 27 | 4.9% | 8 | 1.4% |

## Title audit: sampled Toronto job board tech postings that are not tech jobs

_A hash-ordered random sample of Toronto Region tech postings with an employer title, labelled by hand (audit/README.md). Not tech: another occupation or an AI training gig. Unclear titles count as postings but not as errors, so the share is a lower bound. Intervals are 95% Wilson intervals; the estimated range applies them to all job board postings of the group, one row per posting._

| Group | Job board postings | Sampled | Not tech | Unclear | Not tech % | Interval low % | Interval high % | Estimated not tech low | Estimated not tech high |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All tech codes | 4,742 | 300 | 64 | 26 | 21.3% | 17.1% | 26.3% | 810 | 1,248 |
| IT & systems | 1,894 | 124 | 59 | 16 | 47.6% | 39.0% | 56.3% | 739 | 1,067 |
| Software | 1,588 | 93 | 4 | 4 | 4.3% | 1.7% | 10.5% | 27 | 167 |
| Data | 542 | 37 | 1 | 2 | 2.7% | 0.5% | 13.8% | 3 | 75 |
| Networks & support | 256 | 18 | 0 | 3 | 0.0% | 0.0% | 17.6% | 0 | 45 |
| Web | 223 | 15 | 0 | 1 | 0.0% | 0.0% | 20.4% | 0 | 45 |
| Security | 239 | 13 | 0 | 0 | 0.0% | 0.0% | 22.8% | 0 | 55 |
| NOC 21222 | 1,651 | 112 | 59 | 15 | 52.7% | 43.5% | 61.7% | 718 | 1,018 |
| Other codes | 3,091 | 188 | 5 | 11 | 2.7% | 1.1% | 6.1% | 35 | 188 |

## Title audit: median salary of the sampled postings by label (CAD)

_Plausible salaries of the sampled postings, as annual figures; hourly rates are annualized at the stated hours or 40 a week, which overstates part-time gigs. Medians rounded to the nearest $100._

| Sample | Label | Postings | With salary | Median salary |
| --- | --- | ---: | ---: | ---: |
| All sampled | not_tech | 64 | 62 | 88,900 |
| All sampled | not_tech: ai training gig | 28 | 28 | 135,200 |
| All sampled | not_tech: other occupation | 36 | 34 | 65,300 |
| All sampled | tech | 210 | 193 | 104,300 |
| All sampled | unclear | 26 | 25 | 83,200 |
| IT & systems | not_tech | 59 | 57 | 92,600 |
| IT & systems | not_tech: ai training gig | 27 | 27 | 135,200 |
| IT & systems | not_tech: other occupation | 32 | 30 | 67,800 |
| IT & systems | tech | 49 | 44 | 97,200 |
| IT & systems | unclear | 16 | 15 | 79,800 |

## Direct salary gap by family, Toronto minus the rest of Canada (CAD)

_Difference between the two medians of the direct employer salary table, with a 95% bootstrap interval (4,000 resamples of both groups). An interval that includes zero means these postings cannot tell which place pays more. Postings are treated as independent, so the real uncertainty is larger where one employer posted several ads. Rounded to the nearest $100._

![Direct salary gap by family, Toronto minus the rest of Canada (CAD)](figures/direct_family_gaps.png)

| Family | Toronto salaries | Rest salaries | Gap | Interval low | Interval high | Toronto is |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Networks & support | 237 | 620 | 1,800 | -100 | 3,700 | not distinguishable |
| Software | 195 | 422 | 7,500 | 1,300 | 11,300 | higher |
| IT & systems | 158 | 345 | 4,700 | -100 | 7,900 | not distinguishable |
| Data | 97 | 177 | 12,500 | 5,800 | 17,000 | higher |
| Web | 92 | 278 | -2,700 | -4,700 | 600 | not distinguishable |
| Security | 28 | 62 | 1,300 | -14,400 | 8,300 | not distinguishable |

## Direct salary gap by tech hub, each region minus Toronto (CAD)

_Same method as the table above, for the regions of the tech hubs table. Families are pooled, so a gap also reflects a different mix of occupations. Salaries are not adjusted for the cost of living._

| Region | Region salaries | Toronto salaries | Gap | Interval low | Interval high | Region is |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Lower Mainland–Southwest Region | 428 | 807 | -3,500 | -6,700 | -500 | lower |
| Montréal Region | 197 | 807 | -7,000 | -10,700 | -3,000 | lower |
| Calgary Region | 144 | 807 | -5,400 | -9,400 | -2,500 | lower |
| Montérégie Region | 44 | 807 | -7,700 | -15,000 | -500 | lower |
| Ottawa Region | 84 | 807 | 4,200 | -2,500 | 14,300 | not distinguishable |
| Kitchener–Waterloo–Barrie Region | 73 | 807 | -3,200 | -6,900 | 9,100 | not distinguishable |
| Edmonton Region | 120 | 807 | -8,200 | -11,800 | -3,400 | lower |

---

Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Source: [Job Postings Advertised on Canada's National Job Bank Website](https://open.canada.ca/data/en/dataset/ea639e28-c0fc-48bf-b5dd-b8899bd43072), Employment and Social Development Canada.
