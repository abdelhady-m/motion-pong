using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(Rigidbody))]
public class BallController : MonoBehaviour
{
    [SerializeField] private Vector3 spawnPosition =
        new Vector3(0f, 1.5f, 1.1f);

    [SerializeField] private Vector3 launchVelocity =
        new Vector3(0f, 1f, -3f);

    private Rigidbody rb;

    private void Update()
    {
        if (Keyboard.current != null &&
            Keyboard.current.spaceKey.wasPressedThisFrame)
        {
            Debug.Log("Spacebar detected");
            LaunchBall();
        }
    }

    private void Awake()
    {
        rb = GetComponent<Rigidbody>();
        Debug.Log("BallController initialized");
    }

    public void LaunchBall()
    {
        Debug.Log($"Launching ball with velocity: {launchVelocity}");

        rb.position = spawnPosition;
        rb.rotation = Quaternion.identity;

        rb.linearVelocity = Vector3.zero;
        rb.angularVelocity = Vector3.zero;

        rb.linearVelocity = launchVelocity;
        rb.WakeUp(); //Unity can put stationary Rigidbodies to sleep to avoid unnecessary physics calculations. This explicitly wakes the ball up.
    }

}