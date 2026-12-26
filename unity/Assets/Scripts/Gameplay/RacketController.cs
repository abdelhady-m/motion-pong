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

    private void Update()
    {
        if (receiver == null)
        {
            return;
        }

        TrackingFrame frame = receiver.LatestFrame;

        //Guard Clause: If no frame has been received or the frame doesn't contain a valid position, exit the current Update() call early. The racket will remain at its last valid position until tracking resumes (absolute position for now)
        if (frame == null || !frame.has_position)
        {
            return;
        }

        float x = (frame.position[0] - 0.5f) * movementWidth;
        float y = (0.5f - frame.position[1]) * movementHeight;

        float z = transform.position.z;

        if (frame.has_depth)
        {
            z = Mathf.Clamp(
                frame.depth * depthScale,
                minDepth,
                maxDepth
            );
        }

        transform.position = new Vector3(x, y, z); //Setting transform.position directly changes the GameObject's world position. Because the face and handle are children of Racket, both automatically follow.

        if (frame.has_normal && frame.has_basis) //If the frame has a normal and basis:
    {
        Vector3 forward = ConvertDirection(frame.normal); //Set the calculated normal vector as the "forward" vector
        Vector3 up = ConvertDirection(frame.up); // Set the vector going up from pivot as "up" vector

        transform.rotation = Quaternion.LookRotation(forward, up);
        //Quarternion rotation uses two vectors and Unity constructs the remaining axis accordingly. This is why we dont use frame.right.
    }
   
    }

    private Vector3 ConvertDirection(float[] direction)
    {
        return new Vector3(
            direction[0],
            -direction[1], //Inverting Y-coordinate because the +Y-axis in python/OpenCV is the -Y-axis in Unity
            direction[2]
        );
    }
}