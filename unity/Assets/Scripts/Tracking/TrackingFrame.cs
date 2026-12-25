using System;

[Serializable] //This is a C# attribute, providing additional information about classes, methods or fields. Here, it marks our class as serializable, allowing Unity's built-in JSON utility to deserialize data into it.
public class TrackingFrame
{
    public string state;

    public bool has_position;
    public float[] position;

    public bool has_velocity;
    public float[] velocity;

    public bool has_normal;
    public float[] normal;

    public bool has_basis;
    public float[] right;
    public float[] up;

    public bool has_depth;
    public float depth;

    public bool has_depth_velocity;
    public float depth_velocity;
}