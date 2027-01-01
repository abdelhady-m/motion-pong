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

    [SerializeField] private Vector3 playAreaBounds =
        new Vector3(3f, 4f, 4f);

    [SerializeField] private float maxBallLifetime = 15f;

    [SerializeField] private LayerMask floorLayers;

    [SerializeField] private bool autoServe = true;

    [SerializeField] private float serveDelay = 2f;

    [SerializeField] private GameObject ballShadow;

    private Rigidbody rb;

    private float launchTime;

    private MeshRenderer ballRenderer;
    private SphereCollider ballCollider;

    private float nextServeTime;

    public bool IsInPlay { get; private set; } //Using a public property with a private setter again because other components will eventually need to know whether the ball is in play

    private void Update()
    {
        if (Keyboard.current != null &&
            Keyboard.current.spaceKey.wasPressedThisFrame)
        {
            LaunchBall();
            return;
        }

        if (autoServe &&
            !IsInPlay &&
            Time.time >= nextServeTime)
        {
            LaunchBall();
        }
    }  

    private void Awake()
    {
        rb = GetComponent<Rigidbody>();
        ballRenderer = GetComponent<MeshRenderer>();
        ballCollider = GetComponent<SphereCollider>();
        //Retrieving all components attached to our Ball GameObject
    }

    private void Start()
    {
        DeactivateBall();

        nextServeTime = Time.time + serveDelay;
    }

    private void DeactivateBall()
    {
        rb.linearVelocity = Vector3.zero;
        rb.angularVelocity = Vector3.zero;

        rb.isKinematic = true; //Makes ball ignore forces and gravity

        ballRenderer.enabled = false; //Visual ball dissapears
        ballCollider.enabled = false; //Ball hitbox disabled

        if (ballShadow != null)
        {
            ballShadow.SetActive(false);
        }
    }

    public void LaunchBall()
    {
        rb.position = spawnPosition;
        rb.rotation = Quaternion.identity;

        rb.isKinematic = false;

        rb.linearVelocity = Vector3.zero;
        rb.angularVelocity = Vector3.zero;

        ballRenderer.enabled = true;
        ballCollider.enabled = true;

        if (ballShadow != null)
        {
            ballShadow.SetActive(true);
        }

        rb.linearVelocity = launchVelocity;
        rb.WakeUp(); //Unity can put stationary Rigidbodies to sleep to avoid unnecessary physics calculations. This explicitly wakes the ball up.

        launchTime = Time.time; //Time.time represents elapsed scaled game time in seconds.
        IsInPlay = true;
    }

    private void EndPlay(string reason)
    {
        if (!IsInPlay)
        {
            return;
        }

        IsInPlay = false;

        DeactivateBall();

        nextServeTime = Time.time + serveDelay;

        Debug.Log($"Ball out of play: {reason}");
    }

    private void CheckOutOfPlay()
    {
        if (!IsInPlay)
        {
            return;
        }

        Vector3 position = rb.position;

        if (Mathf.Abs(position.x) > playAreaBounds.x ||
            Mathf.Abs(position.y) > playAreaBounds.y ||
            Mathf.Abs(position.z) > playAreaBounds.z)
        {
            EndPlay("Out of bounds");
        }
        else if (Time.time - launchTime >= maxBallLifetime)
        {
            EndPlay("Lifetime exceeded");
        }
    }

    private void OnCollisionEnter(Collision collision) //built-in Unity event method that is automatically called when a collision begins
    {
        if (!IsInPlay)
        {
            return;
        }

        LimitBallSpeed();

        //Bitwise operation: Unity represents layers using integers from 0 to 31, and a LayerMask uses individual bits to represent which layers are selected. The << operator shifts a bit to the left by the specified number of positions.
        //The & operator performs a 'bitwise AND' between the number of positions shifted and our selected floor layers. & compares two numbers bit by bit and returns 1 in each position where both bits are 1, and 0 everywhere else. (ie. if the result is nonzero, the collided object's layer is included in floorLayers.)
        if ((floorLayers.value &
            (1 << collision.gameObject.layer)) != 0)
        {
            EndPlay("Floor contact");
            return;
        }

        RacketController racket =
            collision.collider.GetComponentInParent<RacketController>();

        if (racket == null)
        {
            return;
        }

        ContactPoint contact = collision.GetContact(0);

        Vector3 pointVelocity =
            racket.GetPointVelocity(contact.point);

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
        if(!IsInPlay)
        {
            return;
        }

        LimitBallSpeed();
        CheckOutOfPlay();
    }

}