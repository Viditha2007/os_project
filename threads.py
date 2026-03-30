import threading
import time
import random


class Producer(threading.Thread):
    def __init__(self, buffer, method, delay=0.4):
        super().__init__()
        self.buffer   = buffer
        self.method   = method
        self.delay    = delay
        self.running  = True
        self.produced = 0
        self.daemon   = True          # dies automatically when main app closes

    def run(self):
        while self.running:
            item = f"Item-{random.randint(1000, 9999)}"
            if self.buffer.produce(item, self.method):
                self.produced += 1
            time.sleep(self.delay)


class Consumer(threading.Thread):
    def __init__(self, buffer, method, delay=0.6):
        super().__init__()
        self.buffer   = buffer
        self.method   = method
        self.delay    = delay
        self.running  = True
        self.consumed = 0
        self.daemon   = True          # dies automatically when main app closes

    def run(self):
        while self.running:
            item = self.buffer.consume(self.method)
            if item:
                self.consumed += 1
            time.sleep(self.delay)