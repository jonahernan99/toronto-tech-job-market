-- Title: Direct employer postings per month by broad occupation category
-- All occupations, by the first digit of the NOC 2021 code, to see whether
-- tech's change is special. Tech occupations sit mostly in natural and applied
-- sciences. The change compares the latest year with two years earlier.
with years as (
    select years_ago, count(distinct source_month) as months
    from history_postings
    group by years_ago
),
counts as (
    select left(noc_code, 1) as digit, years_ago, count(distinct posting_key) as postings
    from history_postings
    where not is_external and noc_code is not null
    group by all
)
select
    case digit
        when '0' then 'Legislative and senior management'
        when '1' then 'Business, finance and administration'
        when '2' then 'Natural and applied sciences'
        when '3' then 'Health'
        when '4' then 'Education, law, social and government services'
        when '5' then 'Art, culture, recreation and sport'
        when '6' then 'Sales and service'
        when '7' then 'Trades, transport and equipment operators'
        when '8' then 'Natural resources and agriculture'
        when '9' then 'Manufacturing and utilities'
        else digit
    end as category,
    round(max(postings / months) filter (where years_ago = 2)) as per_month_2_years_ago,
    round(max(postings / months) filter (where years_ago = 0)) as per_month_latest,
    round(
        100.0 * max(postings / months) filter (where years_ago = 0)
        / max(postings / months) filter (where years_ago = 2) - 100, 1
    ) as change_pct
from counts
join years using (years_ago)
group by digit
order by change_pct nulls last, category;
