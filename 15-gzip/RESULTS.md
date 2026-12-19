# Gzip compression · repetitive and random payloads

On the highlighted logs-8388608 case, .NET took 1.6642 ms and Python took 9.4847 ms per operation. The measured ratio favors .NET by 5.70×.

| Input | .NET ms (process-median range) | Python ms (process-median range) | Python/.NET |
|---|---:|---:|---:|
| logs-65536 | 0.0116 (0.0108–0.0125) | 0.0686 (0.0581–0.0792) | 5.90× |
| random-65536 | 0.5368 (0.5200–0.5537) | 1.5961 (1.3935–1.7987) | 2.97× |
| logs-1048576 | 0.1876 (0.1825–0.1927) | 1.2632 (1.1658–1.3606) | 6.73× |
| random-1048576 | 11.2342 (10.7114–11.7570) | 23.7374 (22.8902–24.5846) | 2.11× |
| logs-8388608 | 1.6642 (1.6207–1.7077) | 9.4847 (8.5426–10.4267) | 5.70× |
| random-8388608 | 89.8544 (88.2591–91.4496) | 217.3198 (208.4675–226.1721) | 2.42× |

| Input | Input bytes | .NET gzip bytes | Python gzip bytes |
|---|---:|---:|---:|
| logs-65536 | 65536 | 889 | 564 |
| random-65536 | 65536 | 69131 | 65574 |
| logs-1048576 | 1048576 | 12810 | 7231 |
| random-1048576 | 1048576 | 1105897 | 1048914 |
| logs-8388608 | 8388608 | 101817 | 57033 |
| random-8388608 | 8388608 | 8847292 | 8391181 |

[Recorded samples and environment](../Benchmarks/ModernDotNet/results/raw.json) · [Measurement methodology](../Benchmarks/ModernDotNet/README.md)
