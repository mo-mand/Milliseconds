# 15 · Gzip compression

Compare .NET `GZipStream` and Python `gzip.compress` on repeated logs and pseudorandom inputs.

From the repository root, with .NET SDK 11.0.100 or a later patch in its feature band and Python 3.13 or newer:

```bash
python Benchmarks/ModernDotNet/run.py --workload gzip
```

- [C# implementation](../Benchmarks/ModernDotNet/dotnet/Program.cs)
- [Python implementation](../Benchmarks/ModernDotNet/python/benchmark.py)
- [Benchmark results](RESULTS.md)
- [Runner and methodology](../Benchmarks/ModernDotNet/README.md)
- [Raw measurements](../Benchmarks/ModernDotNet/results/raw.json)
