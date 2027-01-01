using UnityEngine;

public class ProjectedShadow : MonoBehaviour
{
    [SerializeField] private Transform target;
    [SerializeField] private LayerMask surfaceLayers;
    [SerializeField] private float surfaceOffset = 0.002f; //a little offset above the RaycastHit surface o prevent overlapping geometry from flickering, a rendering issue known as z-fighting.
    [SerializeField] private float maxProjectionDistance = 10f;

    private MeshRenderer shadowRenderer;

    private void Awake()
    {
        shadowRenderer = GetComponent<MeshRenderer>();
    }

    private void LateUpdate() //Unity lifecycle method that runs after the regular Update(). It's useful for objects that visually follow other objects, such as cameras and shadows.
    {
        if (target == null)
        {
            shadowRenderer.enabled = false;
            return;
        }

        //Raycast yields a boolean indicating whether the ray down hit something and provides a RaycCastHit structure containing info about the collision.
        if (Physics.Raycast(
            target.position,
            Vector3.down,
            out RaycastHit hit, //The out keyword allows a method to return additional information through an argument.
            maxProjectionDistance,
            surfaceLayers,
            QueryTriggerInteraction.Ignore))
        {
            transform.position =
                hit.point + hit.normal * surfaceOffset; //surface offset addresses z-fighting.

            shadowRenderer.enabled = true;
        }
        else
        {
            shadowRenderer.enabled = false; //Shadow hidden if no eligible Raycast surface found.
        }
    }
}