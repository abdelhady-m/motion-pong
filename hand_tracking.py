import cv2
import mediapipe as mp #abbreviation
import time
import webcam
from contextlib import closing
import racket
import numpy as np

options = mp.tasks.vision.HandLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(
        model_asset_path="models/hand_landmarker.task" #location of pretrained machine learning model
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
MAX_PREDICTION_TIME = 0.15 #s

MAX_SPEED = 6000.0 #Pixels per second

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

    # previous_center = (previous_x, previous_y)
    # current_center = (current_x, current_y)

    previous_x, previous_y = previous_center
    current_x, current_y = current_center

    delta_x = current_x - previous_x
    vx = delta_x/delta_time

    delta_y = current_y - previous_y
    vy = delta_y/delta_time

    velocity = (vx, vy)
    return velocity


def predict_position(previous_center, previous_velocity, elapsed_time): #Prediction to keep racket moving when not detected
    previous_x, previous_y = previous_center
    vx, vy = previous_velocity

    xf = previous_x + vx * elapsed_time
    yf = previous_y + vy * elapsed_time

    predicted_center = (xf, yf)
    return predicted_center


# def get_palm_normal(hand_world_landmarks):
#     wrist = hand_world_landmarks[0]
#     index_base = hand_world_landmarks[5]
#     pinky_base = hand_world_landmarks[17]

#     #Converting the world landmarks into NumPy vectors:
#     wrist = np.array([wrist.x, wrist.y, wrist.z])
#     index_base = np.array([index_base.x, index_base.y, index_base.z])
#     pinky_base = np.array([pinky_base.x, pinky_base.y, pinky_base.z])

#     vector_1 = index_base - wrist
#     vector_2 = pinky_base - wrist

#     #Calculating the cross product of vectors 1 and 2 to determine what direction the palm is facing:
#     normal = np.cross(vector_1, vector_2)

#     #Normalizing the resultant direction vector:
#     magnitude = np.linalg.norm(normal)

#     EPSILON = 1e-6

#     if magnitude < EPSILON:
#         return None
    
#     unit_normal = normal / magnitude
#     return unit_normal


def get_image_palm_normal(hand_landmarks, frame_shape):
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

    return -normal / magnitude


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


def main():

    with mp.tasks.vision.HandLandmarker.create_from_options(options) as landmarker: #with is a context manager. When execution leaves the with block, the mediapipe detector is automatically closed.

        with closing(webcam.get_frames()) as frames: #closing is a context manager that ensures that the generator is closed properly when done.

            last_timestamp_ms = -1

            previous_center = None
            previous_time = None
            previous_normal = None
            previous_basis = None #To hold last known pos
            previous_velocity = None #For velocity prediction
            was_detected = False
            fps = 0.0
            frame_count = 0
            fps_window_start = time.monotonic()

            for mirror in frames: #Frame Loop

                canvas = racket.create_canvas()
                current_time = time.monotonic()
                tracking_state = "LOST"
                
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


                #Instantaneous FPS calculation (overwritten by avg fps over half sec intervals for smoothing)
                # if previous_frame_time is None:
                #     fps = 0.0
                # else:
                #     delta_frame_time = current_time - previous_frame_time
                #     fps = 1.0/delta_frame_time if delta_frame_time > 0 else 0.
                
                reacquired = hand_detected and not was_detected

                if reacquired:
                    previous_center = None
                    previous_time = None
                    previous_velocity = None
                    previous_normal = None
                    previous_basis = None

                #Hand Detection Condition: Draw Landmarks on the mirrored frame if any are detected. The landmarks are normalized coordinates, so they need to be converted to pixel coordinates before drawing.
                if result.hand_landmarks:
                    #zip() pairs each detected hand's normalized landmarks with its corresponding world landmarks.
                    for hand_landmarks in result.hand_landmarks:

                        if hand_detected:
                            tracking_state = "TRACKED"
                        
                        draw_hand_skeleton(mirror, hand_landmarks)

                        basis = None

                        # current_center = get_palm_center(hand_landmarks)
                        # center_x, center_y = current_center

                        raw_center = get_palm_center(hand_landmarks)
                        # raw_normal = get_palm_normal(world_landmarks)
                        raw_normal = get_image_palm_normal(hand_landmarks, mirror.shape)


                        if raw_normal is not None:
                            normal = smooth_normal(previous_normal, raw_normal)
                            previous_normal = normal
                        else:
                            normal = None
                            previous_normal = None

                        if previous_center is None:
                            current_center = raw_center
                        else:
                            current_center = smooth_position(previous_center, raw_center, alpha=0.5)

                        (center_x, center_y) = current_center

                        h, w = mirror.shape[:2] #height and width of the mirrored frame

                        x = int(center_x * w) #converting normalized/relative coordinates to pixel coordinates by multiplying them by the frame's x or y values
                        y = int(center_y * h)

                        cv2.circle(mirror, (x, y), 15, (0, 0, 255), -1) #draw a red circle at palm center
                        # racket.draw_racket(canvas, current_center) #The parameter palm_center in racket.py receives that tuple and is local to draw_racket()

                        if normal is not None:
                            basis = get_palm_basis(hand_landmarks, mirror.shape, normal)

                            if basis is not None:
                                right, up = basis
                                racket.draw_rotated_racket(canvas, current_center, right, up)
                            else:
                                racket.draw_racket(canvas, current_center)
                        else:
                            racket.draw_racket(canvas, current_center)

                        if normal is not None:
                            racket.draw_normal(canvas, current_center, normal)

                        #Calculating palm center
                        if previous_center is not None and previous_time is not None:
                            delta_time = current_time - previous_time

                            if delta_time > 0:
                                velocity = calculate_velocity(
                                    previous_center, current_center, delta_time
                                )

                                if is_velocity_valid(velocity, canvas.shape):
                                    previous_velocity = velocity
                                    racket.draw_velocity(canvas, current_center, velocity)
                                else:
                                    previous_velocity = None

                                # print(f"vx: {vx:.2f}, vy: {vy:.2f}, speed: {speed:.2f}") #F-string displays velocity components and speed to two decimal places without changing their actual values.

                        previous_center = current_center #Sets the previous positions as the new positions
                        previous_time = current_time
                        previous_basis = basis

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


                            if previous_basis is not None:
                                right, up = previous_basis
                                racket.draw_rotated_racket(canvas, predicted_center, right, up)
                            else:
                                racket.draw_racket(canvas, predicted_center)

                            if previous_normal is not None:
                                racket.draw_normal(canvas, predicted_center, previous_normal)
                                    
                        else:
                            previous_center = None
                            previous_time = None
                            previous_normal = None
                            previous_basis = None
                            previous_velocity = None

                racket.draw_tracking_info(canvas, fps, tracking_state)

                was_detected = hand_detected

                #Showing the mirrored frame with landmarks drawn on it
                cv2.imshow("Mirrored Webcam with Hand Landmarks", mirror)
                #Showing the virtual racket
                cv2.imshow("Virtual Racket", canvas)

                #Checking keyboard input to see if 'q' is pressed to exit the loop and close the webcam feed.
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

if __name__ == "__main__":
    main()