-- Title: Direct employer postings per month by tech family
-- Distinct direct postings in Canada, averaged over the months of each year.
-- The change compares the latest year with two years earlier.
with years as (
    select years_ago, count(distinct source_month) as months
    from history_postings
    group by years_ago
),
counts as (
    select
        coalesce(occupation_family, 'All other occupations') as family,
        years_ago,
        count(distinct posting_key) as postings
    from history_postings
    where not is_external
    group by all
    union all
    select 'All tech', years_ago, count(distinct posting_key)
    from history_postings
    where not is_external and is_tech
    group by all
)
select
    family,
    round(max(postings / months) filter (where years_ago = 2), 1) as per_month_2_years_ago,
    round(max(postings / months) filter (where years_ago = 1), 1) as per_month_1_year_ago,
    round(max(postings / months) filter (where years_ago = 0), 1) as per_month_latest,
    round(
        100.0 * max(postings / months) filter (where years_ago = 0)
        / max(postings / months) filter (where years_ago = 2) - 100, 1
    ) as change_pct
from counts
join years using (years_ago)
group by family
order by family = 'All other occupations', family = 'All tech', per_month_latest desc, family;
