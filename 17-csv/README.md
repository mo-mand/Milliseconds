# CSV aggregation benchmark (project 17)

This project compares Python 3.13's `csv.reader` with a .NET 11 parser using `StreamReader` and `ReadOnlySpan<char>`. Both implementations aggregate integer-cent amounts and row counts for 16 departments. The data generator writes unquoted UTF-8 CSV with LF line endings, matching the format described in the article.

Run the complete experiment from this folder with a Python 3.13 interpreter and .NET 11 SDK:

```powershell
python python/bench.py dotnet
```

The runner creates the 10K, 100K, and 500K row fixtures, builds the C# program, alternates runtime order across four fresh processes per size, records five warmed batches per process, and verifies every aggregate against totals calculated by the fixture generator. `results.json` contains the measured process samples used by the article. The timed path includes decoding, parsing, and building the aggregate arrays; file loading and validation are outside the timer.
