using System.Collections.ObjectModel;
using System.Globalization;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using Microsoft.Win32;
using Ms3Studio.Core.Tune;

namespace Ms3Studio.Desktop.ViewModels;

/// <summary>
/// Opens a .msq tune, shows any 2-D table as an editable heat map, and saves the result as a new file.
/// Edits go through <see cref="MsqDocument"/>, so only the cells you change differ from the original.
/// </summary>
public sealed partial class TuneViewModel : ObservableObject
{
    // Which axis arrays belong to which table. Matched by name for now; the firmware INI will replace
    // this with the real definitions. The table caption always shows which arrays were used.
    static readonly Dictionary<string, (string X, string Y)> AxisMap = BuildAxisMap();

    static Dictionary<string, (string X, string Y)> BuildAxisMap()
    {
        var map = new Dictionary<string, (string X, string Y)>();
        for (int i = 1; i <= 4; i++)
        {
            map[$"veTable{i}"] = ($"frpm_table{i}", $"fmap_table{i}");
            map[$"advanceTable{i}"] = ($"srpm_table{i}", $"smap_table{i}");
        }
        for (int i = 1; i <= 2; i++)
            map[$"afrTable{i}"] = ($"arpm_table{i}", $"amap_table{i}");
        return map;
    }

    MsqDocument? _doc;
    MsqDocument? _original;
    string? _path;
    bool _loading;

    public ObservableCollection<string> Tables { get; } = new();
    public ObservableCollection<CellViewModel> Cells { get; } = new();
    public ObservableCollection<string> ColumnLabels { get; } = new();
    public ObservableCollection<string> RowLabels { get; } = new();

    [ObservableProperty]
    private string? _selectedTable;

    [ObservableProperty]
    private int _columnCount = 1;

    [ObservableProperty]
    private string _status = "Open a .msq tune (or drop one on the window) to view and edit its tables.";

    [ObservableProperty]
    private string _axisCaption = "";

    [ObservableProperty]
    private string _changeSummary = "";

    [ObservableProperty]
    [NotifyCanExecuteChangedFor(nameof(SaveAsCommand))]
    private bool _hasTune;

    partial void OnSelectedTableChanged(string? value) => ShowTable(value);

    // ------------------------------------------------------------------ commands

    [RelayCommand]
    void OpenTune()
    {
        var dialog = new OpenFileDialog { Filter = "TunerStudio tune (*.msq)|*.msq|All files (*.*)|*.*" };
        if (dialog.ShowDialog() == true) LoadFile(dialog.FileName);
    }

    [RelayCommand(CanExecute = nameof(HasTune))]
    void SaveAs()
    {
        if (_doc is null || _path is null) return;
        var dialog = new SaveFileDialog
        {
            Filter = "TunerStudio tune (*.msq)|*.msq",
            FileName = Path.GetFileNameWithoutExtension(_path) + "_edited.msq",
            InitialDirectory = Path.GetDirectoryName(_path),
        };
        if (dialog.ShowDialog() != true) return;
        try
        {
            _doc.Save(dialog.FileName);
            Status = $"Saved {dialog.FileName}. Your original file was not touched.";
        }
        catch (Exception ex)
        {
            Status = $"Could not save: {ex.Message}";
        }
    }

    // ------------------------------------------------------------------ loading

    public void LoadFile(string path)
    {
        try
        {
            var doc = MsqDocument.Load(path);
            _doc = doc;
            _original = MsqDocument.Load(path);
            _path = path;

            SelectedTable = null;
            Tables.Clear();
            foreach (var name in doc.Names.Where(IsTable).OrderBy(n => n, StringComparer.OrdinalIgnoreCase))
                Tables.Add(name);

            HasTune = true;
            ChangeSummary = "";
            Status = $"{Path.GetFileName(path)}: {doc.Count} settings, {Tables.Count} tables.";
            SelectedTable = Tables.Contains("veTable1") ? "veTable1" : Tables.FirstOrDefault();
        }
        catch (Exception ex)
        {
            Status = $"Could not open {Path.GetFileName(path)}: {ex.Message}";
        }
    }

    bool IsTable(string name)
    {
        var a = _doc!.GetAttributes(name);
        return a.TryGetValue("rows", out var r) && a.TryGetValue("cols", out var c)
            && int.TryParse(r, out int rows) && int.TryParse(c, out int cols)
            && rows > 1 && cols > 1 && rows * cols <= 1024;
    }

    // ------------------------------------------------------------------ table display

    void ShowTable(string? name)
    {
        Cells.Clear();
        ColumnLabels.Clear();
        RowLabels.Clear();
        AxisCaption = "";
        if (_doc is null || name is null) return;

        try
        {
            var table = _doc.GetArray(name);
            var (xLabels, xName, xUnits) = Axis(name, isX: true, table.Cols);
            var (yLabels, yName, yUnits) = Axis(name, isX: false, table.Rows);

            ColumnCount = table.Cols;
            foreach (var label in xLabels) ColumnLabels.Add(label);
            // Highest load on top, the way tuners read a table.
            for (int r = table.Rows - 1; r >= 0; r--) RowLabels.Add(yLabels[r]);

            _loading = true;
            for (int r = table.Rows - 1; r >= 0; r--)
                for (int c = 0; c < table.Cols; c++)
                    Cells.Add(new CellViewModel(name, r, c, table.Values[r, c], table.Digits, OnCellEdited));
            _loading = false;
            Recolor();

            string unit = string.IsNullOrEmpty(table.Units) ? "" : $" ({table.Units})";
            AxisCaption = xName is not null && yName is not null
                ? $"{name}{unit}.  Columns: {xName} [{xUnits}].  Rows: {yName} [{yUnits}], highest at the top.  (Axes matched by name until the firmware INI is loaded.)"
                : $"{name}{unit}.  Axis values unknown without the firmware INI, so cells are numbered from 1.";
        }
        catch (Exception ex)
        {
            _loading = false;
            Status = $"Can't display {name}: {ex.Message}";
        }
    }

    (string[] Labels, string? Name, string? Units) Axis(string table, bool isX, int count)
    {
        if (AxisMap.TryGetValue(table, out var axes))
        {
            string axisName = isX ? axes.X : axes.Y;
            if (_doc!.Contains(axisName))
            {
                var axis = _doc.GetArray(axisName);
                var values = new List<double>();
                foreach (double v in axis.Values) values.Add(v);
                if (values.Count == count)
                {
                    var labels = values.Select(v => v.ToString("0.#", CultureInfo.InvariantCulture)).ToArray();
                    return (labels, axisName, axis.Units ?? "");
                }
            }
        }
        return (Enumerable.Range(1, count).Select(i => i.ToString(CultureInfo.InvariantCulture)).ToArray(), null, null);
    }

    void Recolor()
    {
        if (Cells.Count == 0) return;
        double min = Cells.Min(c => c.Value);
        double max = Cells.Max(c => c.Value);
        double span = max - min;
        foreach (var cell in Cells)
            cell.SetHeat(span > 0 ? (cell.Value - min) / span : 0.5);
    }

    void OnCellEdited(CellViewModel cell)
    {
        if (_loading || _doc is null) return;
        _doc.SetCell(cell.Table, cell.DataRow, cell.DataCol, cell.Value);
        Recolor();
        int changed = MsqDocument.Compare(_original!, _doc).Count;
        ChangeSummary = changed == 0
            ? "No changes from the file you opened."
            : $"{changed} setting{(changed == 1 ? "" : "s")} changed from the file you opened. Use Save As to keep them.";
    }
}
