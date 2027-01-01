using UnityEngine;

[RequireComponent(typeof(Rigidbody))]

public class RacketController : MonoBehaviour
{
    [SerializeField] private LayerMask obstacleLayers; //A LayerMask specifies which Unity layers should be considered by a physics query.

    [SerializeField] private float maxMovementStep = 0.01f;
    [SerializeField] private float maxRotationStep = 5f;

    [SerializeField] private UDPReceiver receiver; //declaring a field whose type is another class I wrote myself: Referencing the existing receiver compoonent attached to TrackingManager instead of creating a new UDPReceiver instance.

//XY-Translation
    [SerializeField] private float movementWidth = 10f;
    [SerializeField] private float movementHeight = 5f;

//Depth: Z-Translation
    [SerializeField] private float depthScale = 4f;
    [SerializeField] private float minDepth = -2f;
    [SerializeField] private float maxDepth = 3f;

    [SerializeField] private Vector3 movementOrigin = Vector3.zero;

    private Rigidbody rb;
    private Vector3 targetPosition;
    private Quaternion targetRotation;
    private bool hasValidTarget;
    private BoxCollider[] racketColliders;

    public Vector3 LinearVelocity { get; private set; }
    public Vector3 AngularVelocity { get; private set; }

    private void Awake()
    {
        rb = GetComponent<Rigidbody>();
        racketColliders = GetComponentsInChildren<BoxCollider>();

        targetPosition = rb.position;
        targetRotation = rb.rotation;
    }


    private void Update()
    {
        if (receiver == null || !receiver.IsReceivingData)
        {
            hasValidTarget = false;
            return;
        }

        TrackingFrame frame = receiver.LatestFrame;

        //Guard Clause: If no frame has been received or the frame doesn't contain a valid position, exit the current Update() call early. The racket will remain at its last valid position until tracking resumes (absolute position for now)
        if (frame == null || !frame.has_position)
        {
            hasValidTarget = false;
            return;
        }

        hasValidTarget = true;

        float normalizedX = Mathf.Clamp01(frame.position[0]); //clamp restricts a floating point value to the range 0-1.
        float normalizedY = Mathf.Clamp01(frame.position[1]);

        float x = (normalizedX - 0.5f) * movementWidth;
        float y = (0.5f - normalizedY) * movementHeight;

        float z = targetPosition.z - movementOrigin.z;

        if (frame.has_depth)
        {
            z = Mathf.Clamp(
                -frame.depth * depthScale,
                minDepth,
                maxDepth
            );
        }

        targetPosition = movementOrigin + new Vector3(x, y, z); //Setting transform.position directly changes the GameObject's world position. Because the face and handle are children of Racket, both automatically follow.

        if (frame.has_normal && frame.has_basis) //If the frame has a normal and basis:
    {
        Vector3 forward = ConvertDirection(frame.normal); //Set the calculated normal vector as the "forward" vector
        Vector3 up = ConvertDirection(frame.up); // Set the vector going up from pivot as "up" vector

        //Quarternion rotation uses two vectors and Unity constructs the remaining axis accordingly. This is why we dont use frame.right.
        if (forward.sqrMagnitude > 0.000001f &&
            up.sqrMagnitude > 0.000001f &&
            Vector3.Cross(forward, up).sqrMagnitude > 0.000001f)
        {
            targetRotation = Quaternion.LookRotation(forward, up);
        }
    }
   
    }

    private void FixedUpdate()
    {
        if (!hasValidTarget)
        {
            LinearVelocity = Vector3.zero;
            AngularVelocity = Vector3.zero;
        }
        else
        {
            MoveSafely(targetPosition, targetRotation);
        }
    }

    private Vector3 ConvertDirection(float[] direction)
    {
        return new Vector3(
            direction[0],
            -direction[1], //Inverting Y-coordinate because the +Y-axis in python/OpenCV is the -Y-axis in Unity
            -direction[2]
        );
    }

