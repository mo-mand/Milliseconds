"""Standard-library competitors. Inputs and I/O are outside measured regions."""
import array
import gzip
import hashlib
import heapq
import json
import os
import platform
import statistics
import sys
import time
import zlib
from pathlib import Path

workload, filename, samples = sys.argv[1:]
check_only = samples == "check"
samples = 0 if check_only else int(samples)
assert check_only or samples >= 3
data = Path(filename).read_bytes()
values = array.array("i")
if workload == "topk":
    assert values.itemsize == 4
    values.frombytes(data)
    if sys.byteorder != "little":
        values.byteswap()

def execute():
    if workload == "topk":
        return heapq.nlargest(100, values)
    if workload == "gzip":
        return gzip.compress(data, compresslevel=1, mtime=0)
    if workload == "sha256":
        return hashlib.sha256(data).digest()
    raise ValueError(workload)

result = execute()
if workload == "topk":
    assert result == sorted(values, reverse=True)[:100]
    validation = {"top": result}
elif workload == "gzip":
    restored = gzip.decompress(result)
    assert restored == data
    validation = {"restored_sha256": hashlib.sha256(restored).hexdigest(), "compressed_bytes": len(result)}
else:
    validation = {"digest": result.hex()}

if check_only:
    print(json.dumps(dict(workload=workload, validation=validation)))
    sys.exit(0)

start = time.perf_counter()
while time.perf_counter() - start < 1:
    result = execute()
iterations = 1
while True:
    start = time.perf_counter()
    for _ in range(iterations):
        result = execute()
    if time.perf_counter() - start >= .15 or iterations >= 1_048_576:
        break
    iterations *= 2
timings = []
for _ in range(samples):
    start = time.perf_counter()
    for _ in range(iterations):
        result = execute()
    timings.append((time.perf_counter() - start) * 1000 / iterations)
print(json.dumps(dict(workload=workload, input_bytes=len(data), iterations=iterations,
    samples_ms=timings, validation=validation, runtime=platform.python_version(),
    os=platform.platform(), architecture=platform.machine(), processors=os.cpu_count(),
    zlib=zlib.ZLIB_RUNTIME_VERSION)))
