-- Title: Salary by seniority word in employer titles, Toronto Region tech postings (CAD)
-- Only external job board postings keep the title the employer wrote, so this
-- table covers them alone. Each title gets the most specific level word it
-- contains, checked in this order: intern or co-op, junior, intermediate,
-- manager or director, lead or principal, senior. Ambiguous words (associate,
-- staff, architect) are not used. Template ranges are the repeated wide ranges
-- of the repeated ranges table (at least 20 Toronto tech postings, minimum
-- below maximum); they apply one range to a whole occupation whatever the
-- level, so medians are shown with and without them. Plausible salaries, one
-- row per posting, medians rounded to the nearest $100.
with toronto as (
    select *
    from postings
    where is_tech and is_toronto and salary_is_plausible
    qualify row_number() over (partition by posting_key order by posting_id) = 1
),
ranges as (
    select salary_per, salary_min, salary_max
    from toronto
    group by salary_per, salary_min, salary_max
    having count(*) >= 20 and salary_max > salary_min
),
titled as (
    select
        t.annual_salary,
        r.salary_min is not null as is_template,
        lower(t.original_title) as title
    from toronto as t
    left join ranges as r
        on r.salary_per = t.salary_per
        and r.salary_min = t.salary_min
        and r.salary_max = t.salary_max
    where t.original_title is not null
),
levelled as (
    select
        *,
        case
            when regexp_matches(title, '\b(intern|internship|co-op|coop)\b')
                or regexp_matches(title, '\b(summer|co-op|coop) student\b') then 1
            when regexp_matches(title, '\b(junior|jr|entry[- ]level)\b') then 2
            when regexp_matches(title, '\b(intermediate|mid[- ]level)\b') then 3
            when regexp_matches(title, '\b(manager|director|head of|vp|vice president)\b') then 6
            when regexp_matches(title, '\b(lead|principal)\b') then 5
            when regexp_matches(title, '\b(senior|sr)\b') then 4
            else 7
        end as level_rank
    from titled
)
select
    case level_rank
        when 1 then 'Intern or co-op'
        when 2 then 'Junior'
        when 3 then 'Intermediate'
        when 4 then 'Senior'
        when 5 then 'Lead or principal'
        when 6 then 'Manager or director'
        else 'No level word'
    end as level,
    count(*) as postings,
    round(100.0 * count(*) filter (where is_template) / count(*), 1) as template_pct,
    round(median(annual_salary), -2) as median_all,
    count(*) filter (where not is_template) as non_template_postings,
    round(median(annual_salary) filter (where not is_template), -2) as median_non_template
from levelled
group by level_rank
order by level_rank;
