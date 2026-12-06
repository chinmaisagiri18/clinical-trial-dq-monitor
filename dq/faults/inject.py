"""Fault injection: prove each monitor fires on the failure it is meant to catch.

For each fault, copy the warehouse, append a new load with that fault applied
to the latest load, run every check, and record which checks newly fail
(compared with a clean baseline run). Writes docs/check_coverage.md.

    python -m dq.faults.inject --db data/ctgov.duckdb

The source warehouse needs at least two clean loads so load-over-load checks
have something to compare with.
"""
from __future__ import annotations

import argparse
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

import duckdb

from dq.run_checks import CheckResult, run_all

ROOT = Path(__file__).resolve().parents[2]


def _new_load(con, transform_sql: str, loaded_at: datetime | None = None) -> None:
    """Copy the latest load as a new load, then apply a fault to it."""
    loaded_at = loaded_at or datetime.now(timezone.utc)
    new_id = (loaded_at + timedelta(seconds=1)).strftime("%Y%m%dT%H%M%S%f")
    con.execute(f"""
        create or replace temp table _fault as
        select * replace ('{new_id}' as _load_id, '{loaded_at:%Y-%m-%dT%H:%M:%SZ}' as _loaded_at)
        from raw.studies where _load_id = (select max(_load_id) from raw.studies)""")
    if transform_sql:
        con.execute(transform_sql)
    con.execute("insert into raw.studies by name select * from _fault")


FAULTS: dict[str, tuple[str, Callable]] = {
    "duplicate_records": ("5% of studies delivered twice",
        lambda con: _new_load(con, "insert into _fault select * from _fault using sample 5 percent (bernoulli, 7)")),
    "null_burst": ("enrollment_count missing for 30% of studies",
        lambda con: _new_load(con, "update _fault set enrollment_count = null where hash(nct_id) % 10 < 3")),
    "api_field_renamed": ("API renames a field, so lead_sponsor_class arrives empty",
        lambda con: _new_load(con, "update _fault set lead_sponsor_class = null")),
    "column_dropped": ("raw table loses a column",
        lambda con: (_new_load(con, ""), con.execute("alter table raw.studies drop column conditions"))),
    "volume_drop": ("half the registry missing from a load",
        lambda con: _new_load(con, "delete from _fault where hash(nct_id) % 2 = 0")),
    "stale_load": ("no load for 20 days",
        lambda con: (con.execute("update raw.studies set _loaded_at = strftime(cast(_loaded_at as timestamp) - interval 20 day, '%Y-%m-%dT%H:%M:%SZ')"))),
    "invalid_status": ("status codes outside the registry's list",
        lambda con: _new_load(con, "update _fault set overall_status = 'DONE' where hash(nct_id) % 10 = 0")),
    "malformed_ids": ("study ids not in NCT######## format",
        lambda con: _new_load(con, "update _fault set nct_id = replace(nct_id, 'NCT0', 'NCT') where hash(nct_id) % 10 = 0")),
}


def _failing(results: list[CheckResult]) -> set[str]:
    return {f"[{r.source}] {r.check}" for r in results if r.outcome in ("failed", "error", "warned")}


def run(db: Path) -> dict[str, set[str]]:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "baseline.duckdb"
        shutil.copy(db, base)
        baseline = _failing(run_all(base))
        caught = {}
        for name, (_, apply) in FAULTS.items():
            copy = Path(tmp) / f"{name}.duckdb"
            shutil.copy(db, copy)
            with duckdb.connect(str(copy)) as con:
                apply(con)
            caught[name] = _failing(run_all(copy)) - baseline
        return caught


def write_report(caught: dict[str, set[str]], out: Path) -> None:
    lines = ["# Check coverage: fault injection results", "",
             "Each fault is applied to a copy of the warehouse. Listed checks newly fail compared with a clean run.", "",
             "| Fault | What it simulates | Caught | Checks that fired |", "| --- | --- | --- | --- |"]
    for name, checks in caught.items():
        desc = FAULTS[name][0]
        fired = "<br>".join(sorted(checks)) or "none"
        lines.append(f"| {name} | {desc} | {'yes' if checks else '**NO**'} | {fired} |")
    n = sum(1 for c in caught.values() if c)
    lines += ["", f"**{n} of {len(caught)} faults caught.**"]
    out.write_text("\n".join(lines) + "\n")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", type=Path, default=ROOT / "data/ctgov.duckdb")
    p.add_argument("--out", type=Path, default=ROOT / "docs/check_coverage.md")
    args = p.parse_args()
    caught = run(args.db)
    write_report(caught, args.out)
    print(args.out.read_text())
    if not all(caught.values()):
        raise SystemExit("Some faults were not caught")


if __name__ == "__main__":
    main()
