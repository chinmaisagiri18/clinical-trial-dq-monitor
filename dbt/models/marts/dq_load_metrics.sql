-- One row per load: volume, duplicates and key completeness, for load-over-load checks.
select
    _load_id                                           as load_id,
    min(cast(_loaded_at as timestamp))                 as loaded_at,
    count(*)                                           as row_count,
    count(*) - count(distinct nct_id)                  as duplicate_nct_ids,
    sum(case when nct_id is null then 1 else 0 end)    as missing_nct_ids
from {{ source('raw', 'studies') }}
group by 1
