"""Bound one synthetic worker even when its decoder cannot make progress."""
from contextlib import contextmanager
import threading
import time


@contextmanager
def watchdog(proc, deadline):
    # An independent timer can terminate the child while the supervisor is
    # waiting for a proof, a full frame or the end of a stalled native call.
    expired = threading.Event()

    def stop():
        expired.set()
        proc.kill()

    timer = threading.Timer(max(0, deadline - time.monotonic()), stop)
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join()
        if expired.is_set() or time.monotonic() >= deadline:
            raise TimeoutError("private worker exceeded its deadline")
