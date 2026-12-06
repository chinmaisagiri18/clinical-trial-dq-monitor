-- Results potentially overdue, by lead sponsor class, among studies the rule applies to.
with eligible as (
    select s.*, f.results_potentially_overdue
    from {{ ref('stg_ctgov__studies') }} s
    join {{ ref('fct_study') }} f using (nct_id)
    where s.study_type = 'INTERVENTIONAL' and s.has_us_site
      and s.overall_status in ('COMPLETED', 'TERMINATED')
      and s.primary_completion_date_type = 'ACTUAL'
      and s.primary_completion_date >= cast('{{ var("fdaaa_final_rule_date") }}' as date)
      and s.primary_completion_date < current_date - 395
)
select
    coalesce(lead_sponsor_class, '(missing)') as sponsor_class,
    count(*) as eligible_studies,
    cast(sum(case when results_potentially_overdue then 1 else 0 end) as integer) as potentially_overdue,
    round(100.0 * sum(case when results_potentially_overdue then 1 else 0 end) / count(*), 1) as pct_overdue
from eligible
group by 1
order by eligible_studies desc
