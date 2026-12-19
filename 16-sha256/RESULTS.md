# SHA-256 · bulk content hashing

On the highlighted 8388608 case, .NET took 4.0922 ms and Python took 3.8357 ms per operation. The measured ratio favors Python by 1.07×.

| Input | .NET ms (process-median range) | Python ms (process-median range) | Python/.NET |
|---|---:|---:|---:|
| 65536 | 0.0322 (0.0287–0.0358) | 0.0336 (0.0335–0.0337) | 1.04× |
| 1048576 | 0.5440 (0.5300–0.5580) | 0.5287 (0.5208–0.5366) | 0.97× |
| 8388608 | 4.0922 (4.0504–4.1339) | 3.8357 (3.7082–3.9631) | 0.94× |

[Recorded samples and environment](../Benchmarks/ModernDotNet/results/raw.json) · [Measurement methodology](../Benchmarks/ModernDotNet/README.md)
