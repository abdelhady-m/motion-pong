import numpy as np
import cv2

def create_canvas():
    canvas = np.zeros((600, 800, 3), dtype=np.uint8) #creates an 800 × 600 image with three color channels, just like a webcam frame
    return canvas


def draw_racket(canvas, palm_center): #Function expects two values, and the second (palm_center) is passed through the line in the hand_tracking doc's frame loop
    center_x, center_y = palm_center
    h, w = canvas.shape[:2] #height and width of the mirrored frame

    x = int(center_x * w) #converting normalized/relative coordinates to pixel coordinates by multiplying them by the canvas x or y values
    y = int(center_y * h)

    racket_width = 50
    racket_height = 80

    top_left = (x - racket_width // 2, y - racket_height // 2)
    bottom_right = (x + racket_width // 2, y + racket_height // 2)

    cv2.rectangle(canvas, top_left, bottom_right, (0, 0, 255), -1)