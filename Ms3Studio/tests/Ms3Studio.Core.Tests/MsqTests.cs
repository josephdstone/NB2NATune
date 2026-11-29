using Ms3Studio.Core.Tune;
using Xunit;

namespace Ms3Studio.Core.Tests;

public class MsqTests
{
    [Fact]
    public void Loads_the_real_tune()
    {
        var doc = MsqDocument.Load(Fixtures.Tune);

        Assert.Equal(MsqSourceEncoding.Utf8, doc.SourceEncoding); // TunerStudio wrote UTF-8 degree signs
        Assert.Equal(2562, doc.Count);
        Assert.Equal(8.0, doc.GetDouble("triggerOffset"));
        Assert.Equal(0.0, doc.GetDouble("crank_timing"));
        Assert.Equal(300.0, doc.GetDouble("crankingRPM"));
        Assert.Equal("\"Use Table\"", doc.GetScalarText("timing_flags"));
    }

    [Fact]
    public void Writes_iso8859_1_with_single_byte_degree_signs()
    {
        var bytes = MsqDocument.Load(Fixtures.Tune).ToBytes();

        // The file as saved is 299,450 bytes; its 46 two-byte UTF-8 degree signs become one byte each.
        Assert.Equal(299404, bytes.Length);
        Assert.Equal(46, bytes.Count(b => b == 0xB0));
        for (int i = 0; i < bytes.Length - 1; i++)
            Assert.False(bytes[i] == 0xC2 && bytes[i + 1] == 0xB0, "UTF-8 degree sign left in output");
    }

    [Fact]
    public void A_latin1_file_loads_as_latin1_and_round_trips_byte_for_byte()
    {
        byte[] original = File.ReadAllBytes(Fixtures.TuneCrank10);
        var doc = MsqDocument.Load(original);

        Assert.Equal(MsqSourceEncoding.Latin1, doc.SourceEncoding);
        Assert.Equal(original, doc.ToBytes());
    }

    [Fact]
    public void Editing_one_value_changes_exactly_that_value()
    {
        // Setting crank_timing to 10.0 must reproduce the file made by hand for the car:
        // identical to the original except for that one value (and the degree-sign encoding).
        var doc = MsqDocument.Load(Fixtures.Tune);
        doc.SetScalarText("crank_timing", "10.0");

        byte[] expected = File.ReadAllBytes(Fixtures.TuneCrank10);
        Assert.Equal(expected, doc.ToBytes());
    }

    [Fact]
    public void SetDouble_keeps_the_files_number_format()
    {
        var doc = MsqDocument.Load(Fixtures.Tune);

        doc.SetDouble("crank_timing", 10.0);
        Assert.Equal("10.0", doc.GetScalarText("crank_timing"));
        Assert.Equal(File.ReadAllBytes(Fixtures.TuneCrank10), doc.ToBytes());

        // crankingRPM declares digits="0" but is stored as "300.0"; the stored style wins.
        doc.SetDouble("crankingRPM", 350);
        Assert.Equal("350.0", doc.GetScalarText("crankingRPM"));
    }

    [Fact]
    public void Reads_the_VE_table_with_the_right_shape_and_values()
    {
        var doc = MsqDocument.Load(Fixtures.Tune);
        var ve = doc.GetArray("veTable1");

        Assert.Equal(16, ve.Rows);
        Assert.Equal(16, ve.Cols);
        Assert.Equal(1, ve.Digits);
        Assert.Equal("%", ve.Units);
        Assert.Equal(44.0, ve.Values[0, 0], 6);
        Assert.Equal(63.6, ve.Values[5, 1], 6);
        Assert.Equal(70.4, ve.Values[6, 2], 6);
        Assert.Equal(104.1, ve.Values[15, 15], 6);
    }

    [Fact]
    public void Reads_the_warmup_curve()
    {
        var wue = MsqDocument.Load(Fixtures.Tune).GetArray("wueBins");

        Assert.Equal(10, wue.Rows);
        Assert.Equal(1, wue.Cols);
        double[] expected = { 172, 168, 162, 155, 148, 130, 111, 108, 102, 100 };
        for (int i = 0; i < expected.Length; i++)
            Assert.Equal(expected[i], wue.Values[i, 0], 6);
    }

    [Fact]
    public void Setting_a_cell_to_its_current_value_changes_nothing()
    {
        var doc = MsqDocument.Load(Fixtures.Tune);
        string before = doc.Text;

        doc.SetCell("veTable1", 5, 1, 63.6);

        Assert.Equal(before, doc.Text);
    }

