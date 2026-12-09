# Project progress (update this file after every work session)

Legend: [ ] todo | [~] in progress | [x] done. Owner: A = maeljuhel92-png, B = partner.
Deadline: **11 Dec 2026**. Late penalty: -1 pt/day.

## Status dashboard
| # | Phase | Owner | Status | Evidence screenshot |
|---|---|---|---|---|
| 0 | Repo skeleton + README | A | [x] | n/a |
| 1 | Onyxia service + Git clone + uv project | A+B | [ ] | 01_ |
| 2 | Dataset download + raw profiling | B | [~] | 02_ |
| 3 | Bronze: upload to S3 with a K8s Job | A | [ ] | 03_, 04_ |
| 4 | Silver: Spark cleaning -> Iceberg | B | [ ] | 05_ |
| 5 | Polaris: register silver tables | A | [ ] | 06_ |
| 6 | Gold: Trino star schema + aggregate | A | [ ] | 07_, 08_ |
| 7 | Independent check with DuckDB | B | [ ] | 09_ |
| 8 | Alternatives measured (CSV vs Parquet, Trino vs Spark) | B | [ ] | 10_ |
| 9 | PDF report (4 pages max) | A+B | [ ] | n/a |
| 10 | Final check + email | A+B | [ ] | n/a |

## Step by step

### 1. Environment (Onyxia)
- [ ] Launch `vscode-pyspark` with image `inseefrlab/onyxia-vscode-pyspark:py3.13.15-spark4.1.1`, limits 2000m / 2500Mi (as in the Polaris lab)
- [ ] `git clone` this repo into `/home/onyxia/work/`, then `uv init`/`uv sync`
- [ ] Configure the AWS `default` profile from Onyxia (Data Storage tab), `export LAB_BUCKET_NAME=$KUBERNETES_NAMESPACE`
- [ ] Both members work on their own Onyxia service but the same repo (separate buckets: raw CSV must be uploaded by each, or agree on one namespace for the final screenshots)

### 2. Raw data
- [x] Dataset chosen: `shivamb/netflix-shows` (3.4 MB, 8,807 rows)
- [x] Profiled quality issues (counts on the raw file):
  - empty `director`: 2,634 | `cast`: 825 | `country`: 831 | `date_added`: 10 | `rating`: 4 | `duration`: 3
  - 3 rows where `rating` holds a duration (e.g. "74 min") instead of a rating
  - 88 `date_added` values with a leading space ("September 25, 2021" stored as text)
  - 1,320 rows with several countries in one cell; `listed_in` also multi-valued
  - no duplicate `show_id` (dedup check still kept, replay-safe)
- [ ] Keep the CSV out of Git (see `.gitignore`)

### 3. Bronze (S3 + Kubernetes)
- [ ] Put `k8s/job-upload-bronze.yaml` (ConfigMap + Secret + Job, as in the S3 lab) -> `bronze/netflix/netflix_titles.csv`
- [ ] Verify with `aws s3 ls` and compare ETag with `md5sum`
- [ ] Screenshots: bucket listing + `kubectl logs job/upload-bronze`

### 4. Silver (Spark -> Iceberg), `src/silver_spark.py`
- [ ] Read CSV with `multiLine=True`, explicit schema (no `inferSchema`)
- [ ] Trim text, parse `date_added` to a date, split `duration` into value + unit, fix the 3 misplaced ratings
- [ ] Explode `country` and `listed_in` into bridge tables `title_country`, `title_genre`
- [ ] Dedup on `show_id` with a window function
- [ ] Write `silver.titles`, `silver.title_country`, `silver.title_genre` as Iceberg; assert row counts

### 5. Polaris
- [ ] Deploy Polaris/Trino if not already running (labs 09/10)
- [ ] `register_table` for the silver tables (as `dev`), never write them through the Hadoop catalog afterwards

### 6. Gold (Trino), `src/gold_trino.py`
- [ ] Dimensions with surrogate keys: `dim_country`, `dim_genre`, `dim_type`, `dim_date` (generated)
- [ ] `fact_title` (grain: one title x country), LEFT JOINs to keep unmatched rows
- [ ] Final dataset `gold.titles_by_country_year` answering the research question
- [ ] Assertions silver vs gold (counts + no NULL keys)

### 7. Independent verification
- [ ] `src/verify_duckdb.py`: recompute "titles added in <year> per country" straight from the raw CSV and assert equality with the Trino gold table

### 8. Measurements for the report ("alternatives rejected, with your own numbers")
- [ ] CSV vs Parquet size and bytes read (DuckDB `EXPLAIN ANALYZE`)
- [ ] Trino vs Spark for the gold step (code/behaviour, not just duration)
- [ ] Star schema vs single aggregate: query cost

### 9. Report (PDF, 4 pages max)
Problem + dataset | workflow diagram + technical choices | data quality (real counts above) | results + limits | what changes at 100x size | evidence references. Each screenshot must show Onyxia ID/namespace and date/time. Include the repo link.

### 10. Delivery
- [ ] >= 10 commits over several days, from both members
- [ ] Repo is public; `evidence/` has numbered screenshots `01_...`
- [ ] Email subject: `Big Data project - Gr<XX> - <LASTNAME1 Firstname1> - <LASTNAME2 Firstname2>` + PDF

## Notes
- Never commit credentials (`.polaris-credentials.env`, `s3.env`, `kaggle.json`): they are in `.gitignore`.
- Only Iceberg metadata is committed (`warehouse/**/metadata`), not data files.
