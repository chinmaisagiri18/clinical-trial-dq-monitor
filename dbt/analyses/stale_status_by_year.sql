-- Studies still marked active long after their estimated primary completion, by that year.
select
    extract(year from s.primary_completion_date) as estimated_completion_year,
    count(*) as stale_studies
from {{ ref('dq_study_issues') }} i
join {{ ref('stg_ctgov__studies') }} s using (nct_id)
where i.rule_id = 'stale_active_status'
group by 1
order by 1
