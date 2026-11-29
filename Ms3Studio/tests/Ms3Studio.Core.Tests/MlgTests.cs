using Ms3Studio.Core.Logs;
using System.Buffers.Binary;
using System.Text;
using Xunit;

namespace Ms3Studio.Core.Tests;

public class MlgTests
{
    // ------------------------------------------------------------------ the real log
    // Golden values were computed independently with the Python reference parser
    // (work/parse.py) from the same file.

    [Fact]
    public void Reads_the_header_of_the_real_log()
    {
        var log = MlgReader.Load(Fixtures.Log);

        Assert.Equal(2, log.FormatVersion);
        Assert.Equal(326, log.RecordLength);
        Assert.Equal(177, log.Fields.Count);
        Assert.Equal(1639, log.Rows.Count);
        Assert.Equal(1639, log.BlockTimestamps.Count);
        Assert.Empty(log.Markers);
        Assert.Equal(24, log.Fields.Count(f => f.Name.Length == 0)); // unnamed padding channels
    }

    [Fact]
    public void Finds_channels_by_name()
    {
        var log = MlgReader.Load(Fixtures.Log);

        Assert.Equal(0, log.IndexOf("Time"));
        Assert.Equal(2, log.IndexOf("RPM"));
        Assert.Equal(3, log.IndexOf("MAP"));
        Assert.Equal(11, log.IndexOf("AFR"));
        Assert.Equal(13, log.IndexOf("CLT"));
        Assert.Equal(15, log.IndexOf("Batt V"));
        Assert.Equal(45, log.IndexOf("SPK: Spark Advance"));
        Assert.Equal(-1, log.IndexOf("no such channel"));
        Assert.Throws<KeyNotFoundException>(() => log.Column("no such channel"));
    }

    [Fact]
    public void Reads_channel_metadata()
    {
        var log = MlgReader.Load(Fixtures.Log);

        var map = log.Fields[log.IndexOf("MAP")];
        Assert.Equal(3, map.Type);          // signed 16-bit
        Assert.Equal("kPa", map.Units);
        Assert.Equal(0.1f, map.Scale);

        var time = log.Fields[log.IndexOf("Time")];
        Assert.Equal(7, time.Type);         // float32 seconds
        Assert.Equal("s", time.Units);

        // The field table is UTF-8, so the degree sign must come back as one character, not "Â°".
        Assert.Equal("°F", log.Fields[log.IndexOf("CLT")].Units);
    }

    [Theory]
    //   row,  Time,              RPM,    MAP,                CLT,                AFR,                Batt V,             SPK
    [InlineData(0,    0.0,                0.0,    82.5000012293458,   103.70000154525042, 18.100000269711018, 13.100000195205212, 0.0)]
    [InlineData(50,   3.23799991607666,   0.0,    82.5000012293458,   103.70000154525042, 18.100000269711018, 13.200000196695328, 0.0)]
    [InlineData(100,  6.572000026702881,  1236.0, 63.300000943243504, 103.70000154525042, 19.10000028461218,  11.800000175833702, 10.000000149011612)]
    [InlineData(800,  53.242000579833984, 1014.0, 46.10000068694353, 108.00000160932541, 14.600000217556953, 14.600000217556953, 10.000000149011612)]
    [InlineData(1638, 109.04499816894531, 995.0,  45.500000678002834, 116.6000017374754, 14.500000216066837, 14.600000217556953, 10.000000149011612)]
    public void Matches_the_reference_parser_row_by_row(
        int row, double time, double rpm, double map, double clt, double afr, double batt, double spark)
    {
        var log = MlgReader.Load(Fixtures.Log);
        double[] r = log.Rows[row];

        Assert.Equal(time, r[log.IndexOf("Time")], 6);
        Assert.Equal(rpm, r[log.IndexOf("RPM")], 6);
        Assert.Equal(map, r[log.IndexOf("MAP")], 6);
        Assert.Equal(clt, r[log.IndexOf("CLT")], 6);
        Assert.Equal(afr, r[log.IndexOf("AFR")], 6);
        Assert.Equal(batt, r[log.IndexOf("Batt V")], 6);
        Assert.Equal(spark, r[log.IndexOf("SPK: Spark Advance")], 6);
    }

    [Fact]
    public void Column_returns_one_value_per_row_in_order()
    {
        var log = MlgReader.Load(Fixtures.Log);

        double[] time = log.Column("Time");
        double[] rpm = log.Column("RPM");

        Assert.Equal(1639, time.Length);
        Assert.Equal(1639, rpm.Length);
        Assert.Equal(1236.0, rpm[100], 6);
        Assert.Equal(1467.0, rpm.Max(), 6);
        Assert.Equal(0.0, rpm.Min(), 6);
        for (int i = 1; i < time.Length; i++)
            Assert.True(time[i] >= time[i - 1], $"time went backwards at row {i}");
    }

    [Fact]
    public void Keeps_the_per_block_timestamps()
    {
        var log = MlgReader.Load(Fixtures.Log);

        Assert.Equal(28744, log.BlockTimestamps[0]);
        Assert.Equal(3627, log.BlockTimestamps[log.BlockTimestamps.Count - 1]);
    }

