"""End to end on the synthetic fixture: every injected fault must be caught."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def warehouse(tmp_path_factory):
    db = tmp_path_factory.mktemp("wh") / "ctgov.duckdb"
    env = {**os.environ, "CTGOV_DB": str(db), "SODA_CORE_TELEMETRY_ENABLED": "false"}
    for _ in range(2):  # two clean loads, so load-over-load checks have a baseline
        subprocess.run([sys.executable, "-m", "ingestion.load", "--fixture",
                        "tests/fixtures/sample_studies.json", "--db", str(db)], cwd=ROOT, env=env, check=True)
    subprocess.run(["dbt", "seed", "--project-dir", "dbt", "--profiles-dir", "dbt", "--quiet"],
                   cwd=ROOT, env=env, check=True)
    os.environ.update(env)
    return db


def test_clean_warehouse_passes_every_check(warehouse):
    from dq.run_checks import run_all
    results = run_all(warehouse)
    failed = [r for r in results if r.outcome in ("failed", "error")]
    assert results and not failed, failed


def test_every_fault_is_caught(warehouse):
    from dq.faults.inject import FAULTS, run
    caught = run(warehouse)
    missed = [f for f in FAULTS if not caught[f]]
    assert not missed, f"Faults not caught: {missed}"
