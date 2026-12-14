-- Title: AI and machine learning titles and AI training gigs by month, Canada tech postings
-- Job board tech postings with the employer's title, per monthly file, and
-- how many name AI or machine learning (an AI engineer, a machine learning
-- scientist) or are AI training gigs (remote experts paid by the hour to write
-- or rate training data for AI models). See the specialty table for the rules.
select
    strftime(source_month, '%Y-%m') as month,
    count(distinct posting_key) as titled_postings,
    count(distinct posting_key) filter (where title_specialty = 'AI and machine learning')
        as ai_ml_postings,
    round(100.0 * ai_ml_postings / titled_postings, 1) as ai_ml_pct,
    count(distinct posting_key) filter (where title_specialty = 'AI training gig')
        as gig_postings,
    round(100.0 * gig_postings / titled_postings, 1) as gig_pct
from postings
where is_tech and title_specialty is not null
group by source_month
order by source_month;
