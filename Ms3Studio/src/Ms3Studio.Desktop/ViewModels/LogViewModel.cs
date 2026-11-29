using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Windows.Data;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using Microsoft.Win32;
using Ms3Studio.Core.Logs;

namespace Ms3Studio.Desktop.ViewModels;

/// <summary>One logged channel in the picker list.</summary>
public sealed partial class ChannelItem : ObservableObject
{
    readonly Action _changed;

    public ChannelItem(string name, string units, Action changed)
    {
        Name = name;
        Display = string.IsNullOrEmpty(units) ? name : $"{name} ({units})";
        _changed = changed;
    }

    public string Name { get; }
    public string Display { get; }

    [ObservableProperty]
    private bool _isSelected;

    partial void OnIsSelectedChanged(bool value) => _changed();
}

/// <summary>A line ready to draw.</summary>
public sealed record PlotSeries(string Label, double[] X, double[] Y);

/// <summary>Opens a .mlg data log and lets you overlay any channels.</summary>
public sealed partial class LogViewModel : ObservableObject
{
    readonly ObservableCollection<ChannelItem> _channels = new();
    MlgLog? _log;
    bool _suspend;

    public LogViewModel()
    {
        ChannelsView = CollectionViewSource.GetDefaultView(_channels);
        ChannelsView.Filter = item =>
            item is ChannelItem channel
            && (FilterText.Length == 0 || channel.Name.Contains(FilterText, StringComparison.OrdinalIgnoreCase));
    }

    public ICollectionView ChannelsView { get; }

    /// <summary>What the plot should draw. The window redraws when <see cref="PlotInvalidated"/> fires.</summary>
    public IReadOnlyList<PlotSeries> Series { get; private set; } = Array.Empty<PlotSeries>();

    public event Action? PlotInvalidated;

    [ObservableProperty]
    private string _status = "Open a .mlg log (or drop one on the window) to plot it.";

    [ObservableProperty]
    private string _filterText = "";

    [ObservableProperty]
    private bool _normalize = true;

    partial void OnFilterTextChanged(string value) => ChannelsView.Refresh();

    partial void OnNormalizeChanged(bool value) => Rebuild();

    [RelayCommand]
    void OpenLog()
    {
        var dialog = new OpenFileDialog { Filter = "TunerStudio logs (*.mlg)|*.mlg|All files (*.*)|*.*" };
        if (dialog.ShowDialog() == true) LoadFile(dialog.FileName);
    }

    public void LoadFile(string path)
    {
        try
        {
            var log = MlgReader.Load(path);
            _log = log;

            _suspend = true;
            _channels.Clear();
            foreach (var field in log.Fields)
            {
                if (field.Name.Length == 0) continue; // unnamed padding channels
                _channels.Add(new ChannelItem(field.Name, field.Units, Rebuild));
            }
            foreach (string preset in new[] { "RPM", "AFR", "MAP" })
            {
                var match = _channels.FirstOrDefault(ch => ch.Name == preset);
                if (match is not null) match.IsSelected = true;
            }
            _suspend = false;

            double seconds = log.Rows.Count > 0 && log.IndexOf("Time") >= 0
                ? log.Rows[log.Rows.Count - 1][log.IndexOf("Time")]
                : 0;
            Status = $"{Path.GetFileName(path)}: {log.Rows.Count} records, {_channels.Count} channels, {seconds:0.#} s.";
            Rebuild();
        }
        catch (Exception ex)
        {
            _suspend = false;
            Status = $"Could not open {Path.GetFileName(path)}: {ex.Message}";
        }
    }

    void Rebuild()
    {
        if (_suspend) return;

        var list = new List<PlotSeries>();
        if (_log is not null && _log.Rows.Count > 0)
        {
            double[] x = _log.IndexOf("Time") >= 0
                ? _log.Column("Time")
                : Enumerable.Range(0, _log.Rows.Count).Select(i => (double)i).ToArray();

            foreach (var channel in _channels.Where(ch => ch.IsSelected))
            {
                double[] y = _log.Column(channel.Name);
                string label = channel.Display;
                if (Normalize)
                {
                    double min = y.Min();
                    double max = y.Max();
                    double span = max - min;
                    label = $"{channel.Display}  [{min:0.##} to {max:0.##}]";
                    y = y.Select(v => span > 0 ? (v - min) / span : 0.0).ToArray();
                }
                list.Add(new PlotSeries(label, x, y));
            }
        }

        Series = list;
        PlotInvalidated?.Invoke();
    }
}
