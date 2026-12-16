"""Test-only stand-in for lockmgr (flock based)."""
import fcntl
import os
import time


class LockMgr:
    def __init__(self, lockfile, timeout=30.0):
        self.lockfile = lockfile
        self.timeout = timeout
        self.fd = None
        self.acquired = False

    def acquire(self):
        self.fd = os.open(self.lockfile, os.O_CREAT | os.O_RDWR, 0o600)
        end = time.time() + self.timeout
        while True:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.acquired = True
                return True
            except BlockingIOError:
                if time.time() > end:
                    return False
                time.sleep(0.1)

    def release(self):
        if self.fd is not None:
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)
            self.fd = None
        self.acquired = False
