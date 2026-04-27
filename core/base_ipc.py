from abc import ABC, abstractmethod

class BaseIPC(ABC):
    """
    Abstract Base Class for Inter-Process Communication methods.
    """
    @abstractmethod
    def send(self, message: any, recipient: str = "All"):
        """Send a message to the Peer or a specific recipient."""
        pass

    @abstractmethod
    def receive(self) -> any:
        """Receive a message from the Peer."""
        pass

    @abstractmethod
    def close(self):
        """Close the IPC connection and clean up resources."""
        pass
