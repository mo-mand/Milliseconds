using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

if (args.Length != 2) throw new ArgumentException("Usage: RouteCounts <case> <fixture-path>");
string caseName = args[0];
string[] lines = File.ReadAllLines(args[1], Encoding.UTF8);
var expected = CountRoutes(lines);
if (expected.Values.Sum() != lines.Length || expected.Count != 128)
    throw new InvalidDataException("Route count validation failed");

Dictionary<string, int> CountRoutes(string[] input)
{
    var counts = new Dictionary<string, int>(StringComparer.Ordinal);
    var lookup = counts.GetAlternateLookup<ReadOnlySpan<char>>();
    foreach (string line in input)
    {
        ReadOnlySpan<char> span = line.AsSpan();
        int position = 0;
        ReadOnlySpan<char> route = default;
        for (int field = 0; ; field++)
        {
            while (position < span.Length && char.IsWhiteSpace(span[position])) position++;
            int start = position;
            while (position < span.Length && !char.IsWhiteSpace(span[position])) position++;
            if (start == position) throw new InvalidDataException("Malformed access log row");
            if (field == 6)
            {
                route = span[start..position];
                break;
            }
        }

        ref int count = ref CollectionsMarshal.GetValueRefOrAddDefault(lookup, route, out _);
        count++;
    }
    return counts;
}

string Canonical(Dictionary<string, int> counts) => string.Join('\n', counts
    .OrderBy(pair => pair.Key, StringComparer.Ordinal)
    .Select(pair => $"{pair.Key}\t{pair.Value.ToString(CultureInfo.InvariantCulture)}"));

string expectedHash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(Canonical(expected))));
Dictionary<string, int> result = expected;
var timer = Stopwatch.StartNew();
while (timer.Elapsed.TotalSeconds < 0.5) result = CountRoutes(lines);
int iterations = 1;
while (true)
{
    timer.Restart();
    for (int i = 0; i < iterations; i++) result = CountRoutes(lines);
    if (timer.Elapsed.TotalSeconds >= 0.1) break;
    iterations *= 2;
}

double[] samples = new double[5];
for (int sample = 0; sample < samples.Length; sample++)
{
    timer.Restart();
    for (int i = 0; i < iterations; i++) result = CountRoutes(lines);
    samples[sample] = timer.Elapsed.TotalMilliseconds / iterations;
}

string digest = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(Canonical(result))));
if (digest != expectedHash || result.Values.Sum() != lines.Length)
    throw new InvalidDataException("Aggregated output changed during benchmark");
Console.WriteLine(JsonSerializer.Serialize(new
{
    runtime = System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription,
    case_name = caseName,
    iterations,
    samples_ms = samples,
    validation = new { rows = lines.Length, routes = result.Count, sha256 = digest }
}));
