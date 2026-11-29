using System.IO;
using System.Windows;
using System.Windows.Controls;
using Ms3Studio.Desktop.ViewModels;

namespace Ms3Studio.Desktop;

public partial class MainWindow : Window
{
    readonly MainViewModel _vm = new();

    public MainWindow()
    {
        InitializeComponent();
        DataContext = _vm;

        _vm.Log.PlotInvalidated += RedrawLogPlot;

        AllowDrop = true;
        Drop += OnFileDrop;
        Closing += (_, _) => _vm.Connect.Shutdown();
    }

    // Drop a .msq on the window to open it in Tune, or a .mlg to plot it in Log.
    void OnFileDrop(object sender, DragEventArgs e)
    {
        if (e.Data.GetData(DataFormats.FileDrop) is not string[] files) return;
        foreach (string file in files)
        {
            string extension = Path.GetExtension(file).ToLowerInvariant();
            if (extension == ".msq")
            {
                _vm.Tune.LoadFile(file);
                Tabs.SelectedItem = TuneTab;
            }
            else if (extension == ".mlg")
            {
                _vm.Log.LoadFile(file);
                Tabs.SelectedItem = LogTab;
            }
        }
    }

    void RedrawLogPlot()
    {
        var plot = LogPlot.Plot;
        plot.Clear();
        foreach (var series in _vm.Log.Series)
        {
            var line = plot.Add.ScatterLine(series.X, series.Y);
            line.LegendText = series.Label;
        }
        if (_vm.Log.Series.Count > 0) plot.ShowLegend();
        else plot.HideLegend();
        plot.XLabel("Time (s)");
        plot.YLabel(_vm.Log.Normalize ? "Each channel scaled 0 (its minimum) to 1 (its maximum)" : "Value");
        plot.Axes.AutoScale();
        LogPlot.Refresh();
    }

    void ConnectOutput_TextChanged(object sender, TextChangedEventArgs e) => ConnectOutput.ScrollToEnd();
}
