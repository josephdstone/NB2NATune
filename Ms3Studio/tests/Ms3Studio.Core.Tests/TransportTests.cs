using System.Net;
using System.Net.Sockets;
using Ms3Studio.Core.Transport;
using Xunit;

namespace Ms3Studio.Core.Tests;

public class TransportTests
{
    [Fact]
    public void COM_ports_sort_by_number_not_alphabetically()
    {
        var sorted = SerialTransport.SortPortNames(new[] { "COM10", "COM2", "COM1", "COM11", "COM3" });

        Assert.Equal(new[] { "COM1", "COM2", "COM3", "COM10", "COM11" }, sorted);
    }

    [Fact]
    public async Task Tcp_transport_round_trips_bytes_and_times_out_quietly()
    {
        var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        int port = ((IPEndPoint)listener.LocalEndpoint).Port;

        // A tiny echo server: reads once, echoes it back, then waits for the client to hang up.
        var server = Task.Run(async () =>
        {
            using var client = await listener.AcceptTcpClientAsync();
            var stream = client.GetStream();
            var buf = new byte[16];
            int n = await stream.ReadAsync(buf);
            await stream.WriteAsync(buf.AsMemory(0, n));
            await stream.ReadAsync(buf); // returns 0 once the client closes
        });

        try
        {
            await using (var transport = new TcpTransport("127.0.0.1", port))
            {
                Assert.False(transport.IsOpen);
                await transport.OpenAsync();
                Assert.True(transport.IsOpen);

                await transport.WriteAsync(new byte[] { 1, 2, 3 });

                var received = new List<byte>();
                var rx = new byte[16];
                for (int i = 0; i < 20 && received.Count < 3; i++)
                {
                    int n = await transport.ReadAsync(rx, TimeSpan.FromMilliseconds(500));
                    for (int k = 0; k < n; k++) received.Add(rx[k]);
                }
                Assert.Equal(new byte[] { 1, 2, 3 }, received.ToArray());

                // Nothing more is coming: a read returns 0 after the timeout instead of throwing.
                Assert.Equal(0, await transport.ReadAsync(rx, TimeSpan.FromMilliseconds(100)));
            }

            await server.WaitAsync(TimeSpan.FromSeconds(5));
        }
        finally
        {
            listener.Stop();
        }
    }

    [Fact]
    public async Task Using_a_transport_that_was_never_opened_is_an_error()
    {
        await using var transport = new TcpTransport("127.0.0.1", 1);

        await Assert.ThrowsAsync<InvalidOperationException>(() => transport.WriteAsync(new byte[] { 1 }));
        await Assert.ThrowsAsync<InvalidOperationException>(
            () => transport.ReadAsync(new byte[4], TimeSpan.FromMilliseconds(10)));
    }
}
