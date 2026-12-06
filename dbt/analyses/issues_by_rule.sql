-- How common is each record-level issue in the latest snapshot?
select
    r.rule_name,
    r.dimension,
    r.severity,
    count(distinct i.nct_id) as studies,
    round(100.0 * count(distinct i.nct_id) / (select count(*) from {{ ref('fct_study') }}), 1) as pct_of_studies
from {{ ref('dq_rules') }} r
left join {{ ref('dq_study_issues') }} i using (rule_id)
group by 1, 2, 3
order by studies desc
