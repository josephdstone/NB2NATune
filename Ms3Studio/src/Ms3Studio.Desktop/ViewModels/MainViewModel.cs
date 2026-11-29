namespace Ms3Studio.Desktop.ViewModels;

public sealed class MainViewModel
{
    public ConnectViewModel Connect { get; } = new();
    public TuneViewModel Tune { get; } = new();
    public LogViewModel Log { get; } = new();
}
