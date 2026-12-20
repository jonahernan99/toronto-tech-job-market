-- Title: Largest month-to-month changes in job board postings
-- All occupations, in the four provinces with the most job board postings. A
-- jump here that direct postings of the same province do not share points to a
-- change in which job boards feed Job Bank, not to a change in hiring. The
-- eight largest changes, by ratio, are listed.
with provinces as (
    select province
    from history_postings
    where is_external and province is not null
    group by province
    order by count(distinct posting_key) desc, province
    limit 4
),
monthly as (
    select
        province,
        source_month,
        count(distinct posting_key) filter (where is_external) as boards,
        count(distinct posting_key) filter (where is_external and is_tech) as boards_tech,
        count(distinct posting_key) filter (where not is_external) as direct
    from history_postings
    where province in (select province from provinces)
    group by province, source_month
),
changes as (
    select
        *,
        lag(boards) over w as boards_before,
        lag(boards_tech) over w as tech_before,
        lag(direct) over w as direct_before
    from monthly
    window w as (partition by province order by source_month)
)
select
    strftime(source_month, '%Y-%m') as month,
    province,
    boards_before as job_board_before,
    boards as job_board_after,
    round(100.0 * boards / nullif(boards_before, 0) - 100, 1) as job_board_change_pct,
    round(100.0 * boards_tech / nullif(tech_before, 0) - 100, 1) as job_board_tech_change_pct,
    round(100.0 * direct / nullif(direct_before, 0) - 100, 1) as direct_change_pct
from changes
where boards > 0 and boards_before > 0
order by abs(ln(boards / boards_before)) desc, month, province
limit 8;
