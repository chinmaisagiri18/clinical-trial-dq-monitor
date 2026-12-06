.PHONY: setup load fixture build checks faults findings tableau test ci

export CTGOV_DB ?= $(CURDIR)/data/ctgov.duckdb
export SODA_CORE_TELEMETRY_ENABLED ?= false
export DO_NOT_TRACK ?= 1
DBT = dbt --no-use-colors
DBT_ARGS = --project-dir dbt --profiles-dir dbt

setup:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
	cp -n dbt/profiles.example.yml dbt/profiles.yml || true

load:            ## pull a fresh snapshot from ClinicalTrials.gov (Phase 3)
	python -m ingestion.load

fixture:         ## two loads of the synthetic fixture (offline)
	python -m ingestion.load --fixture tests/fixtures/sample_studies.json
	python -m ingestion.load --fixture tests/fixtures/sample_studies.json

build:
	$(DBT) seed $(DBT_ARGS)

checks: build    ## Soda contract + dbt build/tests, saved to dq.check_results
	python -m dq.run_checks

faults:          ## fault injection, writes docs/check_coverage.md
	python -m dq.faults.inject

findings:
	$(DBT) compile $(DBT_ARGS) -s "resource_type:analysis" -q
	python -m reports.findings

tableau:
	python -m reports.export_for_tableau

test:
	pytest -q
