# Motion Pong

A computer vision-powered motion-controlled ping-pong game in development, designed to turn a standard webcam into a controller without requiring specialized hardware.

The project currently features a functional real-time hand-tracking engine that estimates hand position, orientation, relative depth, and translational velocity to control a virtual racket.

**Development status:** Computer vision prototype complete. Unity integration in progress.

## Features

- Real-time tracking of 21 hand landmarks using MediaPipe.
- Approximate six-degrees-of-freedom (6DoF) motion tracking.
- 3D racket orientation using vector cross products and orthonormal basis construction.
- Relative depth estimation with user-specific calibration.
- Dynamic adjustment of the virtual racket's apparent size based on smoothed, calibrated depth estimates.
- Exponential smoothing for position, orientation, and depth.
- Real-time velocity estimation and XY velocity outlier rejection.
- Short-term motion prediction during tracking interruptions.
- Automatic tracking recovery and state management.
- Live diagnostic visualization of tracking performance and motion data.
- Left- and right-handed motion control with automatic hand switching.
- Consecutive-frame handedness validation to prevent classification errors from reversing racket orientation.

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
├── models/
│   └── hand_landmarker.task
├── webcam.py
├── hand_tracking.py
├── tracking_data.py
├── racket.py
├── requirements.txt
├── .gitignore
└── README.md
```

| Module | Responsibility |
|---|---|
| `webcam.py` | Webcam acquisition and frame generation |
| `hand_tracking.py` | Landmark processing, motion estimation, calibration and prediction |
| `tracking_data.py` | Structured motion data representation |
| `racket.py` | Racket rendering and diagnostic visualization |

## Technologies

- Python (Version 3.14.5)
- OpenCV
- MediaPipe
- NumPy
- Git and GitHub

## Installation

Clone the repository:

```bash
git clone https://github.com/abdelhady-m/motion-pong.git
cd motion-pong
```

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

Install dependencies:

```bash
pip install -r requirements.txt
```

Download the MediaPipe Hand Landmarker model from the [official documentation](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) if it is not already included, and place it at `models/hand_landmarker.task`.

Run the application:

```bash
python hand_tracking.py
```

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
- The current prototype tracks one hand.
- Game physics and multiplayer functionality are not yet implemented.

## Development Roadmap

- [x] Webcam acquisition and hand landmark detection
- [x] Position and velocity estimation
- [x] 3D orientation estimation
- [x] Tracking-loss recovery and motion prediction
- [x] Calibrated relative depth estimation
- [x] Structured motion tracking pipeline
- [ ] Python-to-Unity communication
- [ ] 3D racket control in Unity
- [ ] Ping-pong physics and gameplay
- [ ] Online multiplayer and room-based matchmaking

## Author

Mostafa Abdelhady

Software Engineering, McGill University

[LinkedIn](https://linkedin.com/in/mostafa-abdelhady2008) | [GitHub](https://github.com/abdelhady-m)