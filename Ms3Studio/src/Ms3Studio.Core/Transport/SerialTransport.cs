using System.IO.Ports;
using System.Text.RegularExpressions;

namespace Ms3Studio.Core.Transport;

/// <summary>Talks to the ECU over a COM port (the MS3's USB cable shows up as one).</summary>
public sealed class SerialTransport : IEcuTransport
{
    readonly string _portName;
    readonly int _baudRate;
    SerialPort? _port;

    public SerialTransport(string portName, int baudRate = 115200)
    {
        _portName = portName;
        _baudRate = baudRate;
    }

    public string Name => $"{_portName} @ {_baudRate}";

    public bool IsOpen => _port?.IsOpen == true;

    /// <summary>COM ports present right now, in natural order (COM2 before COM10).</summary>
    public static string[] ListPorts() => SortPortNames(SerialPort.GetPortNames());

    public static string[] SortPortNames(IEnumerable<string> names) =>
        names.OrderBy(PortNumber).ThenBy(n => n, StringComparer.OrdinalIgnoreCase).ToArray();

    static int PortNumber(string name)
    {
        var m = Regex.Match(name, @"\d+$");
        return m.Success && int.TryParse(m.Value, out int n) ? n : int.MaxValue;
    }

    public async Task OpenAsync(CancellationToken cancellationToken = default)
    {
        await CloseAsync().ConfigureAwait(false);
        var port = new SerialPort(_portName, _baudRate, Parity.None, 8, StopBits.One)
        {
            ReadBufferSize = 16384,
            ReadTimeout = 1000,
            WriteTimeout = 1000,
        };
        try
        {
            await Task.Run(port.Open, cancellationToken).ConfigureAwait(false);
        }
        catch
        {
            port.Dispose();
            throw;
        }
        _port = port;
    }

    public Task CloseAsync()
    {
        var port = _port;
        _port = null;
        if (port != null)
        {
            try
            {
                if (port.IsOpen) port.Close();
            }
            catch (IOException)
            {
                // The cable was pulled; there is nothing left to close.
            }
            finally
            {
                port.Dispose();
            }
        }
        return Task.CompletedTask;
    }

    public Task WriteAsync(ReadOnlyMemory<byte> data, CancellationToken cancellationToken = default)
    {
        var port = _port ?? throw new InvalidOperationException("Transport is not open.");
        byte[] copy = data.ToArray();
        return Task.Run(() => port.Write(copy, 0, copy.Length), cancellationToken);
    }

    public Task<int> ReadAsync(Memory<byte> buffer, TimeSpan timeout, CancellationToken cancellationToken = default)
    {
        var port = _port ?? throw new InvalidOperationException("Transport is not open.");
        return Task.Run(() =>
        {
            cancellationToken.ThrowIfCancellationRequested();
            port.ReadTimeout = (int)Math.Clamp(timeout.TotalMilliseconds, 1, int.MaxValue);
            try
            {
                var temp = new byte[buffer.Length];
                int n = port.Read(temp, 0, temp.Length);
                temp.AsSpan(0, n).CopyTo(buffer.Span);
                return n;
            }
            catch (TimeoutException)
            {
                return 0;
            }
        }, cancellationToken);
    }

    public async ValueTask DisposeAsync() => await CloseAsync().ConfigureAwait(false);
}
