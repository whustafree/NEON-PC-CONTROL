"""Punto de entrada del servidor NEON PC CONTROL."""
from __future__ import annotations

import argparse
import json
import secrets
import socket
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import uvicorn

# Permite ejecutar tanto como módulo (`python -m neon_server.main`) como script congelado.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from neon_server import audio as audio_ctl
    from neon_server.app import create_app
    from neon_server.auth import PairingManager
    from neon_server.config import APP_NAME, LOG_FILE, VERSION, Config
    from neon_server.discovery import DiscoveryService, MAGIC
    from neon_server.gui import NeonGUI
    from neon_server.hardware import TelemetryCollector, lhm_available, lhm_status, local_ip
    from neon_server.tray import create_icon
    from neon_server.usb_watch import UsbReverseWatchdog, find_adb
else:
    from . import audio as audio_ctl
    from .app import create_app
    from .auth import PairingManager
    from .config import APP_NAME, LOG_FILE, VERSION, Config
    from .discovery import DiscoveryService, MAGIC
    from .gui import NeonGUI
    from .hardware import TelemetryCollector, lhm_available, lhm_status, local_ip
    from .tray import create_icon
    from .usb_watch import UsbReverseWatchdog, find_adb


def setup_console() -> None:
    """En el .exe sin consola redirige stdout/stderr a un archivo de log."""
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if getattr(sys, "frozen", False) and (sys.stdout is None or sys.stderr is None):
            log = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
            sys.stdout = log
            sys.stderr = log
    except Exception:
        pass


def log_error(message: str) -> None:
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as handle:
            handle.write(message + "\n")
    except Exception:
        pass


