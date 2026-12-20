-- Title: Direct tech postings asking for under 2 years of experience, by family
-- Canada, direct employer postings. A fall inside every family means the
-- overall change is not only a shift towards more senior families.
with one_per_posting as (
    select *
    from history_postings
    where is_tech and not is_external and experience is not null
    qualify row_number() over (partition by posting_key order by posting_id) = 1
)
select
    occupation_family as family,
    count(*) filter (where years_ago = 2) as postings_2_years_ago,
    round(
        100.0 * count(*) filter (where years_ago = 2 and experience_rank <= 3)
        / nullif(count(*) filter (where years_ago = 2), 0), 1
    ) as under_2_years_2_years_ago_pct,
    count(*) filter (where years_ago = 0) as postings_latest,
    round(
        100.0 * count(*) filter (where years_ago = 0 and experience_rank <= 3)
        / nullif(count(*) filter (where years_ago = 0), 0), 1
    ) as under_2_years_latest_pct
from one_per_posting
group by occupation_family
order by postings_latest desc, family;
