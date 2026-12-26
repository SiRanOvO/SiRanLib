"""Read private commit and resident memory for an owned Windows QA process."""
import ctypes as ct
from ctypes import wintypes as wt


class Counters(ct.Structure):
    _fields_ = [
        ("size", wt.DWORD),
        ("faults", wt.DWORD),
        *[(name, ct.c_size_t) for name in (
            "peak_working_set", "working_set", "peak_paged_pool", "paged_pool",
            "peak_nonpaged_pool", "nonpaged_pool", "pagefile", "peak_pagefile", "private",
        )],
    ]


def process_memory(handle):
    read = ct.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
    read.argtypes = [wt.HANDLE, ct.POINTER(Counters), wt.DWORD]
    read.restype = wt.BOOL
    counters = Counters()
    counters.size = ct.sizeof(counters)
    if not read(handle, ct.byref(counters), counters.size):
        return None  # The isolated process can exit between poll and sampling.
    return {
        "private_bytes": counters.private,
        "working_set_bytes": counters.working_set,
        "peak_commit_bytes": counters.peak_pagefile,
        "peak_working_set_bytes": counters.peak_working_set,
    }
