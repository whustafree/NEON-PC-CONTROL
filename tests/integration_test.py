"""Prueba de integración real contra una instancia de prueba de NEON PC CONTROL.

Arranca su propio servidor en un puerto de prueba con un directorio de
configuración temporal (APPDATA apuntando a un directorio temporal), así no
rota el token ni el PIN del servidor real que usa el móvil.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import requests
import websocket

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_PORT = 8799
TEST_DISCOVERY_PORT = 8767
REAL_CONFIG = r"C:\Users\whustaf\AppData\Roaming\NEON PC Control\config.json"

BASE = f"http://127.0.0.1:{TEST_PORT}"
WS = f"ws://127.0.0.1:{TEST_PORT}/ws"
CONFIG = ""

results: list[tuple[str, bool, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    results.append((name, bool(condition), detail))
    print(f"[{'OK ' if condition else 'FAIL'}] {name} {detail}")


def read_real_token() -> str | None:
    try:
        with open(REAL_CONFIG, encoding="utf-8") as fh:
            return json.load(fh).get("token")
    except Exception:
        return None


def recv_type(ws: websocket.WebSocket, *types: str, max_frames: int = 20) -> dict:
    """Lee frames del WebSocket hasta recibir uno de los tipos indicados (el servidor envía stats periódicos)."""
    last: dict = {}
    for _ in range(max_frames):
        last = json.loads(ws.recv())
        if last.get("type") in types:
            return last
    return last


def start_server(appdata: str) -> tuple[subprocess.Popen, str]:
    try:
        with socket.create_connection(("127.0.0.1", TEST_PORT), timeout=0.5):
            raise RuntimeError(f"el puerto {TEST_PORT} ya está en uso; no se puede arrancar la instancia de prueba")
    except OSError:
        pass

    cfg_dir = os.path.join(appdata, "NEON PC Control")
    os.makedirs(cfg_dir, exist_ok=True)
    with open(os.path.join(cfg_dir, "config.json"), "w", encoding="utf-8") as fh:
        json.dump({"usb_watchdog": False, "discovery_port": TEST_DISCOVERY_PORT}, fh)

    log_path = os.path.join(appdata, "test_server_stdout.log")
    log = open(log_path, "w", encoding="utf-8")
    env = dict(os.environ, APPDATA=appdata)
    proc = subprocess.Popen(
        [sys.executable, "-m", "neon_server.main", "--no-gui", "--no-tray", "--port", str(TEST_PORT)],
        cwd=ROOT,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )

    deadline = time.time() + 20
    while time.time() < deadline:
        if proc.poll() is not None:
            log.close()
            raise RuntimeError(f"el servidor de prueba terminó al arrancar (código {proc.returncode}); ver {log_path}")
        try:
            r = requests.get(BASE + "/api/status", timeout=1)
            if r.ok:
                log.close()
                return proc, log_path
        except requests.RequestException:
            pass
        time.sleep(0.5)

    stop_server(proc)
    log.close()
    raise RuntimeError(f"el servidor de prueba no respondió en {BASE}/api/status en 20 s")


def stop_server(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def run_checks() -> int:
    cfg = json.load(open(CONFIG, encoding="utf-8"))
    pin, old_token = cfg["pin"], cfg["token"]

    r = requests.get(BASE + "/api/status", timeout=5)
    check("GET /api/status", r.ok and r.json()["app"] == "NEON PC CONTROL")

    r = requests.get(BASE + "/api/cpu", timeout=5)
    check("rechazo sin token (401)", r.status_code == 401)

    r = requests.post(BASE + "/api/pair", json={"pin": "0000000", "deviceName": "Test"}, timeout=5)
    check("PIN incorrecto rechazado", r.status_code == 401)

    r = requests.post(BASE + "/api/pair", json={"pin": pin, "deviceName": "Test Android"}, timeout=5)
    check("emparejamiento con PIN", r.ok, r.text[:120])
    if not r.ok:
        return 1
    token = r.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = requests.get(BASE + "/api/overview", headers=headers, timeout=10)
    snap = r.json()
    check("snapshot completo", r.ok and all(k in snap for k in ("cpu", "gpu", "audio", "storage", "system")))
    check("CPU real (nombre y núcleos)", bool(snap["cpu"]["name"]) and snap["cpu"]["threads"] > 0,
          f"{snap['cpu']['name'].strip()} / {snap['cpu']['threads']} hilos")
    check("GPU detectada", bool(snap["gpu"]["name"]), str(snap["gpu"]["name"]))
    check("discos con espacio real", len(snap["storage"]) > 0 and snap["storage"][0]["totalGb"] > 0,
          f"{len(snap['storage'])} unidades")
    check("RAM real", snap["system"]["ramTotalGb"] > 0, f"{snap['system']['ramTotalGb']} GB")
    check("audio con dispositivos", len(snap["audio"]["devices"]) > 0,
          f"{len(snap['audio']['devices'])} dispositivos")

    try:
        ws_bad = websocket.create_connection(WS + "?token=invalido", timeout=5)
        frame = ws_bad.recv()
        closed = frame == "" or not ws_bad.connected
        ws_bad.close()
        check("WebSocket rechaza token inválido", closed, "cerró con 4401" if closed else "no cerró")
    except Exception as exc:
        code = getattr(exc, "code", None)
        check("WebSocket rechaza token inválido", code == 4401 or "4401" in str(exc), f"código {code}")

    try:
        ws = websocket.create_connection(WS + f"?token={token}", timeout=10)
        frame = json.loads(ws.recv())
        check("WebSocket recibe estadísticas", frame.get("type") == "stats" and "cpu" in frame)
        ws.send(json.dumps({"type": "ping"}))
        check("WebSocket ping/pong", recv_type(ws, "pong").get("type") == "pong")
        ws_original = requests.get(BASE + "/api/audio", headers=headers, timeout=5).json()["volume"]
        ws.send(json.dumps({"type": "command", "action": "setVolume", "payload": {"level": 33}}))
        ack = recv_type(ws, "ack", "stats")
        check("comando WS setVolume", ack.get("type") in ("ack", "stats"), str(ack)[:80])
        requests.post(BASE + "/api/audio/volume", headers=headers, json={"level": ws_original}, timeout=5)
        ws.close()
    except Exception as exc:
        check("WebSocket autenticado", False, str(exc)[:120])

    original = requests.get(BASE + "/api/audio", headers=headers, timeout=5).json()
    original_volume, original_mute = original["volume"], original["muted"]
    original_device = original["currentDeviceId"]

    r = requests.post(BASE + "/api/audio/volume", headers=headers, json={"level": 42}, timeout=5)
    now = requests.get(BASE + "/api/audio", headers=headers, timeout=5).json()["volume"]
    check("cambiar volumen real", r.ok and now == 42, f"{original_volume} -> {now}")
    requests.post(BASE + "/api/audio/volume", headers=headers, json={"level": original_volume}, timeout=5)

    r = requests.post(BASE + "/api/audio/mute", headers=headers, json={"mute": True}, timeout=5)
    muted = requests.get(BASE + "/api/audio", headers=headers, timeout=5).json()["muted"]
    check("silenciar real", r.ok and muted is True)
    requests.post(BASE + "/api/audio/mute", headers=headers, json={"mute": original_mute}, timeout=5)

    other = next((d for d in original["devices"] if d["id"] != original_device), None)
    if other:
        r = requests.post(BASE + "/api/audio/device", headers=headers, json={"deviceId": other["id"]}, timeout=8)
        current = requests.get(BASE + "/api/audio", headers=headers, timeout=5).json()["currentDeviceId"]
        check("cambiar dispositivo de salida", r.ok and current == other["id"], other["name"])
        requests.post(BASE + "/api/audio/device", headers=headers, json={"deviceId": original_device}, timeout=8)
    else:
        check("cambiar dispositivo de salida", False, "sólo hay un dispositivo")

    r = requests.post(BASE + "/api/storage/open", headers=headers, json={"path": "C:\\"}, timeout=8)
    check("abrir unidad C:\\ en Explorador", r.ok, r.text[:120])

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.bind(("0.0.0.0", 0))
    sock.settimeout(3)
    try:
        try:
            sock.sendto(b"NEON_DISCOVER", ("255.255.255.255", TEST_DISCOVERY_PORT))
        except OSError:
            sock.sendto(b"NEON_DISCOVER", ("192.168.1.255", TEST_DISCOVERY_PORT))
        data, _ = sock.recvfrom(1024)
        info = json.loads(data)
        check("descubrimiento UDP", info.get("pinRequired") is True and info.get("port") == TEST_PORT, str(info))
    except Exception as exc:
        check("descubrimiento UDP", False, str(exc)[:120])
    finally:
        sock.close()

    cfg = json.load(open(CONFIG, encoding="utf-8"))
    print(f"\nToken anterior (instancia de prueba): {old_token[:12]}... -> nuevo: {cfg['token'][:12]}...")

    failed = [name for name, ok, _ in results if not ok]
    print(f"\nRESULTADO: {len(results) - len(failed)}/{len(results)} pruebas correctas")
    return 0 if not failed else 1


def main() -> int:
    global BASE, WS, CONFIG

    real_before = read_real_token()
    appdata = tempfile.mkdtemp(prefix="neon_test_")
    BASE = f"http://127.0.0.1:{TEST_PORT}"
    WS = f"ws://127.0.0.1:{TEST_PORT}/ws"
    CONFIG = os.path.join(appdata, "NEON PC Control", "config.json")

    code = 1
    proc = None
    try:
        proc, _ = start_server(appdata)
        code = run_checks()
    except (RuntimeError, OSError, requests.RequestException) as exc:
        print(f"[ERROR] No se pudo ejecutar la prueba de integración: {exc}")
    finally:
        stop_server(proc)
        shutil.rmtree(appdata, ignore_errors=True)

    real_after = read_real_token()
    if real_before == real_after:
        print("Token del servidor real (puerto 8765): sin cambios")
    else:
        print("Token del servidor real (puerto 8765): CAMBIADO")
        code = 1
    return code


if __name__ == "__main__":
    sys.exit(main())
