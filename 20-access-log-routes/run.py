import json
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
COUNTS = (10_000, 100_000, 500_000)
ROUTE_NAMES = ("orders", "users", "items", "search")
ROUTES = [f"/api/v1/{ROUTE_NAMES[i // 32]}/{i % 32:03d}" for i in range(128)]

def create_fixture(count, path):
    rng = random.Random(20261225)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for i in range(count):
            bucket = rng.randrange(100)
            route_index = rng.randrange(8) if bucket < 80 else 8 + rng.randrange(120)
            route = ROUTES[route_index]
            stream.write(f'198.51.100.{i%240+1} - - [25/Dec/2026:12:34:56 +0000] "GET {route} HTTP/1.1" 200 {128+i%8192}\n')

def main():
    dotnet = shutil.which("dotnet")
    if dotnet is None:
        raise RuntimeError("Install the .NET 11 SDK and make 'dotnet' available on PATH")
    env = os.environ.copy()
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1")

    project = ROOT / "dotnet" / "RouteCounts.csproj"
    subprocess.run([dotnet, "build", str(project), "-c", "Release", "--nologo", "--disable-build-servers"],
                   cwd=ROOT, env=env, check=True)
    dll = ROOT / "dotnet" / "bin" / "Release" / "net11.0" / "RouteCounts.dll"
    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    records = []
    fixtures = {}
    for count in COUNTS:
        path = data_dir / f"routes-{count}.log"
        create_fixture(count, path)
        fixtures[str(count)] = {"file": path.name, "rows": count, "bytes": path.stat().st_size}

    for case_index, count in enumerate(COUNTS):
        label = str(count)
        path = data_dir / f"routes-{count}.log"
        expected = None
        for process in range(4):
            languages = ("dotnet", "python") if (process + case_index) % 2 == 0 else ("python", "dotnet")
            pair = {}
            for language in languages:
                command = ([dotnet, str(dll), label, str(path)] if language == "dotnet" else
                           [sys.executable, str(ROOT / "python" / "bench.py"), label, str(path)])
                completed = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True, check=True)
                row = json.loads(completed.stdout)
                row.update(language=language, case=label, process=process + 1)
                pair[language] = row["validation"]
                records.append(row)
                print(f"{label:>7} process {process+1}/4 {language:6} {statistics.median(row['samples_ms']):9.3f} ms", flush=True)
            if pair["dotnet"] != pair["python"]:
                raise AssertionError(f"Cross-runtime count mismatch on {label}: {pair}")
            if expected is None:
                expected = pair["dotnet"]

    output = {"created_at": datetime.now(timezone.utc).isoformat(), "machine": platform.platform(),
              "processor": platform.processor(), "python": platform.python_version(),
              "dotnet_sdk": subprocess.check_output([dotnet, "--version"], text=True).strip(),
              "method": "In-memory access-log route aggregation; fixture reads outside timing; 4 fresh processes × 5 warmed batches per language and case",
              "fixtures": fixtures, "records": records}
    path = ROOT / "results.json"
    path.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"All {len(records)} process runs passed exact count and canonical-digest checks.")
    print(f"Saved {path}")

if __name__ == "__main__":
    main()
