# F1 project handover

Milad owns ingestion, Silver, the Spark comparison and the corresponding evidence. Maël owns Gold, its tests, independent verification and interpretation. Both authors contribute to the report. Submission is due 11 December 2026.

## Execution status

- [x] Download and checksum Kaggle v24, profile the selected tables.
- [x] Run Spark 4.1.1 and DuckDB against the complete snapshot locally.
- [x] Record the Onyxia run and add numbered screenshots.
- [x] Build Gold, verify a result independently and add reproduction commands to README.
- [ ] Finish the four-page report, reference evidence and check public Git history.

## Data flow and design

```mermaid
flowchart LR
  K[Kaggle v24] --> B[S3 Bronze CSV]
  B --> S[PySpark in the Onyxia pod]
  S --> P[S3 Silver Parquet]
  P --> D[DuckDB join check]
  P --> G[Planned dbt Gold models]
```

The AWS CLI stages the seven verified S3 objects on the pod. This keeps S3 transfer separate from computation and lets Spark validate all tables before upload. Spark runs with two local threads in one pod. One Snappy Parquet file per table keeps the small dataset easy to query. The uploader checks each object by reading it back. A failed transfer can leave a partial layer. Rerun and validate before consuming it. Use one writer per bucket.

## Silver contract for Maël

Run the README in your own Onyxia namespace to reproduce Silver with your credentials. Point dbt at `s3://<your-bucket>/f1/silver/<table>/data.parquet`. Keep the original camelCase field names. The full types are in [silver.py](src/silver.py). The tested join is in [check_silver.py](src/check_silver.py).

| Table | Rows | Primary key | Use |
|---|---:|---|---|
| results | 26,759 | resultId | One recorded result, grid, finish, laps and status |
| qualifying | 10,494 | qualifyId | Session rank and Q1–Q3 times |
| races | 1,125 | raceId | Season, round, date and circuitId |
| circuits | 77 | circuitId | Track and country |
| drivers | 861 | driverId | Driver identity |
| constructors | 212 | constructorId | Team identity |
| status | 139 | statusId | Recorded reason or finish status |

Join races, drivers, constructors and status to results by their IDs, then circuits through races. Left join qualifying on raceId, driverId and constructorId. Alias its position as qualifying_position. Expect 26,759 distinct result IDs and 10,484 matched qualification records. Qualifying coverage starts in 1994 and varies by race.

## Quality findings for the report

- Spark parses the literal `\N` as null. In 10,953 results the finishing position is missing. Keep positionText, positionOrder and status for analysis. Use position = 1 for a recorded win. PositionOrder also ranks unclassified entries.
- 1,638 records have grid_raw = 0. Silver sets grid to null for these. For example, resultId 2282 has status “107% Rule”. Exclude unknown starts from grid comparisons. Keep a known first-place start in the denominator even if the driver retires.
- 85 race/driver pairs recur, accounting for 91 extra records. Race 792 and driver 501 have three result IDs (19062, 20252, 20255). Deduplicating by driver and race would discard history. All seven primary keys and all checked references passed.
- There are 1,136 grid = 1 records across 1,125 races. For a race-level conversion rate, group by raceId first. Count a success if any entry with grid = 1 also has position = 1. Report the number of eligible races per group. Explain shared drives and distinguish grid position from qualifying rank.
- For independent verification, recompute one circuit or decade from the raw CSVs with Python's csv module and compare both numerator and denominator with Gold.

## Performance measurements

Onyxia, 9 December 2026, namespace `user-m-dankha-ece`. Spark 4.1.1 ran in local[2] mode inside the pod. DuckDB 2.0.1 used two threads. Silver took 80.14 s including transfers, startup and checks. Its seven files totalled 768,634 bytes, 69% smaller than Bronze, including schema changes. The benchmark overlapped Silver processing, so timings reflect shared CPU load.

| results.csv scale | Rows | Bytes | Spark seconds | DuckDB seconds |
|---|---:|---:|---:|---:|
| 1× | 26,759 | 1,721,961 | 1.3543 | 0.0607 |
| 10× | 267,590 | 17,218,053 | 1.4642 | 0.2668 |
| 100× | 2,675,900 | 172,178,973 | 4.6605 | 2.4055 |

Both engines produced identical counts and lap totals by status. Each timing is the median of three warm queries excluding startup, input generation and S3. DuckDB was faster for this aggregation. Spark provides explicit schema enforcement and a transformation path that can later run on multiple workers. Repeated rows preserve the original distribution. The experiment measures scan and aggregation cost only. At 100× the full raw input would be about 248 MB. Reassess staging space, join memory and output file sizes before increasing parallelism.

## Evidence and submission

1. [Bronze upload and checksum verification](evidence/01_bronze.jpg)
2. [Spark validation and seven Silver objects](evidence/02_silver.jpg)
3. [DuckDB readback and join check](evidence/03_duckdb.jpg)
4. [Spark and DuckDB benchmark](evidence/04_benchmark.jpg)

Maël can start Gold from the verified Silver files or reproduce them in his own namespace. Add Gold and independent verification evidence from 05 onward. Reference the screenshots in the four-page report, include the repository link and check the ten-commit minimum across several days.
5. [Gold dbt run and S3 output](evidence/05_gold.png)
6. [dbt tests](evidence/06_dbt_tests.png)
7. [Independent verification for the 1990s](evidence/07_verification.png)
