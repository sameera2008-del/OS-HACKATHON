import multiprocessing
from multiprocessing import Queue, Pipe, Manager
import os
import sys
import time
from app import ChatApp
from core.pipe_ipc import PipeIPC
from core.queue_ipc import MultiUserQueueIPC
from core.shared_mem_ipc import MultiUserSHMIPC
from core.hybrid_ipc import HybridIPC
from core.registry import MultiUserRegistry

def run_app_final(username, users_dict, lock, inbox_queue, shm_name):
    # Setup Registry proxy
    registry = MultiUserRegistry(users_dict, lock)
    
    # 2. Setup IPC Objects
    pipe_dummy = None 
    queue_multi = MultiUserQueueIPC(username, registry)
    shm_multi = MultiUserSHMIPC(username, shm_name, lock, create=False)
    
    hybrid = HybridIPC(pipe_dummy, queue_multi, shm_multi)
    hybrid.set_mode('queue') # Default for demo
    
    app = ChatApp(username, ipc_obj=hybrid, registry=registry)
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()

if __name__ == "__main__":
    multiprocessing.freeze_support()
    
    manager = Manager()
    users_dict = manager.dict()
    lock = manager.Lock()
    shm_name = "shm_multi_chat_v6"
    
    # Keep SHM alive in parent on Windows!
    from multiprocessing.shared_memory import SharedMemory
    shm_parent = None
    try:
        shm_parent = SharedMemory(name=shm_name, create=True, size=20480)
        shm_parent.buf[0:4] = b'\x00\x00\x00\x00'
    except FileExistsError:
        shm_parent = SharedMemory(name=shm_name, create=False)

    print("Launching Multi-User IPC Chat System (3 Participants)...")
    
    usernames = ["User_Alpha", "User_Beta", "User_Gamma"]
    processes = []
    inboxes = {}
    
    for name in usernames:
        inbox = manager.Queue()
        inboxes[name] = inbox
        users_dict[name] = inbox
        
    for name in usernames:
        p = multiprocessing.Process(target=run_app_final, 
                                 args=(name, users_dict, lock, inboxes[name], shm_name))
        p.start()
        processes.append(p)
        time.sleep(0.5)

    try:
        for p in processes:
            p.join()
    finally:
        if shm_parent:
            shm_parent.close()
            try:
                shm_parent.unlink()
            except:
                pass
        manager.shutdown()
        print("System shutdown.")
