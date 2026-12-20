-- Title: AI in job board tech titles, year by year
-- Share of job board tech postings whose employer title names AI or machine
-- learning, with the rules of the specialties table. Ads recruiting people to
-- train AI models are counted apart.
select
    year,
    count(distinct posting_key) as titled_postings,
    round(
        100.0 * count(distinct posting_key) filter (where title_specialty = 'AI and machine learning')
        / titled_postings, 1
    ) as ai_ml_pct,
    round(
        100.0 * count(distinct posting_key)
            filter (where is_toronto and title_specialty = 'AI and machine learning')
        / nullif(count(distinct posting_key) filter (where is_toronto), 0), 1
    ) as toronto_ai_ml_pct,
    round(
        100.0 * count(distinct posting_key) filter (where title_specialty = 'AI training gig')
        / titled_postings, 1
    ) as ai_training_gigs_pct
from history_postings
where title_specialty is not null
group by year, years_ago
order by years_ago desc;
