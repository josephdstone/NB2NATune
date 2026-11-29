using System.Net.Sockets;

namespace Ms3Studio.Core.Transport;

/// <summary>Talks to the ECU through a TCP serial bridge (Wi-Fi adapter, ESP32 bridge, ser2net...).</summary>
public sealed class TcpTransport : IEcuTransport
{
    readonly string _host;
    readonly int _port;
    TcpClient? _client;
    NetworkStream? _stream;

    public TcpTransport(string host, int port)
    {
        _host = host;
        _port = port;
    }

    public string Name => $"tcp://{_host}:{_port}";

    public bool IsOpen => _client?.Connected == true;

    public async Task OpenAsync(CancellationToken cancellationToken = default)
    {
        await CloseAsync().ConfigureAwait(false);
        var client = new TcpClient { NoDelay = true };
        try
        {
            await client.ConnectAsync(_host, _port, cancellationToken).ConfigureAwait(false);
        }
        catch
        {
            client.Dispose();
            throw;
        }
        _client = client;
        _stream = client.GetStream();
    }

    public Task CloseAsync()
    {
        _stream?.Dispose();
        _client?.Dispose();
        _stream = null;
        _client = null;
        return Task.CompletedTask;
    }

    public async Task WriteAsync(ReadOnlyMemory<byte> data, CancellationToken cancellationToken = default)
    {
        var stream = _stream ?? throw new InvalidOperationException("Transport is not open.");
        await stream.WriteAsync(data, cancellationToken).ConfigureAwait(false);
        await stream.FlushAsync(cancellationToken).ConfigureAwait(false);
    }

    public async Task<int> ReadAsync(Memory<byte> buffer, TimeSpan timeout, CancellationToken cancellationToken = default)
    {
        var stream = _stream ?? throw new InvalidOperationException("Transport is not open.");
        using var timeoutSource = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        timeoutSource.CancelAfter(timeout);
        try
        {
            return await stream.ReadAsync(buffer, timeoutSource.Token).ConfigureAwait(false);
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            return 0; // timed out
        }
    }

    public async ValueTask DisposeAsync() => await CloseAsync().ConfigureAwait(false);
}
