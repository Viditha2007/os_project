import threading
import queue
import time
import random

class BoundedBuffer:
    def __init__(self, size=10):
        self.buffer = queue.Queue(maxsize=size)
        self.mutex = threading.Lock()
        self.empty = threading.Semaphore(size)
        self.full = threading.Semaphore(0)
        self.condition = threading.Condition(self.mutex)
        self.log = []

    def produce(self, item, method="condition"):
        start = time.time()
        if method == "semaphore":
            self.empty.acquire()
            self.mutex.acquire()
            self.buffer.put(item)
            self.mutex.release()
            self.full.release()
        elif method == "condition":
            with self.condition:
                while self.buffer.full():
                    self.condition.wait()
                self.buffer.put(item)
                self.condition.notify_all()
        else:  # mutex only (race condition demo)
            with self.mutex:
                if not self.buffer.full():
                    self.buffer.put(item)
                else:
                    self.log.append(f"[{time.strftime('%H:%M:%S')}] DROPPED (Race Condition): {item}")
                    return False
        self.log.append(f"[{time.strftime('%H:%M:%S')}] PRODUCED: {item} using {method}")
        return True

    def consume(self, method="condition"):
        item = None
        if method == "semaphore":
            self.full.acquire()
            self.mutex.acquire()
            item = self.buffer.get()
            self.mutex.release()
            self.empty.release()
        elif method == "condition":
            with self.condition:
                while self.buffer.empty():
                    self.condition.wait()
                item = self.buffer.get()
                self.condition.notify_all()
        else:
            with self.mutex:
                if not self.buffer.empty():
                    item = self.buffer.get()
        if item:
            self.log.append(f"[{time.strftime('%H:%M:%S')}] CONSUMED: {item} using {method}")
        return item