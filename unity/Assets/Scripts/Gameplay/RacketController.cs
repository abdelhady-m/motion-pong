using UnityEngine;

public class RacketController : MonoBehaviour
{
    [SerializeField] private UDPReceiver receiver; //declaring a field whose type is another class I wrote myself: Referencing the existing receiver compoonent attached to TrackingManager instead of creating a new UDPReceiver instance.

//XY-Translation
    [SerializeField] private float movementWidth = 10f;
    [SerializeField] private float movementHeight = 5f;

//Depth: Z-Translation
    [SerializeField] private float depthScale = 4f;
    [SerializeField] private float minDepth = -2f;
    [SerializeField] private float maxDepth = 3f;

    [SerializeField] private Vector3 movementOrigin = Vector3.zero;

    private void Update()
    {
        if (receiver == null || !receiver.IsReceivingData)
        {
            return;
        }

        TrackingFrame frame = receiver.LatestFrame;

        //Guard Clause: If no frame has been received or the frame doesn't contain a valid position, exit the current Update() call early. The racket will remain at its last valid position until tracking resumes (absolute position for now)
        if (frame == null || !frame.has_position)
        {
            return;
        }

        float normalizedX = Mathf.Clamp01(frame.position[0]); //clamp restricts a floating point value to the range 0-1.
        float normalizedY = Mathf.Clamp01(frame.position[1]);

        float x = (normalizedX - 0.5f) * movementWidth;
        float y = (0.5f - normalizedY) * movementHeight;

        float z = transform.position.z - movementOrigin.z;

        if (frame.has_depth)
        {
            z = Mathf.Clamp(
                -frame.depth * depthScale,
                minDepth,
                maxDepth
            );
        }

        transform.position = movementOrigin + new Vector3(x, y, z); //Setting transform.position directly changes the GameObject's world position. Because the face and handle are children of Racket, both automatically follow.

        if (frame.has_normal && frame.has_basis) //If the frame has a normal and basis:
    {
        Vector3 forward = ConvertDirection(frame.normal); //Set the calculated normal vector as the "forward" vector
        Vector3 up = ConvertDirection(frame.up); // Set the vector going up from pivot as "up" vector

        //Quarternion rotation uses two vectors and Unity constructs the remaining axis accordingly. This is why we dont use frame.right.
        if (forward.sqrMagnitude > 0.000001f &&
            up.sqrMagnitude > 0.000001f &&
            Vector3.Cross(forward, up).sqrMagnitude > 0.000001f)
        {
            transform.rotation = Quaternion.LookRotation(forward, up);
        }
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
}