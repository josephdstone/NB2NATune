using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

namespace Ms3Studio.Core.Tune;

/// <summary>Which text encoding the .msq bytes were actually in when loaded.</summary>
public enum MsqSourceEncoding
{
    /// <summary>Valid UTF-8 (TunerStudio often writes this even though the XML header says ISO-8859-1).</summary>
    Utf8,
    /// <summary>Single-byte ISO-8859-1.</summary>
    Latin1,
}

/// <summary>A numeric array (a table or a curve) read from a tune.</summary>
public sealed record MsqArray(string Name, int Rows, int Cols, int Digits, double[,] Values, string? Units);

/// <summary>
/// Lossless reader/editor for TunerStudio .msq tune files.
///
/// The file is kept as text and edited in place, so everything you do not touch (whitespace,
/// ordering, line endings) is preserved exactly. Edits replace only the characters of the
/// value being changed.
///
/// Encoding: the file declares ISO-8859-1, but TunerStudio can write the degree sign as UTF-8.
/// Loading accepts either. <see cref="ToBytes"/> always writes ISO-8859-1 (degree sign = 0xB0),
/// which matches the declared encoding and avoids "MSQ Units Mismatch" warnings on load.
/// </summary>
public sealed class MsqDocument
{
    static readonly Regex ElementRx = new(
        @"<(?<tag>constant|pcVariable)(?<attrs>(?:\s+[\w:\-]+=""[^""]*"")*)\s*>(?<body>.*?)</\k<tag>>",
        RegexOptions.Singleline | RegexOptions.CultureInvariant);

    static readonly Regex AttrRx = new(
        @"(?<k>[\w:\-]+)=""(?<v>[^""]*)""",
        RegexOptions.CultureInvariant);

    static readonly Regex TokenRx = new(@"\S+", RegexOptions.CultureInvariant);

    sealed class Entry
    {
        public required string Tag { get; init; }
        public required string Name { get; init; }
        public required Dictionary<string, string> Attrs { get; init; }
        public int BodyStart;
        public int BodyLength;
    }

    string _text;
    readonly List<Entry> _entries = new();
    readonly Dictionary<string, Entry> _byName = new(StringComparer.Ordinal);

    MsqDocument(string text, MsqSourceEncoding encoding)
    {
        _text = text;
        SourceEncoding = encoding;
        Index();
    }

    public MsqSourceEncoding SourceEncoding { get; }

    /// <summary>The full document text.</summary>
    public string Text => _text;

    /// <summary>Names of every constant / pcVariable in file order.</summary>
    public IEnumerable<string> Names => _entries.Select(e => e.Name);

    public int Count => _entries.Count;

    // ------------------------------------------------------------------ load / save

    public static MsqDocument Load(string path) => Load(File.ReadAllBytes(path));

    public static MsqDocument Load(byte[] bytes)
    {
        try
        {
            string text = new UTF8Encoding(false, true).GetString(bytes);
            return new MsqDocument(text, MsqSourceEncoding.Utf8);
        }
        catch (DecoderFallbackException)
        {
            return new MsqDocument(Encoding.Latin1.GetString(bytes), MsqSourceEncoding.Latin1);
        }
    }

    /// <summary>Serialise as ISO-8859-1 (the encoding the file declares).</summary>
    public byte[] ToBytes()
    {
        foreach (char c in _text)
        {
            if (c > 0xFF)
                throw new InvalidOperationException(
                    $"Character U+{(int)c:X4} cannot be written as ISO-8859-1.");
        }
        return Encoding.Latin1.GetBytes(_text);
    }

    public void Save(string path) => File.WriteAllBytes(path, ToBytes());

    // ------------------------------------------------------------------ lookup

    public bool Contains(string name) => _byName.ContainsKey(name);

    public IReadOnlyDictionary<string, string> GetAttributes(string name) => Require(name).Attrs;

    /// <summary>The raw text between the tags, exactly as stored.</summary>
    public string GetRawBody(string name)
    {
        var e = Require(name);
        return _text.Substring(e.BodyStart, e.BodyLength);
    }

    // ------------------------------------------------------------------ scalars

    /// <summary>A scalar's text, trimmed (enum values keep their quotes, e.g. "Use Table").</summary>
    public string GetScalarText(string name) => GetRawBody(name).Trim();

