"""Linux-only kill-safe shared cells for the virtual process fixture.

A stopped/killed peer must never own a Python semaphore needed by the independent
latch or supervisor. Uses the system compiler runtime's lock-free 64-bit atomics,
not a production device driver or portable multiprocessing replacement.
"""
import ctypes
from functools import lru_cache
import multiprocessing as mp
import mmap
import os
import struct
import time


@lru_cache(maxsize=1)
def runtime():
    lib=ctypes.CDLL('libatomic.so.1')
    load=getattr(lib,'__atomic_load_8')
    load.argtypes=(ctypes.c_void_p,ctypes.c_int);load.restype=ctypes.c_uint64
    store=getattr(lib,'__atomic_store_8')
    store.argtypes=(ctypes.c_void_p,ctypes.c_uint64,ctypes.c_int)
    cas=getattr(lib,'__atomic_compare_exchange_8')
    cas.argtypes=(ctypes.c_void_p,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_bool,ctypes.c_int,ctypes.c_int)
    cas.restype=ctypes.c_bool
    lock_free=getattr(lib,'__atomic_is_lock_free')
    lock_free.argtypes=(ctypes.c_size_t,ctypes.c_void_p);lock_free.restype=ctypes.c_bool
    return load,store,cas,lock_free


class AtomicPage:
    """Explicit inherited anonymous Linux shared page for the native watchdog."""
    def __init__(self):
        self.fd = os.memfd_create('quillo-virtual-latch', os.MFD_CLOEXEC)
        os.ftruncate(self.fd,4096)
        self.mapping = mmap.mmap(self.fd,4096)
        self.used = 0

    def allocate(self):
        if self.used+8 > 4096:
            raise BufferError('virtual latch page full')
        offset=self.used;self.used+=8
        return ctypes.c_uint64.from_buffer(self.mapping,offset),offset

    def close(self):
        # Cells keep the mapping alive until their last reference is released.
        if self.fd >= 0:
            os.close(self.fd);self.fd=-1


class AtomicCell:
    def __init__(self, value=0, *, page=None):
        self.page = page
        if page is None:
            self.storage = mp.RawValue(ctypes.c_uint64, 0)
            self.offset = None
        else:
            self.storage,self.offset=page.allocate()
        self.floating = isinstance(value, float)
        self.load,self.store,self.cas,lock_free=runtime()
        if not lock_free(8, ctypes.addressof(self.storage)):
            raise RuntimeError('fixture requires actual lock-free aligned 64-bit atomics')
        self.value = value

    @property
    def value(self):
        bits = self.load(ctypes.addressof(self.storage), 5)  # sequential consistency
        return struct.unpack('<d',struct.pack('<Q',bits))[0] if self.floating else bits

    @value.setter
    def value(self, value):
        bits = struct.unpack('<Q',struct.pack('<d',value))[0] if self.floating else int(value)
        self.store(ctypes.addressof(self.storage), bits, 5)

    def compare_exchange(self, expected, desired):
        previous = ctypes.c_uint64(expected)
        return self.cas(ctypes.addressof(self.storage), ctypes.byref(previous), desired,
                        False, 5, 5)


class AtomicEvent(AtomicCell):
    def is_set(self):
        return bool(self.value)

    def set(self):
        self.value = 1

    def wait(self, timeout=None):
        deadline = None if timeout is None else time.monotonic()+timeout
        while not self.is_set():
            if deadline is not None and time.monotonic() >= deadline:
                return False
            time.sleep(.001)
        return True