class ServerController:
    def __init__(self, config: Config, app):
        self.config = config
        self.app = app
        self.server: uvicorn.Server | None = None
        self.thread: threading.Thread | None = None
        self.lock = threading.RLock()
        self.icon = None
        self.gui = None
        self.discovery = None
        self.usb_watch = None
        self.pairing = None
        self._power_event: threading.Event | None = None
        self._power_thread: threading.Thread | None = None
        self._power_deadline = 0.0
        self._power_action = ""

    @property
    def running(self) -> bool:
        return bool(self.thread and self.thread.is_alive() and self.server and not self.server.should_exit)

    def start(self) -> None:
        with self.lock:
            if self.running:
                return
            uv_config = uvicorn.Config(
                self.app,
                host=self.config.host,
                port=self.config.port,
                log_level="warning",
                access_log=self.config.access_log,
                loop="asyncio",
                ws="auto",
            )
            self.server = uvicorn.Server(uv_config)
            self.server.should_exit = False

            def runner() -> None:
                try:
                    self.server.run()
                except Exception:
                    import traceback

                    log_error("Error en el servidor HTTP:\n" + traceback.format_exc())

            self.thread = threading.Thread(target=runner, name="neon-http", daemon=True)
            self.thread.start()

    def stop(self) -> None:
        with self.lock:
            if self.server:
                self.server.should_exit = True
            if self.thread and self.thread.is_alive():
                self.thread.join(timeout=4)
            self.server = None
            self.thread = None

    def restart(self) -> None:
        self.stop()
        time.sleep(0.3)
        self.start()

    def show_window(self) -> None:
        if self.gui:
            self.gui.show()

    def shutdown(self) -> None:
        self.stop()
        if self.discovery:
            self.discovery.stop()
        if self.usb_watch:
            self.usb_watch.stop()
        if self.icon:
            self.icon.stop()
        if self.gui:
            self.gui.destroy()

    def quit(self) -> None:
        self.shutdown()

    def copy_ip(self) -> None:
        try:
            import pyperclip  # opcional

            pyperclip.copy(local_ip())
        except Exception:
            pass

    def copy_pin(self) -> None:
        try:
            import pyperclip  # opcional

            pyperclip.copy(self.config.pin)
        except Exception:
            pass

    def toggle_startup(self) -> None:
        try:
            self.config.set_run_at_startup(not self.config.start_with_windows)
        except Exception as exc:
            print(f"No se pudo cambiar inicio automático: {exc}")

    # --------------------------------------------------------- ajustes de la GUI
    def set_interval(self, seconds: float) -> None:
        self.config.interval_seconds = max(0.25, min(60.0, float(seconds)))
        self.config.save()

    def set_alerts(self, enabled: bool, cpu_temp: float, disk_free_percent: float) -> None:
        self.config.alerts_enabled = bool(enabled)
        self.config.alert_cpu_temp = max(40.0, min(110.0, float(cpu_temp)))
        self.config.alert_disk_free_percent = max(1.0, min(50.0, float(disk_free_percent)))
        self.config.save()

    def set_tray(self, enabled: bool) -> None:
        self.config.tray = bool(enabled)
        self.config.save()

    def set_access_log(self, enabled: bool) -> None:
        self.config.access_log = bool(enabled)
        self.config.save()

    def set_visible_cards(self, visible: dict[str, bool]) -> None:
        self.config.visible_cards = {str(k): bool(v) for k, v in visible.items()}
        self.config.save()

    def set_usb_watchdog(self, enabled: bool) -> None:
        with self.lock:
            self.config.usb_watchdog = bool(enabled)
            self.config.save()
            if self.usb_watch:
                self.usb_watch.stop()
                self.usb_watch = None
            if self.config.usb_watchdog:
                watch = UsbReverseWatchdog(self.config.port)
                watch.start()
                self.usb_watch = watch

    def set_discovery(self, enabled: bool) -> None:
        with self.lock:
            self.config.discovery_enabled = bool(enabled)
            self.config.save()
            if self.discovery:
                self.discovery.stop()
                self.discovery = None
            if self.config.discovery_enabled and not self.config.usb_only:
                discovery = DiscoveryService(self.config)
                discovery.start()
                self.discovery = discovery

    def set_usb_only(self, enabled: bool) -> None:
        """Sólo cable USB: escucha en loopback y sin anuncios en la LAN."""
        with self.lock:
            self.config.usb_only = bool(enabled)
            if enabled:
                self.config.host = "127.0.0.1"
                self.config.discovery_enabled = False
                self.config.usb_watchdog = True
            else:
                self.config.host = "0.0.0.0"
                self.config.discovery_enabled = True
            self.config.save()
        self.restart()  # el host sólo se aplica al crear el servidor
        self.set_discovery(self.config.discovery_enabled)
        self.set_usb_watchdog(self.config.usb_watchdog)

    def set_allow_pairing(self, enabled: bool) -> None:
        self.config.allow_pairing = bool(enabled)
        self.config.save()

    def set_notifications(self, enabled: bool) -> None:
        self.config.notifications_enabled = bool(enabled)
        self.config.save()

    def regenerate_pin(self) -> str:
        return self.pairing.reset_pin() if self.pairing else self.config.pin

    def set_pin(self, pin: str) -> str:
        return self.pairing.set_pin(pin) if self.pairing else self.config.pin

    def regenerate_token(self) -> str:
        return self.pairing.regenerate_token() if self.pairing else self.config.token

    def revoke_device(self, index: int) -> int:
        return self.pairing.revoke_device(index) if self.pairing else len(self.config.paired_devices)

    def set_pin_lock(self, locked: bool) -> None:
        self.config.pin_locked = bool(locked)
        if locked:
            self.config.custom_pin = self.config.pin
        self.config.save()

    def set_theme(self, theme: str) -> None:
        self.config.theme = theme
        self.config.save()

    def usb_status(self) -> dict:
        """Estado del cable/reverse para el indicador de conexión de la ventana."""
        result = {"adbAvailable": False, "device": False, "reverse": False}
        adb = find_adb()
        if not adb:
            return result
        result["adbAvailable"] = True
        try:
            state = UsbReverseWatchdog._run(adb, "get-state")
            result["device"] = "device" in state.lower()
            if result["device"]:
                listing = UsbReverseWatchdog._run(adb, "reverse", "--list")
                result["reverse"] = f"tcp:{self.config.port}" in listing
        except Exception:
            pass
        return result

    def run_diagnostics(self) -> list[dict]:
        """Comprueba HTTP, WebSocket, descubrimiento UDP y el túnel USB."""
        checks: list[dict] = []
        base = f"127.0.0.1:{self.config.port}"

        try:
            with urllib.request.urlopen(f"http://{base}/api/status", timeout=3) as response:
                code = response.status
            checks.append({"name": "HTTP /api/status", "ok": code == 200, "detail": f"HTTP {code}"})
        except Exception as exc:
            checks.append({"name": "HTTP /api/status", "ok": False, "detail": str(exc)[:90]})

        try:
            import websocket

            token = urllib.parse.quote(self.config.token)
            ws = websocket.create_connection(f"ws://{base}/ws?token={token}", timeout=3)
            ws.send(json.dumps({"type": "ping"}))
            ws.recv()
            ws.close()
            checks.append({"name": "WebSocket", "ok": True, "detail": "conectado, ping/pong OK"})
        except Exception as exc:
            checks.append({"name": "WebSocket", "ok": False, "detail": str(exc)[:90]})

        if self.config.discovery_enabled and not self.config.usb_only:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.settimeout(2.0)
                sock.sendto(MAGIC, ("255.255.255.255", self.config.discovery_port))
                data, addr = sock.recvfrom(1024)
                sock.close()
                peer = json.loads(data.decode("utf-8", "replace")).get("ip", addr[0])
                checks.append({"name": "Descubrimiento UDP", "ok": True, "detail": f"respuesta de {peer}"})
            except Exception as exc:
                checks.append({"name": "Descubrimiento UDP", "ok": False, "detail": str(exc)[:90]})
        else:
            checks.append({"name": "Descubrimiento UDP", "ok": True, "detail": "omitido (está desactivado)"})

        usb = self.usb_status()
        if usb.get("adbAvailable"):
            ok = bool(usb.get("device") and usb.get("reverse"))
            detail = f"device={usb.get('device')}, reverse tcp:{self.config.port}={usb.get('reverse')}"
        else:
            ok, detail = False, "adb no encontrado"
        checks.append({"name": "Túnel USB (adb reverse)", "ok": ok, "detail": detail})
        return checks

    def sensor_status(self) -> dict:
        return lhm_status()

    def reinstall_sensors(self) -> str:
        """Abre el script de instalación de sensores como administrador."""
        script = Path(__file__).resolve().parent.parent / "instalar_sensores.bat"
        try:
            import os

            os.startfile(str(script))
            return f"Abriendo {script.name} como administrador"
        except Exception as exc:
            return f"No se pudo abrir el instalador: {exc}"

    def quick_audio(self, action: str) -> str:
        try:
            if action == "mute":
                audio_ctl.set_mute(True)
                return "Audio silenciado"
            if action == "volume20":
                audio_ctl.set_mute(False)
                audio_ctl.set_volume(20)
                return "Volumen al 20 %"
            if action == "night":
                audio_ctl.set_mute(False)
                audio_ctl.set_volume(15)
                return "Modo noche: volumen al 15 %"
            return "Acción de audio desconocida"
        except Exception as exc:
            return f"No se pudo aplicar el audio: {exc}"

    def set_audio_volume(self, level: float) -> int:
        return audio_ctl.set_volume(level)

    def set_audio_mute(self, mute: bool) -> bool:
        return audio_ctl.set_mute(mute)

    def set_audio_device(self, device_id: str) -> str:
        return audio_ctl.set_default_device(device_id)

    def apply_profile(self, name: str) -> str:
        presets = {
            "rendimiento": dict(interval=0.5, alerts=True, cpuTemp=80.0, disk=15.0, notifications=True),
            "ahorro": dict(interval=3.0, alerts=True, cpuTemp=85.0, disk=10.0, notifications=True),
            "silencioso": dict(interval=2.0, alerts=False, cpuTemp=90.0, disk=5.0, notifications=False),
        }
        if name not in presets:
            return "Perfil desconocido"
        preset = presets[name]
        self.config.profile = name
        self.config.interval_seconds = preset["interval"]
        self.config.alerts_enabled = preset["alerts"]
        self.config.alert_cpu_temp = preset["cpuTemp"]
        self.config.alert_disk_free_percent = preset["disk"]
        self.config.notifications_enabled = preset["notifications"]
        self.config.save()
        return f"Perfil {name} aplicado"

    def schedule_power(self, action: str, seconds: int) -> str:
        actions = {"shutdown": "apagado", "restart": "reinicio", "sleep": "suspensión", "lock": "bloqueo"}
        if action not in actions:
            return "Acción no válida"
        self.cancel_power()
        seconds = max(5, min(7200, int(seconds)))
        event = threading.Event()
        self._power_event = event
        self._power_action = actions[action]
        self._power_deadline = time.time() + seconds

        def runner() -> None:
            if event.wait(seconds):
                return
            try:
                self.app.state.neon.power_action(action, self.config.pin)
            except Exception as exc:
                log_error(f"No se pudo ejecutar {action} programado: {exc}")
            self._power_event = None
            self._power_thread = None

        self._power_thread = threading.Thread(target=runner, name="neon-power-timer", daemon=True)
        self._power_thread.start()
        return f"{actions[action]} programado en {seconds} s"

    def cancel_power(self) -> str:
        if self._power_event is not None:
            self._power_event.set()
            self._power_event = None
            self._power_thread = None
            return "Temporizador cancelado"
        return "No hay temporizador activo"

    def power_status(self) -> dict:
        active = bool(self._power_event and self._power_thread and self._power_thread.is_alive())
        return {
            "active": active,
            "action": self._power_action,
            "remaining": max(0, int(self._power_deadline - time.time())) if active else 0,
        }

    def sensors_alive(self) -> bool:
        return bool(lhm_available() or lhm_status()["sensors"])

    def advanced_sensors(self) -> dict:
        if __package__ in (None, ""):
            from neon_server.hardware import advanced_sensors as get_advanced
        else:
            from .hardware import advanced_sensors as get_advanced
        return get_advanced()

    def open_drive(self, path: str) -> str:
        return self.app.state.neon.open_drive(path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} v{VERSION}")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--pin", default=None, help="Fijar PIN de emparejamiento")
    parser.add_argument("--interval", type=float, default=None)
    parser.add_argument("--no-tray", action="store_true", help="No mostrar icono en la bandeja")
    parser.add_argument("--no-gui", action="store_true", help="No mostrar la ventana (solo bandeja)")
    parser.add_argument("--reset-pin", action="store_true", help="Generar un PIN nuevo")
    parser.add_argument("--minimized", action="store_true", help="Uso interno al iniciar con Windows")
    return parser.parse_args()


