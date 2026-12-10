# Formula 1 · Winning from first on the grid

**Authors** — DANKHA Milad and JUHEL Maël

**Prerequisites** — Onyxia VS Code PySpark (4 CPUs, 3,800 MiB), Spark 4.1.1, Python 3.13, Git, uv, AWS CLI and DuckDB CLI with the course S3 credentials.

**Dataset** — Rohan Rao, [Formula 1 World Championship, v24](https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020/versions/24), sourced from Ergast. Kaggle lists CC0. Downloaded 9 December 2026. Seven CSV files total 2,475,621 bytes.

**Question** — How often did a driver starting first win a Grand Prix from 1950 to 2024, and how did the rate vary by circuit and decade?

**S3** — Under `s3://<namespace>/f1/`, inputs are `bronze/<table>.csv`, cleaned files are `silver/<table>/data.parquet` and outputs are `gold/{fct_pole_races,gold_pole_by_circuit,gold_pole_by_decade}.parquet`. The evidence uses `user-m-dankha-ece` for Bronze/Silver and `user-m-juhel-ece` for Gold. Reproduce all stages in your own bucket.

**Reproduction** — Download the linked ZIP and upload it as `~/work/f1.zip` in Onyxia. Run in Bash.

```bash
git clone https://github.com/maeljuhel92-png/Big-data-Final-Project.git
cd Big-data-Final-Project
export LAB_BUCKET_NAME="$KUBERNETES_NAMESPACE"
python3 src/bronze.py --archive ~/work/f1.zip
spark-submit --master 'local[2]' src/silver.py
python3 src/check_silver.py
uv pip install --target .bench --python python3 duckdb==2.0.1
PYTHONPATH="$PWD/.bench:$PYTHONPATH" spark-submit --master 'local[2]' src/benchmark.py
uv venv .venv --python python3
uv pip install --python .venv/bin/python dbt-duckdb==1.11.1
source .venv/bin/activate
cd src/dbt_gold
dbt run --profiles-dir .
dbt test --profiles-dir .
cd ../..
python3 src/bronze.py --archive ~/work/f1.zip --local data
python3 src/verify_gold.py data/bronze 1990
duckdb -c "SELECT * FROM read_parquet('s3://$LAB_BUCKET_NAME/f1/gold/gold_pole_by_decade.parquet') WHERE decade=1990"
```

Compare both counts (162 races, 69 wins). To restart, refresh expired Onyxia credentials, restore the bucket variable and rerun the failed stage and subsequent steps from the indicated directory. Outputs reuse the same keys.
