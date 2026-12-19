"""Run the 10 analytical queries in sql/queries.sql and save results to reports/query_results.txt."""
import pandas as pd

from config import REPORTS, SQL_DIR, get_engine


def main():
    engine, out = get_engine(), []
    for block in (SQL_DIR / "queries.sql").read_text().split("-- Q")[1:]:
        title, _, sql = block.partition("\n")
        out.append(f"Q{title}\n{pd.read_sql(sql.strip().rstrip(';'), engine).to_string(index=False)}\n")
    (REPORTS / "query_results.txt").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
