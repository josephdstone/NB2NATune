using System.Buffers.Binary;

namespace Ms3Studio.Core.Protocol;

public enum EnvelopeStatus
{
    /// <summary>A complete, CRC-valid frame was decoded.</summary>
    Ok,
    /// <summary>Not enough bytes yet; keep reading.</summary>
    NeedMoreData,
    /// <summary>A complete frame arrived but its CRC did not match. The frame is skipped.</summary>
    BadCrc,
}

/// <summary>
/// The CRC "message envelope" used by newer MegaSquirt firmware on the serial link:
/// <c>[payload length: u16 big-endian][payload][CRC-32 of payload: u32 big-endian]</c>.
///
/// This class only does framing. What goes inside the payload (command letters, table numbers,
/// offsets, return codes) is defined by the firmware's INI file and is handled one layer up,
/// once the INI for your firmware has been loaded.
/// </summary>
public static class MsEnvelope
{
    public const int MaxPayload = 0xFFFF;

    public static byte[] Encode(ReadOnlySpan<byte> payload)
    {
        if (payload.Length > MaxPayload)
            throw new ArgumentException($"Payload is {payload.Length} bytes; the maximum is {MaxPayload}.", nameof(payload));

        var frame = new byte[2 + payload.Length + 4];
        BinaryPrimitives.WriteUInt16BigEndian(frame.AsSpan(0, 2), (ushort)payload.Length);
        payload.CopyTo(frame.AsSpan(2));
        BinaryPrimitives.WriteUInt32BigEndian(frame.AsSpan(2 + payload.Length, 4), Crc32.Compute(payload));
        return frame;
    }

    /// <summary>
    /// Try to decode one frame from the start of <paramref name="buffer"/>.
    /// <paramref name="consumed"/> is how many bytes the caller should drop (0 when more data is needed).
    /// </summary>
    public static EnvelopeStatus TryDecode(ReadOnlySpan<byte> buffer, out byte[] payload, out int consumed)
    {
        payload = Array.Empty<byte>();
        consumed = 0;
        if (buffer.Length < 2) return EnvelopeStatus.NeedMoreData;

        int length = BinaryPrimitives.ReadUInt16BigEndian(buffer);
        int total = 2 + length + 4;
        if (buffer.Length < total) return EnvelopeStatus.NeedMoreData;

        var body = buffer.Slice(2, length);
        uint expected = BinaryPrimitives.ReadUInt32BigEndian(buffer.Slice(2 + length, 4));
        consumed = total;
        if (Crc32.Compute(body) != expected) return EnvelopeStatus.BadCrc;

        payload = body.ToArray();
        return EnvelopeStatus.Ok;
    }
}
