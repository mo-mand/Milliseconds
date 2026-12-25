using System.Buffers;
using System.Buffers.Text;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;

byte[] input = File.ReadAllBytes(args[0]);

object Execute()
{
    byte[] encoded = new byte[Base64.GetMaxEncodedToUtf8Length(input.Length)];
    if (Base64.EncodeToUtf8(input, encoded, out int consumed, out int written) != OperationStatus.Done ||
        consumed != input.Length || written != encoded.Length)
        throw new InvalidDataException("Incomplete Base64 encoding");

    int padding = encoded.Length == 0 || encoded[^1] != (byte)'=' ? 0 : encoded[^2] == (byte)'=' ? 2 : 1;
    byte[] decoded = new byte[Base64.GetMaxDecodedFromUtf8Length(encoded.Length) - padding];
    if (Base64.DecodeFromUtf8(encoded, decoded, out consumed, out written) != OperationStatus.Done ||
        consumed != encoded.Length || written != decoded.Length)
        throw new InvalidDataException("Incomplete Base64 decoding");
    return (encoded, decoded);
}

var (initialEncoded, initialDecoded) = ((byte[], byte[]))Execute();
if (!initialDecoded.AsSpan().SequenceEqual(input))
    throw new InvalidDataException("Base64 round-trip changed bytes");
var validation = new
{
    bytes = initialEncoded.Length,
    sha256 = Convert.ToHexStringLower(SHA256.HashData(initialEncoded))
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
