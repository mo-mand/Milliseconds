"""Run the JSON round-trip benchmark against .NET 11 and Python 3.13."""
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SIZES = (1_000, 10_000, 100_000)


def orders(size):
    return [dict(id=i, sku=f"sku{i % 97:03}", amountCents=(i * 37) % 25000, paid=i % 3 == 0)
            for i in range(size)]


def encode(records):
    return json.dumps(records, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def measure(size):
    source = orders(size)

    def execute():
        payload = encode(source)
        return payload, json.loads(payload)

    payload, decoded = execute()
    if decoded != source:
        raise ValueError("JSON round-trip changed order values")
    validation = {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}

    start = time.perf_counter()
    while time.perf_counter() - start < 0.5:
        execute()
    iterations = 1
    while True:
        start = time.perf_counter()
        for _ in range(iterations):
            execute()
        if time.perf_counter() - start >= 0.1:
            break
        iterations *= 2

    samples = []
    for _ in range(5):
        start = time.perf_counter()
        for _ in range(iterations):
            execute()
        samples.append((time.perf_counter() - start) * 1000 / iterations)
    return {"runtime": platform.python_version(), "iterations": iterations,
            "samples_ms": samples, "validation": validation}


def run(dotnet):
    dotnet = str(Path(dotnet).resolve()) if Path(dotnet).exists() else dotnet
    env = os.environ.copy()
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1")
    project = ROOT / "dotnet" / "Benchmarks.csproj"
    subprocess.run([dotnet, "build", str(project), "-c", "Release", "--disable-build-servers"],
                   env=env, check=True)
    assembly = ROOT / "dotnet" / "bin" / "Release" / "net11.0" / "Benchmarks.dll"
    commands = {
        "dotnet": [dotnet, str(assembly)],
        "python": [sys.executable, str(Path(__file__).resolve()), "--worker"],
    }
    records = []
    for size in SIZES:
        expected_payload = encode(orders(size))
        expected = {"bytes": len(expected_payload),
                    "sha256": hashlib.sha256(expected_payload).hexdigest()}
        for process in range(4):
            order = ("dotnet", "python") if (process + size) % 2 == 0 else ("python", "dotnet")
            for runtime in order:
                completed = subprocess.run([*commands[runtime], str(size)], env=env,
                                           text=True, capture_output=True, check=True)
                result = json.loads(completed.stdout)
                if result["validation"] != expected:
                    raise ValueError(f"{runtime} produced a mismatched JSON payload for {size} records")
                record = {"runtime": result["runtime"], "runtime_key": runtime, "workload": "json",
                          "size": size, "round": process + 1, "iterations": result["iterations"],
                          "samples_ms": result["samples_ms"], "validation": result["validation"]}
                records.append(record)
                print(f"{runtime:6} {size:>8} orders {statistics.median(result['samples_ms']):9.4f} ms",
                      flush=True)
    report = {"machine": platform.platform(), "processor": platform.processor(),
              "sdk": subprocess.check_output([dotnet, "--version"], text=True, env=env).strip(),
              "records": records}
    (ROOT / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified all {len(records)} process runs against identical payload references.")


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        print(json.dumps(measure(int(sys.argv[2]))))
    else:
        run(sys.argv[1])
