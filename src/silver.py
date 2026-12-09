"""Build the seven Silver tables from the verified Bronze snapshot."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from pyspark.sql import SparkSession, functions as F

from bronze import DATA, aws, copy, fetch_bronze, root, stamp, verify

SCHEMAS = {
    "circuits": "circuitId INT, circuitRef STRING, name STRING, location STRING, country STRING, lat DOUBLE, lng DOUBLE, alt INT, url STRING",
    "constructors": "constructorId INT, constructorRef STRING, name STRING, nationality STRING, url STRING",
    "drivers": "driverId INT, driverRef STRING, number INT, code STRING, forename STRING, surname STRING, dob DATE, nationality STRING, url STRING",
    "races": """raceId INT, year INT, round INT, circuitId INT, name STRING, date DATE,
        time STRING, url STRING, fp1_date DATE, fp1_time STRING, fp2_date DATE,
        fp2_time STRING, fp3_date DATE, fp3_time STRING, quali_date DATE,
        quali_time STRING, sprint_date DATE, sprint_time STRING""",
    "status": "statusId INT, status STRING",
    "qualifying": """qualifyId INT, raceId INT, driverId INT, constructorId INT,
        number INT, position INT, q1 STRING, q2 STRING, q3 STRING""",
    "results": """resultId INT, raceId INT, driverId INT, constructorId INT, number INT,
        grid INT, position INT, positionText STRING, positionOrder INT, points DOUBLE,
        laps INT, time STRING, milliseconds LONG, fastestLap INT, rank INT,
        fastestLapTime STRING, fastestLapSpeed DOUBLE, statusId INT""",
}


def read_csv(spark, table, path):
    verify(table, path.read_bytes())
    frame = spark.read.csv(str(path), schema=SCHEMAS[table], header=True,
                           enforceSchema=False, nullValue=r"\N", mode="FAILFAST")
    if table == "results":
        # A zero grid is ambiguous. Keep the source value for auditing.
        frame = frame.withColumnRenamed("grid", "grid_raw")
        frame = frame.withColumn("grid", F.when(F.col("grid_raw") > 0, F.col("grid_raw")))
        frame = frame.withColumn("is_classified", F.col("position").isNotNull())
    return frame


def validate(tables):
    for name, frame in tables.items():
        key = frame.columns[0]
        rows, unique = frame.agg(F.count("*"), F.countDistinct(key)).first()
        if rows != DATA[name]["rows"] or unique != rows:
            raise ValueError(f"{name}: expected {DATA[name]['rows']} distinct {key}, got {unique} in {rows}")
        print(f"{name:14} {rows:6} rows   unique {key}", flush=True)

    for name in ("races", "results", "qualifying"):
        for parent in ("circuits", "races", "drivers", "constructors", "status"):
            key = tables[parent].columns[0]
            if parent != name and key in tables[name].columns:
                orphan = tables[name].join(tables[parent].select(key), key, "left_anti").first()
                if orphan:
                    raise ValueError(f"{name}: unmatched {key}={orphan[key]}")
    if tables["qualifying"].groupBy("raceId", "driverId").count().filter("count > 1").first():
        raise ValueError("Ambiguous qualification join")
    results = tables["results"]
    missing = results.filter("grid IS NULL").count()
    unclassified = results.filter("position IS NULL").count()
    repeated = results.groupBy("raceId", "driverId").count().filter("count > 1").count()
    print(f"Keys OK. Unknown grid: {missing}. Missing finish position: {unclassified}.")
    print(f"Repeated race/driver pairs retained: {repeated}.")


def build(spark, bronze, output):
    tables = {}
    for table in DATA:
        frame = read_csv(spark, table, bronze / f"{table}.csv")
        directory = output / table
        frame.coalesce(1).write.mode("error").parquet(str(directory), compression="snappy")
        tables[table] = spark.read.parquet(str(directory))
    validate(tables)


def publish(output, local):
    total = 0
    for table in DATA:
        source, = (output / table).glob("*.parquet")
        total += source.stat().st_size
        key = f"silver/{table}/data.parquet"
        if local:
            target = local / key
            target.parent.mkdir(parents=True, exist_ok=True)
            source.replace(target)
        else:
            uri = f"{root()}/{key}"
            copy(source, uri)
            check = output / "readback"
            copy(uri, check)
            if check.read_bytes() != source.read_bytes():
                raise ValueError(f"Readback mismatch: {uri}")
    print(f"Silver Parquet: {total} bytes")
    if not local:
        aws("ls", f"{root()}/silver/", "--recursive")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", type=Path, help="Local data root for offline checks")
    args = parser.parse_args()
    start = perf_counter()
    stamp("Silver start")
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        bronze = (args.local or base).resolve() / "bronze"
        if not args.local:
            fetch_bronze(bronze)
        spark = SparkSession.builder.appName("F1 Silver").config("spark.sql.shuffle.partitions", 4).getOrCreate()
        try:
            print(f"Spark {spark.version} {spark.sparkContext.master} {spark.sparkContext.applicationId}")
            build(spark, bronze, base / "output")
        finally:
            spark.stop()
        publish(base / "output", args.local)
    stamp(f"Silver verified in {perf_counter() - start:.2f} s")


if __name__ == "__main__":
    main()
