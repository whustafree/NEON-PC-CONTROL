"""Vigilante USB: restaura `adb reverse` cuando el móvil vuelve a conectarse."""
from __future__ import annotations

import os
import subprocess
import threading
from pathlib import Path

_CREATE_NO_WINDOW = 0x08000000


def find_adb() -> str | None:
    candidates = [
        Path(os.getenv("LOCALAPPDATA", "")) / "Android" / "Sdk" / "platform-tools" / "adb.exe",
        Path(os.getenv("ANDROID_HOME", "")) / "platform-tools" / "adb.exe",
        Path(os.getenv("ProgramFiles", "")) / "Android" / "android-sdk" / "platform-tools" / "adb.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    from shutil import which

    return which("adb")


class UsbReverseWatchdog(threading.Thread):
    daemon = True

    def __init__(self, port: int, adb: str | None = None, interval: float = 3.0):
        super().__init__(name="neon-usb-watch", daemon=True)
        self.port = port
        self.adb = adb or find_adb()
        self.interval = interval
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    @staticmethod
    def _run(adb: str, *args: str) -> str:
        proc = subprocess.run(
            [adb, *args],
            capture_output=True,
            text=True,
            timeout=8,
            creationflags=_CREATE_NO_WINDOW,
        )
        return (proc.stdout or "").strip()

    def run(self) -> None:
        if not self.adb:
            return
        while not self._stop_event.is_set():
            try:
                state = self._run(self.adb, "get-state")
                if "device" in state.lower():
                    listing = self._run(self.adb, "reverse", "--list")
                    if f"tcp:{self.port}" not in listing:
                        self._run(self.adb, "reverse", f"tcp:{self.port}", f"tcp:{self.port}")
            except Exception:
                pass
            self._stop_event.wait(self.interval)
