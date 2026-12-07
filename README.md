# Clinical Trial Registry Data Quality Monitor

**Live dashboard:** [Tableau Public](https://public.tableau.com/views/Clinical_Trial_DQ/ClinicalTrialDQDashboard)

**Can you trust what ClinicalTrials.gov says about a trial, and which sponsors are late posting results?**

Researchers, regulators and pharma teams read trial status, dates and results straight from the public registry. This project monitors that registry like a production data source: a weekly snapshot of every Phase 3 study, a data contract on the raw load, record-level quality rules in dbt, load-over-load monitors for volume and silent schema drift, and a fault-injection suite that proves each check actually fires.

`Python · ClinicalTrials.gov API v2 · DuckDB · dbt · Soda Core (data contracts) · Tableau · GitHub Actions`

---

## How it works

```mermaid
flowchart LR
    A[ClinicalTrials.gov API v2<br/>Phase 3 studies] -->|weekly snapshot| B[(raw.studies<br/>one load per run)]
    B --> C{Soda contract<br/>schema, missing, duplicates,<br/>valid values, freshness}
    B --> D[dbt staging<br/>latest snapshot, typed]
    D --> E[dbt record-level rules<br/>dq_study_issues]
    B --> F[dbt load monitors<br/>volume change, null-rate drift]
    E --> G[fct_study, sponsor scorecard]
    C --> H[(dq.check_results)]
    F --> H
    G --> T[Tableau: registry quality + pipeline health]
    H --> T
```

## The checks

**Load-level (is this delivery healthy?)**

| Check | Tool | Catches |
| --- | --- | --- |
| Schema matches the contract (all 23 columns present) | Soda | A column dropped from the feed |
| No missing or duplicate `nct_id`; ids match `NCT` + 8 digits | Soda | Broken keys, double deliveries, malformed ids |
| `overall_status` within the registry's code list | Soda, dbt | New or corrupted status codes |
| Missing `lead_sponsor_class` < 5%, `enrollment_count` < 10% | Soda | Completeness regressions |
| Fresh: newest load under 8 days old | Soda, dbt | A missed weekly run |
| Row count within 20% of the previous load | dbt (custom test) | Partial pulls |
| Null rate per column within 20 points of the previous load | dbt (custom test) | **Silent schema drift**: an API field renamed upstream arrives as all nulls |

**Record-level (is this study's record believable?)**, defined once in [dbt/seeds/dq_rules.csv](dbt/seeds/dq_rules.csv):

| Rule | Dimension |
| --- | --- |
| Missing enrollment / primary completion date / sponsor class | Completeness |
| Completion date before start date; completed with zero actual enrollment | Validity |
| Status Completed but primary completion still "Estimated" | Consistency |
| Still marked recruiting or active a year past its estimated completion | Timeliness |
| Results potentially overdue | Timeliness |

"Results potentially overdue" approximates the FDAAA 801 rule: a Phase 2 or later interventional study with a US site, completed after January 18, 2017, more than 12 months (plus 30 days' grace) past its actual primary completion date, with no results posted. It is a screening flag, not a legal finding: the registry does not say which trials are "applicable clinical trials", and sponsors can certify a delay.

## Proving the checks work: fault injection

A check that has never failed has never been tested. `make faults` copies the warehouse, injects one fault at a time as a new load, runs every check, and records which ones newly fail. CI runs this on every push and fails if any fault slips through.

| Fault | What it simulates |
| --- | --- |
| duplicate_records | 5% of studies delivered twice |
| null_burst | enrollment missing for 30% of studies |
| api_field_renamed | a field silently arrives empty |
| column_dropped | the raw table loses a column |
| volume_drop | half the registry missing from a load |
| stale_load | no load for 20 days |
| invalid_status | status codes outside the registry's list |
| malformed_ids | study ids in the wrong format |

Result on the test fixture: **8 of 8 faults caught**, each by at least one check, most by two independent layers. Full matrix: [docs/check_coverage.md](docs/check_coverage.md).

## Findings

From the first live run (50,344 Phase 3 studies; all 27 pipeline checks passed). Full detail is written to
`docs/findings.md` by `make findings`.

- **About 1 in 10 Phase 3 records (10.3%) breaks at least one data-quality rule.** The most common issue is a
  missing primary completion date, on 3,247 studies.
- **13.3% of trials that look due to post results have not, by this project's rule.** It's a rule-based flag
  ("potentially overdue"), not a legal finding.
- **The gap is not mainly industry.** Potentially overdue rates are 23% for federal sponsors and 21% for "other"
  sponsors (mostly universities and hospitals), against 11% for industry.

## Recommendation

Anyone using registry dates or results status for analysis should filter on these rules first, and treat
academic and federal studies' result status with the most caution. For the registry, the fastest win is the
missing primary completion date: one field behind the largest single rule failure.

## Dashboard

[Open the dashboard on Tableau Public](https://public.tableau.com/views/Clinical_Trial_DQ/ClinicalTrialDQDashboard). Build guide: [tableau/README.md](tableau/README.md).

---

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp dbt/profiles.example.yml dbt/profiles.yml

make load        # snapshot of Phase 3 studies from the live API (a few minutes)
make checks      # Soda contract + dbt models and tests; results saved to dq.check_results
make findings    # docs/findings.md
make tableau     # CSVs for Tableau
```

Run `make load checks` again a week later to see the load-over-load monitors compare two real snapshots. Offline: `make fixture checks faults` uses the synthetic fixture.

`tests/fixtures/sample_studies.json` is **synthetic** (fictional sponsors, planted issues) and is used only by tests and CI.

## Layout

```
ingestion/      API client (paging, rate limits, field-list fallback), flattening, loader
dq/soda/        data source config and the raw-load data contract
dq/run_checks   runs Soda + dbt and stores every result
dq/faults/      fault-injection harness and coverage report
dbt/            staging, record-level rules, load monitors, sponsor scorecard, custom tests, analyses
reports/        findings and Tableau export
tableau/        dashboard build guide
```
