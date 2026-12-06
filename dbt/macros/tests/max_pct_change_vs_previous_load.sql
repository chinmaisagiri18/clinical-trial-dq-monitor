{# Volume anomaly: fail when a load's row count moves more than max_pct
   from the previous load. Runs on dq_load_metrics (one row per load). #}
{% test max_pct_change_vs_previous_load(model, column_name, max_pct=20) %}
with ordered as (
    select load_id, {{ column_name }} as value,
           lag({{ column_name }}) over (order by loaded_at) as previous_value
    from {{ model }}
)
select *
from ordered
where previous_value is not null
  and previous_value > 0
  and abs(value - previous_value) * 100.0 / previous_value > {{ max_pct }}
{% endtest %}
