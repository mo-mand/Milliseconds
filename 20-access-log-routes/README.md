# Access-log route counting benchmark (project 20)

This project compares Python 3.13 `collections.Counter` with a .NET 11 span-based dictionary aggregation. Both implementations count the request path from the same generated Apache-style access logs.

## Run it

Requirements: Python 3.13 and the .NET 11 SDK available on `PATH`.

```powershell
python .\run.py
```

The runner creates fixtures of 10,000, 100,000, and 500,000 rows, builds the Release C# project, and runs four fresh processes per language and case with five warmed batches per process. It checks row totals, the number of distinct routes, and an identical canonical SHA-256 digest. Generated log fixtures are written to `data/` and are not checked in.

## Results

| Rows | .NET median (ms) | Python median (ms) | .NET lead |
|---:|---:|---:|---:|
| 10,000 | 2.481 | 11.807 | 4.76× |
| 100,000 | 29.785 | 106.477 | 3.57× |
| 500,000 | 94.090 | 557.559 | 5.93× |

The 500K .NET process medians varied more than the smaller cases; consult `results.json` for every process sample and range. Input file reads and output validation are excluded from the timed loop.

![Access-log route count latency](charts/Diagram1.jpg)

![Access-log route counting throughput](charts/Diagram2.jpg)

Full article: https://milliseconds.dev/blog/20-access-log-routes
