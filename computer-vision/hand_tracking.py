import cv2
import mediapipe as mp #abbreviation
import time
import webcam
from contextlib import closing
import racket
import numpy as np
from tracking_data import TrackingFrame
from collections import deque
from pathlib import Path
from udp_sender import UDPSender

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "hand_landmarker.task"

options = mp.tasks.vision.HandLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(
        model_asset_path=str(MODEL_PATH) #location of pretrained machine learning model
    ),
    running_mode=mp.tasks.vision.RunningMode.VIDEO, #tells mediapipe how images will be supplied (image, video, or live_stream)
    num_hands=1,
    min_hand_detection_confidence=0.75,
    min_tracking_confidence=0.3
)

HAND_CONNECTIONS = ( #All caps because its a constant, not a variable. This is a tuple of tuples that defines the connections between the landmarks of the hand. 
    # Palm
    (0, 1), (0, 5), (0, 17), (5, 9), (9, 13), (13, 17),
    # Thumb
    (1, 2), (2, 3), (3, 4),
    # Index
    (5, 6), (6, 7), (7, 8),
    # Middle
    (9, 10), (10, 11), (11, 12),
    # Ring
    (13, 14), (14, 15), (15, 16),
    # Pinky
    (17, 18), (18, 19), (19, 20),
)

TRACKING_GRACE_PERIOD = 1.0  #Seconds
REACQUISITION_BLEND_ALPHA = 0.65 #s. This is an initial tuning value. It prioritizes the newly detected position while retaining some continuity with the previous displayed position.
MAX_PREDICTION_TIME = 0.25 #s
PREDICTION_DAMPING = 5.0

MAX_SPEED = 6000.0 #Pixels per second

HAND_LABEL_MISMATCH_THRESHOLD = 5 #Frames

#Helper function to check speed against its maximum threshold. 
def is_velocity_valid(velocity, canvas_shape):
    vx, vy = velocity
    h, w = canvas_shape[:2]

    speed = np.hypot(vx * w, vy * h)

    return np.isfinite(speed) and speed <= MAX_SPEED


def draw_hand_skeleton(frame, hand_landmarks):
    h, w = frame.shape[:2] #height and width of the mirrored frame
    points = []

    #1. Collect all 21 points
    for landmark in hand_landmarks:
        x = int(landmark.x * w) #convert normalized coordinates to pixel coordinates
        y = int(landmark.y * h)
        points.append((x, y)) #append the pixel coordinates to the points list

    #2. Draw lines between the landmarks to visualize the hand skeleton
    for start, end in HAND_CONNECTIONS: #draw lines between the landmarks to visualize the hand skeleton
        cv2.line(frame, points[start], points[end], (255, 255, 255), 2)

    #3. Draw circles at each landmark to visualize the hand landmarks
    for point in points:
        cv2.circle(frame, point, 8, (0, 255, 0), -1) #draw a green circle at each landmark


def get_palm_center(hand_landmarks):
    palm_indices = [0, 5, 9, 13, 17] #indices of the landmarks that make up the palm

    x_coords = [hand_landmarks[i].x for i in palm_indices]
    y_coords = [hand_landmarks[i].y for i in palm_indices]

    average_x_coord = sum(x_coords) / len(x_coords) #Averaging out the x-coordinates of the five landmarks to approximate x at the center of the palm
    average_y_coord = sum(y_coords) / len(y_coords) #Averaging out the y-coordinates of the five landmarks to approximate x at the center of the palm
    return (average_x_coord, average_y_coord) #The centroid of points


def smooth_position(previous_center, raw_center, alpha=0.5):
    previous_x, previous_y = previous_center
    raw_x, raw_y = raw_center

    smoothed_x = alpha * raw_x + (1 - alpha) * previous_x
    smoothed_y = alpha * raw_y + (1 - alpha) * previous_y

    return (smoothed_x, smoothed_y)


