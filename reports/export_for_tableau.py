"""Export marts and check history to CSV for Tableau (free edition reads files)."""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
TABLES = {"fct_study": "marts.fct_study", "dim_sponsor": "marts.dim_sponsor",
          "dq_study_issues": "marts.dq_study_issues", "mart_sponsor_scorecard": "marts.mart_sponsor_scorecard",
          "dq_load_metrics": "marts.dq_load_metrics", "dq_column_null_rates": "marts.dq_column_null_rates",
          "check_results": "dq.check_results"}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", default=str(ROOT / "data/ctgov.duckdb"))
    p.add_argument("--out", default=str(ROOT / "tableau/data"))
    args = p.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(args.db, read_only=True) as con:
        for name, rel in TABLES.items():
            con.execute(f"copy (select * from {rel}) to '{(out / f'{name}.csv').as_posix()}' (header)")
    print(f"Wrote {len(TABLES)} CSVs to {out}/")


if __name__ == "__main__":
    main()
