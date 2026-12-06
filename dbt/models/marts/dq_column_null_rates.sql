-- Null rate per column per load, long format. A field the API renamed shows up
-- here as a column whose null rate jumps between loads.
{% set cols = ['brief_title', 'overall_status', 'study_type', 'phases', 'enrollment_count',
               'lead_sponsor_name', 'lead_sponsor_class', 'start_date', 'primary_completion_date',
               'completion_date', 'last_update_post_date', 'conditions', 'location_countries', 'has_results'] %}
with raw as (select * from {{ source('raw', 'studies') }})
{% for c in cols %}
select
    _load_id as load_id,
    min(cast(_loaded_at as timestamp)) as loaded_at,
    '{{ c }}' as column_name,
    round(100.0 * sum(case when {{ c }} is null then 1 else 0 end) / count(*), 2) as null_pct
from raw
group by 1
{% if not loop.last %}union all{% endif %}
{% endfor %}
