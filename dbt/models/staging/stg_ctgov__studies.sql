-- Latest load only, one row per study, dates parsed.
with latest_load as (
    select max(_load_id) as load_id from {{ source('raw', 'studies') }}
),

studies as (
    select s.*
    from {{ source('raw', 'studies') }} s
    join latest_load l on s._load_id = l.load_id
    where s.nct_id is not null
    qualify row_number() over (partition by s.nct_id order by s.last_update_post_date desc) = 1
)

select
    nct_id,
    brief_title,
    overall_status,
    study_type,
    phases,
    try_cast(enrollment_count as integer)                    as enrollment_count,
    enrollment_type,
    lead_sponsor_name,
    lead_sponsor_class,
    {{ parse_ctgov_date('start_date') }}                     as start_date,
    {{ parse_ctgov_date('primary_completion_date') }}        as primary_completion_date,
    {{ ctgov_date_precision('primary_completion_date') }}    as primary_completion_precision,
    primary_completion_date_type,
    {{ parse_ctgov_date('completion_date') }}                as completion_date,
    completion_date_type,
    {{ parse_ctgov_date('study_first_post_date') }}          as study_first_post_date,
    {{ parse_ctgov_date('last_update_post_date') }}          as last_update_post_date,
    {{ parse_ctgov_date('results_first_post_date') }}        as results_first_post_date,
    conditions,
    intervention_types,
    location_countries,
    coalesce(has_results = 'true', false)                    as has_results,
    coalesce(location_countries like '%United States%', false) as has_us_site,
    _load_id                                                 as load_id,
    cast(_loaded_at as timestamp)                            as loaded_at
from studies
