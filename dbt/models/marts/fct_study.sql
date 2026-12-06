-- One row per study with issue flags, for the Tableau study table and filters.
with s as (select * from {{ ref('stg_ctgov__studies') }}),
issues as (
    select nct_id,
           count(*) as issue_count,
           max(case when severity = 'high' then 1 else 0 end) = 1 as has_high_issue,
           max(case when rule_id = 'results_potentially_overdue' then 1 else 0 end) = 1 as results_potentially_overdue
    from {{ ref('dq_study_issues') }}
    group by 1
)
select
    s.nct_id,
    s.brief_title,
    {{ dbt.hash('coalesce(s.lead_sponsor_name, \'_unknown_\')') }} as sponsor_key,
    s.overall_status,
    s.phases,
    s.enrollment_count,
    s.start_date,
    s.primary_completion_date,
    s.primary_completion_date_type,
    s.completion_date,
    s.last_update_post_date,
    s.results_first_post_date,
    s.has_results,
    s.has_us_site,
    s.conditions,
    coalesce(i.issue_count, 0)                     as issue_count,
    coalesce(i.has_high_issue, false)              as has_high_issue,
    coalesce(i.results_potentially_overdue, false) as results_potentially_overdue,
    s.load_id
from s
left join issues i using (nct_id)
