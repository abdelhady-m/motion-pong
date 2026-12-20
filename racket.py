import numpy as np
import cv2
import math

def create_canvas():
    canvas = np.zeros((600, 800, 3), dtype=np.uint8) #creates an 800 × 600 image with three color channels, just like a webcam frame
    return canvas


def to_pixel_coordinates(canvas, position): #Helper Function to convert normalized coordinates to pixel coordinates. This is necessary because the hand tracking model outputs normalized coordinates (between 0 and 1) relative to the image dimensions, while OpenCV requires pixel coordinates for drawing.
        h, w = canvas.shape[:2] #height and width of the mirrored frame
        x, y = position

        return int(x * w), int(y * h) 


def draw_racket(canvas, palm_center): #Function expects two values, and the second (palm_center) is passed through the line in the hand_tracking doc's frame loop
    center_x, center_y = palm_center

    racket_width = 50
    racket_height = 80

    x, y = to_pixel_coordinates(canvas, palm_center) #Reusing the helper function to convert normalized coordinates to pixel coordinates for drawing the racket on the canvas.

    top_left = (x - racket_width // 2, y - racket_height // 2)
    bottom_right = (x + racket_width // 2, y + racket_height // 2)

    cv2.rectangle(canvas, top_left, bottom_right, (0, 0, 255), -1)


def draw_velocity(canvas, palm_center, velocity):
    center_x, center_y = palm_center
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
                f"Speed: {speed:.2f} px/s",
                (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, #Font scale multiplier, not the actual font size in pixels
                (0, 255, 0),
                2 #Thickness of the text in pixels
                )
