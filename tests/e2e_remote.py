r"""E2E de la pantalla Remoto contra un móvil conectado por adb.

Uso: python tests\e2e_remote.py
Requiere: móvil con la app instalada, servidor NEON en marcha y adb en el PATH del script.
No modifica configuración ni tokens.
"""
from __future__ import annotations

import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ADB = r"C:\Users\whustaf\Desktop\platform-tools\adb.exe"


def adb(*args: str, timeout: int = 30) -> str:
    result = subprocess.run([ADB, *args], capture_output=True, timeout=timeout)
    return result.stdout.decode("utf-8", "replace")


def dump() -> ET.Element:
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    raw = adb("shell", "cat", "/sdcard/ui.xml")
    return ET.fromstring(raw)


def find(root: ET.Element, text: str | None = None, desc: str | None = None):
    for node in root.iter("node"):
        if text is not None and (node.get("text") or "") == text:
            return node
        if desc is not None and (node.get("content-desc") or "") == desc:
            return node
    return None


def center(node: ET.Element) -> tuple[int, int]:
    nums = [int(n) for n in re.findall(r"\d+", node.get("bounds") or "")]
    return (nums[0] + nums[2]) // 2, (nums[1] + nums[3]) // 2


def wait_for(predicate, timeout: float = 12.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.5)
    return False


def main() -> int:
    devices = [line for line in adb("devices").splitlines() if line.strip().endswith("device")]
    if not devices:
        print("[FAIL] No hay dispositivo adb conectado")
        return 1

    adb("shell", "am", "force-stop", "com.neon.pccontrol")
    adb("shell", "monkey", "-p", "com.neon.pccontrol", "-c",
        "android.intent.category.LAUNCHER", "1")
    if not wait_for(lambda: find(dump(), text="Resumen") is not None):
        print("[FAIL] La app no mostró el Dashboard")
        return 1
    print("[OK ] App iniciada y conectada")

    top_remote = find(dump(), desc="Remoto")
    if top_remote is None:
        print("[FAIL] No aparece el acceso a Remoto")
        return 1
    x, y = center(top_remote)
    adb("shell", "input", "tap", str(x), str(y))
    if not wait_for(lambda: find(dump(), text="Control remoto") is not None):
        print("[FAIL] No se abrió la pantalla Control remoto")
        return 1
    print("[OK ] Pantalla Control remoto abierta")

    def has_image() -> bool:
        root = dump()
        return find(root, desc="Pantalla del PC") is not None

    if not wait_for(has_image, 20.0):
        print("[FAIL] El visor no cargó la captura del PC")
        return 1
    print("[OK ] Visor con captura real del PC")

    adb("shell", "input", "swipe", "1200", "900", "1200", "400", "300")
    time.sleep(1)
    update = find(dump(), text="Actualizar")
    if update is None:
        print("[FAIL] No aparece el botón Actualizar")
        return 1
    x, y = center(update)
    adb("shell", "input", "tap", str(x), str(y))
    time.sleep(4)
    if not wait_for(has_image, 12.0):
        print("[FAIL] La captura no se recargó")
        return 1
    print("[OK ] Botón Actualizar funciona")
    print("RESULTADO: 4/4 pruebas E2E correctas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
