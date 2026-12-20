-- Title: Postings per month by source, year by year
-- Distinct postings per monthly file, averaged over each year. Years are
-- 12-month blocks counted back from the latest month, so the first one may
-- hold fewer months. Direct postings are written by employers on Job Bank;
-- the others are copied from external job boards. Tech share is the share of
-- all the source's postings that are tech occupations.
select
    year,
    count(distinct source_month) as months,
    round(count(distinct posting_key) filter (where is_tech and not is_external) / months)
        as direct_tech,
    round(count(distinct posting_key) filter (where not is_external) / months) as direct_all,
    round(100.0 * direct_tech / direct_all, 1) as direct_tech_share_pct,
    round(count(distinct posting_key) filter (where is_tech and is_external) / months)
        as job_board_tech,
    round(count(distinct posting_key) filter (where is_external) / months) as job_board_all,
    round(100.0 * job_board_tech / job_board_all, 1) as job_board_tech_share_pct
from history_postings
group by year, years_ago
order by years_ago desc;
