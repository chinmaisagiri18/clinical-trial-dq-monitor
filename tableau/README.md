# Tableau data-health dashboard: build guide

```bash
make tableau        # writes tableau/data/*.csv
```

## Data sources

1. `fct_study.csv` related to `dim_sponsor.csv` on `sponsor_key`, and to `dq_study_issues.csv` on `nct_id`.
2. `mart_sponsor_scorecard.csv` on its own.
3. `dq_load_metrics.csv`, `dq_column_null_rates.csv` and `check_results.csv` for pipeline health over time.

## Calculated fields

```
// Share of studies with any issue
SUM(IF [issue_count] > 0 THEN 1 ELSE 0 END) / COUNT([nct_id])

// Results potentially overdue (share)
SUM(IF [results_potentially_overdue] THEN 1 ELSE 0 END) / COUNT([nct_id])

// Check pass rate (on check_results)
SUM(IF [outcome] = "passed" THEN 1 ELSE 0 END) / COUNT([check_name])

// Load size change vs previous load (table calculation on dq_load_metrics, by loaded_at)
(SUM([row_count]) - LOOKUP(SUM([row_count]), -1)) / LOOKUP(SUM([row_count]), -1)
```

## Dashboard: two pages

**Page 1, Registry data quality**
- KPI band: studies, % with any issue, % results potentially overdue, high-severity issues.
- Bar: issues by rule, colored by dimension (completeness, validity, consistency, timeliness).
- Bar: % results potentially overdue by sponsor class.
- Table: sponsor scorecard (10+ studies), sortable, with a drill-through to the study list and NCT ids.

**Page 2, Pipeline health**
- Line: row_count per load, with a reference band at plus or minus 20%.
- Heatmap: null_pct by column (rows) and load (columns), so a renamed API field shows up as a dark stripe.
- Table: latest check results, failed first.

Title each page with its finding, not its topic, for example "1 in 5 eligible Phase 3 trials has results potentially overdue". Publish to Tableau Public and put the link in the README.
