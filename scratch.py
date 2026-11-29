import time

def watch(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        latency = time.time() - start
        print("took", round(latency, 3), "seconds")
        return result
    return wrapper

@watch
def slow_hello(name):
    time.sleep(1)
    return "hello " + name

print(slow_hello("Siya"))