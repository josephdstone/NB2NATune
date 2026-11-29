namespace Ms3Studio.Core.Logs;

/// <summary>One logged channel as described in the MLVLG header.</summary>
public sealed record MlgField(
    int Index,
    int Type,
    string Name,
    string Units,
    float Scale,
    float Transform,
    int Digits,
    string Category);

/// <summary>A "MARK" entry (e.g. TunerStudio going offline/online) and the row it appeared before.</summary>
public sealed record MlgMarker(int RowIndex, string Message);

/// <summary>A parsed MegaLogViewer (.mlg, MLVLG v2) data log.</summary>
public sealed class MlgLog
{
    public MlgLog(
        int formatVersion,
        uint timestamp,
        int recordLength,
        IReadOnlyList<MlgField> fields,
        IReadOnlyList<double[]> rows,
        IReadOnlyList<ushort> blockTimestamps,
        IReadOnlyList<MlgMarker> markers)
    {
        FormatVersion = formatVersion;
        Timestamp = timestamp;
        RecordLength = recordLength;
        Fields = fields;
        Rows = rows;
        BlockTimestamps = blockTimestamps;
        Markers = markers;
    }

    public int FormatVersion { get; }
    public uint Timestamp { get; }
    public int RecordLength { get; }
    public IReadOnlyList<MlgField> Fields { get; }

    /// <summary>One array per record; element i is the value of Fields[i] (already scaled).</summary>
    public IReadOnlyList<double[]> Rows { get; }

    /// <summary>The 16-bit timestamp stored in each data block (parallel to Rows).</summary>
    public IReadOnlyList<ushort> BlockTimestamps { get; }

    public IReadOnlyList<MlgMarker> Markers { get; }

    /// <summary>Index of the first field with this name, or -1.</summary>
    public int IndexOf(string name)
    {
        for (int i = 0; i < Fields.Count; i++)
            if (string.Equals(Fields[i].Name, name, StringComparison.Ordinal))
                return i;
        return -1;
    }

    /// <summary>All values of one channel, in row order.</summary>
    public double[] Column(string name)
    {
        int idx = IndexOf(name);
        if (idx < 0) throw new KeyNotFoundException($"No channel named '{name}'.");
        var result = new double[Rows.Count];
        for (int r = 0; r < result.Length; r++)
            result[r] = Rows[r][idx];
        return result;
    }
}
