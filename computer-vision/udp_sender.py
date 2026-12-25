import socket
#A socket is an endpoint through which applications communicate.

class UDPSender:
    def __init__(self, host="127.0.0.1", port=5005): #127.0.0.1 is the loopback address, which refers to the local machine. The port number 5005 is an arbitrary choice; I'll make Unity listen in on the same port to receive the data.
        self.address = (host, port)

        self.socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

    def send(self, tracking):
        message = tracking.to_json()
        data = message.encode("utf-8") #Encoding the JSON string into bytes using UTF-8 encoding so that Unity can decode it correctly. The encode() method converts the string into a bytes object.

        self.socket.sendto(data, self.address) #Transmits one UDP datagram containing one complete frame of tracking data to the specified address (host and port).
    
    def close(self):
        self.socket.close()