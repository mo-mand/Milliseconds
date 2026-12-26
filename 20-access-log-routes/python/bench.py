from collections import Counter
import hashlib
import json
import sys
import time
from pathlib import Path

case_name, fixture = sys.argv[1:3]
lines = Path(fixture).read_text(encoding="utf-8").splitlines()

def count_routes(records):
    return Counter(line.split()[6] for line in records)

def canonical(counts):
    return "\n".join(f"{key}\t{counts[key]}" for key in sorted(counts))

expected = count_routes(lines)
if sum(expected.values()) != len(lines) or len(expected) != 128:
    raise ValueError("Route count validation failed")
expected_hash = hashlib.sha256(canonical(expected).encode("utf-8")).hexdigest().upper()
result = expected
start = time.perf_counter()
while time.perf_counter() - start < 0.5:
    result = count_routes(lines)
iterations = 1
while True:
    start = time.perf_counter()
    for _ in range(iterations):
        result = count_routes(lines)
    if time.perf_counter() - start >= 0.1:
        break
    iterations *= 2

samples = []
for _ in range(5):
    start = time.perf_counter()
    for _ in range(iterations):
        result = count_routes(lines)
    samples.append((time.perf_counter() - start) * 1000 / iterations)

digest = hashlib.sha256(canonical(result).encode("utf-8")).hexdigest().upper()
if digest != expected_hash or sum(result.values()) != len(lines):
    raise ValueError("Aggregated output changed during benchmark")
print(json.dumps({"runtime": sys.version.split()[0], "case_name": case_name, "iterations": iterations,
                  "samples_ms": samples, "validation": {"rows": len(lines), "routes": len(result), "sha256": digest}}))
