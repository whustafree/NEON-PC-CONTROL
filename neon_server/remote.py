"""Control remoto del PC: captura de pantalla, ratón y teclado (Windows).

Todas las funciones de entrada usan ``ctypes`` (sin dependencias nuevas) y
apuntan a la sesión interactiva actual del usuario. Se mantienen los nombres
de constantes y el mapa VK aislados para poder inyectar mocks en los tests.
"""
from __future__ import annotations

import ctypes
from io import BytesIO
from typing import Any

from PIL import ImageGrab

# Flags de mouse_event (Win32).
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
KEYEVENTF_KEYUP = 0x0002

# Códigos virtual-key de las teclas aceptadas por el contrato.
VK_KEYS: dict[str, int] = {
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "space": 0x20,
    "escape": 0x1B,
    "pageup": 0x21,
    "pagedown": 0x22,
    "home": 0x24,
    "end": 0x23,
    "enter": 0x0D,
}

BUTTONS: dict[str, tuple[int, int]] = {
    "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
    "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
}

try:  # pruebas en plataformas sin user32: se inyecta un mock en su lugar
    user32: Any = ctypes.windll.user32
except (AttributeError, OSError):  # pragma: no cover - sólo Windows en producción
    user32 = None


def _win32() -> Any:
    u32 = user32
    if u32 is None:
        raise RuntimeError("user32 no está disponible (se requiere Windows)")
    return u32


def capture_screenshot(quality: int = 80) -> bytes:
    """Devuelve la pantalla principal como JPEG con la calidad indicada (10-100)."""
    quality = max(10, min(100, int(quality)))
    try:
        image = ImageGrab.grab()
        if image.mode != "RGB":
            image = image.convert("RGB")
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=quality)
        return buffer.getvalue()
    except Exception as exc:
        raise RuntimeError(f"No se pudo capturar la pantalla: {exc}") from exc


def move_mouse(x: float, y: float) -> None:
    """Mueve el cursor a (x, y) normalizados en 0..1 sobre la pantalla principal."""
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        raise ValueError("x e y deben ser números entre 0 y 1")
    if not (0.0 <= x <= 1.0) or not (0.0 <= y <= 1.0):
        raise ValueError("x e y deben estar entre 0 y 1")
    u32 = _win32()
    width = int(u32.GetSystemMetrics(0))
    height = int(u32.GetSystemMetrics(1))
    u32.SetCursorPos(int(round(x * width)), int(round(y * height)))


def click(button: str) -> bool:
    """Ejecuta un clic izquierdo o derecho y devuelve True si se envió."""
    flags = BUTTONS.get(str(button).lower())
    if flags is None:
        raise ValueError("button debe ser 'left' o 'right'")
    u32 = _win32()
    down, up = flags
    u32.mouse_event(down, 0, 0, 0, 0)
    u32.mouse_event(up, 0, 0, 0, 0)
    return True


def press_key(key: str) -> bool:
    """Pulsa una tecla del mapa VK; devuelve False si la tecla es desconocida."""
    vk = VK_KEYS.get(str(key).lower())
    if vk is None:
        return False
    u32 = _win32()
    u32.keybd_event(vk, 0, 0, 0)
    u32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
    return True
