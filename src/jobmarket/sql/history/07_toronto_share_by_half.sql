-- Title: Toronto's share of Canada's tech postings, by half of each year
-- The first and last six months of each 12-month year. A seasonal pattern
-- would repeat from year to year. Shares are of distinct postings.
select
    year,
    case when half = 1 then 'first six months' else 'last six months' end as half_year,
    count(distinct posting_key) as tech_postings,
    round(100.0 * count(distinct posting_key) filter (where is_toronto) / tech_postings, 1)
        as toronto_all_pct,
    round(
        100.0 * count(distinct posting_key) filter (where is_toronto and is_external)
        / nullif(count(distinct posting_key) filter (where is_external), 0), 1
    ) as toronto_job_board_pct,
    round(
        100.0 * count(distinct posting_key) filter (where is_toronto and not is_external)
        / nullif(count(distinct posting_key) filter (where not is_external), 0), 1
    ) as toronto_direct_pct
from (
    select *, case when months_ago % 12 >= 6 then 1 else 2 end as half
    from history_postings
    where is_tech
)
group by year, years_ago, half
order by years_ago desc, half;
