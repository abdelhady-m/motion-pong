
# Motion Pong

A computer vision-powered motion-controlled ping-pong game in development, designed to turn a standard webcam into a controller without requiring specialized hardware.

The project currently features a functional real-time hand-tracking engine that estimates hand position, orientation, relative depth, and translational velocity to control a virtual racket.

**Development status:** Computer vision prototype complete. Unity integration in progress.

## Features

### Computer Vision & Hand Tracking

- Real-time hand landmark detection using MediaPipe and OpenCV.
- Smoothed palm position and orientation estimation.
- Orientation-compensated depth estimation with independent palm dimension calibration.
- Real-time velocity estimation with outlier rejection.
- Damped motion prediction during temporary tracking loss.
- Smooth tracking reacquisition through position blending.
- Tracking state management (TRACKED, PREDICTED, HELD, LOST).
- Left- and right-hand support.
- Real-time tracking visualization and debugging overlays.

### Unity Integration

- Real-time Python-to-Unity communication using UDP and JSON.
- Multithreaded UDP receiver with thread-safe data exchange.
- Full six-degrees-of-freedom (6DOF) racket control.
- Configurable 3D movement boundaries and movement origin.
- Incoming tracking data validation and rotation safeguards.
- Connection timeout detection and automatic recovery.
- Unity capped at 60 FPS, with Python tracking tested at approximately 30 FPS at 720p.


## Technical Architecture

The computer vision pipeline separates webcam acquisition, motion estimation, structured tracking data, and visualization.

```text
Webcam Input
     |
MediaPipe Hand Landmark Detection
     |
Position, Orientation & Depth Estimation
     |
Smoothing, Velocity & Motion Prediction
     |
TrackingFrame
     |
OpenCV Visualization
```

### Project Structure

```text
motion-pong/
├── computer-vision/
│   ├── models/
│   │   └── hand_landmarker.task
│   ├── webcam.py
│   ├── hand_tracking.py
│   ├── tracking_data.py
│   ├── racket.py
│   └── requirements.txt
├── unity/
│   ├── Assets/
│   ├── Packages/
│   └── ProjectSettings/
├── .gitignore
└── README.md
```

| Module | Responsibility |
|---|---|
| `webcam.py` | Webcam acquisition and frame generation |
| `hand_tracking.py` | Landmark processing, motion estimation, calibration and prediction |
| `tracking_data.py` | Structured motion data representation |
| `racket.py` | Racket rendering and diagnostic visualization |
| `unity/` | Unity game project and future motion controller integration |

## Technologies

- Python (Version 3.14.5)
- OpenCV
- MediaPipe
- NumPy
- Unity 6.6 (Universal Render Pipeline)
- C# (Unity integration in development)
- Git and GitHub

## Installation

Clone the repository:

```bash
git clone https://github.com/abdelhady-m/motion-pong.git
cd motion-pong
```

### Computer Vision Setup

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Or on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Navigate to the computer vision directory and install dependencies:

```bash
cd computer-vision
pip install -r requirements.txt
```

Download the MediaPipe Hand Landmarker model from the [official documentation](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) if it is not already included, and place it at `computer-vision/models/hand_landmarker.task` relative to the repository root.

Run the application from the `computer-vision/` directory:

```bash
python hand_tracking.py
```

### Unity Setup

1. Install Unity Hub.
2. Install Unity Editor version 6.6 (6000.6.2f1).
3. Add the repository's `unity/` directory as an existing project in Unity Hub.
4. Open the project and allow Unity to import its assets and dependencies.

Unity integration is currently in development. The computer vision prototype can be run independently of Unity.

## Controls

| Input | Action |
|---|---|
| Move hand | Translate the virtual racket |
| Rotate hand | Change racket orientation |
| Move toward or away from webcam | Change relative depth |
| C | Calibrate neutral hand depth |
| Q | Exit application |

For depth calibration, hold your hand at a comfortable neutral distance for at least 15 consecutive detected frames before pressing C.

## Current Limitations

- Depth is estimated from apparent palm size rather than a depth sensor and may be affected by hand rotation due to foreshortening.
- Hand orientation and lighting conditions can affect tracking accuracy.
- The current prototype tracks one hand at a time.
- Python-to-Unity communication is not yet implemented.
- Game physics and multiplayer functionality are not yet implemented.

## Development Roadmap

### Phase 1 — Computer Vision

- [x] Webcam acquisition and hand landmark detection
- [x] Position and velocity estimation
- [x] 3D orientation estimation
- [x] Tracking-loss recovery and motion prediction
- [x] Calibrated relative depth estimation
- [x] Structured motion tracking pipeline
- [x] Handedness stabilization and automatic hand switching
- [x] Depth-based perspective visualization

### Phase 2 — Unity Integration

- [x] Unity project setup and repository integration
- [ ] Tracking data serialization
- [ ] Python-to-Unity communication
- [ ] 3D racket translation and rotation in Unity
- [ ] Configurable playing area and motion sensitivity
- [ ] Integration and stability testing

### Phase 3 — Gameplay

- [ ] Ping-pong physics and collision handling
- [ ] Game mechanics and scoring
- [ ] User interface and game environment

### Phase 4 — Multiplayer

- [ ] Online multiplayer
- [ ] Room-based matchmaking
- [ ] Multiplayer synchronization and latency handling

## Author

Mostafa Abdelhady

Software Engineering, McGill University

[LinkedIn](https://linkedin.com/in/mostafa-abdelhady2008) | [GitHub](https://github.com/abdelhady-m)
