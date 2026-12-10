# Formula 1 · From starting grid to race result

## Authors
DANKHA Milad and JUHEL Maël

## Prerequisites
Use the course Onyxia VS Code PySpark service (4 CPUs, 4 GiB), with Python, Spark 4.1, AWS CLI, DuckDB CLI, curl, Git and uv. Use the service's S3 credentials and DuckDB secret. Run commands from the repository root.

## Dataset
[Rohan Rao, Formula 1 World Championship](https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020/versions/24), Ergast data, Kaggle v24, CC0 as listed by Kaggle. Downloaded 9 December 2026. Seven complete CSVs total **2,475,621 bytes**. The loader extracts only the files listed in [the checksum manifest](src/dataset.json).

## Research question
How often does the driver starting first win a Grand Prix, and how does that association vary across circuits and decades from 1950 to 2024? Where qualifying records exist, we can also compare qualifying rank with the starting grid.

## S3 paths
The default bucket is the current namespace (Milad uses `user-m-dankha-ece`). Under `s3://<bucket>/f1/`, Bronze uses `bronze/<table>.csv`, Silver uses `silver/<table>/data.parquet`, and Gold will use `gold/`.

## Reproduce Bronze and Silver
Download the linked v24 ZIP, name it `f1-v24-milad.zip` and upload it into the cloned folder before running Bronze. Kaggle returned HTTP 404 from our pod.
```bash
git clone -b milad/f1-bronze-silver https://github.com/maeljuhel92-png/Big-data-Final-Project.git
cd Big-data-Final-Project
export LAB_BUCKET_NAME="$KUBERNETES_NAMESPACE"
python3 src/bronze.py --archive f1-v24-milad.zip
spark-submit --master 'local[2]' src/silver.py
python3 src/check_silver.py
uv pip install --target .bench --python "$(command -v python3)" duckdb==2.0.1
PYTHONPATH="$PWD/.bench:$PYTHONPATH" spark-submit --master 'local[2]' src/benchmark.py
```

After interruption, rerun the failed step and downstream checks. Each run replaces the same seven object keys per layer. Refresh expired Onyxia credentials before retrying. Wait for the Silver check to pass before starting Gold. See [handover and evidence](PROGRESS.md).

## Reproduce Gold
```bash
export LAB_BUCKET_NAME="$KUBERNETES_NAMESPACE"
uv venv .venv --python "$(command -v python3)" && source .venv/bin/activate
uv pip install dbt-duckdb
cd dbt_gold && dbt run --profiles-dir . && dbt test --profiles-dir . && cd ..
python3 src/bronze.py --archive f1-v24-milad.zip --local data
python3 src/verify_gold.py data/bronze 1990
```
Gold is written to `s3://<bucket>/f1/gold/`.