def calculate_velocity(previous_center, current_center, delta_time):

    previous_x, previous_y = previous_center
    current_x, current_y = current_center

    delta_x = current_x - previous_x
    vx = delta_x/delta_time

    delta_y = current_y - previous_y
    vy = delta_y/delta_time

    velocity = (vx, vy)
    return velocity


#Prediction damping helper
def get_effective_prediction_time(elapsed_time):
    return (
        1 - np.exp(-PREDICTION_DAMPING * elapsed_time)
    ) / PREDICTION_DAMPING


def predict_position(
    previous_center,
    previous_velocity,
    elapsed_time
):
    previous_x, previous_y = previous_center
    vx, vy = previous_velocity

    effective_time = get_effective_prediction_time(
        elapsed_time
    )

    xf = previous_x + vx * effective_time
    yf = previous_y + vy * effective_time

    return (xf, yf)


def get_image_palm_normal(hand_landmarks, frame_shape, hand_label):
    h, w = frame_shape[:2]

    points = []

    for i in (0, 5, 17):
        lm = hand_landmarks[i]

        point = np.array([
            lm.x * w,
            lm.y * h,
            lm.z * w
        ])

        points.append(point)

    wrist, index_base, pinky_base = points

    vector_1 = index_base - wrist
    vector_2 = pinky_base - wrist

    normal = np.cross(vector_1, vector_2)

    magnitude = np.linalg.norm(normal)

    if magnitude < 1e-6:
        return None

    if hand_label == "Left":
        return normal / magnitude
    
    return -normal / magnitude

#Palm size for depth detection
def get_palm_size(hand_landmarks, frame_shape):
    h, w = frame_shape[:2]

    pairs = [(0, 5), (0, 9), (0, 13), (0, 17), (5, 17)] #we'll use distance between these stable landmark pairs (in pixels) to determine how far hand is from screen

    distances = []
    for start, end in pairs:
        a = hand_landmarks[start]
        b = hand_landmarks[end]
        dx = (b.x - a.x) * w
        dy = (b.y - a.y) * h
        distances.append(np.hypot(dx, dy))

    return np.mean(distances)

def get_palm_dimensions(hand_landmarks, frame_shape):
    h, w = frame_shape[:2]

    wrist = np.array([
        hand_landmarks[0].x * w,
        hand_landmarks[0].y * h
    ])

    knuckles = np.array([
        [hand_landmarks[i].x * w, hand_landmarks[i].y * h]
        for i in (5, 9, 13, 17)
    ])

    knuckle_center = np.mean(knuckles, axis=0)

    palm_height = np.linalg.norm(knuckle_center - wrist)
    palm_width = np.linalg.norm(knuckles[0] - knuckles[-1])

    return palm_width, palm_height

def smooth_normal(previous_normal, raw_normal, alpha=0.4):

    if previous_normal is None:
        return raw_normal

    smoothed = alpha * raw_normal + (1 - alpha) * previous_normal

    magnitude = np.linalg.norm(smoothed)

    if magnitude < 1e-6:
        return raw_normal

    return smoothed / magnitude


def get_palm_basis(hand_landmarks, frame_shape, normal):
    h, w = frame_shape[:2]

    wrist = hand_landmarks[0]
    wrist = np.array([wrist.x * w, wrist.y * h, wrist.z * w])

    knuckle_indices = (5, 9, 13, 17)

    knuckles = np.array([
        [hand_landmarks[i].x * w,
        hand_landmarks[i].y * h,
        hand_landmarks[i].z * w]
        for i in knuckle_indices
    ])

    knuckle_center = np.mean(knuckles, axis=0)

    raw_up = knuckle_center - wrist

    # Remove the component along the normal
    up = raw_up - np.dot(raw_up, normal) * normal

    magnitude = np.linalg.norm(up)

    if magnitude < 1e-6:
        return None

    up = up / magnitude
    right = np.cross(up, normal)

    return right, up

