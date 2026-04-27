import time
import multiprocessing
from core.queue_ipc import MultiUserQueueIPC
from core.shared_mem_ipc import MultiUserSHMIPC
from core.registry import MultiUserRegistry
from utils.performance import PerformanceMonitor

def user_task(name, start_event, method, shm_name, lock, manager):
    # Setup registry internally for benchmark if needed
    # But better to pass a shared registry if possible
    # Manager objects are shared.
    
    # Needs a way to access the registry
    # We'll pass it in
    from main import MultiUserRegistry
    registry = MultiUserRegistry(manager)
    
    inbox = manager.Queue()
    registry.register_user(name, inbox)
    
    if method == "queue":
        ipc = MultiUserQueueIPC(name, registry)
    else:
        ipc = MultiUserSHMIPC(name, shm_name, lock)
        
    perf = PerformanceMonitor()
    start_event.wait()
    perf.start_measure()
    
    for i in range(100):
        start = time.time()
        ipc.send(f"msg_{i}")
        ipc.receive()
        latency = (time.time() - start) * 1000
        perf.record_message(latency)
        
    stats = perf.stop_measure()
    print(f"[{name}] Done: Throughput={stats['throughput']:.2f} msg/s | Avg Latency={stats['avg_latency']:.4f} ms")

def benchmark_multi_user(method="queue", num_users=3):
    manager = multiprocessing.Manager()
    from core.registry import MultiUserRegistry
    registry = MultiUserRegistry(manager)
    lock = manager.Lock()
    shm_name = f"bench_shm_{method}"
    
    from multiprocessing.shared_memory import SharedMemory
    try:
        ts = SharedMemory(name=shm_name, create=True, size=20480)
        ts.buf[0:4] = b'\x00\x00\x00\x00'
        ts.close()
    except:
        pass

    start_event = multiprocessing.Event()
    processes = []
    for i in range(num_users):
        p = multiprocessing.Process(target=user_task, args=(f"User_{i}", start_event, method, shm_name, lock, manager))
        p.start()
        processes.append(p)
        
    time.sleep(1)
    print(f"--- Starting {method.upper()} Multi-User Benchmark ---")
    start_event.set()
    
    for p in processes:
        p.join()

if __name__ == "__main__":
    benchmark_multi_user("queue")
    benchmark_multi_user("shm")
