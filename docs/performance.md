# Performance

Measurements taken on 4 December 2026 on macOS 26.7.3, Darwin 25.6.0, x86-64, Intel Core i9-9880H at 2.30 GHz, 16 logical processors and 16 GiB RAM. Node.js 22.23.5 and CPython 3.12.8 ran independent synthetic benchmarks in sequential processes.

Each case times its first invocation after runtime setup, warms up with up to 40 calls, then measures repeated calls. Latency columns are in microseconds per operation. Fast scenarios divide the duration of each batch by its operation count. p50, p95 and p99 use the empirical nearest rank. Throughput derives from the elapsed time of the measured batches. First invocation excludes import time. For 25-sample cases, p99 is the observed maximum.

The record scenarios process structured IDs, email addresses and credential fields. The context case applies a single conditional email rule. The base case applies an email rule and a token removal rule. Projection uses three explicit wildcard allowlist paths. The limit case reads the synthetic input before rejecting a wildcard expansion. Operations include validation, safe copying and output construction.

Node reports the signed difference in heap usage across a sample group after requesting garbage collection before the group. Python reports peak traced allocations in a separate single operation after timing. These metrics measure different quantities. Package sizes and validation evidence are in the [release check](checkpoint-dmp-01.md).

Run from a clean checkout with the project built.

```sh
npm run build
node --expose-gc benchmarks/run.mjs
PYTHONPATH=python python benchmarks/run.py
```

## JavaScript

| Scenario | Samples × batch | First µs | ops/s | p50 µs | p95 µs | p99 µs | Heap delta B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| email | 100 × 100 | 1,420.0 | 133,032.2 | 5.5 | 18.3 | 29.7 | 1,709,680 |
| phone | 100 × 100 | 675.5 | 182,978.0 | 3.2 | 10.9 | 20.4 | 1,394,944 |
| card | 100 × 100 | 277.7 | 115,345.0 | 4.0 | 15.7 | 102.3 | 1,326,920 |
| compile | 100 × 30 | 511.0 | 27,328.9 | 33.6 | 58.7 | 67.8 | 698,656 |
| small compiled | 100 × 30 | 1,484.5 | 26,307.2 | 31.5 | 71.2 | 93.2 | 1,847,200 |
| small compile and apply | 100 × 30 | 754.8 | 13,435.4 | 68.2 | 114.9 | 206.9 | 1,341,648 |
| deep record | 100 × 1 | 259.8 | 4,798.5 | 181.8 | 423.4 | 652.6 | 1,266,560 |
| nested arrays | 100 × 1 | 734.3 | 2,191.7 | 353.8 | 904.0 | 1,245.1 | 1,438,432 |
| 100 rows | 100 × 1 | 2,036.6 | 834.5 | 905.2 | 2,630.2 | 2,822.2 | 2,555,736 |
| 1000 rows | 50 × 1 | 10,363.8 | 70.7 | 13,064.9 | 26,090.6 | 33,602.8 | 4,410,592 |
| 10000 rows | 25 × 1 | 155,018.3 | 6.2 | 158,655.3 | 180,203.6 | 203,742.8 | 51,505,872 |
| 100 rows with context | 100 × 1 | 1,095.7 | 935.2 | 837.5 | 2,181.6 | 2,293.0 | 12,511,856 |
| 100 rows with projection | 100 × 1 | 1,971.3 | 738.1 | 1,230.8 | 2,205.7 | 2,393.3 | 14,306,872 |
| 100 rows with report | 100 × 1 | 2,475.1 | 476.9 | 939.7 | 6,596.8 | 17,134.8 | 15,821,760 |
| compile 200 rules | 50 × 1 | 11,525.7 | 232.7 | 4,177.9 | 8,165.1 | 14,851.9 | 6,002,560 |
| wildcard limit | 100 × 1 | 4,387.4 | 1,473.2 | 572.2 | 973.9 | 2,974.5 | 3,582,840 |

## Python

| Scenario | Samples × batch | First µs | ops/s | p50 µs | p95 µs | p99 µs | Peak traced B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| email | 100 × 100 | 483.2 | 60,961.0 | 13.2 | 23.3 | 30.6 | 863 |
| phone | 100 × 100 | 331.7 | 33,258.8 | 17.7 | 61.5 | 186.4 | 1,774 |
| card | 100 × 100 | 180.4 | 34,123.5 | 15.2 | 71.3 | 320.1 | 697 |
| compile | 100 × 30 | 170.0 | 5,580.9 | 157.8 | 378.3 | 822.4 | 2,678 |
| small compiled | 100 × 30 | 184.6 | 7,282.8 | 92.0 | 403.7 | 855.3 | 3,080 |
| small compile and apply | 100 × 30 | 414.1 | 3,137.2 | 293.7 | 572.8 | 686.7 | 4,174 |
| deep record | 100 × 1 | 482.6 | 2,995.7 | 376.1 | 464.6 | 559.4 | 12,336 |
| nested arrays | 100 × 1 | 1,467.4 | 872.4 | 1,334.0 | 1,480.3 | 1,562.8 | 14,362 |
| 100 rows | 100 × 1 | 3,157.3 | 252.6 | 3,407.6 | 5,930.1 | 6,423.7 | 103,344 |
| 1000 rows | 50 × 1 | 45,621.2 | 14.5 | 63,381.7 | 99,414.0 | 106,103.0 | 1,161,280 |
| 10000 rows | 25 × 1 | 559,215.2 | 1.9 | 517,053.6 | 695,179.3 | 835,996.3 | 11,710,552 |
| 100 rows with context | 100 × 1 | 3,235.5 | 257.2 | 3,422.8 | 6,054.7 | 6,160.4 | 91,616 |
| 100 rows with projection | 100 × 1 | 4,881.0 | 163.8 | 5,326.2 | 8,525.2 | 14,230.1 | 115,376 |
| 100 rows with report | 100 × 1 | 4,646.3 | 203.4 | 4,721.3 | 6,720.1 | 7,007.6 | 104,016 |
| compile 200 rules | 50 × 1 | 65,252.6 | 16.1 | 57,577.6 | 82,824.5 | 93,058.1 | 126,754 |
| wildcard limit | 100 × 1 | 1,138.0 | 994.3 | 922.1 | 1,485.7 | 1,598.0 | 8,760 |

Use these results to estimate synchronous boundary cost on a similar workload. The 10,000-row cases illustrate why long jobs should process bounded batches. Differences between cases include distinct operations and runtime noise. No cross-project performance comparison was run.
