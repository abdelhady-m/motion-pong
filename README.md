# Motion Pong

A computer vision-powered, motion-controlled table tennis game that transforms a standard webcam into a three-dimensional game controller without requiring specialized hardware.

Motion Pong combines real-time hand tracking, six-degrees-of-freedom (6DOF) racket control, and physics-based gameplay through a Python computer vision engine integrated with Unity.

**Development status:** Functional gameplay prototype with continuous automatic serving. Gameplay mechanics, visual design, and user experience are under active development.

## Features

### Computer Vision & Hand Tracking

- Real-time hand landmark detection using MediaPipe and OpenCV.
- Smoothed palm position and orientation estimation.
- Orientation-compensated depth estimation with independent palm dimension calibration.
- Real-time velocity estimation with outlier rejection.
- Damped motion prediction during temporary tracking loss.
- Smooth tracking reacquisition through position blending.
- Tracking state management (TRACKED, PREDICTED, HELD, LOST).
- Left- and right-hand support with handedness stabilization.
- Real-time tracking visualization and debugging overlays.

### Unity Integration

- Real-time Python-to-Unity communication using UDP and JSON.
- Multithreaded UDP receiver with thread-safe data exchange.
- Full six-degrees-of-freedom (6DOF) racket control.
- Configurable 3D movement boundaries and movement origin.
- Incoming tracking data validation and rotation safeguards.
- Connection timeout detection and automatic recovery.
- Unity capped at 60 FPS, with Python tracking tested at approximately 30 FPS at 720p.

### Gameplay and Physics

- Physically simulated table tennis ball with gravity, bouncing, and racket collisions.
- Collision-aware racket movement with positional and rotational substeps to reduce clipping through the table.
- Linear and angular racket velocity estimation, including contact-point velocity calculations.
- Physics-based racket impacts responsive to swing speed, direction, and rotation.
- Configurable maximum ball speed to maintain playable gameplay.
- Projected ball and racket shadows for improved spatial awareness and depth perception.
- Automatic out-of-play detection based on floor contact, gameplay boundaries, and ball lifetime.
- Continuous automatic serving with configurable delays and ball reuse.
- Automatic ball and shadow visibility management between serves.
- Manual ball launching for testing and debugging.

## Technical Architecture

Motion Pong uses a modular, cross-language architecture that separates computer vision, motion estimation, network communication, racket control, and gameplay physics.

Python processes webcam input and transmits structured tracking data to Unity through a local UDP connection. Unity receives and validates the tracking data, translates it into three-dimensional racket movement, and manages physics simulation and gameplay.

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
     +------------------------+
     |                        |
OpenCV Visualization    JSON Serialization
                              |
                         UDP Transport
                              |
                     Unity UDP Receiver
                              |
                   Tracking Data Validation
                              |
                     6DOF Racket Controller
                              |
                    Physics & Collision Handling
                              |
                       Gameplay Systems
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
│   ├── udp_sender.py
│   ├── test_receiver.py
│   └── requirements.txt
├── unity/
│   ├── Assets/
│   │   ├── Materials/
│   │   ├── Scenes/
│   │   └── Scripts/
│   │       ├── Core/
│   │       ├── Gameplay/
│   │       ├── Networking/
│   │       ├── Tracking/
│   │       └── Visuals/
│   ├── Packages/
│   └── ProjectSettings/
├── .gitignore
└── README.md
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `webcam.py` | Webcam acquisition and frame generation |
| `hand_tracking.py` | Landmark processing, motion estimation, calibration, and prediction |
| `tracking_data.py` | Structured tracking data representation and JSON serialization |
| `racket.py` | Computer vision racket rendering and diagnostic visualization |
| `udp_sender.py` | Real-time tracking data transmission |
| `test_receiver.py` | Standalone UDP communication testing |
| `UDPReceiver.cs` | Multithreaded UDP reception, data validation, and connection monitoring |
| `TrackingFrame.cs` | Unity-side representation of incoming tracking data |
| `RacketController.cs` | 6DOF racket control, collision-aware movement, and velocity estimation |
| `BallController.cs` | Ball launching, speed safeguards, lifecycle management, and automatic serving |
| `ProjectedShadow.cs` | Projected depth indicators for the ball and racket |
| `FrameRateController.cs` | Unity frame rate management |

## Technologies

- Python 3.14.5
- OpenCV
- MediaPipe
- NumPy
- Unity 6.6 (Universal Render Pipeline)
- C#
- UDP socket communication
- JSON serialization
- Multithreading
- Git and GitHub

## Installation

### Prerequisites

- A computer with a standard webcam.
- Python 3.14.5 or a compatible Python version.
- Unity Hub.
- Unity Editor 6.6 (6000.6.2f1).
- Git.

### Clone the Repository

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

Download the MediaPipe Hand Landmarker model from the [official documentation](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) if it is not already included.

Place the model at `computer-vision/models/hand_landmarker.task` relative to the repository root.

Run the computer vision application from the `computer-vision/` directory:

```bash
python hand_tracking.py
```

Grant webcam access if prompted by your operating system.

The computer vision application can also be run independently of Unity for tracking visualization and debugging.

### Unity Setup

