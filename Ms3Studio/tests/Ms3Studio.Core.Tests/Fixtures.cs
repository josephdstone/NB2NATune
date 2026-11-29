namespace Ms3Studio.Core.Tests;

static class Fixtures
{
    public static string Path(string file) =>
        System.IO.Path.Combine(AppContext.BaseDirectory, "TestData", file);

    // Your tune as TunerStudio saved it (UTF-8 degree signs, triggerOffset 8.0, crank_timing 0.0).
    public static string Tune => Path("CurrentTune.msq");

    // The same tune with only crank_timing changed to 10.0, written as ISO-8859-1.
    public static string TuneCrank10 => Path("CurrentTune_crank10.msq");

    // A real log (2026-11-24 20:13, 1639 records).
    public static string Log => Path("log_2026-11-24_20.13.04.mlg");
}