#Helper function to calculate weighted average of palm length and width depending on current hand position. The more reliable measurement at a given position is prioritized in the weighting.
def get_dimension_weights(basis, exponent=2):
    right, up = basis

    width_weight = (1 - right[2] ** 2) ** exponent
    height_weight = (1 - up[2] ** 2) ** exponent
    #Squaring the reliability score penalizes unreliable dimensions more aggressively while preserving equal weighting when both dimensions are equally reliable.

    total_weight = width_weight + height_weight

    return (
        width_weight / total_weight,
        height_weight / total_weight
    )


def estimate_depth(palm_size, reference_palm_size): #Depth Function
    if palm_size <= 0:
        return None

    return reference_palm_size / palm_size - 1 #Subtracting 1 makes the neutral position equal to zero.

#Each player's neutral position will be different, so we'll implement size calibration

#Weighted depth
def estimate_weighted_depth(
    palm_width,
    palm_height,
    reference_width,
    reference_height,
    basis
):
    width_depth = estimate_depth(palm_width, reference_width)
    height_depth = estimate_depth(palm_height, reference_height)

    if width_depth is None or height_depth is None:
        return None

    width_weight, height_weight = get_dimension_weights(basis)

    return (
        width_depth * width_weight
        + height_depth * height_weight
    )


def main():

    with (
        mp.tasks.vision.HandLandmarker.create_from_options(options) as landmarker,
        closing(webcam.get_frames()) as frames,
        closing(UDPSender()) as sender
    ):