    [Fact]
    public void A_truncated_file_yields_only_the_complete_records()
    {
        byte[] all = File.ReadAllBytes(Fixtures.Log);

        // Data starts at byte 317216 and each block is 4 + 326 + 1 = 331 bytes. A block counts once
        // its 330 header+data bytes are present, so 400,000 bytes hold 250 records.
        var log = MlgReader.Parse(all.AsSpan(0, 400_000).ToArray());

        Assert.Equal(250, log.Rows.Count);
        Assert.Equal(177, log.Fields.Count);
    }

    [Fact]
    public void Rejects_a_file_that_is_not_an_mlvlg_log()
    {
        Assert.Throws<InvalidDataException>(() => MlgReader.Parse(new byte[100]));
        Assert.Throws<InvalidDataException>(() => MlgReader.Parse(Encoding.ASCII.GetBytes("time,rpm\n1,2\n")));
    }

    // ------------------------------------------------------------------ a tiny synthetic log
    // Covers things the real log doesn't have: marker blocks, a signed channel with a transform,
    // and a bit-field channel (which must be left raw, never scaled).

    [Fact]
    public void Parses_markers_signed_values_transforms_and_bit_fields()
    {
        var log = MlgReader.Parse(BuildSyntheticLog());

        Assert.Equal(3, log.Fields.Count);
        Assert.Equal(5, log.RecordLength);
        Assert.Equal(2, log.Rows.Count);

        // Row 0: RPM 1000 (u16, scale 1); Temp raw -50 -> (-50 + 10) * 0.5 = -20; Flags 5 (bit-field, raw).
        Assert.Equal(1000.0, log.Rows[0][0], 9);
        Assert.Equal(-20.0, log.Rows[0][1], 9);
        Assert.Equal(5.0, log.Rows[0][2], 9);

        // Row 1: RPM 2000; Temp raw +30 -> (30 + 10) * 0.5 = 20; Flags 255 (still raw, not 25.5).
        Assert.Equal(2000.0, log.Rows[1][0], 9);
        Assert.Equal(20.0, log.Rows[1][1], 9);
        Assert.Equal(255.0, log.Rows[1][2], 9);

        // The marker sits between the two records.
        var marker = Assert.Single(log.Markers);
        Assert.Equal(1, marker.RowIndex);
        Assert.Equal("Going offline", marker.Message);

        Assert.Equal(new ushort[] { 10, 30 }, log.BlockTimestamps.ToArray());
    }

    static byte[] BuildSyntheticLog()
    {
        var b = new List<byte>();

        // Header (24 bytes)
        b.AddRange(Encoding.ASCII.GetBytes("MLVLG")); b.Add(0);
        PutU16(b, 2);                    // format version
        PutU32(b, 1_700_000_000);        // timestamp
        PutU32(b, 24 + 3 * 89);          // info-data start (unused by the reader)
        PutU32(b, 24 + 3 * 89);          // data start
        PutU16(b, 5);                    // record length: u16 + s16 + u8
        PutU16(b, 3);                    // field count

        // Field table (3 x 89 bytes)
        PutField(b, 2,  "RPM",   "RPM", 1.0f, 0.0f);   // U16
        PutField(b, 3,  "Temp",  "C",   0.5f, 10.0f);  // S16, with a transform
        PutField(b, 10, "Flags", "",    0.1f, 0.0f);   // U08 bit-field: scale must be ignored

        int counter = 0;
        // Record 0
        b.Add(0); b.Add((byte)counter++); PutU16(b, 10);
        PutU16(b, 1000); PutU16(b, unchecked((ushort)(short)-50)); b.Add(5); b.Add(0);
        // Marker
        b.Add(1); b.Add((byte)counter++); PutU16(b, 20);
        PutText(b, "Going offline", 50);
        // Record 1
        b.Add(0); b.Add((byte)counter++); PutU16(b, 30);
        PutU16(b, 2000); PutU16(b, 30); b.Add(255); b.Add(0);

        return b.ToArray();
    }

    static void PutU16(List<byte> b, int v)
    {
        b.Add((byte)(v >> 8));
        b.Add((byte)v);
    }

    static void PutU32(List<byte> b, uint v)
    {
        PutU16(b, (int)(v >> 16));
        PutU16(b, (int)(v & 0xFFFF));
    }

    static void PutF32(List<byte> b, float v)
    {
        var tmp = new byte[4];
        BinaryPrimitives.WriteSingleBigEndian(tmp, v);
        b.AddRange(tmp);
    }

    static void PutText(List<byte> b, string s, int size)
    {
        byte[] bytes = Encoding.Latin1.GetBytes(s);
        for (int i = 0; i < size; i++)
            b.Add(i < bytes.Length ? bytes[i] : (byte)0);
    }

    static void PutField(List<byte> b, byte type, string name, string units, float scale, float transform)
    {
        b.Add(type);
        PutText(b, name, 34);
        PutText(b, units, 10);
        b.Add(0);                 // display style
        PutF32(b, scale);
        PutF32(b, transform);
        b.Add(0);                 // digits
        PutText(b, "", 34);       // category
    }
}
