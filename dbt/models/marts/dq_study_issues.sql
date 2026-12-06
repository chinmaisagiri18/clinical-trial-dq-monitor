-- One row per study per failed record-level rule (rules in seeds/dq_rules.csv).
with s as (
    select * from {{ ref('stg_ctgov__studies') }}
),

checks as (
    select nct_id, 'missing_enrollment' as rule_id, cast(null as varchar) as detail
    from s where enrollment_count is null

    union all
    select nct_id, 'missing_primary_completion', null
    from s where primary_completion_date is null and overall_status not in ('WITHDRAWN')

    union all
    select nct_id, 'missing_sponsor_class', null
    from s where lead_sponsor_class is null

    union all
    select nct_id, 'completion_before_start',
           'start ' || cast(start_date as varchar) || ', completion ' || cast(completion_date as varchar)
    from s where completion_date < start_date

    union all
    select nct_id, 'completed_with_estimated_date', null
    from s where overall_status = 'COMPLETED' and primary_completion_date_type = 'ESTIMATED'

    union all
    select nct_id, 'completed_zero_enrollment', null
    from s where overall_status = 'COMPLETED' and enrollment_type = 'ACTUAL' and enrollment_count = 0

    union all
    select nct_id, 'stale_active_status',
           'estimated primary completion ' || cast(primary_completion_date as varchar)
    from s
    where overall_status in ('RECRUITING', 'NOT_YET_RECRUITING', 'ACTIVE_NOT_RECRUITING', 'ENROLLING_BY_INVITATION')
      and primary_completion_date < {{ add_days('current_date', -var('stale_status_days')) }}

    union all
    select nct_id, 'results_potentially_overdue',
           'results were due ' || cast({{ add_months('primary_completion_date', var('results_due_months')) }} as varchar)
    from s
    where study_type = 'INTERVENTIONAL'
      and phases is not null and phases not in ('PHASE1', 'EARLY_PHASE1', 'NA')
      and has_us_site
      and overall_status in ('COMPLETED', 'TERMINATED')
      and primary_completion_date_type = 'ACTUAL'
      and primary_completion_date >= cast('{{ var("fdaaa_final_rule_date") }}' as date)
      and {{ add_days(add_months('primary_completion_date', var('results_due_months')), var('results_grace_days')) }} < current_date
      and not has_results
)

select
    c.nct_id,
    c.rule_id,
    r.rule_name,
    r.dimension,
    r.severity,
    c.detail
from checks c
join {{ ref('dq_rules') }} r using (rule_id)
