{# Freshness on a model (source freshness covers raw; this covers the load log). #}
{% test recent_load(model, column_name, max_days=8) %}
select max({{ column_name }}) as last_load
from {{ model }}
having max({{ column_name }}) < current_date - {{ max_days }}
{% endtest %}