    private bool IsPoseBlocked(Vector3 position, Quaternion rotation)
    {
        foreach (BoxCollider box in racketColliders)
        {
            Vector3 localCenter = transform.InverseTransformPoint(
                box.transform.TransformPoint(box.center)
            );

            Vector3 worldCenter = position + rotation *
                Vector3.Scale(localCenter, transform.lossyScale);

            Quaternion relativeRotation =
                Quaternion.Inverse(transform.rotation) *
                box.transform.rotation;

            Quaternion worldRotation = rotation * relativeRotation;

            //Calulating dimensions of the collider box, half extent is half width. We use lossyScale to account for the independent scaling we applied to the racket and its children.
            Vector3 halfExtents = Vector3.Scale(
                box.size * 0.5f,
                box.transform.lossyScale
            );

            //Physics query: Is the racket in contact with the tabletop?
            if (Physics.CheckBox(
                worldCenter,
                halfExtents,
                worldRotation,
                obstacleLayers,
                QueryTriggerInteraction.Ignore))
            {
                return true;
            }
        }

        return false;
    }

    // Finding the closest safe pose instead of simply rejected racket pos values that intersect the table (using a binary search algorithm)
    private void MoveSafely(Vector3 position, Quaternion rotation)
{
    Vector3 startPosition = rb.position;
    Quaternion startRotation = rb.rotation;

    float distance = Vector3.Distance(startPosition, position);
    float angle = Quaternion.Angle(startRotation, rotation);

    int movementSteps = Mathf.CeilToInt(
        distance / maxMovementStep
    );

    int rotationSteps = Mathf.CeilToInt(
        angle / maxRotationStep
    );

    int steps = Mathf.Max(
        1, Mathf.Max(movementSteps, rotationSteps)
    );

    float lastSafeT = 0f;

    for (int i = 1; i <= steps; i++)
    {
        float t = (float)i / steps;

        Vector3 testPosition = Vector3.Lerp(
            startPosition, position, t
        );

        Quaternion testRotation = Quaternion.Slerp(
            startRotation, rotation, t
        );

        //Binary search
        if (IsPoseBlocked(testPosition, testRotation))
        {
            float low = lastSafeT;
            float high = t;

            for (int j = 0; j < 8; j++)
            {
                float mid = (low + high) * 0.5f;

                Vector3 midPosition = Vector3.Lerp(
                    startPosition, position, mid
                );

                Quaternion midRotation = Quaternion.Slerp(
                    startRotation, rotation, mid
                );

                if (IsPoseBlocked(midPosition, midRotation))
                {
                    high = mid;
                }
                else
                {
                    low = mid;
                }
            }

            lastSafeT = low;
            break;
        }

        lastSafeT = t;
    }

    ApplyPose(
    Vector3.Lerp(startPosition, position, lastSafeT),
    Quaternion.Slerp(startRotation, rotation, lastSafeT)
    
    );
    
}

    public Vector3 GetPointVelocity(Vector3 worldPoint)
    {
        Vector3 offset = worldPoint - rb.position; //displacement vector from the racket's Rigidbody origin to the contact point on the racket

        //Total velocity (translational + rotational)
        return LinearVelocity +
            Vector3.Cross(AngularVelocity, offset); //calculates the additional velocity caused by rotation
    }

    private void ApplyPose(Vector3 position, Quaternion rotation)
    {
        LinearVelocity =
            (position - rb.position) / Time.fixedDeltaTime; //fixedDeltaTime because the racket movement occurs inside FixedUpdate(), which runs according to Unity's physics timestep rather than its rendering frame rate.

        Quaternion deltaRotation =
            rotation * Quaternion.Inverse(rb.rotation); //Unity world-space rotation to get from old to new orientation

        deltaRotation.ToAngleAxis(out float angle, out Vector3 axis); //Converting the Quaternion to an angle and axis

        if (angle > 180f)
        {
            angle -= 360f; //We only subtract from 360 if its over 180 to get the smaller angle/shorter rotation (to avoid enormous angular velocities)
        }

        if (Mathf.Abs(angle) < 0.001f)
        {
            AngularVelocity = Vector3.zero;
        }
        else
        {
            AngularVelocity =
                axis * (angle * Mathf.Deg2Rad / Time.fixedDeltaTime);
                //Degrees to radians because Unity expresses angular velocity in rad/s. The resulting vector describes both the axis of rotation and the speed of rotation.
        }

        rb.MovePosition(position);
        rb.MoveRotation(rotation);
    }

}