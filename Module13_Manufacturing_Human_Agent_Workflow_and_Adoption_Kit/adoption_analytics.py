"""Adoption analytics with DuckDB: runs every query in sql/ over the usage data and writes an adoption report.

  python adoption_analytics.py                       # all queries → output/adoption_report.md (+ one CSV per query)
  python adoption_analytics.py --sql "SELECT shift, count(*) FROM wo GROUP BY shift"     # ad-hoc question
  python adoption_analytics.py --shell               # interactive SQL prompt (type 'exit' to stop)

Tables: wo (data/work_orders.csv), survey (data/survey.csv)
"""
import argparse
from pathlib import Path

import duckdb

H = Path(__file__).parent


def connect():
    con = duckdb.connect()
    con.execute(f"CREATE VIEW wo AS SELECT * FROM read_csv_auto('{(H / 'data' / 'work_orders.csv').as_posix()}')")
    con.execute(f"CREATE VIEW survey AS SELECT * FROM read_csv_auto('{(H / 'data' / 'survey.csv').as_posix()}')")
    return con


def md_table(df) -> str:
    cols = list(df.columns)
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    rows += ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sql")
    ap.add_argument("--shell", action="store_true")
    a = ap.parse_args()
    con = connect()
    if a.sql:
        print(md_table(con.execute(a.sql).df()))
        return
    if a.shell:
        while (q := input("sql> ").strip()).lower() not in ("exit", "quit"):
            try:
                print(md_table(con.execute(q).df()))
            except Exception as e:  # noqa: BLE001
                print("error:", e)
        return
    (H / "output").mkdir(exist_ok=True)
    md = ["# Adoption report — work-order drafting agent (Kempen Plastics)", ""]
    for f in sorted((H / "sql").glob("*.sql")):
        sql = f.read_text(encoding="utf-8")
        df = con.execute(sql).df()
        df.to_csv(H / "output" / f"{f.stem}.csv", index=False)
        title = sql.splitlines()[0].lstrip("- ").strip()
        md += [f"## {f.stem}", "", f"_{title}_", "", md_table(df), ""]
        print(f"✓ {f.stem}: {len(df)} rows")
    (H / "output" / "adoption_report.md").write_text("\n".join(md), encoding="utf-8")
    print("Written output/adoption_report.md and output/*.csv")


if __name__ == "__main__":
    main()
