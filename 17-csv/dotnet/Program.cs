using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;

byte[] input = File.ReadAllBytes(args[0]);
object result = Aggregate(input);

var timer = Stopwatch.StartNew();
while (timer.Elapsed.TotalSeconds < 0.5) result = Aggregate(input);

int iterations = 1;
while (true)
{
    timer.Restart();
    for (int i = 0; i < iterations; i++) result = Aggregate(input);
    if (timer.Elapsed.TotalSeconds >= 0.1) break;
    iterations *= 2;
}

double[] samples = new double[5];
for (int sample = 0; sample < samples.Length; sample++)
{
    timer.Restart();
    for (int i = 0; i < iterations; i++) result = Aggregate(input);
    samples[sample] = timer.Elapsed.TotalMilliseconds / iterations;
}

GC.KeepAlive(result);
Console.WriteLine(JsonSerializer.Serialize(new
{
    runtime = RuntimeInformation.FrameworkDescription,
    iterations,
    samples_ms = samples,
    validation = result
}));

static object Aggregate(byte[] input)
{
    using var stream = new MemoryStream(input, writable: false);
    using var reader = new StreamReader(stream, Encoding.UTF8, detectEncodingFromByteOrderMarks: false);
    if (reader.ReadLine() != "id,department,amount_cents,status")
        throw new InvalidDataException("Unexpected CSV header");

    long[] totals = new long[16];
    int[] counts = new int[16];
    while (reader.ReadLine() is string line)
    {
        ReadOnlySpan<char> row = line.AsSpan();
        row = row[(row.IndexOf(',') + 1)..];
        int end = row.IndexOf(',');
        int department = int.Parse(row[..end], NumberStyles.None, CultureInfo.InvariantCulture);

        row = row[(end + 1)..];
        int cents = int.Parse(row[..row.IndexOf(',')], NumberStyles.None, CultureInfo.InvariantCulture);
        totals[department] += cents;
        counts[department]++;
    }

    return new { totals, counts };
}
