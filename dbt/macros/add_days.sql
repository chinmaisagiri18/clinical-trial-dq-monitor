{% macro add_days(date_expr, days) -%}
    {{ return(adapter.dispatch('add_days', 'ctgov_dq')(date_expr, days)) }}
{%- endmacro %}
{% macro default__add_days(date_expr, days) -%}dateadd(day, {{ days }}, {{ date_expr }}){%- endmacro %}
{% macro duckdb__add_days(date_expr, days) -%}cast({{ date_expr }} + interval ({{ days }}) day as date){%- endmacro %}

{% macro add_months(date_expr, months) -%}
    {{ return(adapter.dispatch('add_months', 'ctgov_dq')(date_expr, months)) }}
{%- endmacro %}
{% macro default__add_months(date_expr, months) -%}dateadd(month, {{ months }}, {{ date_expr }}){%- endmacro %}
{% macro duckdb__add_months(date_expr, months) -%}cast({{ date_expr }} + interval ({{ months }}) month as date){%- endmacro %}
