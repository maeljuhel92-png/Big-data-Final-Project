"""Read the actual Silver files with DuckDB and check the join expected by Gold."""
import argparse
from pathlib import Path
import subprocess

from bronze import DATA, root, stamp


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", type=Path)
    args = parser.parse_args()
    base = (str(args.local.resolve()) if args.local else root()).replace("'", "''")
    stamp(f"DuckDB Silver check: {base}")
    statements = []
    for name, metadata in DATA.items():
        statements.append(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{base}/silver/{name}/data.parquet')")
        statements.append(f"SELECT '{name}' AS source_table, count(*) AS rows_read, "
                          f"CASE WHEN count(*) = {metadata['rows']} THEN 'OK' ELSE error('Wrong {name} count') END AS result FROM {name}")
    statements.append("""
        SELECT count(*) AS joined_rows, count(q.qualifyId) AS matched_qualifications,
               CASE WHEN count(*) = 26759 AND count(DISTINCT r.resultId) = 26759
                         AND count(q.qualifyId) = 10484 THEN 'OK'
                    ELSE error('Unexpected join cardinality') END AS result
        FROM results r
        JOIN races c ON c.raceId = r.raceId
        JOIN circuits t ON t.circuitId = c.circuitId
        JOIN drivers d ON d.driverId = r.driverId
        JOIN constructors e ON e.constructorId = r.constructorId
        JOIN status s ON s.statusId = r.statusId
        LEFT JOIN qualifying q ON q.raceId = r.raceId AND q.driverId = r.driverId
                              AND q.constructorId = r.constructorId
    """)
    if args.local:
        import duckdb
        with duckdb.connect() as db:
            for sql in statements:
                result = db.execute(sql).fetchall()
                if result:
                    print(result)
    else:
        # The course image configures the S3 secret for its bundled DuckDB CLI.
        subprocess.run(["duckdb", "-bail", "-list", ":memory:"],
                       input=";\n".join(statements) + ";\n", text=True, check=True)
    stamp("All seven tables and join cardinality verified")


if __name__ == "__main__":
    main()
