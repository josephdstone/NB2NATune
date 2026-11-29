# Ms3Studio

A Windows replacement for TunerStudio, for a MegaSquirt MS3 (firmware 1.6.1, AMP EFI). C# on .NET 8, WPF desktop app.

Status: **early foundation.** It opens your real tune and log files and can test the COM port. It does not
talk the full ECU protocol yet (see [Roadmap](#roadmap)).

## Read this first: it has not been compiled

The environment this was written in had no .NET SDK, no Windows, and no network. **Nothing here has been
compiled, and no test or window has been run.** What *has* been checked:

- Every expected value in the tests was computed independently in Python from your real files
  (`tools/golden_msq.py`, `tools/golden_mlg.py`; `tools/parse.py` is the log-format reference).
- The CRC-32 and envelope logic were transliterated to Python and matched `zlib`.
- XAML files parse as well-formed XML and brackets balance in every `.cs` file.
- Package versions were looked up on nuget.org (CommunityToolkit.Mvvm 8.4.0, ScottPlot.WPF 5.0.56,
  System.IO.Ports 8.0.0).

Expect a few compile errors on the first build, most likely in the WPF project. The app project has the
most unverified code (XAML bindings and the ScottPlot calls). Send me the error list and I will fix them.

## Why WPF

Windows only means the UI can use the best native stack: COM ports just work (`System.IO.Ports`), a live
gauge page and a 16x16 table are cheap to draw, and there is no cross-platform layer to fight. The logic lives
in `Ms3Studio.Core`, which has no UI code, so the screens can be replaced later without touching it.

## Layout

```
Ms3Studio.sln
src/Ms3Studio.Core/          .NET 8 class library, no UI
  Tune/MsqDocument.cs        lossless .msq reader/editor (changes only the characters you edit)
  Logs/MlgReader.cs          .mlg (MLVLG v2) log reader
  Protocol/Crc32.cs          CRC-32
  Protocol/MsEnvelope.cs     [u16 length][payload][CRC-32] framing used on the MS3 serial link
  Transport/                 IEcuTransport, SerialTransport (COM port), TcpTransport
src/Ms3Studio.Desktop/       WPF app (net8.0-windows), MVVM with CommunityToolkit.Mvvm, ScottPlot for charts
tests/Ms3Studio.Core.Tests/  xUnit tests; your real tune and log are the fixtures
tools/                       Python scripts that reproduce the golden test values
```

## Build and run

Needs Windows 10/11 and the .NET 8 SDK (or Visual Studio 2022 17.8+ with the ".NET desktop development"
workload). The first build downloads NuGet packages, so it needs internet access.

```
dotnet test tests/Ms3Studio.Core.Tests
dotnet run --project src/Ms3Studio.Desktop
```

Run the tests first. They are the quickest way to find out whether the core compiled and behaves.

## What the app does today

- **Connect:** lists COM ports, opens one, and sends the signature query `Q`, first inside a CRC envelope and
  then bare, and shows exactly what came back (hex, text, and whether the CRC checks out). Read-only. This
  tells us which framing your firmware answers before the real protocol layer exists. **Close TunerStudio
  first**, since only one program can own a COM port.
- **Tune:** open a `.msq` (or drop one on the window), pick any 2-D table, see it as a heat map, edit cells,
  and **Save as** a new file. Your original is never overwritten. The file is written as ISO-8859-1 so
  TunerStudio does not show "MSQ Units Mismatch". Axis labels are matched by name for the VE, spark-advance
  and AFR tables; the caption under the table says which arrays were used. Other tables show cell numbers
  until the INI is loaded.
- **Log:** open a `.mlg` (or drop one on the window), tick the channels you want, and overlay them. Channels
  are normalised to 0-1 by default so RPM and AFR can share one chart.

## Roadmap

1. **Now:** file formats, framing, serial transport, the three screens above.
2. **Live connection (read-only):** parse the firmware INI, connect, verify the ECU signature against it, show
   live gauges. Needs `mainController.ini` (below).
3. **Editor against the ECU:** tables and settings read from and written to the ECU, with a diff view and an
   automatic backup first. Writing is off until you turn it on.
4. **Logging and analysis:** record `.mlg`, replay, VE analysis suggestions.

## What I need from you for the live connection

The firmware's INI file defines every command, memory page, offset and channel for your exact firmware. The
protocol layer is built from it rather than guessed. TunerStudio keeps a copy in your project:

```
Documents\TunerStudioProjects\<your project>\projectCfg\mainController.ini
```

Also useful: paste what the **Ask for signature** button prints. It shows which framing the ECU answers.

## Safety rules the design follows

- Read-only until you turn writing on.
- On connect, compare the ECU's signature to the INI's. A mismatch means no table access.
- Every write is preceded by a diff of what will change and a saved backup of what is on the ECU now.
- Tune files are edited in place and always saved as a new file.
- No burning to the ECU while the engine is running unless you explicitly confirm.

## Known limits

- `.msq` parsing is a regex over `<constant>` and `<pcVariable>` elements. Self-closing elements are not
  matched; your files have none.
- Cell edits are not range-checked yet; the INI will supply each setting's limits.
- `.mlg` reading supports the field types TunerStudio writes (U08/S08/U16/S16/U32/S32/S64/F32 and the
  bit-field types); anything else throws.
- The UI uses the stock WPF look. Styling comes after the behaviour is right.
