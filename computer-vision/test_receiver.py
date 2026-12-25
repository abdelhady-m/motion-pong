import socket
import json

receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
receiver.bind(("127.0.0.1", 5005))

print("Listening for tracking data...")

try:
    while True:
        data, address = receiver.recvfrom(4096)

        message = data.decode("utf-8")
        tracking = json.loads(message)

        print(tracking)

except KeyboardInterrupt:
    print("Receiver stopped.")

finally:
    receiver.close()