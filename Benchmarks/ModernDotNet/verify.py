"""Exercise edge cases and SHA-256 known-answer vectors without timing."""
import array
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
dotnet = sys.argv[1] if len(sys.argv) > 1 else "dotnet"
if Path(dotnet).is_file():
    dotnet = str(Path(dotnet).resolve())
environment = os.environ.copy()
environment.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", DOTNET_CLI_HOME=str(ROOT / ".cli"),
    APPDATA=str(ROOT / ".cli/APPDATA"), LOCALAPPDATA=str(ROOT / ".cli/LOCALAPPDATA"), NUGET_PACKAGES=str(ROOT / ".cli/packages"))
subprocess.run([dotnet, "build", str(ROOT / "dotnet/ModernDotNet.csproj"), "-c", "Release", "--disable-build-servers",
    f"-p:RestoreConfigFile={ROOT / 'NuGet.Config'}"], env=environment, cwd=ROOT, check=True)
dll = ROOT / "dotnet/bin/Release/net11.0/ModernDotNet.dll"
cases = []
for values in ([], [7], [-10, -5, -100], [9] * 150, list(range(200)), list(range(200, 0, -1)), [-2147483648, 2147483647, 0]):
    data = array.array("i", values)
    if sys.byteorder != "little":
        data.byteswap()
    cases.append(("topk", data.tobytes(), sorted(values, reverse=True)[:100]))
for data in (b"", b"abc", b"a" * 100_000, bytes(range(256)) * 16):
    cases.append(("sha256", data, hashlib.sha256(data).hexdigest()))
    cases.append(("gzip", data, hashlib.sha256(data).hexdigest()))
with tempfile.TemporaryDirectory(dir=ROOT) as temp:
    path = Path(temp) / "input.bin"
    for workload, data, expected in cases:
        path.write_bytes(data)
        results = []
        for command in ([dotnet, str(dll)], [sys.executable, str(ROOT / "python/benchmark.py")]):
            output = subprocess.check_output(command + [workload, str(path), "check"], env=environment, text=True)
            validation = json.loads(output)["validation"]
            field = {"topk": "top", "sha256": "digest", "gzip": "restored_sha256"}[workload]
            assert validation[field] == expected, (workload, validation, expected)
            results.append(validation[field])
        assert results[0] == results[1]
print(f"Passed {len(cases)} edge cases across both implementations (30 process checks).")
