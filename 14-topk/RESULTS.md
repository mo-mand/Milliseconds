# Top-K ranking · one million integer scores

On the highlighted 1000000 case, .NET took 0.6541 ms and Python took 21.9376 ms per operation. The measured ratio favors .NET by 33.54×.

| Input | .NET ms (process-median range) | Python ms (process-median range) | Python/.NET |
|---|---:|---:|---:|
| 10000 | 0.0144 (0.0127–0.0160) | 0.4167 (0.4134–0.4200) | 29.00× |
| 100000 | 0.0770 (0.0751–0.0788) | 2.5078 (2.4438–2.5717) | 32.58× |
| 1000000 | 0.6541 (0.5616–0.7466) | 21.9376 (20.3443–23.5310) | 33.54× |

[Recorded samples and environment](../Benchmarks/ModernDotNet/results/raw.json) · [Measurement methodology](../Benchmarks/ModernDotNet/README.md)
