using Ms3Studio.Core.Protocol;
using System.Text;
using Xunit;

namespace Ms3Studio.Core.Tests;

public class ProtocolTests
{
    [Fact]
    public void Crc32_matches_the_standard_check_value()
    {
        // The universally published CRC-32 check value for the ASCII string "123456789".
        Assert.Equal(0xCBF43926u, Crc32.Compute(Encoding.ASCII.GetBytes("123456789")));
    }

    [Fact]
    public void Envelope_round_trips()
    {
        byte[] payload = { 0x72, 0x00, 0x07, 0x00, 0x00, 0x00, 0x04 };
        byte[] frame = MsEnvelope.Encode(payload);

        Assert.Equal(2 + payload.Length + 4, frame.Length);
        Assert.Equal(0, frame[0]);
        Assert.Equal(payload.Length, frame[1]);

        var status = MsEnvelope.TryDecode(frame, out var decoded, out int consumed);
        Assert.Equal(EnvelopeStatus.Ok, status);
        Assert.Equal(frame.Length, consumed);
        Assert.Equal(payload, decoded);
    }

    [Fact]
    public void Envelope_asks_for_more_data_until_the_frame_is_complete()
    {
        byte[] frame = MsEnvelope.Encode(new byte[] { 1, 2, 3 });
        for (int len = 0; len < frame.Length; len++)
        {
            var status = MsEnvelope.TryDecode(frame.AsSpan(0, len), out _, out int consumed);
            Assert.Equal(EnvelopeStatus.NeedMoreData, status);
            Assert.Equal(0, consumed);
        }
    }

    [Fact]
    public void Envelope_detects_corruption_and_skips_the_bad_frame()
    {
        byte[] frame = MsEnvelope.Encode(new byte[] { 10, 20, 30, 40 });
        frame[3] ^= 0xFF; // flip a payload byte

        var status = MsEnvelope.TryDecode(frame, out var payload, out int consumed);
        Assert.Equal(EnvelopeStatus.BadCrc, status);
        Assert.Equal(frame.Length, consumed);
        Assert.Empty(payload);
    }

    [Fact]
    public void Envelope_decodes_back_to_back_frames()
    {
        byte[] a = MsEnvelope.Encode(new byte[] { 1 });
        byte[] b = MsEnvelope.Encode(new byte[] { 2, 3 });
        byte[] stream = a.Concat(b).ToArray();

        Assert.Equal(EnvelopeStatus.Ok, MsEnvelope.TryDecode(stream, out var first, out int used));
        Assert.Equal(new byte[] { 1 }, first);

        Assert.Equal(EnvelopeStatus.Ok, MsEnvelope.TryDecode(stream.AsSpan(used), out var second, out _));
        Assert.Equal(new byte[] { 2, 3 }, second);
    }
}
