"""Run every data quality monitor and return one flat list of results.

Two layers:
- Soda contract (dq/soda/raw_studies_contract.yml) on the newest raw load:
  schema, missing, duplicate, invalid values and format, row count, freshness.
- dbt tests: record-level rules feed the marts, and load-over-load monitors
  (volume change, null-rate drift, duplicates, recency) run on dq_load_metrics
  and dq_column_null_rates.

    python -m dq.run_checks                    # prints a summary, writes dq.check_results
"""
from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "dq/soda/raw_studies_contract.yml"
DATASOURCE = ROOT / "dq/soda/datasource.yml"
DBT_DIR = ROOT / "dbt"


@dataclass
class CheckResult:
    source: str      # soda | dbt
    check: str
    outcome: str     # passed | failed | warned | error


def latest_load_id(db: Path) -> str:
    with duckdb.connect(str(db), read_only=True) as con:
        return con.execute("select max(_load_id) from raw.studies").fetchone()[0]


def run_soda(db: Path) -> list[CheckResult]:
    os.environ.setdefault("SODA_CORE_TELEMETRY_ENABLED", "false")
    os.environ["CTGOV_DB"] = str(db)
    from soda_core.contracts.api.verify_api import verify_contract_locally

    session = verify_contract_locally(
        data_source_file_path=str(DATASOURCE),
        contract_file_path=str(CONTRACT),
        variables={"LOAD_ID": latest_load_id(db)},
    )
    out = []
    for vr in session.contract_verification_results:
        for r in vr.check_results:
            name = f"{r.check.column_name or 'dataset'}: {r.check.type}"
            out.append(CheckResult("soda", name, r.outcome.name.lower()))
    if session.has_errors and not out:
        out.append(CheckResult("soda", "contract run", "error"))
    return out


def run_dbt(db: Path) -> list[CheckResult]:
    os.environ["CTGOV_DB"] = str(db)
    from dbt.cli.main import dbtRunner

    args = ["build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR), "--quiet"]
    res = dbtRunner().invoke(args)
    out = []
    for r in (res.result or []):
        node = r.node
        if node.resource_type in ("test", "unit_test"):
            status = str(r.status).split(".")[-1].lower()
            outcome = {"pass": "passed", "fail": "failed", "warn": "warned"}.get(status, status)
            name = node.name if node.resource_type == "unit_test" else _dbt_test_name(node)
            out.append(CheckResult("dbt", name, outcome))
        elif str(r.status).split(".")[-1].lower() == "error":
            out.append(CheckResult("dbt", f"model {node.name}", "error"))
    return out


def _dbt_test_name(node) -> str:
    meta = node.test_metadata
    col = getattr(node, "column_name", None)
    model = (node.attached_node or "").split(".")[-1] or "?"
    return f"{model}.{col}: {meta.name}" if meta and col else (f"{model}: {meta.name}" if meta else node.name)


def run_all(db: Path) -> list[CheckResult]:
    return run_soda(db) + run_dbt(db)


def save(results: list[CheckResult], db: Path) -> None:
    run_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with duckdb.connect(str(db)) as con:
        con.execute("create schema if not exists dq")
        con.execute("create table if not exists dq.check_results (run_at varchar, load_id varchar, source varchar, check_name varchar, outcome varchar)")
        load_id = con.execute("select max(_load_id) from raw.studies").fetchone()[0]
        con.executemany("insert into dq.check_results values (?, ?, ?, ?, ?)",
                        [(run_at, load_id, r.source, r.check, r.outcome) for r in results])


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", type=Path, default=ROOT / "data/ctgov.duckdb")
    args = p.parse_args()
    results = run_all(args.db)
    save(results, args.db)
    failed = [r for r in results if r.outcome in ("failed", "error")]
    print(f"{len(results)} checks: {len(results) - len(failed)} ok, {len(failed)} failed")
    for r in failed:
        print(f"  FAILED [{r.source}] {r.check}")


if __name__ == "__main__":
    main()
