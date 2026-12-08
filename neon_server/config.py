"""Configuración persistente del servidor NEON PC CONTROL."""
from __future__ import annotations

import json
import os
import secrets
from dataclasses import asdict, dataclass, field
from pathlib import Path

APP_NAME = "NEON PC CONTROL"
VERSION = "1.0.0"

APPDATA_DIR = Path(os.getenv("APPDATA", str(Path.home() / "AppData" / "Roaming"))) / "NEON PC Control"
CONFIG_FILE = APPDATA_DIR / "config.json"
LOG_FILE = APPDATA_DIR / "server.log"


@dataclass
class Config:
    host: str = "0.0.0.0"
    port: int = 8765
    discovery_port: int = 8766
    pin: str = field(default_factory=lambda: f"{secrets.randbelow(1_000_000):06d}")
    pin_locked: bool = False
    custom_pin: str | None = None
    token: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    interval_seconds: float = 1.0
    tray: bool = True
    start_with_windows: bool = False
    alerts_enabled: bool = True
    alert_cpu_temp: float = 80.0
    alert_disk_free_percent: float = 15.0
    usb_watchdog: bool = True
    discovery_enabled: bool = True
    usb_only: bool = False
    access_log: bool = False
    allow_pairing: bool = True
    notifications_enabled: bool = True
    theme: str = "hud"
    profile: str = "rendimiento"
    window_geometry: str = "1040x780+80+40"
    active_tab: int = 0
    visible_cards: dict[str, bool] = field(
        default_factory=lambda: {"cpu": True, "gpu": True, "ram": True, "temps": True, "pc": True}
    )
    paired_devices: list[dict] = field(default_factory=list)

    @classmethod
    def load(cls) -> "Config":
        cfg = cls()
        try:
            if CONFIG_FILE.exists():
                data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                for key, value in data.items():
                    if hasattr(cfg, key):
                        setattr(cfg, key, value)
        except Exception:
            pass
        return cfg

    def save(self) -> None:
        APPDATA_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    def set_run_at_startup(self, enabled: bool) -> None:
        """Activa/desactiva el inicio automático con Windows (registry Run)."""
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
        )
        try:
            if enabled:
                exe = Path(os.sys.argv[0]).resolve()
                command = f'"{exe}" --minimized'
                winreg.SetValueEx(key, "NeonPcControl", 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(key, "NeonPcControl")
                except FileNotFoundError:
                    pass
        finally:
            winreg.CloseKey(key)
        self.start_with_windows = enabled
        self.save()
