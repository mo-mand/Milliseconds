# .NET 11 benchmark suite

Shared runner and implementations for [14 Top-K](../../14-topk), [15 Gzip](../../15-gzip), and [16 SHA-256](../../16-sha256).

Install the .NET 11 SDK (11.0.100 or a later patch in the 11.0.1xx feature band) and Python 3.13 or newer. The runner uses standard-library APIs and needs no NuGet or pip packages.

From this folder, run `python run.py` for all 12 cases or pass `--workload topk`, `--workload gzip`, or `--workload sha256`. Use `--dotnet` to select a particular SDK installation. Run `python verify.py` for untimed correctness checks.

The published measurements are in [results/raw.json](results/raw.json) with [fixture hashes](results/fixtures.json). Reproduction runs save their samples under `.generated/results/`.

The runner builds Release, generates deterministic shared files, and runs 12 cases twice: 48 fresh processes total. Each process validates its output, warms up for one second, calibrates its batch to at least 150 ms, then records seven batches. Run order alternates both across cases and across rounds. All measurements are sequential; run on an otherwise idle machine.

The published results retain environment information, fixture SHA-256 hashes, every sample, iterations per sample, output checks, and gzip output sizes. Reports summarize the median of the two per-process medians and show their range. These are warmed operation timings, **not cold starts**, and do not measure file I/O, input generation, process startup, or output verification. Allocation and ordinary GC costs in the measured operation remain included. A retained previous result is replaced on each call in both runtimes.

## Workloads and fairness

- **Top 100:** .NET `PriorityQueue<int,int>` against Python `heapq.nlargest`. Both scan the same little-endian int32 values and return the largest 100 values in descending order. .NET starts with an `int[]`; Python starts with `array('i')`. Input parsing is excluded, but Python boxing when iterating its typed array is included. This is a comparison of these implementations and input representations, not every Python option such as NumPy's partition.
- **Gzip:** `GZipStream(Fastest)` against `gzip.compress(compresslevel=1, mtime=0)`. Both return complete gzip byte arrays, including .NET's `MemoryStream.ToArray()` copy. Highly repetitive synthetic log templates and seeded pseudorandom bytes bracket two entropy extremes; neither is a representative production corpus. Both outputs must decompress to the original bytes. Compression presets and native backends are not guaranteed identical, so report **compressed size alongside latency**, not just speed ratios. Decompression is checked but not timed.
- **SHA-256:** `SHA256.HashData` against `hashlib.sha256(...).digest()`. Both return 32 digest bytes and must match an independent runner digest. The OS crypto provider, Python build, native library, and available hardware instructions influence the results. This is bulk hashing, not password hashing or a security comparison.

These are custom wall-clock measurements, not BenchmarkDotNet statistics. Two process repetitions reveal some variability but do not establish confidence intervals. The suite does not measure peak RSS, allocation totals, throughput under concurrency, cold starts, or other machines. Avoid running website builds or other heavy work during measurement. No claims are made about .NET 10-to-11 improvements because .NET 10 was not measured here.