#with is a context manager. When execution leaves the with block, the mediapipe detector is automatically closed.
#closing is a context manager that ensures that the generator is closed properly when done.

            last_timestamp_ms = -1

            previous_center = None
            last_displayed_center = None

            previous_time = None
            previous_normal = None
            previous_basis = None #To hold last known pos
            previous_velocity = None #For velocity prediction
            was_detected = False
            locked_hand_label = None
            hand_label_mismatch_count = 0
            fps = 0.0
            frame_count = 0
            fps_window_start = time.monotonic()
            
            reference_palm_width = None
            reference_palm_height = None

            palm_width_samples = deque(maxlen=15)
            palm_height_samples = deque(maxlen=15)
            #Deque establishes a stable baseline over the last 15 frames for palm size calibration. As you append each new frame's measurement, the oldest measurement drops off automatically.
            
            previous_depth = None
            previous_depth_velocity = None

            for mirror in frames: #Frame Loop

                tracking = TrackingFrame()
                canvas = racket.create_canvas()
                current_time = time.monotonic()
                tracking_state = "LOST"
                current_depth = None
                depth_velocity = None
                palm_size = None
                
                #measuring how many frames we've processed over an interval
                frame_count += 1

                elapsed_time = current_time - fps_window_start

                if elapsed_time >= 0.5:
                    fps = frame_count / elapsed_time

                    frame_count = 0
                    fps_window_start = current_time

                #Converting colors of mirrored frame from BGR to RGB
                rgb_frame = cv2.cvtColor(mirror, cv2.COLOR_BGR2RGB)

                #Frames as mediapipe compatible images:
                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb_frame,
                )

                #Generating timestamps for each frame in milliseconds. This is important for mediapipe to interpret the frames correctly.
                timestamp_ms = time.monotonic_ns() // 1_000_000 #provides mediapipe with increasing timestamps to interpret the frames
                if timestamp_ms <= last_timestamp_ms:
                    timestamp_ms = last_timestamp_ms + 1
                last_timestamp_ms = timestamp_ms

                #Result object contains several landmark detection properties documented in mecdiapipe hand landmarker guide
                result = landmarker.detect_for_video(
                    image=mp_image,
                    timestamp_ms=timestamp_ms
                )

                hand_detected = bool(result.hand_landmarks)

                if not hand_detected:
                    palm_width_samples.clear()
                    palm_height_samples.clear()
                    hand_label_mismatch_count = 0
                
                reacquired = hand_detected and not was_detected

                short_reacquisition = (
                    reacquired
                    and previous_time is not None
                    and last_displayed_center is not None
                    and current_time - previous_time <= TRACKING_GRACE_PERIOD
                )

                if reacquired:
                    if not short_reacquisition:
                        previous_center = None
                        previous_normal = None
                        previous_basis = None
                        previous_depth = None

                    previous_time = None
                    previous_velocity = None
                    previous_depth_velocity = None

                #Hand Detection Condition: Draw Landmarks on the mirrored frame if any are detected. The landmarks are normalized coordinates, so they need to be converted to pixel coordinates before drawing.
                if result.hand_landmarks:
                    for hand_landmarks, handedness in zip(
                        result.hand_landmarks, result.handedness
                    ):
                        raw_hand_label = handedness[0].category_name

                        #Correct handedness label for mirrored frame
                        detected_hand_label = "Left" if raw_hand_label == "Right" else "Right"

                        if locked_hand_label is None:
                            locked_hand_label = detected_hand_label
                            hand_label_mismatch_count = 0

                        elif detected_hand_label != locked_hand_label:
                            hand_label_mismatch_count += 1

                            if hand_label_mismatch_count >= HAND_LABEL_MISMATCH_THRESHOLD:
                                locked_hand_label = detected_hand_label
                                hand_label_mismatch_count = 0

                                # Reset motion history when switching hands
                                previous_normal = None
                                previous_basis = None
                                previous_center = None
                                previous_velocity = None
                                previous_time = None
                                previous_depth = None
                                previous_depth_velocity = None
                                palm_width_samples.clear()
                                palm_height_samples.clear()
                                short_reacquisition = False

                        else:
                            hand_label_mismatch_count = 0

                        tracking_state = "TRACKED"
                        
                        draw_hand_skeleton(mirror, hand_landmarks)

                        basis = None
                        raw_basis = None

                        raw_center = get_palm_center(hand_landmarks)

                        palm_size = get_palm_size(hand_landmarks, mirror.shape)

                        palm_width, palm_height = get_palm_dimensions(
                            hand_landmarks, mirror.shape
                        )
                        
                        palm_width_samples.append(palm_width)
                        palm_height_samples.append(palm_height)

                        raw_normal = get_image_palm_normal(hand_landmarks, mirror.shape, locked_hand_label)


                        if raw_normal is not None:
                            normal = smooth_normal(previous_normal, raw_normal)
                            previous_normal = normal
                        else:
                            normal = None
                            previous_normal = None

                        if short_reacquisition:
                            current_center = smooth_position(
                                last_displayed_center,
                                raw_center,
                                alpha=REACQUISITION_BLEND_ALPHA
                            )

                        elif previous_center is None:
                            current_center = raw_center

                        else:
                            current_center = smooth_position(
                                previous_center,
                                raw_center,
                                alpha=0.5
                            )

                        (center_x, center_y) = current_center

                        h, w = mirror.shape[:2] #height and width of the mirrored frame

                        x = int(center_x * w) #converting normalized/relative coordinates to pixel coordinates by multiplying them by the frame's x or y values
                        y = int(center_y * h)

                        cv2.circle(mirror, (x, y), 15, (0, 0, 255), -1) #draw a red circle at palm center

                        if normal is not None:
                            basis = get_palm_basis(hand_landmarks, mirror.shape, normal)

                        if raw_normal is not None:
                            raw_basis = get_palm_basis(
                                hand_landmarks, mirror.shape, raw_normal
                            )

                        if (
                            reference_palm_width is not None
                            and reference_palm_height is not None
                            and raw_basis is not None
                        ):
                            raw_depth = estimate_weighted_depth(
                                palm_width,
                                palm_height,
                                reference_palm_width,
                                reference_palm_height,
                                raw_basis
                            )

                            if raw_depth is not None:

                                # Smooth depth
                                if previous_depth is None:
                                    current_depth = raw_depth
                                else:
                                    alpha = 0.4
                                    current_depth = (
                                        alpha * raw_depth
                                        + (1 - alpha) * previous_depth
                                    )

                                # Calculate depth velocity
                                if (
                                    previous_depth is not None
                                    and previous_time is not None
                                ):
                                    delta_time = current_time - previous_time

                                    if delta_time > 0:
                                        depth_velocity = (
                                            current_depth - previous_depth
                                        ) / delta_time

                                previous_depth = current_depth
                                previous_depth_velocity = depth_velocity


                        #Calculating palm center
                        if previous_center is not None and previous_time is not None:
                            delta_time = current_time - previous_time

                            if delta_time > 0:
                                velocity = calculate_velocity(
                                    previous_center, current_center, delta_time
                                )

                                if is_velocity_valid(velocity, canvas.shape):
                                    previous_velocity = velocity
                                else:
                                    print("Velocity rejected")
                                    previous_velocity = None

                        previous_center = current_center #Sets the previous positions as the new positions
                        previous_time = current_time
                        previous_basis = basis

                        tracking = TrackingFrame(
                            state=tracking_state,
                            position=current_center,
                            velocity=previous_velocity,
                            normal=normal,
                            basis=basis,
                            depth=current_depth,
                            depth_velocity=depth_velocity
                        )

                else: #If no hand detected

                    if previous_center is not None and previous_time is not None:
                        time_since_detection = current_time - previous_time

                        if time_since_detection <= TRACKING_GRACE_PERIOD: #Grace period condition

                            prediction_time = min(time_since_detection, MAX_PREDICTION_TIME)

                            if previous_velocity is not None:
                                predicted_center = predict_position(previous_center, previous_velocity, prediction_time)

                                if time_since_detection < MAX_PREDICTION_TIME:
                                    tracking_state = "PREDICTED"
                                else:
                                    tracking_state = "HELD"

                            else:
                                predicted_center = previous_center
                                tracking_state = "HELD"

                            predicted_depth = previous_depth

                            if previous_depth is not None and previous_depth_velocity is not None:
                                predicted_depth = (
                                    previous_depth
                                    + previous_depth_velocity
                                    * get_effective_prediction_time(prediction_time)
                                )

                            tracking = TrackingFrame(
                                state=tracking_state,
                                position=predicted_center,
                                normal=previous_normal,
                                basis=previous_basis,
                                depth=predicted_depth
                            )
                                    
                        else: #when grace period expires
                            previous_center = None
                            previous_time = None
                            previous_normal = None
                            previous_basis = None
                            previous_velocity = None
                            previous_depth = None
                            previous_depth_velocity = None
                            locked_hand_label = None
                            hand_label_mismatch_count = 0

                last_displayed_center = tracking.position

                sender.send(tracking) #Sending tracking data to Unity via UDP
                
                racket.draw_tracking_frame(canvas, tracking, fps)

                racket.draw_depth_info(
                    canvas,
                    tracking,
                    reference_palm_width is not None
                    and reference_palm_height is not None,
                    palm_size
                )

                was_detected = hand_detected

                #Showing the mirrored frame with landmarks drawn on it
                cv2.imshow("Mirrored Webcam with Hand Landmarks", mirror)
                #Showing the virtual racket
                cv2.imshow("Virtual Racket", canvas)

                #Keyboard Inputs:

                key = cv2.waitKey(1) & 0xFF

                if key == ord('c'): #hold hand at a comfortable neutral distance with your palm facing the camera directly, keep it steady half a second, press C to calibrate
                    if (
                        hand_detected
                        and len(palm_width_samples) == 15
                        and len(palm_height_samples) == 15
                    ):
                        reference_palm_width = np.median(palm_width_samples)
                        reference_palm_height = np.median(palm_height_samples)

                        previous_depth = None
                        previous_depth_velocity = None

                elif key == ord('q'): #Checking keyboard input to see if 'q' is pressed to exit the loop and close the webcam feed.
                    break

if __name__ == "__main__":
    main()