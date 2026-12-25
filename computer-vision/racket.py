import numpy as np
import cv2
import math

DEPTH_SCALE_STRENGTH = 0.5

def create_canvas():
    canvas = np.zeros((600, 800, 3), dtype=np.uint8) #creates an 800 × 600 image with three color channels, just like a webcam frame
    return canvas


def to_pixel_coordinates(canvas, position): #Helper Function to convert normalized coordinates to pixel coordinates. This is necessary because the hand tracking model outputs normalized coordinates (between 0 and 1) relative to the image dimensions, while OpenCV requires pixel coordinates for drawing.
        h, w = canvas.shape[:2] #height and width of the mirrored frame
        x, y = position

        return int(x * w), int(y * h) 


def draw_racket(canvas, palm_center, scale=1.0): #Function expects two values, and the second (palm_center) is passed through the line in the hand_tracking doc's frame loop
    
    racket_width = int(100 * scale) #cv2.rectangle needs integer values
    racket_height = int(120 * scale)

    x, y = to_pixel_coordinates(canvas, palm_center) #Reusing the helper function to convert normalized coordinates to pixel coordinates for drawing the racket on the canvas.

    top_left = (x - racket_width // 2, y - racket_height // 2)
    bottom_right = (x + racket_width // 2, y + racket_height // 2)

    cv2.rectangle(canvas, top_left, bottom_right, (0, 0, 255), -1)


def draw_rotated_racket(canvas, palm_center, right, up, scale=1.0): #Function expects four values, and the second (palm_center) is passed through the line in the hand_tracking doc's frame loop
    x, y = to_pixel_coordinates(canvas, palm_center)

    half_width = 50 * scale
    half_height = 60 * scale

#Calculating the four corners of the racket in 3D space based on the palm center, right vector, and up vector. The racket is represented as a rectangle centered at the palm center, with its orientation determined by the right and up vectors.
    top_left = -half_width * right + half_height * up
    top_right = half_width * right + half_height * up
    bottom_left = -half_width * right - half_height * up
    bottom_right = half_width * right - half_height * up


#Projecting all four corners onto the canvas
    top_left_pixel = (
    int(x + top_left[0]),
    int(y + top_left[1])
    )
    top_right_pixel = (
    int(x + top_right[0]),
    int(y + top_right[1])
    )
    bottom_left_pixel = (
    int(x + bottom_left[0]),
    int(y + bottom_left[1])
    )
    bottom_right_pixel = (
    int(x + bottom_right[0]),
    int(y + bottom_right[1])
    )


#Drawing the racket as a filled polygon on the canvas using the projected pixel coordinates of its corners.
    points = np.array([
        top_left_pixel,
        top_right_pixel,
        bottom_right_pixel,
        bottom_left_pixel], dtype=np.int32) #instructs an array to store every element as a signed 32-bit integer

    cv2.fillConvexPoly(canvas, points, (0,0,255))

def draw_velocity(canvas, palm_center, velocity):

    vx, vy = velocity

    h, w = canvas.shape[:2]

    x, y = to_pixel_coordinates(canvas, palm_center) #Reusing the helper function to convert normalized coordinates to pixel coordinates for drawing the velocity arrow on the canvas.

    #Calculating velocity components in pixels per second
    vx_pixel = vx * w
    vy_pixel = vy * h

    speed = math.hypot(vx_pixel, vy_pixel) #Calculating speed (magnitude) from velocity components using Pythagorean theorem in pixels/s

    #Calculating the endpoint of motion (arrow endpoint) if the racket travels 0.1s (arbitary visualization duration) at its current velocity.
    x_end = x + vx_pixel * 0.1 #(xf = xi + vt)
    y_end = y + vy_pixel * 0.1 #(yf = yi + vt)

    #Drawing the velocity visualization arrow
    cv2.arrowedLine(canvas, (x,y), (int(x_end), int(y_end)), (0, 255, 0), 3)

    #Displaying speed as text (magnitude)
    cv2.putText(canvas,
                f"Speed: {speed:.1f} px/s",
                (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, #Font scale multiplier, not the actual font size in pixels
                (0, 255, 0),
                2 #Thickness of the text in pixels
                )

def draw_normal(canvas, palm_center, normal):
    x, y = to_pixel_coordinates(canvas, palm_center)
    nx, ny, nz = normal

    arrow_length = 100

    #Calculate the projected arrow endpoint in pixel coordinates
    x_end = int(x + nx * arrow_length)
    y_end = int(y + ny * arrow_length)

    #Draw the palm normal as a cyan arrow
    cv2.arrowedLine(canvas, (x, y), (x_end, y_end), (255, 255, 0), 3)

    #Display the three normal components
    cv2.putText(canvas,
                f"Normal: ({nx:.1f}, {ny:.1f}, {nz:.1f})",
                (20, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
                )


def draw_tracking_info(canvas, fps, tracking_state):
    #Display FPS on the canvas
    cv2.putText(canvas,
                f"FPS: {fps:.1f}",
                (20, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2
                )

#Tracking states
    colors = {
        "TRACKED": (0, 255, 0),
        "PREDICTED": (0, 255, 255),
        "HELD": (0, 165, 255),
        "LOST": (0, 0, 255)
    }

    cv2.putText(
        canvas,
        f"Tracking: {tracking_state}",
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        colors[tracking_state],
        2
    )

def draw_tracking_frame(canvas, tracking, fps):

    #Using relative scale for depth visualization. The scale factor is calculated based on the depth value. The scale is clamped between 0.5 and 2.0 to avoid extreme sizes.
    scale = 1.0

    if tracking.depth is not None:
        scale = 1 / max(1 + tracking.depth, 0.01)
        scale = 1 + (scale - 1) * DEPTH_SCALE_STRENGTH
        scale = np.clip(scale, 0.5, 2.0)


    if tracking.position is not None:

        if tracking.basis is not None:
            right, up = tracking.basis
            draw_rotated_racket(canvas, tracking.position, right, up, scale)
        else:
            draw_racket(canvas, tracking.position, scale)

        if tracking.normal is not None:
            draw_normal(canvas, tracking.position, tracking.normal)

        if tracking.velocity is not None:
            draw_velocity(canvas, tracking.position, tracking.velocity)

    draw_tracking_info(canvas, fps, tracking.state)


def draw_depth_info(canvas, tracking, calibrated, palm_size):

    if palm_size is not None:
        cv2.putText(
            canvas,
            f"Palm size: {palm_size:.1f} px",
            (380, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

    if not calibrated:
        depth_text = "Press C to calibrate depth"

    elif tracking.depth is not None:
        depth_text = f"Depth: {tracking.depth:.3f}"

    else:
        depth_text = "Depth: N/A"

    cv2.putText(canvas,
                depth_text,
                (380, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
                )

    if tracking.depth_velocity is not None:
        cv2.putText(
            canvas,
            f"Depth velocity: {tracking.depth_velocity:.3f}/s",
            (380, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 0),
            2
        )
