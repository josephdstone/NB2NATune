namespace Ms3Studio.Core.Transport;

/// <summary>
/// A byte pipe to the ECU. The protocol layer only ever talks to this interface, so each
/// platform supplies whatever it can actually do: USB serial (Windows, Android), TCP to a
/// Wi-Fi serial bridge (every platform, and the practical route on iPhone/iPad), BLE, and so on.
/// </summary>
public interface IEcuTransport : IAsyncDisposable
{
    string Name { get; }
    bool IsOpen { get; }

    Task OpenAsync(CancellationToken cancellationToken = default);
    Task CloseAsync();

    Task WriteAsync(ReadOnlyMemory<byte> data, CancellationToken cancellationToken = default);

    /// <summary>
    /// Read up to <c>buffer.Length</c> bytes. Returns as soon as at least one byte is available,
    /// or 0 if nothing arrives within <paramref name="timeout"/>.
    /// </summary>
    Task<int> ReadAsync(Memory<byte> buffer, TimeSpan timeout, CancellationToken cancellationToken = default);
}
