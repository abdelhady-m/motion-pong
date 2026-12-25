import cv2
from contextlib import closing

def get_frames():
    cap = cv2.VideoCapture(0)

    try: #Executes code that could produce errors. If an error occurs, the finally block will ensure that the webcam is released and all OpenCV windows are closed.
        if not cap.isOpened():
            print("Error: Could not open webcam.")
            return None
        
        while True:
            ret, frame = cap.read() #ret is a boolean indicating if the frame was read correctly, frame is the image itself
            if not ret: #if the frame was not read correctly, break the loop.
                print("Error: Could not read webcam frame.")
                break

            mirror = cv2.flip(frame, 1) #flip the frame horizontally
            yield mirror #Send the mirrored frame to hand_tracking.py to process before showing it on screen.

    finally: #finally block will always execute, even if an error occurs in the try block. This ensures that webcam can be turned off properly.
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    with closing(get_frames()) as frames: #closing is a context manager that ensures that the generator is closed properly when done.
        for mirror in frames:
            cv2.imshow("Mirrored Webcam", mirror)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
