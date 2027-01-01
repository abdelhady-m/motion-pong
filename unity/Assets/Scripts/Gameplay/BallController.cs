using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(Rigidbody))]
public class BallController : MonoBehaviour
{
    [SerializeField] private Vector3 spawnPosition =
        new Vector3(0f, 1.5f, 1.1f);

    [SerializeField] private Vector3 launchVelocity =
        new Vector3(0f, 1f, -3f);
    
    [SerializeField] private float maxBallSpeed = 10f;

    private Rigidbody rb;

    private void Update()
    {
        if (Keyboard.current != null &&
            Keyboard.current.spaceKey.wasPressedThisFrame)
        {
            LaunchBall();
        }
    }

    private void Awake()
    {
        rb = GetComponent<Rigidbody>();
    }

    public void LaunchBall()
    {

        rb.position = spawnPosition;
        rb.rotation = Quaternion.identity;

        rb.linearVelocity = Vector3.zero;
        rb.angularVelocity = Vector3.zero;

        rb.linearVelocity = launchVelocity;
        rb.WakeUp(); //Unity can put stationary Rigidbodies to sleep to avoid unnecessary physics calculations. This explicitly wakes the ball up.
    }

    private void OnCollisionEnter(Collision collision) //built-in Unity event method that is automatically called when a collision begins
    {
        LimitBallSpeed();

        RacketController racket =
            collision.collider.GetComponentInParent<RacketController>();

        if (racket == null)
        {
            return;
        }

        ContactPoint contact = collision.GetContact(0);

        Vector3 pointVelocity =
            racket.GetPointVelocity(contact.point);

        Debug.Log(
            $"Racket impact | " +
            $"Linear: {racket.LinearVelocity.magnitude:F2} m/s | " +
            $"Angular: {racket.AngularVelocity.magnitude:F2} rad/s | " +
            $"Contact speed: {pointVelocity.magnitude:F2} m/s | " +
            $"Outgoing ball speed: {rb.linearVelocity.magnitude:F2} m/s"
        );
    }

    private void LimitBallSpeed() //Vector3.ClampMagnitude() is a Unity method limits the magnitude of a vector without changing its direction.
    {
        rb.linearVelocity = Vector3.ClampMagnitude(
            rb.linearVelocity,
            maxBallSpeed
        );
    }

    private void FixedUpdate()
    {
        LimitBallSpeed();
    }

}