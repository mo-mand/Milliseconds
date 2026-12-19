# 16 · SHA-256 hashing

Compare .NET `SHA256.HashData` and Python `hashlib.sha256` on the same in-memory buffers.

From the repository root, with .NET SDK 11.0.100 or a later patch in its feature band and Python 3.13 or newer:

```bash
python Benchmarks/ModernDotNet/run.py --workload sha256
```

- [C# implementation](../Benchmarks/ModernDotNet/dotnet/Program.cs)
- [Python implementation](../Benchmarks/ModernDotNet/python/benchmark.py)
- [Benchmark results](RESULTS.md)
- [Runner and methodology](../Benchmarks/ModernDotNet/README.md)
- [Raw measurements](../Benchmarks/ModernDotNet/results/raw.json)
