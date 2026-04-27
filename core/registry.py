import multiprocessing

class MultiUserRegistry:
    """
    A central registry to track active users.
    Uses a shared dictionary proxy from multiprocessing.Manager.
    """
    def __init__(self, users_dict, lock):
        self.users = users_dict
        self.lock = lock
        
    def register_user(self, username: str, inbox_queue):
        with self.lock:
            # We store the queue proxy directly
            self.users[username] = inbox_queue
            print(f"Registry: User '{username}' registered.")

    def unregister_user(self, username: str):
        with self.lock:
            if username in self.users:
                del self.users[username]
                print(f"Registry: User '{username}' removed.")

    def get_all_users(self):
        return list(self.users.keys())

    def get_user_queue(self, username: str):
        return self.users.get(username)
