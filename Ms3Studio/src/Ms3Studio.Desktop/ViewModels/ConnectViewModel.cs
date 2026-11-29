using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using Ms3Studio.Core.Protocol;
using Ms3Studio.Core.Transport;

namespace Ms3Studio.Desktop.ViewModels;

/// <summary>
/// A port test. It opens the COM port and asks the ECU for its signature ('Q'), which is a read-only
/// query, then shows exactly what came back. That tells us which framing your firmware answers to
/// before the real protocol layer (built from the firmware INI) exists.
/// </summary>
public sealed partial class ConnectViewModel : ObservableObject
{
    SerialTransport? _transport;

    public ConnectViewModel()
    {
        Output = "Port test (read-only). Only the signature query 'Q' is sent; nothing is written to the ECU.\r\n"
               + "Close TunerStudio first: only one program can use a COM port at a time.\r\n";
        RefreshPorts();
    }

    public ObservableCollection<string> Ports { get; } = new();

    [ObservableProperty]
    private string? _selectedPort;

    [ObservableProperty]
    private string _baudText = "115200";

    [ObservableProperty]
    private string _output = "";

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(IsClosed))]
    [NotifyPropertyChangedFor(nameof(OpenButtonText))]
    [NotifyCanExecuteChangedFor(nameof(ProbeCommand))]
    private bool _isOpen;

    public bool IsClosed => !IsOpen;

    public string OpenButtonText => IsOpen ? "Close port" : "Open port";

    // ------------------------------------------------------------------ commands

    [RelayCommand]
    void RefreshPorts()
    {
        string? keep = SelectedPort;
        Ports.Clear();
        foreach (string p in SerialTransport.ListPorts()) Ports.Add(p);
        SelectedPort = keep is not null && Ports.Contains(keep) ? keep : Ports.FirstOrDefault();
        Append(Ports.Count == 0
            ? "No COM ports found. Plug in the ECU's USB cable, then press Refresh."
            : $"COM ports: {string.Join(", ", Ports)}");
    }

    [RelayCommand]
    async Task ToggleOpenAsync()
    {
        if (IsOpen)
        {
            Shutdown();
            Append("Port closed.");
            return;
        }
        if (string.IsNullOrWhiteSpace(SelectedPort))
        {
            Append("Pick a COM port first.");
            return;
        }
        if (!int.TryParse(BaudText, out int baud) || baud < 300)
        {
            Append("Baud rate must be a number such as 115200.");
            return;
        }

        try
        {
            var transport = new SerialTransport(SelectedPort, baud);
            await transport.OpenAsync();
            _transport = transport;
            IsOpen = true;
            Append($"Opened {transport.Name}.");
        }
        catch (Exception ex)
        {
            Append($"Could not open {SelectedPort}: {ex.Message}  (Is TunerStudio still running?)");
        }
    }

    bool CanProbe() => IsOpen;

    [RelayCommand(CanExecute = nameof(CanProbe))]
    async Task ProbeAsync()
    {
        var transport = _transport;
        if (transport is null) return;

        try
        {
            // The CRC-framed form first: if the ECU wanted a framed command and we sent a bare 'Q'
            // first, its parser could sit waiting for more bytes and swallow the second attempt.
            await SendAndShowAsync(transport, "'Q' in a CRC envelope", MsEnvelope.Encode(new byte[] { (byte)'Q' }));
            await Task.Delay(500);
            await SendAndShowAsync(transport, "bare 'Q'", new byte[] { (byte)'Q' });
        }
        catch (Exception ex)
        {
            Append($"Probe failed: {ex.Message}");
        }
    }

    public void Shutdown()
    {
        var transport = _transport;
        _transport = null;
        if (transport is not null) _ = transport.CloseAsync();
        IsOpen = false;
    }

    // ------------------------------------------------------------------ helpers

    async Task SendAndShowAsync(SerialTransport transport, string label, byte[] bytes)
    {
        var buffer = new byte[4096];

        // Throw away anything already waiting so the reply we show belongs to this command.
        for (int i = 0; i < 20 && await transport.ReadAsync(buffer, TimeSpan.FromMilliseconds(30)) > 0; i++) { }

        Append($"> {label}: {Hex(bytes)}");
        await transport.WriteAsync(bytes);

        var received = new List<byte>();
        var deadline = DateTime.UtcNow.AddMilliseconds(1500);
        while (DateTime.UtcNow < deadline)
        {
            int n = await transport.ReadAsync(buffer, TimeSpan.FromMilliseconds(150));
            if (n == 0)
            {
                if (received.Count > 0) break; // the reply has finished
                continue;
            }
            for (int i = 0; i < n; i++) received.Add(buffer[i]);
        }

        if (received.Count == 0)
        {
            Append("< no reply");
            return;
        }

        byte[] reply = received.ToArray();
        Append($"< {reply.Length} bytes: {Hex(reply)}");
        Append($"  as text: {Ascii(reply)}");
        if (MsEnvelope.TryDecode(reply, out byte[] payload, out _) == EnvelopeStatus.Ok)
            Append($"  valid CRC envelope; payload ({payload.Length} bytes) as text: {Ascii(payload)}");
    }

    static string Hex(byte[] bytes) => BitConverter.ToString(bytes).Replace('-', ' ');

    static string Ascii(IEnumerable<byte> bytes) =>
        new string(bytes.Select(b => b >= 32 && b < 127 ? (char)b : '.').ToArray());

    void Append(string line)
    {
        string text = Output + line + "\r\n";
        Output = text.Length > 20000 ? text[^10000..] : text;
    }
}
