"""Reproduce the .NET 11 and Python CSV aggregation benchmark."""
import csv
import io
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SIZES = (10_000, 100_000, 500_000)


def aggregate(data):
    totals = [0] * 16
    counts = [0] * 16
    with io.TextIOWrapper(io.BytesIO(data), encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows) != ["id", "department", "amount_cents", "status"]:
            raise ValueError("Unexpected CSV header")
        for _, department, cents, _ in rows:
            key = int(department)
            totals[key] += int(cents)
            counts[key] += 1
    return {"totals": totals, "counts": counts}


def measure(path):
    data = Path(path).read_bytes()

    def execute():
        return aggregate(data)

    result = execute()
    start = time.perf_counter()
    while time.perf_counter() - start < 0.5:
        result = execute()
    iterations = 1
    while True:
        start = time.perf_counter()
        for _ in range(iterations):
            result = execute()
        if time.perf_counter() - start >= 0.1:
            break
        iterations *= 2
    samples = []
    for _ in range(5):
        start = time.perf_counter()
        for _ in range(iterations):
            result = execute()
        samples.append((time.perf_counter() - start) * 1000 / iterations)
    return {"runtime": platform.python_version(), "iterations": iterations,
            "samples_ms": samples, "validation": result}


def fixture(size, path):
    totals = [0] * 16
    counts = [0] * 16
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write("id,department,amount_cents,status\n")
        for i in range(size):
            department = i % 16
            cents = (i * 73) % 100_000
            stream.write(f"{i},{department},{cents},paid\n")
            totals[department] += cents
            counts[department] += 1
    return {"totals": totals, "counts": counts}


def run(dotnet):
    dotnet = str(Path(dotnet).resolve()) if Path(dotnet).exists() else dotnet
    env = os.environ.copy()
    cli = ROOT / ".cli"
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
               DOTNET_CLI_HOME=str(cli), NUGET_PACKAGES=str(cli / "packages"))
    if os.name == "nt":
        for key in ("APPDATA", "LOCALAPPDATA"):
            folder = cli / key
            folder.mkdir(parents=True, exist_ok=True)
            env[key] = str(folder)
    project = ROOT / "dotnet" / "Benchmarks.csproj"
    subprocess.run([dotnet, "build", str(project), "-c", "Release", "--disable-build-servers"],
                   env=env, check=True)
    assembly = ROOT / "dotnet" / "bin" / "Release" / "net11.0" / "Benchmarks.dll"
    commands = {
        "dotnet": [dotnet, str(assembly)],
        "python": [sys.executable, str(Path(__file__).resolve()), "--worker"],
    }
    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    cases = []
    for size in SIZES:
        path = data_dir / f"csv-{size}.csv"
        expected = fixture(size, path)
        cases.append((size, path, expected))

    records = []
    for process in range(4):
        for size, path, expected in cases:
            order = ("dotnet", "python") if (process + size) % 2 == 0 else ("python", "dotnet")
            for runtime in order:
                args = [*commands[runtime], str(path)]
                completed = subprocess.run(args, env=env, text=True, capture_output=True, check=True)
                result = json.loads(completed.stdout)
                if result["validation"] != expected:
                    raise ValueError(f"{runtime} returned incorrect aggregate values")
                record = {"runtime": result["runtime"], "runtime_key": runtime,
                          "size": size, "round": process + 1, "iterations": result["iterations"],
                          "samples_ms": result["samples_ms"], "validation": result["validation"],
                          "fixture_bytes": path.stat().st_size}
                records.append(record)
                print(f"{runtime:6} {size:>8} rows {statistics.median(result['samples_ms']):9.4f} ms",
                      flush=True)
    report = {"machine": platform.platform(), "processor": platform.processor(),
              "sdk": subprocess.check_output([dotnet, "--version"], text=True, env=env).strip(),
              "records": records}
    (ROOT / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified all {len(records)} process runs against the generated reference values.")


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        print(json.dumps(measure(sys.argv[2])))
    else:
        run(sys.argv[1])
