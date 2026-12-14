# Ms3Studio

A Windows replacement for TunerStudio, for the owner's MS3 (firmware 1.6.1, signature "MS3 Format 0592.13P"). C# on .NET 8.
The core library is in `src/Ms3Studio.Core` and the WPF app is in `src/Ms3Studio.Desktop`. Tests are in `tests/Ms3Studio.Core.Tests`.

## Status

**It has never been compiled.** It was written without a .NET SDK. Expect some compile errors, most likely in the WPF/XAML and ScottPlot calls.
The golden test values were computed in Python from the owner's real files (`tools/golden_*.py`).

## First steps

1. `dotnet test tests/Ms3Studio.Core.Tests`. Fix compile errors until the tests pass.
2. `dotnet run --project src/Ms3Studio.Desktop`.
3. On the Connect tab, use **Ask for signature** with TunerStudio closed, and record what the ECU answers.
4. Stage 2 (live, read-only): build the protocol layer from the firmware INI. It lives in the TunerStudio project at `projectCfg\mainController.ini`.

## Rules

- Read-only first.
- Verify the ECU signature against the INI before touching any table.
- Diff and back up before any write.
- Writing stays off until the owner turns it on.
- Tune files are always saved as new files, written in ISO-8859-1.
