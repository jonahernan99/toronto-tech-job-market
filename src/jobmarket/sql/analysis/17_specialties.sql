-- Title: Specialty named in employer titles, Toronto Region vs. rest of Canada tech postings (CAD)
-- Job board postings only, the ones that keep the employer's title. Each title
-- gets one specialty from ordered patterns (jobmarket/specialties.py): AI
-- training gigs and security guards first, then AI and machine learning,
-- security, QA, data, cloud and DevOps, mobile, web, enterprise platforms,
-- embedded, analysis, IT support and general software. A title naming a
-- specialty is a tech job in all but 5 of 206 hand-labelled postings; one
-- naming none is not in 31 of 66. Shares are of each area's job board tech
-- postings. Salaries leave out template ranges (as in the seniority table)
-- and implausible values; one row per posting, rounded to the nearest $100.
-- Many medians land on $120,000: 448 Toronto job board postings, in 11
-- occupations, give exactly $10,000 a month, the most repeated single salary
-- (the next, $80 an hour, appears 103 times). at_10k_month_pct shows how much
-- of each specialty sits on that value; quartiles show the spread around it.
-- AI training gig salaries are hourly rates annualized like every hourly
-- posting (the weekly hours given, else 40); the gigs are paid by the hour
-- and rarely full time, so they are not yearly earnings.
with tech as (
    select *
    from postings
    where is_tech and title_specialty is not null
    qualify row_number() over (partition by posting_key order by posting_id) = 1
),
ranges as (
    select salary_per, salary_min, salary_max
    from postings
    where is_tech and is_toronto and salary_is_plausible
    qualify row_number() over (partition by posting_key order by posting_id) = 1
),
templates as (
    select salary_per, salary_min, salary_max
    from ranges
    group by salary_per, salary_min, salary_max
    having count(*) >= 20 and salary_max > salary_min
),
marked as (
    select
        t.*,
        t.is_toronto and t.salary_is_plausible and r.salary_min is null as is_salary,
        t.salary_per = 'Month' and t.salary_min = 10000 and t.salary_max = 10000
            as is_10k_month
    from tech as t
    left join templates as r
        on r.salary_per = t.salary_per
        and r.salary_min = t.salary_min
        and r.salary_max = t.salary_max
)
select
    title_specialty as specialty,
    count(*) filter (where is_toronto) as toronto_postings,
    round(100.0 * toronto_postings / sum(toronto_postings) over (), 1) as toronto_pct,
    round(
        100.0 * count(*) filter (where not is_toronto)
        / sum(count(*) filter (where not is_toronto)) over (),
        1
    ) as rest_pct,
    count(*) filter (where is_salary) as toronto_salaries,
    round(
        100.0 * count(*) filter (where is_salary and is_10k_month) / toronto_salaries, 1
    ) as at_10k_month_pct,
    round(quantile_cont(annual_salary, 0.25) filter (where is_salary), -2) as toronto_q1,
    round(median(annual_salary) filter (where is_salary), -2) as toronto_median,
    round(quantile_cont(annual_salary, 0.75) filter (where is_salary), -2) as toronto_q3
from marked
group by title_specialty
order by
    title_specialty = 'AI training gig',
    title_specialty = 'No specialty word',
    toronto_postings desc,
    title_specialty;
