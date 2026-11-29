using System.Buffers.Binary;
using System.Text;

namespace Ms3Studio.Core.Logs;

/// <summary>
/// Reads MLVLG v2 logs as written by TunerStudio.
///
/// Layout (all big-endian): "MLVLG\0", version u16, timestamp u32, info-data start u32,
/// data start u32, record length u16, field count u16, then one 89-byte descriptor per field
/// (type u8, name[34], units[10], style u8, scale f32, transform f32, digits u8, category[34]).
/// Data blocks start at the data offset: type u8 (0 = data), counter u8, timestamp u16, then
/// <c>record length</c> bytes of packed field values and a 1-byte CRC. Any other block type is a
/// 50-byte text marker.
/// Value = (raw + transform) * scale, except bit-field types (10/11/12) which are left raw.
/// </summary>
public static class MlgReader
{
    const int FieldDescriptorSize = 89;
    const int MarkerTextSize = 50;

    public static MlgLog Load(string path) => Parse(File.ReadAllBytes(path));

    public static MlgLog Parse(byte[] data)
    {
        if (data.Length < 24 || data[0] != (byte)'M' || data[1] != (byte)'L' || data[2] != (byte)'V'
            || data[3] != (byte)'L' || data[4] != (byte)'G')
            throw new InvalidDataException("Not an MLVLG file.");

        ReadOnlySpan<byte> d = data;
        int version = BinaryPrimitives.ReadUInt16BigEndian(d.Slice(6, 2));
        uint timestamp = BinaryPrimitives.ReadUInt32BigEndian(d.Slice(8, 4));
        int dataBegin = checked((int)BinaryPrimitives.ReadUInt32BigEndian(d.Slice(16, 4)));
        int recordLength = BinaryPrimitives.ReadUInt16BigEndian(d.Slice(20, 2));
        int fieldCount = BinaryPrimitives.ReadUInt16BigEndian(d.Slice(22, 2));

        var fields = new List<MlgField>(fieldCount);
        var sizes = new int[fieldCount];
        int o = 24;
        for (int i = 0; i < fieldCount; i++, o += FieldDescriptorSize)
        {
            if (o + FieldDescriptorSize > d.Length)
                throw new InvalidDataException("Truncated field table.");
            int type = d[o];
            sizes[i] = SizeOf(type);
            fields.Add(new MlgField(
                Index: i,
                Type: type,
                Name: ReadCString(d.Slice(o + 1, 34)),
                Units: ReadCString(d.Slice(o + 35, 10)),
                Scale: BinaryPrimitives.ReadSingleBigEndian(d.Slice(o + 46, 4)),
                Transform: BinaryPrimitives.ReadSingleBigEndian(d.Slice(o + 50, 4)),
                Digits: d[o + 54],
                Category: ReadCString(d.Slice(o + 55, 34))));
        }

        var rows = new List<double[]>();
        var stamps = new List<ushort>();
        var markers = new List<MlgMarker>();

        int pos = dataBegin;
        while (pos + 4 + recordLength <= d.Length)
        {
            if (d[pos] == 0)
            {
                stamps.Add(BinaryPrimitives.ReadUInt16BigEndian(d.Slice(pos + 2, 2)));
                var record = d.Slice(pos + 4, recordLength);
                var values = new double[fieldCount];
                int q = 0;
                for (int i = 0; i < fieldCount; i++)
                {
                    int n = sizes[i];
                    if (q + n > recordLength)
                        throw new InvalidDataException("Field table does not fit in the record length.");
                    int type = fields[i].Type;
                    double raw = ReadRaw(type, record.Slice(q, n));
                    bool bitField = type == 10 || type == 11 || type == 12;
                    values[i] = bitField ? raw : (raw + (double)fields[i].Transform) * (double)fields[i].Scale;
                    q += n;
                }
                rows.Add(values);
                pos += 4 + recordLength + 1;
            }
            else
            {
                if (pos + 4 + MarkerTextSize > d.Length) break;
                markers.Add(new MlgMarker(rows.Count, ReadCString(d.Slice(pos + 4, MarkerTextSize))));
                pos += 4 + MarkerTextSize;
            }
        }

        return new MlgLog(version, timestamp, recordLength, fields, rows, stamps, markers);
    }

    static int SizeOf(int type) => type switch
    {
        0 or 1 or 10 or 16 => 1,
        2 or 3 or 11 => 2,
        4 or 5 or 7 or 12 => 4,
        6 => 8,
        _ => throw new InvalidDataException($"Unsupported MLVLG field type {type}."),
    };

    static double ReadRaw(int type, ReadOnlySpan<byte> b) => type switch
    {
        0 or 10 or 16 => (double)b[0],
        1 => (double)(sbyte)b[0],
        2 or 11 => (double)BinaryPrimitives.ReadUInt16BigEndian(b),
        3 => (double)BinaryPrimitives.ReadInt16BigEndian(b),
        4 or 12 => (double)BinaryPrimitives.ReadUInt32BigEndian(b),
        5 => (double)BinaryPrimitives.ReadInt32BigEndian(b),
        6 => (double)BinaryPrimitives.ReadInt64BigEndian(b),
        7 => (double)BinaryPrimitives.ReadSingleBigEndian(b),
        _ => throw new InvalidDataException($"Unsupported MLVLG field type {type}."),
    };

    // TunerStudio writes the field table as UTF-8 (the degree sign in "°F" is C2 B0). Decode as
    // UTF-8, and fall back to Latin-1 for loggers that wrote single-byte text.
    static string ReadCString(ReadOnlySpan<byte> s)
    {
        int zero = s.IndexOf((byte)0);
        if (zero >= 0) s = s.Slice(0, zero);
        try
        {
            return StrictUtf8.GetString(s);
        }
        catch (DecoderFallbackException)
        {
            return Encoding.Latin1.GetString(s);
        }
    }

    static readonly UTF8Encoding StrictUtf8 = new(encoderShouldEmitUTF8Identifier: false, throwOnInvalidBytes: true);
}
