-- Title: Tech postings listed in ten or more economic regions, by month
-- A data quality check. Almost every tech posting covers one to three of Canada's 76 economic regions; a few external job board ads are listed in dozens, one row per city, and inflate row counts (not distinct postings). Wide postings are ads in 10 or more regions; months without any are left out.
with by_posting as (
    select
        source_month,
        posting_key,
        count(*) as row_count,
        count(distinct economic_region) as regions
    from postings
    where is_tech
    group by source_month, posting_key
),

by_month as (
    select
        source_month,
        count(*) filter (where regions >= 10) as wide_postings,
        max(regions) as most_regions,
        coalesce(sum(row_count) filter (where regions >= 10), 0) as wide_rows,
        sum(row_count) as tech_rows
    from by_posting
    group by source_month
)

select
    strftime(source_month, '%Y-%m') as month,
    wide_postings,
    most_regions,
    wide_rows,
    tech_rows,
    round(100.0 * wide_rows / tech_rows, 1) as wide_share_of_rows_pct
from by_month
where wide_postings > 0
order by source_month;
