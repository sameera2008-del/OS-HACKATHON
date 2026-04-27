import time

class PerformanceMonitor:
    """
    Utility for measuring latency and throughput.
    """
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.message_count = 0
        self.total_latency = 0

    def start_measure(self):
        """Start a measurement session."""
        self.start_time = time.time()
        self.message_count = 0
        self.total_latency = 0

    def record_message(self, latency: float = 0):
        """Record a single message event."""
        self.message_count += 1
        self.total_latency += latency

    def stop_measure(self) -> dict:
        """Stop measurement and return statistics."""
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        
        if duration == 0:
            throughput = 0
        else:
            throughput = self.message_count / duration
        
        avg_latency = (self.total_latency / self.message_count) if self.message_count > 0 else 0
        
        return {
            'duration': duration,
            'message_count': self.message_count,
            'throughput': throughput,
            'avg_latency': avg_latency
        }
