# JSON round-trip benchmark (project 18)

This project compares Python 3.13's standard `json` module with .NET 11 `System.Text.Json` for compact UTF-8 encode-and-decode round trips. The same deterministic order records are used in each runtime. Every worker verifies the restored objects and the runner checks the encoded byte length and SHA-256 against a shared reference.

## Run the benchmark

Requirements: Python 3.13 and the .NET 11 SDK.

```powershell
python python/bench.py dotnet
```

The runner measures 1K, 10K, and 100K orders, using four fresh processes per runtime and size and five warmed batches per process. It alternates runtime order and writes the process samples to `results.json`. Both chart images are in `charts/`.

## Results

At 100K orders, .NET's median was 248.192 ms and Python's was 403.589 ms, a 1.63x .NET lead. Python led at 1K and 10K orders. `results.json` contains the raw process samples used for the article.

![JSON encode and decode round-trip latency](charts/Diagram1.jpg)

![JSON round-trip throughput in thousands of records per second](charts/Diagram2.jpg)
