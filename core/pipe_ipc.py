from multiprocessing.connection import Connection
from .base_ipc import BaseIPC

class PipeIPC(BaseIPC):
    """
    Inter-Process Communication using multiprocessing Pipes.
    """
    def __init__(self, connection: Connection):
        self.connection = connection

    def send(self, message: any, recipient: str = "All"):
        """Send a message to the Peer."""
        try:
            self.connection.send(message)
        except (IOError, EOFError):
            pass

    def receive(self) -> any:
        """Receive a message from the Peer."""
        try:
            if self.connection.poll(0.1):  # Non-blocking poll with timeout
                return self.connection.recv()
        except (IOError, EOFError):
            pass
        return None

    def close(self):
        """Close the IPC connection."""
        self.connection.close()
