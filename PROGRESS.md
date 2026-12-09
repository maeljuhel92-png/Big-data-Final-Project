# F1 project handover

Milad owns ingestion, Silver, the Spark comparison and the corresponding evidence. Maël owns Gold, its tests, independent verification and interpretation. Both authors contribute to the report. Submission is due 11 December 2026.

## Execution status

- [x] Download and checksum Kaggle v24, profile the selected tables.
- [x] Run Spark 4.1.1 and DuckDB against the complete snapshot locally.
- [ ] Record the Onyxia run and add numbered screenshots.
- [ ] Build Gold, verify a result independently and add reproduction commands to README.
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

Local development run on Apple M1, Spark 4.1.1 local[2] and DuckDB 2.0.1 with two threads. These figures are local checks. Record the Onyxia measurements separately. The seven Parquet files totalled 769,043 bytes versus 2,475,621 raw bytes (69% smaller, with some schema changes).

| results.csv scale | Rows | Bytes | Spark seconds | DuckDB seconds |
|---|---:|---:|---:|---:|
| 1× | 26,759 | 1,721,961 | 0.1671 | 0.0085 |
| 10× | 267,590 | 17,218,053 | 0.2655 | 0.0413 |
| 100× | 2,675,900 | 172,178,973 | 1.2488 | 0.3696 |

Both engines produced identical counts and lap totals by status. Each timing is the median of three warm queries excluding startup, input generation and S3. DuckDB was faster for this aggregation. Spark provides explicit schema enforcement and a transformation path that can later run on multiple workers. Repeated rows preserve the original distribution. The experiment measures scan and aggregation cost only. At 100× the full raw input would be about 248 MB. Reassess staging space, join memory and output file sizes before increasing parallelism.

## Evidence and submission

Capture namespace, date and time together with each trace. Save numbered images in evidence/. Suggested sequence: 01 Bronze listing, 02 Spark validation and Silver listing, 03 DuckDB readback, 04 benchmark, 05 onward Gold and independent verification. Reference each image in the report. Include the repository URL, diagram, measured alternatives, quality counts, findings, limitations and scale discussion. Check at least ten genuine commits across several days with both authors represented.
