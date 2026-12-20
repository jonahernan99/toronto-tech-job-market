-- Title: Tech postings by month and source
-- Distinct tech postings per monthly file.
select
    strftime(source_month, '%Y-%m') as month,
    count(distinct posting_key) filter (where not is_external) as direct_canada,
    count(distinct posting_key) filter (where not is_external and is_toronto) as direct_toronto,
    round(100.0 * direct_toronto / nullif(direct_canada, 0), 1) as direct_toronto_share_pct,
    count(distinct posting_key) filter (where is_external) as job_board_canada,
    count(distinct posting_key) filter (where is_external and is_toronto) as job_board_toronto,
    round(100.0 * job_board_toronto / nullif(job_board_canada, 0), 1)
        as job_board_toronto_share_pct
from history_postings
where is_tech
group by source_month
order by source_month;
