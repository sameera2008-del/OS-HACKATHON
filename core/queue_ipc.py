from .base_ipc import BaseIPC
import queue

class MultiUserQueueIPC(BaseIPC):
    """
    Broadcast-capable IPC using multiprocessing Queues and a central registry.
    """
    def __init__(self, username: str, registry):
        self.username = username
        self.registry = registry
        # Each user has their own inbox queue managed in the registry
        self.inbox = registry.get_user_queue(username)

    def send(self, message: any, recipient: str = "All"):
        """Broadcast or Direct Message a user in the registry."""
        formatted_msg = f"{self.username}: {message}"
        if recipient != "All":
            formatted_msg = f"[DM from {self.username}]: {message}"
            all_users = [recipient]
        else:
            all_users = [u for u in self.registry.get_all_users() if u != self.username]
        
        for user in all_users:
            q_obj = self.registry.get_user_queue(user)
            if q_obj:
                try:
                    q_obj.put(formatted_msg, block=False)
                except queue.Full:
                    pass

    def receive(self) -> any:
        """Receive a message from the private inbox."""
        if not self.inbox:
            return None
        try:
            return self.inbox.get(block=False)
        except queue.Empty:
            return None

    def close(self):
        """Cleanup user from registry if needed."""
        self.registry.unregister_user(self.username)
