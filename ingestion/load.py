"""Pull a full snapshot of the registry scope and append it to raw.studies as one load.

Each run is a complete snapshot with its own _load_id, so load-over-load
checks (volume change, null-rate drift) can compare consecutive loads.

    python -m ingestion.load                       # live API, Phase 3 studies
    python -m ingestion.load --phase PHASE2        # different scope
    python -m ingestion.load --fixture tests/fixtures/sample_studies.json
"""
from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from ingestion.ctgov_client import CTGovClient
from ingestion.flatten import CONTRACT, to_ndjson

DB_PATH = Path("data/ctgov.duckdb")
RAW_DIR = Path("data/raw")
META = ["_load_id", "_loaded_at"]


def load_ndjson(path: Path, db_path: Path = DB_PATH) -> int:
    """Append an NDJSON file to raw.studies. Columns are read by name, so a file
    missing a column (schema drift) still loads and the drift checks catch it."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(db_path)) as con:
        con.execute("create schema if not exists raw")
        cols = ", ".join(f"{c} varchar" for c in CONTRACT + META)
        con.execute(f"create table if not exists raw.studies ({cols})")
        con.execute(f"""insert into raw.studies by name
                        select * from read_json('{path.as_posix()}', format='newline_delimited',
                                                 union_by_name=true, sample_size=-1)""")
        return con.execute(f"select count(*) from read_json('{path.as_posix()}', format='newline_delimited')").fetchone()[0]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser()
    p.add_argument("--phase", default="PHASE3")
    p.add_argument("--fixture", type=Path)
    p.add_argument("--db", type=Path, default=DB_PATH)
    args = p.parse_args()

    now = datetime.now(timezone.utc)
    loaded_at, load_id = now.strftime("%Y-%m-%dT%H:%M:%SZ"), now.strftime("%Y%m%dT%H%M%S%f")
    if args.fixture:
        studies = json.loads(args.fixture.read_text())["studies"]
    else:
        studies = list(CTGovClient().studies(phase=args.phase))
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"studies_{load_id}.ndjson"
    path.write_text(to_ndjson(studies, loaded_at, load_id))
    n = load_ndjson(path, args.db)
    logging.info("Load %s: %s studies", load_id, n)


if __name__ == "__main__":
    main()
