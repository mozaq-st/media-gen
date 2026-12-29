"""Importing this makes every child process start without a console window on Windows.

The kit's background steps (close-idle, the browser status check, taskkill) run from a detached process that has no
console, so Windows opened a new Terminal window for each child: a pile of empty windows after a few jobs (Dec 28 2026).
tools/flowgen.py and tools/flowchrome.py import this first. No effect on macOS or Linux."""
import os
import subprocess

CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008

if os.name == "nt" and not getattr(subprocess.Popen, "_kit_nowindow", False):
    _init = subprocess.Popen.__init__

    def _quiet_init(self, *args, **kwargs):
        flags = kwargs.get("creationflags", 0)
        if not flags & DETACHED_PROCESS:  # the two flags cannot be combined
            kwargs["creationflags"] = flags | CREATE_NO_WINDOW
        _init(self, *args, **kwargs)

    subprocess.Popen.__init__ = _quiet_init
    subprocess.Popen._kit_nowindow = True
