{# Silent schema drift: if the API renames a field, the flattened column goes
   null. Fail when any column's null rate jumps by more than max_points
   percentage points from the previous load. Runs on dq_column_null_rates. #}
{% test null_rate_drift(model, column_name, max_points=20) %}
with ordered as (
    select load_id, column_name as col, {{ column_name }} as null_pct,
           lag({{ column_name }}) over (partition by column_name order by loaded_at) as previous_pct
    from {{ model }}
)
select *
from ordered
where previous_pct is not null
  and null_pct - previous_pct > {{ max_points }}
{% endtest %}
