# Base64 round-trip benchmark (project 19)

This project compares .NET 11 `System.Buffers.Text.Base64` with Python 3.13's `base64` module. Both encode the same seeded byte buffers and decode their output. The harness verifies that every decoded buffer matches the input and checks the encoded length and SHA-256 against a shared reference.

## Run the benchmark

Requirements: Python 3.13 and the .NET 11 SDK.

```powershell
python python/bench.py dotnet
```

The runner measures 64 KiB, 1 MiB, and 8 MiB fixtures, using four fresh processes per runtime and size and five warmed batches per process. It alternates runtime order and writes process samples to `results.json`.

## Results

At 8 MiB, .NET's median was 16.835 ms and Python's was 164.975 ms, a 9.80x .NET lead. The encoded payload is 11,184,812 bytes for the 8 MiB input.

![Base64 encode and decode round-trip latency](charts/Diagram1.jpg)

![Base64 round-trip throughput in GiB of original input per second](charts/Diagram2.jpg)
