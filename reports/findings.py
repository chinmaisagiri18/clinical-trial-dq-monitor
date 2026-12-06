"""Write docs/findings.md from the dbt analyses (run after `make build`)."""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
COMPILED = ROOT / "dbt/target/compiled/ctgov_dq/analyses"
QUESTIONS = [
    ("issues_by_rule", "How common is each data quality issue?"),
    ("overdue_by_sponsor_class", "Who is late posting results? (potentially overdue, by sponsor class)"),
    ("top_sponsors_overdue", "Which large sponsors have the most potentially overdue results?"),
    ("stale_status_by_year", "How old are the stale 'still active' records?"),
]


def md_table(df, max_rows=15) -> str:
    df = df.head(max_rows)
    fmt = lambda v: "n/a" if v is None or (isinstance(v, float) and v != v) else str(v)
    head = "| " + " | ".join(df.columns) + " |\n| " + " | ".join("---" for _ in df.columns) + " |\n"
    return head + "".join("| " + " | ".join(fmt(v) for v in r) + " |\n" for r in df.itertuples(index=False))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", default=str(ROOT / "data/ctgov.duckdb"))
    p.add_argument("--out", default=str(ROOT / "docs/findings.md"))
    args = p.parse_args()
    con = duckdb.connect(args.db, read_only=True)
    n, with_issue = con.execute("select count(*), sum(case when issue_count > 0 then 1 else 0 end) from marts.fct_study").fetchone()
    loads = con.execute("select count(*), max(loaded_at) from marts.dq_load_metrics").fetchone()
    parts = [f"# Findings (generated {date.today()})", "",
             f"Latest snapshot: {n:,} studies; {with_issue:,} ({100 * with_issue / n:.1f}%) have at least one issue. "
             f"Loads monitored: {loads[0]} (latest {loads[1]}).", ""]
    for name, q in QUESTIONS:
        parts += [f"## {q}", "", md_table(con.execute((COMPILED / f"{name}.sql").read_text()).df()), ""]
    Path(args.out).write_text("\n".join(parts))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
