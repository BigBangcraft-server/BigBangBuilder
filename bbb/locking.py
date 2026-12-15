"""Exclusive local file lock released when the enclosing handle closes."""

import os

if os.name == "nt":
    import msvcrt

    LOCK_EX = 1

    def flock(handle, operation):
        if operation != LOCK_EX:
            raise ValueError("Only exclusive locks supported")
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
else:
    from fcntl import flock as flock, LOCK_EX as LOCK_EX
