-- Sponsors with 10+ studies in scope, ranked by potentially overdue results.
select sponsor_name, sponsor_class, studies, results_potentially_overdue, pct_with_issues
from {{ ref('mart_sponsor_scorecard') }}
where studies >= 10
order by results_potentially_overdue desc, studies desc
limit 15
