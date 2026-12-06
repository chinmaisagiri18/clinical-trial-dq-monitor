{# The registry stores dates as "YYYY-MM-DD" or month-only "YYYY-MM".
   Month-only dates become the first of the month; date_precision records which. #}
{% macro parse_ctgov_date(column) -%}
    case
        when {{ column }} is null then null
        when length({{ column }}) = 7 then cast({{ column }} || '-01' as date)
        when length({{ column }}) = 10 then cast({{ column }} as date)
    end
{%- endmacro %}

{% macro ctgov_date_precision(column) -%}
    case when {{ column }} is null then null
         when length({{ column }}) = 7 then 'month'
         when length({{ column }}) = 10 then 'day'
         else 'invalid' end
{%- endmacro %}
