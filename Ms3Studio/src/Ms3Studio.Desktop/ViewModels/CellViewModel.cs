using System.Globalization;
using System.Windows.Media;
using CommunityToolkit.Mvvm.ComponentModel;

namespace Ms3Studio.Desktop.ViewModels;

/// <summary>One editable cell of a tune table, coloured like a heat map.</summary>
public sealed partial class CellViewModel : ObservableObject
{
    readonly Action<CellViewModel> _edited;

    public CellViewModel(string table, int dataRow, int dataCol, double value, int digits, Action<CellViewModel> edited)
    {
        Table = table;
        DataRow = dataRow;
        DataCol = dataCol;
        Value = value;
        _edited = edited;
        _text = value.ToString("F" + Math.Max(0, digits), CultureInfo.InvariantCulture);
    }

    public string Table { get; }

    /// <summary>Row index in the tune file (row 0 = lowest load). The screen shows the highest load on top.</summary>
    public int DataRow { get; }

    public int DataCol { get; }

    public double Value { get; private set; }

    [ObservableProperty]
    private string _text;

    [ObservableProperty]
    private Brush _background = Brushes.White;

    partial void OnTextChanged(string value)
    {
        if (double.TryParse(value, NumberStyles.Float, CultureInfo.InvariantCulture, out double v)
            && double.IsFinite(v)
            && Math.Abs(v - Value) > 1e-9)
        {
            Value = v;
            _edited(this);
        }
    }

    // Green (low) -> yellow -> red (high), the usual spreadsheet colour scale.
    static readonly (double T, byte R, byte G, byte B)[] Stops =
    {
        (0.0, 99, 190, 123),
        (0.5, 255, 235, 132),
        (1.0, 248, 105, 107),
    };

    public void SetHeat(double t)
    {
        t = Math.Clamp(t, 0.0, 1.0);
        var (a, b) = t <= 0.5 ? (Stops[0], Stops[1]) : (Stops[1], Stops[2]);
        double u = (t - a.T) / (b.T - a.T);
        byte Mix(byte x, byte y) => (byte)Math.Round(x + (y - x) * u);
        var brush = new SolidColorBrush(Color.FromRgb(Mix(a.R, b.R), Mix(a.G, b.G), Mix(a.B, b.B)));
        brush.Freeze();
        Background = brush;
    }
}
