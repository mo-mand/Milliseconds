using System.Diagnostics;
using System.IO.Compression;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 3) throw new ArgumentException("Usage: ModernDotNet <topk|gzip|sha256> <input-file> <samples>");
string workload = args[0];
byte[] input = File.ReadAllBytes(args[1]);
bool checkOnly = args[2] == "check";
int samples = checkOnly ? 0 : int.Parse(args[2]);
if (!checkOnly && samples < 3) throw new ArgumentException("At least three samples required");
int[] values = [];
if (workload == "topk")
{
    values = new int[input.Length / 4];
    if (!BitConverter.IsLittleEndian || input.Length % 4 != 0) throw new InvalidDataException("Expected little-endian int32 data");
    Buffer.BlockCopy(input, 0, values, 0, input.Length);
}
object Execute() => workload switch
{
    "topk" => TopK(values),
    "gzip" => Compress(input),
    "sha256" => SHA256.HashData(input),
    _ => throw new ArgumentException("Unknown workload")
};

object result = Execute();
object validation;
if (workload == "topk")
{
    int[] expected = values.OrderDescending().Take(100).ToArray();
    if (!((int[])result).SequenceEqual(expected)) throw new InvalidDataException("Top-K mismatch");
    validation = new { top = (int[])result };
}
else if (workload == "gzip")
{
    using var compressed = new MemoryStream((byte[])result);
    using var decoder = new GZipStream(compressed, CompressionMode.Decompress);
    using var restored = new MemoryStream();
    decoder.CopyTo(restored);
    if (!restored.ToArray().AsSpan().SequenceEqual(input)) throw new InvalidDataException("Gzip roundtrip mismatch");
    validation = new { restored_sha256 = Convert.ToHexStringLower(SHA256.HashData(restored.ToArray())), compressed_bytes = ((byte[])result).Length };
}
else validation = new { digest = Convert.ToHexStringLower((byte[])result) };

if (checkOnly)
{
    Console.WriteLine(JsonSerializer.Serialize(new { workload, validation }));
    return;
}

// Warm up both tiered JIT and native library paths before calibration.
var warmup = Stopwatch.StartNew();
while (warmup.Elapsed.TotalSeconds < 1) result = Execute();
int iterations = 1;
while (true)
{
    var calibration = Stopwatch.StartNew();
    for (int i = 0; i < iterations; i++) result = Execute();
    if (calibration.Elapsed.TotalSeconds >= 0.15 || iterations >= 1_048_576) break;
    iterations *= 2;
}
double[] timings = new double[samples];
for (int sample = 0; sample < samples; sample++)
{
    var watch = Stopwatch.StartNew();
    for (int i = 0; i < iterations; i++) result = Execute();
    timings[sample] = watch.Elapsed.TotalMilliseconds / iterations;
}
GC.KeepAlive(result);
Console.WriteLine(JsonSerializer.Serialize(new { workload, input_bytes = input.Length, iterations, samples_ms = timings, validation,
    runtime = RuntimeInformation.FrameworkDescription, os = RuntimeInformation.OSDescription,
    architecture = RuntimeInformation.ProcessArchitecture.ToString(), processors = Environment.ProcessorCount }));

static int[] TopK(int[] data)
{
    int count = Math.Min(100, data.Length);
    var queue = new PriorityQueue<int, int>(count);
    foreach (int value in data)
    {
        if (queue.Count < count) queue.Enqueue(value, value);
        else if (value > queue.Peek()) queue.DequeueEnqueue(value, value);
    }
    int[] top = new int[count];
    for (int i = count - 1; i >= 0; i--) top[i] = queue.Dequeue();
    return top;
}

static byte[] Compress(byte[] data)
{
    using var output = new MemoryStream();
    using (var gzip = new GZipStream(output, CompressionLevel.Fastest, leaveOpen: true)) gzip.Write(data);
    return output.ToArray();
}