    public double GetDouble(string name)
    {
        string t = GetScalarText(name);
        if (!double.TryParse(t, NumberStyles.Float, CultureInfo.InvariantCulture, out double v))
            throw new FormatException($"'{name}' is not numeric: {t}");
        return v;
    }

    /// <summary>Replace a scalar's text verbatim (include the quotes for enum values).</summary>
    public void SetScalarText(string name, string text)
    {
        var e = Require(name);
        if (e.Attrs.ContainsKey("rows") || e.Attrs.ContainsKey("cols"))
            throw new InvalidOperationException($"'{name}' is an array; use SetArray or SetCell.");
        ReplaceBody(e, text);
    }

    public void SetDouble(string name, double value)
    {
        var e = Require(name);
        string old = _text.Substring(e.BodyStart, e.BodyLength).Trim();
        SetScalarText(name, Format(value, DigitsFor(e, old)));
    }

    // ------------------------------------------------------------------ arrays

    public MsqArray GetArray(string name)
    {
        var e = Require(name);
        (int rows, int cols) = Dimensions(e);
        var tokens = Tokens(e);
        if (tokens.Count != rows * cols)
            throw new InvalidDataException(
                $"'{name}' declares {rows}x{cols} but has {tokens.Count} values.");

        var values = new double[rows, cols];
        for (int i = 0; i < tokens.Count; i++)
        {
            if (!double.TryParse(tokens[i].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out double v))
                throw new FormatException($"'{name}' value #{i} is not numeric: {tokens[i].Value}");
            values[i / cols, i % cols] = v;
        }

        int digits = e.Attrs.TryGetValue("digits", out var d) && int.TryParse(d, out int dd) ? dd : 0;
        e.Attrs.TryGetValue("units", out var units);
        return new MsqArray(name, rows, cols, digits, values, units);
    }

    public double GetCell(string name, int row, int col)
    {
        var a = GetArray(name);
        return a.Values[row, col];
    }

    /// <summary>Change one cell. Cells whose value is unchanged keep their original text.</summary>
    public void SetCell(string name, int row, int col, double value)
    {
        var e = Require(name);
        (int rows, int cols) = Dimensions(e);
        if (row < 0 || row >= rows || col < 0 || col >= cols)
            throw new ArgumentOutOfRangeException(nameof(row), $"'{name}' is {rows}x{cols}.");
        int target = row * cols + col;
        ReplaceTokens(e, (i, old) => i == target ? FormatIfChanged(e, old, value) : null);
    }

    /// <summary>Replace a whole array. Only cells that actually changed are rewritten.</summary>
    public void SetArray(string name, double[,] values)
    {
        var e = Require(name);
        (int rows, int cols) = Dimensions(e);
        if (values.GetLength(0) != rows || values.GetLength(1) != cols)
            throw new ArgumentException($"'{name}' is {rows}x{cols}; got {values.GetLength(0)}x{values.GetLength(1)}.");
        ReplaceTokens(e, (i, old) => FormatIfChanged(e, old, values[i / cols, i % cols]));
    }

    // ------------------------------------------------------------------ internals

    Entry Require(string name)
    {
        if (!_byName.TryGetValue(name, out var e))
            throw new KeyNotFoundException($"No constant named '{name}'.");
        return e;
    }

    static (int rows, int cols) Dimensions(Entry e)
    {
        int rows = e.Attrs.TryGetValue("rows", out var r) ? int.Parse(r, CultureInfo.InvariantCulture) : 1;
        int cols = e.Attrs.TryGetValue("cols", out var c) ? int.Parse(c, CultureInfo.InvariantCulture) : 1;
        return (rows, cols);
    }

    List<Match> Tokens(Entry e)
    {
        string body = _text.Substring(e.BodyStart, e.BodyLength);
        return TokenRx.Matches(body).Cast<Match>().ToList();
    }

    static string Format(double v, int digits) =>
        v.ToString("F" + Math.Max(0, digits), CultureInfo.InvariantCulture);

    static int DecimalsOf(string token)
    {
        int dot = token.IndexOf('.');
        return dot < 0 ? 0 : token.Length - dot - 1;
    }

