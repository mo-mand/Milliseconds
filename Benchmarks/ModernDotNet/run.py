"""Generate byte-identical fixtures, run sequentially in alternating order, verify outputs."""
import argparse
import array
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dotnet", default="dotnet")
    parser.add_argument("--workload", choices=("topk", "gzip", "sha256"))
    parser.add_argument("--samples", type=int, default=7)
    parser.add_argument("--rounds", type=int, default=2)
    args = parser.parse_args()
    if args.samples < 3 or args.rounds < 1:
        parser.error("Require samples >= 3, rounds >= 1")
    dotnet = str(Path(args.dotnet).resolve()) if Path(args.dotnet).exists() else args.dotnet
    data_dir = ROOT / ".generated" / "data"
    results_dir = ROOT / ".generated" / "results"
    data_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)
    cases = []
    for count in (10_000, 100_000, 1_000_000):
        values = array.array("i", (((i * 1664525 + 1013904223) & 0x7fffffff) for i in range(count)))
        if sys.byteorder != "little":
            values.byteswap()
        path = data_dir / f"topk-{count}.bin"
        path.write_bytes(values.tobytes())
        cases.append(("topk", str(count), path))
    for size in (65_536, 1_048_576, 8_388_608):
        rng = random.Random(42)
        random_bytes = rng.randbytes(size)
        line = b'{"service":"milliseconds","status":200,"route":"/api/search","elapsed_us":1234}\n'
        logs = (line * (size // len(line) + 1))[:size]
        for kind, payload in (("logs", logs), ("random", random_bytes)):
            path = data_dir / f"{kind}-{size}.bin"
            path.write_bytes(payload)
            cases.append(("gzip", f"{kind}-{size}", path))
        cases.append(("sha256", str(size), data_dir / f"random-{size}.bin"))
    if args.workload:
        cases = [case for case in cases if case[0] == args.workload]
    manifest = [{"file": p.name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(data_dir.glob("*.bin"))]
    (data_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    environment = os.environ.copy()
    environment.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", DOTNET_CLI_HOME=str(ROOT / ".cli"))
    if os.name == "nt":
        for key in ("APPDATA", "LOCALAPPDATA"):
            directory = ROOT / ".cli" / key
            directory.mkdir(parents=True, exist_ok=True)
            environment[key] = str(directory)
    environment["NUGET_PACKAGES"] = str(ROOT / ".cli" / "packages")
    project = ROOT / "dotnet" / "ModernDotNet.csproj"
    subprocess.run([dotnet, "build", str(project), "-c", "Release", "--nologo", "--disable-build-servers",
        f"-p:RestoreConfigFile={ROOT / 'NuGet.Config'}"], env=environment, cwd=ROOT, check=True)
    dll = ROOT / "dotnet/bin/Release/net11.0/ModernDotNet.dll"
    sdk = subprocess.check_output([dotnet, "--version"], env=environment, cwd=ROOT, text=True).strip()
    records = []
    raw_path = results_dir / f"{args.workload or 'all'}.json"
    metadata = dict(created_at=datetime.now(timezone.utc).isoformat(), sdk=sdk, cpu=platform.processor(),
        machine=platform.platform(), timing="Warmed single process; calibrated batches >=150ms; no I/O; allocation and GC included", fixtures=manifest)
    for round_index in range(args.rounds):
        for workload, label, path in cases:
            outputs = {}
            order = ("dotnet", "python") if (len(records) // 2 + round_index) % 2 == 0 else ("python", "dotnet")
            for language in order:
                command = [dotnet, str(dll)] if language == "dotnet" else [sys.executable, str(ROOT / "python/benchmark.py")]
                completed = subprocess.run(command + [workload, str(path), str(args.samples)], env=environment, text=True, capture_output=True, check=True)
                record = json.loads(completed.stdout)
                record.update(language=language, case=label, round=round_index + 1)
                records.append(record)
                outputs[language] = record
                print(f"round {round_index + 1} {workload} {label} {language}: {statistics.median(record['samples_ms']):.4f} ms", flush=True)
                raw_path.write_text(json.dumps(dict(metadata=metadata, records=records), indent=2) + "\n")
            left, right = (outputs[x]["validation"] for x in ("dotnet", "python"))
            field = {"topk": "top", "gzip": "restored_sha256", "sha256": "digest"}[workload]
            assert left[field] == right[field], (workload, label, left, right)
            if workload in ("gzip", "sha256"):
                assert left[field] == hashlib.sha256(path.read_bytes()).hexdigest()
    print(f"All {len(records)} process runs passed cross-language checks. Results: {raw_path}")

if __name__ == "__main__":
    main()
