from multiprocessing.shared_memory import SharedMemory
import struct
from .base_ipc import BaseIPC

class MultiUserSHMIPC(BaseIPC):
    """
    Broadcast-capable IPC using a Global Circular Buffer in Shared Memory.
    """
    def __init__(self, username: str, shm_name: str, lock, size: int = 20480, create: bool = False):
        self.username = username
        self.lock = lock
        self.size = size
        self.create = create
        self.shm_name = shm_name
        
        try:
            self.shm = SharedMemory(name=shm_name, create=create, size=size)
            if create:
                # Initialize TotalMessages count to 0
                self.shm.buf[0:4] = struct.pack('I', 0)
        except FileExistsError:
            self.shm = SharedMemory(name=shm_name, create=False)
            
        self.last_read_idx = 0
        # Initialize last_read_idx to current message count to skip old history
        self.last_read_idx = struct.unpack('I', self.shm.buf[0:4])[0]

    def send(self, message: str, recipient: str = "All"):
        """Append a message to the global circular buffer with recipient header."""
        formatted_msg = f"{self.username}: {message}"
        if recipient != "All":
            formatted_msg = f"[DM from {self.username}]: {message}"
            
        msg_bytes = formatted_msg.encode('utf-8')[:970]
        length = len(msg_bytes)
        
        # Recipient header (20 bytes, padded)
        recipient_bytes = recipient.encode('utf-8')[:20].ljust(20, b'\x00')
        
        with self.lock:
            count = struct.unpack('I', self.shm.buf[0:4])[0]
            slot = count % 20
            offset = 4 + (slot * 1000)
            
            # Slot: [Recipient(20) | Len(4) | Payload]
            self.shm.buf[offset : offset+20] = recipient_bytes
            self.shm.buf[offset+20 : offset+24] = struct.pack('I', length)
            self.shm.buf[offset+24 : offset+24+length] = msg_bytes
            
            self.shm.buf[0:4] = struct.pack('I', count + 1)

    def receive(self) -> str:
        """Read the next message if it's for this user or 'All'."""
        total_count = struct.unpack('I', self.shm.buf[0:4])[0]
        
        while total_count > self.last_read_idx:
            slot = self.last_read_idx % 20
            offset = 4 + (slot * 1000)
            
            # Read recipient
            recipient_bytes = bytes(self.shm.buf[offset : offset+20]).rstrip(b'\x00')
            recipient = recipient_bytes.decode('utf-8')
            
            length = struct.unpack('I', self.shm.buf[offset+20 : offset+24])[0]
            msg_bytes = bytes(self.shm.buf[offset+24 : offset+24+length])
            
            self.last_read_idx += 1
            
            # Filtering: Check if it's for me or for 'All'
            if recipient == "All" or recipient == self.username:
                return msg_bytes.decode('utf-8')
            
            # If not for me, continue to next message in the backlog
            total_count = struct.unpack('I', self.shm.buf[0:4])[0]
            
        return None

    def close(self):
        """Close the shared memory link."""
        if self.shm:
            self.shm.close()
            if self.create:
                try:
                    self.shm.unlink()
                except:
                    pass
