select
    {{ dbt.hash('coalesce(lead_sponsor_name, \'_unknown_\')') }} as sponsor_key,
    coalesce(lead_sponsor_name, '(missing)') as sponsor_name,
    max(lead_sponsor_class) as sponsor_class
from {{ ref('stg_ctgov__studies') }}
group by 1, 2