    // Use the larger of the declared 'digits' and the decimals the cell already has, so a new value
    // never loses precision and still matches its neighbours (wueBins declares digits="0" but is
    // stored as "172.0", so an edited cell is written "134.0", not "134").
    static int DigitsFor(Entry e, string existingToken)
    {
        int declared = e.Attrs.TryGetValue("digits", out var d) && int.TryParse(d, out int dd) ? dd : 0;
        return Math.Max(declared, DecimalsOf(existingToken));
    }

    /// <summary>Returns the new token text, or null when the value is unchanged.</summary>
    static string? FormatIfChanged(Entry e, string oldToken, double value)
    {
        if (double.TryParse(oldToken, NumberStyles.Float, CultureInfo.InvariantCulture, out double cur)
            && Math.Abs(cur - value) < 1e-9)
            return null;
        return Format(value, DigitsFor(e, oldToken));
    }

    void ReplaceTokens(Entry e, Func<int, string, string?> replacement)
    {
        string body = _text.Substring(e.BodyStart, e.BodyLength);
        var sb = new StringBuilder(body.Length + 16);
        int last = 0, index = 0;
        foreach (Match m in TokenRx.Matches(body))
        {
            sb.Append(body, last, m.Index - last);
            string? repl = replacement(index, m.Value);
            sb.Append(repl ?? m.Value);
            last = m.Index + m.Length;
            index++;
        }
        sb.Append(body, last, body.Length - last);
        string newBody = sb.ToString();
        if (newBody != body) ReplaceBody(e, newBody);
    }

    void ReplaceBody(Entry e, string newBody)
    {
        _text = string.Concat(
            _text.AsSpan(0, e.BodyStart),
            newBody.AsSpan(),
            _text.AsSpan(e.BodyStart + e.BodyLength));
        int delta = newBody.Length - e.BodyLength;
        int oldStart = e.BodyStart;
        e.BodyLength = newBody.Length;
        if (delta != 0)
        {
            foreach (var x in _entries)
                if (x.BodyStart > oldStart) x.BodyStart += delta;
        }
    }

    void Index()
    {
        _entries.Clear();
        _byName.Clear();
        foreach (Match m in ElementRx.Matches(_text))
        {
            var attrs = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (Match a in AttrRx.Matches(m.Groups["attrs"].Value))
                attrs[a.Groups["k"].Value] = a.Groups["v"].Value;
            if (!attrs.TryGetValue("name", out var name)) continue;

            var body = m.Groups["body"];
            var entry = new Entry
            {
                Tag = m.Groups["tag"].Value,
                Name = name,
                Attrs = attrs,
                BodyStart = body.Index,
                BodyLength = body.Length,
            };
            _entries.Add(entry);
            _byName[name] = entry; // names are unique in real files
        }
    }

    // ------------------------------------------------------------------ comparing

    /// <summary>Every constant whose value differs between two tunes (for a "review changes" screen).</summary>
    public static IReadOnlyList<MsqChange> Compare(MsqDocument before, MsqDocument after)
    {
        var changes = new List<MsqChange>();
        foreach (var name in before.Names)
        {
            if (!after.Contains(name))
            {
                changes.Add(new MsqChange(name, before.GetRawBody(name).Trim(), "(missing)"));
                continue;
            }
            string a = Normalise(before.GetRawBody(name));
            string b = Normalise(after.GetRawBody(name));
            if (a != b)
                changes.Add(new MsqChange(name, before.GetRawBody(name).Trim(), after.GetRawBody(name).Trim()));
        }
        foreach (var name in after.Names)
            if (!before.Contains(name))
                changes.Add(new MsqChange(name, "(missing)", after.GetRawBody(name).Trim()));
        return changes;
    }

    // Numbers are compared by value so "43.12" and "43.120" are the same; text is compared as-is.
    static string Normalise(string body)
    {
        var parts = body.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries);
        var sb = new StringBuilder();
        foreach (var p in parts)
        {
            if (double.TryParse(p, NumberStyles.Float, CultureInfo.InvariantCulture, out double v))
                sb.Append(v.ToString("R", CultureInfo.InvariantCulture));
            else
                sb.Append(p);
            sb.Append(' ');
        }
        return sb.ToString();
    }
}

/// <summary>One changed constant between two tunes.</summary>
public sealed record MsqChange(string Name, string Before, string After);
