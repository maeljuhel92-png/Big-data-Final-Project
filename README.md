# Big Data Final Project: Netflix catalog pipeline (bronze -> silver -> gold)

## Authors
- LASTNAME1, Firstname1 (GitHub: maeljuhel92-png)
- LASTNAME2, Firstname2 (GitHub: <partner-handle>)

Group: Gr<XX> | Onyxia namespace: `user-<id>` | Deadline: 11 Dec 2026

## Prerequisites
Onyxia `vscode-pyspark` service (image `py3.13.15-spark4.1.1`, 2000m CPU / 2500Mi RAM), Polaris and Trino deployed (labs 09 and 10), `uv`, AWS CLI, DuckDB CLI, Kaggle account (to download the CSV).

## Dataset
- **Name:** Netflix Movies and TV Shows (`netflix_titles.csv`), 8,807 rows x 12 columns
- **URL:** https://www.kaggle.com/datasets/shivamb/netflix-shows
- **License:** *to confirm on the Kaggle page before submission*
- **Download date:** 2026-12-09 | **Size:** 3.4 MB (3,399,671 bytes), within the 1-5 MB limit
- The CSV is **not** committed (`.gitignore`); download it as in step 1 below.

## Problem statement
Which countries add the most titles to Netflix each year since 2015, and has the share of TV shows grown compared with movies? The pipeline answers this with a star-schema gold layer, and one result is re-computed independently with DuckDB directly from the raw CSV.

## S3 paths (bucket = `s3://$KUBERNETES_NAMESPACE`)
| Layer | Path |
|---|---|
| Raw (bronze) | `bronze/netflix/netflix_titles.csv` |
| Silver (Iceberg) | `warehouse/silver/titles`, `silver/title_country`, `silver/title_genre` |
| Gold (Iceberg) | `warehouse/gold/fact_title`, `dim_country`, `dim_genre`, `dim_date`, `dim_type`, `titles_by_country_year` |

## Reproduction (from an Onyxia terminal)
```bash
# 0. Setup
git clone https://github.com/maeljuhel92-png/Big-data-Final-Project && cd Big-data-Final-Project
export LAB_BUCKET_NAME="$KUBERNETES_NAMESPACE"
uv sync
# 1. Raw data: download from Kaggle (web UI, then drag the CSV into VS Code) or: kaggle datasets download -d shivamb/netflix-shows
# 2. Bronze: upload with a Kubernetes Job
kubectl create configmap netflix-data --from-file=netflix_titles.csv
kubectl apply -f k8s/job-upload-bronze.yaml && kubectl logs job/upload-bronze
# 3. Silver: Spark -> Iceberg, then register in Polaris
spark-submit --packages org.apache.iceberg:iceberg-spark-runtime-4.1_2.13:1.11.0 src/silver_spark.py
# 4. Gold: Trino star schema
uv run python src/gold_trino.py
# 5. Independent check: DuckDB on raw CSV vs gold
uv run python src/verify_duckdb.py
```
**Restart:** S3 credentials are temporary; if you get `ExpiredToken`, restart the service, refresh the AWS profile, and refresh the `polaris-s3` secret (see Polaris/Trino labs). Every script is idempotent (`CREATE OR REPLACE` / `IF NOT EXISTS`).

> Detailed status and task split: see [PROGRESS.md](PROGRESS.md).