def main() -> None:
    setup_console()
    args = parse_args()
    config = Config.load()
    if args.host:
        config.host = args.host
    if args.port:
        config.port = args.port
    if args.pin:
        config.pin = str(args.pin).strip()
        config.custom_pin = config.pin
        config.pin_locked = True
    if args.interval:
        config.interval_seconds = max(0.25, min(60.0, args.interval))
    if args.reset_pin:
        if config.pin_locked:
            print("PIN personalizado activo: no se regenera. Cámbialo tú desde Ajustes.")
        else:
            config.pin = f"{secrets.randbelow(1_000_000):06d}"
    config.save()

    pairing = PairingManager(config)
    collector = TelemetryCollector()
    app = create_app(config, pairing, collector)
    controller = ServerController(config, app)
    controller.pairing = pairing

    if config.discovery_enabled and not config.usb_only:
        discovery = DiscoveryService(config)
        controller.discovery = discovery
        discovery.start()

    usb_watch = UsbReverseWatchdog(config.port) if config.usb_watchdog else None
    if usb_watch:
        usb_watch.start()
        controller.usb_watch = usb_watch

    controller.start()

    ip = local_ip()
    print("=" * 58)
    print(f"  {APP_NAME} v{VERSION}")
    print("=" * 58)
    print(f"  IP local      : {ip}")
    print(f"  PIN           : {config.pin}")
    print(f"  API local     : http://{ip}:{config.port}/api/status")
    print(f"  WebSocket     : ws://{ip}:{config.port}/ws?token=<TOKEN>")
    print(f"  Descubrimiento: UDP {config.discovery_port}")
    print("=" * 58)

    if not args.no_tray:
        icon = create_icon(config, controller)
        controller.icon = icon
        threading.Thread(target=icon.run, name="neon-tray", daemon=True).start()

    if not args.no_gui:
        try:
            gui = NeonGUI(config, controller, app.state.neon)
            controller.gui = gui
            gui.run()
        except Exception as exc:
            log_error(f"No se pudo iniciar la ventana: {exc}")
            if args.no_tray:
                while True:
                    time.sleep(1)
    elif args.no_tray:
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    else:
        # Sin ventana: el icono de bandeja mantiene vivo el proceso.
        while controller.icon and getattr(controller.icon, "visible", True):
            time.sleep(1)

    if usb_watch:
        usb_watch.stop()
    controller.shutdown()


if __name__ == "__main__":
    main()
