using UnityEngine;

public class FrameRateController : MonoBehaviour
{
    [SerializeField] private int targetFrameRate = 60;

    private void Awake() //Awake() is another Unity lifecycle method, similar to Start(), except that it executes earlier during initialization.
    {
        QualitySettings.vSyncCount = 0; //VSync synchronizes rendering with your monitor's refresh rate. On desktop platforms, enabling VSync can override our manually specified frame rate.
        Application.targetFrameRate = targetFrameRate;
    }
}