    [Fact]
    public void Setting_a_cell_changes_one_token_and_nothing_else()
    {
        var doc = MsqDocument.Load(Fixtures.Tune);
        var original = MsqDocument.Load(Fixtures.Tune);

        doc.SetCell("veTable1", 5, 1, 64.0);

        Assert.Equal(64.0, doc.GetCell("veTable1", 5, 1), 6);
        var change = Assert.Single(MsqDocument.Compare(original, doc));
        Assert.Equal("veTable1", change.Name);
        Assert.Equal(original.Text.Length, doc.Text.Length); // "63.6" -> "64.0" is the same width

        // Every other cell is untouched.
        var a = original.GetArray("veTable1").Values;
        var b = doc.GetArray("veTable1").Values;
        for (int r = 0; r < 16; r++)
            for (int c = 0; c < 16; c++)
                if (!(r == 5 && c == 1))
                    Assert.Equal(a[r, c], b[r, c], 9);
    }

    [Fact]
    public void Edits_do_not_disturb_later_entries()
    {
        // A longer replacement shifts everything after it; later constants must still resolve.
        var doc = MsqDocument.Load(Fixtures.Tune);
        double afterBefore = doc.GetDouble("crankingRPM");
        var wue = (double[,])doc.GetArray("wueBins").Values.Clone();
        wue[0, 0] = 1234.5; // wider than the "172.0" it replaces

        doc.SetArray("wueBins", wue);

        Assert.Equal(1234.5, doc.GetArray("wueBins").Values[0, 0], 6);
        Assert.Equal(afterBefore, doc.GetDouble("crankingRPM"));
        Assert.Equal(8.0, doc.GetDouble("triggerOffset"));
        Assert.Equal(63.6, doc.GetCell("veTable1", 5, 1), 6);
    }

    [Fact]
    public void Setting_a_whole_array_only_rewrites_changed_cells()
    {
        var doc = MsqDocument.Load(Fixtures.Tune);
        var values = (double[,])doc.GetArray("wueBins").Values.Clone();
        values[5, 0] = 134; // was 130

        doc.SetArray("wueBins", values);

        // Written in the same style as its neighbours ("134.0"), though the table declares digits="0".
        Assert.Contains("134.0", doc.GetRawBody("wueBins"));
        Assert.Equal(134.0, doc.GetArray("wueBins").Values[5, 0], 6);
        Assert.Equal(100.0, doc.GetArray("wueBins").Values[9, 0], 6);
        var change = Assert.Single(MsqDocument.Compare(MsqDocument.Load(Fixtures.Tune), doc));
        Assert.Equal("wueBins", change.Name);
    }

    [Fact]
    public void Compare_reports_exactly_the_hand_made_change()
    {
        var before = MsqDocument.Load(Fixtures.Tune);
        var after = MsqDocument.Load(Fixtures.TuneCrank10);

        var change = Assert.Single(MsqDocument.Compare(before, after));
        Assert.Equal("crank_timing", change.Name);
        Assert.Equal("0.0", change.Before);
        Assert.Equal("10.0", change.After);
    }

    [Fact]
    public void Compare_treats_43_12_and_43_120_as_the_same_number()
    {
        string Doc(string value) =>
            "<?xml version=\"1.0\" encoding=\"ISO-8859-1\"?>\r\n<msq>\r\n" +
            $"<constant name=\"x\" digits=\"2\">{value}</constant>\r\n</msq>\r\n";

        var a = MsqDocument.Load(System.Text.Encoding.Latin1.GetBytes(Doc("43.12")));
        var b = MsqDocument.Load(System.Text.Encoding.Latin1.GetBytes(Doc("43.120")));

        Assert.Empty(MsqDocument.Compare(a, b));
    }

    [Fact]
    public void Unknown_names_and_bad_edits_are_rejected()
    {
        var doc = MsqDocument.Load(Fixtures.Tune);

        Assert.Throws<KeyNotFoundException>(() => doc.GetDouble("noSuchConstant"));
        Assert.Throws<InvalidOperationException>(() => doc.SetScalarText("veTable1", "1.0"));
        Assert.Throws<ArgumentOutOfRangeException>(() => doc.SetCell("veTable1", 99, 0, 1.0));
        Assert.Throws<ArgumentException>(() => doc.SetArray("veTable1", new double[2, 2]));
    }
}
