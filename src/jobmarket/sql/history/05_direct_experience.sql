-- Title: Experience asked for in direct tech postings, year by year
-- Share of direct employer tech postings in Canada by the experience they ask
-- for. The last column gives the share asking for under 2 years in all other
-- occupations, for comparison.
with one_per_posting as (
    select *
    from history_postings
    where not is_external and experience is not null
    qualify row_number() over (partition by posting_key order by posting_id) = 1
)
select
    year,
    count(*) filter (where is_tech) as tech_postings,
    round(
        100.0 * count(*) filter (where is_tech and experience_rank <= 3)
        / count(*) filter (where is_tech), 1
    ) as under_2_years_pct,
    round(
        100.0 * count(*) filter (where is_tech and experience_rank = 4)
        / count(*) filter (where is_tech), 1
    ) as from_2_to_3_years_pct,
    round(
        100.0 * count(*) filter (where is_tech and experience_rank in (5, 6))
        / count(*) filter (where is_tech), 1
    ) as from_3_years_pct,
    round(
        100.0 * count(*) filter (where not is_tech and experience_rank <= 3)
        / count(*) filter (where not is_tech), 1
    ) as other_occupations_under_2_years_pct
from one_per_posting
group by year, years_ago
order by years_ago desc;
