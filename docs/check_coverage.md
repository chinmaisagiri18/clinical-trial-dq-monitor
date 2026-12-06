# Check coverage: fault injection results

Each fault is applied to a copy of the warehouse. Listed checks newly fail compared with a clean run.

| Fault | What it simulates | Caught | Checks that fired |
| --- | --- | --- | --- |
| duplicate_records | 5% of studies delivered twice | yes | [dbt] dq_load_metrics.duplicate_nct_ids: accepted_values<br>[soda] nct_id: duplicate |
| null_burst | enrollment_count missing for 30% of studies | yes | [dbt] dq_column_null_rates.null_pct: null_rate_drift<br>[soda] enrollment_count: missing |
| api_field_renamed | API renames a field, so lead_sponsor_class arrives empty | yes | [dbt] dq_column_null_rates.null_pct: null_rate_drift<br>[soda] lead_sponsor_class: missing |
| column_dropped | raw table loses a column | yes | [dbt] model dq_column_null_rates<br>[dbt] model stg_ctgov__studies<br>[soda] dataset: schema |
| volume_drop | half the registry missing from a load | yes | [dbt] dq_load_metrics.row_count: max_pct_change_vs_previous_load |
| stale_load | no load for 20 days | yes | [dbt] dq_load_metrics.loaded_at: recent_load<br>[soda] dataset: freshness |
| invalid_status | status codes outside the registry's list | yes | [dbt] stg_ctgov__studies.overall_status: accepted_values<br>[soda] overall_status: invalid |
| malformed_ids | study ids not in NCT######## format | yes | [soda] nct_id: invalid |

**8 of 8 faults caught.**
