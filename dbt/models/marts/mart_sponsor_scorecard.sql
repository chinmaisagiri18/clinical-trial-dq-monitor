-- Data quality scorecard per lead sponsor (sponsors with 10+ studies in scope).
with f as (select * from {{ ref('fct_study') }})
select
    d.sponsor_name,
    d.sponsor_class,
    count(*)                                                       as studies,
    sum(case when f.issue_count > 0 then 1 else 0 end)             as studies_with_issues,
    round(100.0 * sum(case when f.issue_count > 0 then 1 else 0 end) / count(*), 1) as pct_with_issues,
    sum(case when f.results_potentially_overdue then 1 else 0 end) as results_potentially_overdue,
    sum(case when f.has_high_issue then 1 else 0 end)              as studies_with_high_issue
from f
join {{ ref('dim_sponsor') }} d using (sponsor_key)
group by 1, 2
