using UnityEngine;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Text;

public class UDPReceiver : MonoBehaviour
{
    [SerializeField] private int port = 5005;
    [SerializeField] private float connectionTimeout = 0.5f;

    private UdpClient client;
    private Thread receiveThread;
    private volatile bool isRunning; //Since both threads will access isRunning, we want changes made by one thread to be visible to the other. The volatile keyword provides memory visibility guarantees for this field. We'll use it as a signal telling the receiver thread whether it should continue running.
    private string latestMessage; //Both threads can access this field because they're executing methods belonging to the same UDPReceiver instance.
    private readonly object messageLock = new object(); //Creates an object exclusively for thread synchronization
    private float lastReceivedTime;
    public TrackingFrame LatestFrame { get; private set; }
    public bool IsReceivingData =>
    LatestFrame != null &&
    Time.realtimeSinceStartup - lastReceivedTime <= connectionTimeout;

    private void Start() //void means it returns null. start is init.
    {
        client = new UdpClient(
            new IPEndPoint(IPAddress.Loopback, port)
        );

        Debug.Log($"UDP receiver listening on port {port}"); //Debug.log is print, ${} is string interpolation like python's f string.
   
        isRunning = true;

            receiveThread = new Thread(ReceiveData);
            receiveThread.IsBackground = true;
            receiveThread.Start();
   
    }


    private void ReceiveData()
    {
        IPEndPoint remoteEndpoint = new IPEndPoint(
            IPAddress.Any, 0
        );

        while (isRunning)
        {
            try
            {
                byte[] data = client.Receive(ref remoteEndpoint);

                string message = Encoding.UTF8.GetString(data);

                lock (messageLock) //A lock ensures that only one thread at a time can execute a section of code protected by the same lock object.
                {
                    latestMessage = message;
                }
            }
            catch (SocketException)
            {
                if (!isRunning)
                {
                    break;
                }

                throw;
            }
            catch (System.ObjectDisposedException)
            {
                break;
            }
        }
    }

    private bool IsValidVector(float[] values, int expectedLength)
    {
        if (values == null || values.Length != expectedLength)
        {
            return false;
        }

        foreach (float value in values)
        {
            if (float.IsNaN(value) || float.IsInfinity(value))
            {
                return false;
            }
        }

        return true;
    }

    private bool IsValidFrame(TrackingFrame frame)
{
    if (frame == null)
    {
        return false;
    }

    if (frame.state != "TRACKED" &&
        frame.state != "PREDICTED" &&
        frame.state != "HELD" &&
        frame.state != "LOST")
    {
        return false;
    }

    if (frame.has_position &&
        !IsValidVector(frame.position, 2))
    {
        return false;
    }

    if (frame.has_velocity &&
        !IsValidVector(frame.velocity, 2))
    {
        return false;
    }

    if (frame.has_normal &&
        !IsValidVector(frame.normal, 3))
    {
        return false;
    }

    if (frame.has_basis &&
        (!IsValidVector(frame.right, 3) ||
         !IsValidVector(frame.up, 3)))
    {
        return false;
    }

    if (frame.has_depth &&
        (float.IsNaN(frame.depth) ||
         float.IsInfinity(frame.depth)))
    {
        return false;
    }

    if (frame.has_depth_velocity &&
        (float.IsNaN(frame.depth_velocity) ||
         float.IsInfinity(frame.depth_velocity)))
    {
        return false;
    }

    return true;
}


    private void Update()
    {
        string message;

        lock (messageLock)
        {
            message = latestMessage;
            latestMessage = null;
        }

        if (message != null)
        {
            try
            {
                TrackingFrame frame =
                    JsonUtility.FromJson<TrackingFrame>(message);

                if (IsValidFrame(frame))
                {
                    LatestFrame = frame;
                    lastReceivedTime = Time.realtimeSinceStartup;
                }
                else
                {
                    Debug.LogWarning($"Invalid tracking frame: {message}");
                }
            }
            catch (System.ArgumentException)
            {
                Debug.LogWarning("Malformed tracking JSON");
            }
        }
    }

    private void OnDestroy()
    {
        isRunning = false;

        client?.Close();

        receiveThread?.Join();

        Debug.Log("UDP receiver closed");
    }
}