"""Compare the same CSV scan and aggregation in two warm engines."""
import argparse
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import duckdb
from pyspark.sql import SparkSession

from bronze import DATA, copy, root, stamp, verify

QUERY = """
SELECT CAST(statusId AS INTEGER) AS status_id, COUNT(*) AS entries,
       SUM(CAST(laps AS BIGINT)) AS total_laps
FROM entries
GROUP BY CAST(statusId AS INTEGER)
ORDER BY status_id
"""


def measure(query):
    expected = query()
    times = []
    for _ in range(3):
        start = perf_counter()
        rows = query()
        times.append(perf_counter() - start)
        if rows != expected:
            raise ValueError("Unstable benchmark result")
    return expected, median(times)


def compare(spark, db, directory, source, scale):
    path = directory / "scaled.csv"
    header, records = source.split(b"\n", 1)
    with path.open("wb") as stream:
        stream.write(header + b"\n")
        for _ in range(scale):
            stream.write(records)
            if not records.endswith(b"\n"):
                stream.write(b"\n")
    spark.read.csv(str(path), header=True).createOrReplaceTempView("entries")
    db.read_csv(str(path), header=True, all_varchar=True).create_view("entries", replace=True)
    left, spark_seconds = measure(lambda: [tuple(row) for row in spark.sql(QUERY).collect()])
    right, duck_seconds = measure(lambda: db.execute(QUERY).fetchall())
    count = sum(row[1] for row in left)
    if left != right or count != DATA["results"]["rows"] * scale:
        raise ValueError("Engines disagree or rows are missing")
    print(f"{scale:3}x {path.stat().st_size:10} bytes {count:8} rows "
          f"Spark {spark_seconds:.4f}s DuckDB {duck_seconds:.4f}s MATCH", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        if args.local:
            path = args.local / "bronze/results.csv"
        else:
            path = directory / "results.csv"
            copy(f"{root()}/bronze/results.csv", path)
        source = path.read_bytes()
        verify("results", source)
        spark = SparkSession.builder.appName("F1 benchmark").config("spark.sql.shuffle.partitions", 2).getOrCreate()
        try:
            with duckdb.connect(config={"threads": 2, "memory_limit": "512MB"}) as db:
                stamp(f"Spark {spark.version} {spark.sparkContext.master} / DuckDB {duckdb.__version__}")
                print("results.csv only, warm median of 3, excluding startup and S3 transfer")
                for scale in (1, 10, 100):
                    compare(spark, db, directory, source, scale)
        finally:
            spark.stop()
        stamp("Benchmark complete")


if __name__ == "__main__":
    main()
