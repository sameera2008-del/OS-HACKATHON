from .base_ipc import BaseIPC
from .pipe_ipc import PipeIPC
from .queue_ipc import MultiUserQueueIPC
from .shared_mem_ipc import MultiUserSHMIPC

class HybridIPC(BaseIPC):
    """
    Manages multiple IPC methods and allows dynamic switching at runtime.
    
    Supports:
    - pipe
    - queue
    - shm
    - adaptive (auto-selects based on message size)
    """
    def __init__(self, pipe: PipeIPC, queue: MultiUserQueueIPC, shm: MultiUserSHMIPC):
        self.methods = {
            k: v for k, v in {
                'pipe': pipe,
                'queue': queue,
                'shm': shm
            }.items() if v is not None
        }
        self.current_mode = 'pipe'

    def set_mode(self, mode: str):
        if mode in self.methods or mode == 'adaptive':
            self.current_mode = mode

    def send(self, message: str, recipient: str = "All"):
        """Send a message using the current mode or adaptive logic with recipient support."""
        mode = self.current_mode
        
        # Adaptive Logic: Use SHM for large payloads (>200 chars)
        if mode == 'adaptive':
            if len(message) > 200:
                mode = 'shm'
            else:
                mode = 'queue'
        
        # Send using the selected method
        self.methods[mode].send(message, recipient=recipient)

    def receive(self) -> str:
        """Listen on all initialized methods for any incoming message."""
        # Check current mode first (optimization)
        mode = self.current_mode
        if mode != 'adaptive':
             msg = self.methods[mode].receive()
             if msg: return msg
        
        # Fallback: Check all methods for any incoming signal
        for m in self.methods.values():
            msg = m.receive()
            if msg: return msg
        return None

    def close(self):
        """Close all underlying IPC methods."""
        for m in self.methods.values():
            m.close()