1. Install Unity Hub.
2. Install Unity Editor version 6.6 (6000.6.2f1).
3. Add the repository's `unity/` directory as an existing project in Unity Hub.
4. Open the project and allow Unity to import its assets and dependencies.
5. Open the `Gameplay` scene located in `Assets/Scenes/`.
6. Start the Python hand-tracking application if it is not already running.
7. Complete depth calibration using the instructions below.
8. Enter Play Mode in Unity.
9. Control the virtual racket using your hand.

Automatic serving is enabled by default in the gameplay scene.

Python and Unity communicate locally through UDP on `127.0.0.1:5005`. No external server or internet connection is required for gameplay.

### Depth Calibration

Depth calibration establishes a reference palm size corresponding to the player's neutral hand position.

1. Position yourself comfortably in front of the webcam.
2. Hold your hand at a comfortable neutral distance from the camera.
3. Keep your palm open and facing the webcam directly, without tilting it horizontally or vertically.
4. Hold your hand steady briefly to allow calibration samples to accumulate.
5. Press **C** while the Python visualization window is focused.

Keeping the palm directly facing the camera during calibration is important because the depth estimation system uses independent apparent palm width and height measurements as reference dimensions.

After calibration, moving your hand toward or away from the webcam controls the racket's depth within the virtual environment.

Recalibrate if you significantly change your seating position, webcam placement, or tracking hand.

### Controls

| Input | Action |
|---|---|
| Hand translation | Move the racket horizontally, vertically, and in depth |
| Hand rotation | Control the racket's three-dimensional orientation |
| C (Python window) | Calibrate or recalibrate depth |
| Space (Unity window) | Manually launch or reset the ball |
| Q (Python window) | Exit the computer vision application |

## Gameplay

The current prototype features a continuous table tennis practice loop.

Balls are automatically launched from the opposite side of the table, allowing the player to practice returning shots using natural hand movements.

The racket responds to hand translation and rotation, while Unity's physics engine handles ball movement, bouncing, and collisions.

A ball is considered out of play when it:

- Touches the floor.
- Travels beyond the configured gameplay boundaries.
- Exceeds its maximum permitted lifetime.

Once a ball goes out of play, it is temporarily hidden and deactivated before being reset and launched again after a configurable delay.

Projected shadows indicate the positions of the ball and racket relative to the table and floor, providing additional visual cues for depth perception and alignment.

## Current Limitations

- Depth is estimated from apparent palm dimensions rather than a dedicated depth sensor and may be somewhat affected by foreshortening and perspective distortion.
- Hand orientation, lighting conditions, occlusion, and rapid movements can affect tracking accuracy.
- The current prototype tracks one hand at a time.
- Depth perception and racket alignment may require practice, particularly for first-time players.
- Racket collision constraints may occasionally restrict movement near table edges.
- Automatic serving currently uses a fixed launch position and trajectory.
- The current environment uses placeholder geometry and materials.
- The prototype requires separate Python and Unity processes.
- Standalone distribution and cross-platform compatibility have not yet been fully tested.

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
- [x] Tracking data serialization
- [x] Python-to-Unity communication
- [x] Multithreaded UDP receiver
- [x] 3D racket translation and rotation in Unity
- [x] Orientation-compensated depth estimation
- [x] Configurable playing area and motion sensitivity
- [x] Tracking data validation and connection monitoring
- [x] Performance optimization
- [x] Integration and stability testing

### Phase 3 — Gameplay and Physics

- [x] 3D gameplay environment and playing area
- [x] Rigidbody-based racket movement
- [x] Ball physics and collision handling
- [x] Collision-aware racket movement
- [x] Racket velocity estimation and physics-based impacts
- [x] Ball speed safeguards
- [x] Projected depth indicators
- [x] Ball lifecycle and out-of-play detection
- [x] Continuous automatic serving
- [ ] Randomized serve positions and trajectories
- [ ] Table tennis rules and bounce detection
- [ ] Scoring and successful return tracking
- [ ] Difficulty settings and training modes
- [ ] Player readiness and tracking-loss handling
- [ ] Gameplay refinement and accessibility improvements

### Phase 4 — Visual Design and User Interface

- [ ] Refined 3D racket, table, and net models
- [ ] Materials and lighting improvements
- [ ] Camera perspective and environment design
- [ ] Main menu and game mode selection
- [ ] In-game HUD and score display
- [ ] Tracking status indicators
- [ ] Interactive calibration interface
- [ ] Pause and settings menus
- [ ] Sound effects and visual feedback
- [ ] UI animations and visual polish

### Phase 5 — Packaging and Distribution

- [ ] Standalone application packaging
- [ ] Simplified computer vision backend startup
- [ ] Cross-platform compatibility testing
- [ ] Performance profiling and optimization
- [ ] Gameplay demonstration video
- [ ] Public prototype release

### Phase 6 — Advanced Gameplay and Multiplayer

- [ ] Gesture-triggered gameplay actions
- [ ] On-demand serving and advanced training modes
- [ ] Two-handed tracking and manual serving
- [ ] Advanced ball physics and spin mechanics
- [ ] AI opponent
- [ ] Competitive match modes
- [ ] Online multiplayer
- [ ] Room-based matchmaking
- [ ] Multiplayer synchronization and latency handling
- [ ] Browser-based deployment exploration

The roadmap represents planned development directions and may evolve as the project progresses.

## Author

**Mostafa Abdelhady**

Software Engineering, McGill University

[LinkedIn](https://linkedin.com/in/mostafa-abdelhady2008) | [GitHub](https://github.com/abdelhady-m)
