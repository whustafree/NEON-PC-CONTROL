"""Emparejamiento por PIN y autenticación por token."""
from __future__ import annotations

import hmac
import secrets
import time
from datetime import datetime

from .config import Config


class PairingManager:
    def __init__(self, config: Config):
        self.config = config
        self._failed = 0
        self._locked_until = 0.0

    @property
    def locked(self) -> bool:
        return time.time() < self._locked_until

    def verify(self, token: str | None) -> bool:
        return bool(token) and hmac.compare_digest(token, self.config.token)

    def verify_pin(self, pin: str | None) -> bool:
        return bool(pin) and hmac.compare_digest(str(pin).strip(), self.config.pin)

    def pair(self, pin: str, device_name: str) -> str | None:
        if self.locked or not self.config.allow_pairing:
            return None
        if not hmac.compare_digest(str(pin).strip(), self.config.pin):
            self._failed += 1
            if self._failed >= 5:
                self._locked_until = time.time() + 30
                self._failed = 0
            return None
        self._failed = 0
        self.config.token = secrets.token_urlsafe(32)
        self.config.paired_devices.append(
            {"name": str(device_name)[:80], "pairedAt": datetime.now().isoformat(timespec="seconds")}
        )
        self.config.paired_devices = self.config.paired_devices[-20:]
        self.config.save()
        return self.config.token

    def reset_pin(self) -> str:
        """Genera un PIN nuevo sin tocar el token de los dispositivos ya vinculados."""
        self.config.pin = f"{secrets.randbelow(1_000_000):06d}"
        self.config.custom_pin = None
        self.config.pin_locked = False
        self.config.save()
        self._failed = 0
        self._locked_until = 0.0
        return self.config.pin

    def set_pin(self, pin: str) -> str:
        self.config.pin = str(pin).strip()[:16]
        self.config.custom_pin = self.config.pin
        self.config.pin_locked = True
        self.config.save()
        self._failed = 0
        self._locked_until = 0.0
        return self.config.pin

    def regenerate_token(self) -> str:
        """Rota el token; desconecta a todos los clientes hasta que vuelvan a emparejar."""
        self.config.token = secrets.token_urlsafe(32)
        self.config.save()
        return self.config.token

    def revoke_device(self, index: int) -> int:
        """Quita un dispositivo de la lista y rota el token por seguridad."""
        devices = self.config.paired_devices
        if 0 <= index < len(devices):
            devices.pop(index)
        self.config.paired_devices = devices[-20:]
        self.config.token = secrets.token_urlsafe(32)
        self.config.save()
        return len(self.config.paired_devices)
