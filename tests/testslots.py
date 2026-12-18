"""At most SLOTS full test runs at a time on the owner's PC, whichever session started them (2026-12-18: four routines and a 6-way split ran together, one run
holds about 1.6 GB, and the 16 GB machine ran out of memory).  A run that finds every slot taken waits for one.  The lock is held by the operating system on an
open file, so a killed run frees its slot by itself.  Not in CI (one runner per job)."""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

SLOTS = 2
HELD = "SOKUHOU_TEST_SLOT"      # set for child processes: a test that starts run_tests.py again must not wait for its own parent


def _try(path: Path):
    f = open(path, "a+b")
    try:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f


def acquire(slots: int = SLOTS, folder: Path | None = None, wait: float = 3 * 3600, pause: float = 15, out=sys.stderr):
    """The open lock file of a free slot (keep it for as long as the run lasts), or None where no limit applies.  Gives up waiting after `wait` seconds and
    stops: running anyway is what fills the memory."""
    if os.environ.get("CI") or os.environ.get(HELD):
        return None
    folder = folder or Path(tempfile.gettempdir())
    end, told = time.monotonic() + wait, False
    while True:
        for i in range(slots):
            f = _try(folder / f"sokuhou-test-slot-{i}.lock")
            if f:
                os.environ[HELD] = str(i)
                return f
        if time.monotonic() >= end:
            sys.exit(f"stop: {slots} other test runs have held every slot for {int(wait)} s; run the tests later")
        if not told:
            print(f"waiting: {slots} test runs are already going on this PC", file=out, flush=True)
            told = True
        time.sleep(pause)
