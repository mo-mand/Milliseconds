using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;

int size = int.Parse(args[0], CultureInfo.InvariantCulture);
Order[] orders = CreateOrders(size);
var options = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

object Execute()
{
    byte[] encoded = JsonSerializer.SerializeToUtf8Bytes(orders, options);
    Order[] decoded = JsonSerializer.Deserialize<Order[]>(encoded, options)!;
    return (encoded, decoded);
}

var (initialBytes, initialOrders) = ((byte[], Order[]))Execute();
if (!initialOrders.SequenceEqual(orders))
    throw new InvalidDataException("JSON round-trip changed order values");
var validation = new
{
    bytes = initialBytes.Length,
    sha256 = Convert.ToHexStringLower(SHA256.HashData(initialBytes))
};

var timer = Stopwatch.StartNew();
while (timer.Elapsed.TotalSeconds < 0.5) _ = Execute();

int iterations = 1;
while (true)
{
    timer.Restart();
    for (int i = 0; i < iterations; i++) _ = Execute();
    if (timer.Elapsed.TotalSeconds >= 0.1) break;
    iterations *= 2;
}

double[] samples = new double[5];
for (int sample = 0; sample < samples.Length; sample++)
{
    timer.Restart();
    for (int i = 0; i < iterations; i++) _ = Execute();
    samples[sample] = timer.Elapsed.TotalMilliseconds / iterations;
}

Console.WriteLine(JsonSerializer.Serialize(new
{
    runtime = RuntimeInformation.FrameworkDescription,
    iterations,
    samples_ms = samples,
    validation
}));

static Order[] CreateOrders(int size) => Enumerable.Range(0, size)
    .Select(i => new Order(i, $"sku{i % 97:000}", (i * 37) % 25000, i % 3 == 0))
    .ToArray();

record Order(int Id, string Sku, int AmountCents, bool Paid);
