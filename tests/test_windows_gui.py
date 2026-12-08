"""Pruebas permanentes de la ventana de Windows y la lógica asociada.

Ejecutar con:  python -m unittest discover -s tests -p "test_windows_gui.py" -v
No requiere servidor ni móvil: usa configuración y controladores simulados.
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from neon_server import config as cfgmod  # noqa: E402
from neon_server import gui as guimod  # noqa: E402
from neon_server import main as mainmod  # noqa: E402
from neon_server.auth import PairingManager  # noqa: E402
from neon_server.config import Config  # noqa: E402
from neon_server.gui import NeonGUI  # noqa: E402
from neon_server.hardware import lhm_status  # noqa: E402

TMP = pathlib.Path(tempfile.gettempdir())
cfgmod.CONFIG_FILE = TMP / "neon_tests_config.json"
guimod.LOG_FILE = TMP / "neon_tests_server.log"


class FakeThread:
    def start(self):
        pass

    def stop(self):
        pass


mainmod.DiscoveryService = lambda config: FakeThread()
mainmod.UsbReverseWatchdog = lambda port: FakeThread()
mainmod.find_adb = lambda: None


class FakePower:
    def __init__(self):
        self.calls = []

    def power_action(self, action, pin):
        self.calls.append(action)
        return action

    def open_drive(self, path):
        self.calls.append(path)
        return path


class FakeApp:
    def __init__(self):
        self.state = SimpleNamespace(neon=FakePower())


class FakeController:
    running = True

    def __init__(self, config):
        self.config = config
        self.profiles = []
        self.theme = None
        self.shutdown_called = False
        self.audio = []

    def set_theme(self, name):
        self.theme = name
        self.config.theme = name
        self.config.save()

    def apply_profile(self, name):
        self.profiles.append(name)
        return f"perfil {name}"

    def schedule_power(self, action, seconds):
        return "programado"

    def cancel_power(self):
        return "cancelado"

    def power_status(self):
        return {"active": False, "remaining": 0, "action": ""}

    def usb_status(self):
        return {"adbAvailable": True, "device": True, "reverse": True}

    def sensors_alive(self):
        return True

    def sensor_status(self):
        return {"task": "Ready", "mode": "Web", "sensors": 246, "cpuTemp": 41.0, "cpuPower": 16.7}

    def advanced_sensors(self):
        return {"temperatures": {"CPU": 44.0}, "fans": {"CPU Fan": 1200.0},
                "voltages": {"Core": 1.2}, "clocks": {"Core": 3600.0}, "loads": {"CPU": 10.0}}

    def run_diagnostics(self):
        return [{"name": "HTTP /api/status", "ok": True, "detail": "HTTP 200"}]

    def quick_audio(self, action):
        self.audio.append(action)
        return f"audio:{action}"

    def open_drive(self, path):
        return path

    def reinstall_sensors(self):
        return "instalador abierto"

    def shutdown(self):
        self.shutdown_called = True

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


class FakeState:
    last_snapshot = {
        "cpu": {"usage": 42.0, "temperature": 50.0, "history": [10, 20, 30, 42]},
        "gpu": {"usage": 25.0, "history": [5, 10, 25]},
        "system": {"ramPercent": 61.0, "pcName": "TEST-PC", "ip": "192.168.1.8"},
        "storage": [{"letter": "C:"}, {"letter": "D:"}],
        "alerts": [],
    }
    clients = set()


def pump(gui, predicate, timeout=4.0):
    """Atiende eventos Tk hasta que se cumple la condición o vence el tiempo."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        gui.root.update()
        if predicate():
            return True
        time.sleep(0.05)
    return bool(predicate())


class BaseTest(unittest.TestCase):
    def setUp(self):
        if cfgmod.CONFIG_FILE.exists():
            cfgmod.CONFIG_FILE.unlink()
        self.config = Config.load()
        self.gui = None

    def tearDown(self):
        if self.gui is not None:
            try:
                self.gui._shutdown_ui()
            except Exception:
                pass

    def _make_gui(self):
        controller = FakeController(self.config)
        gui = NeonGUI(self.config, controller, FakeState())
        gui.root.update()
        return gui


class TestConfigAndAuth(BaseTest):
    def test_new_fields_and_persistence(self):
        self.assertTrue(self.config.allow_pairing)
        self.assertTrue(self.config.notifications_enabled)
        self.assertEqual(self.config.theme, "hud")
        self.assertEqual(self.config.profile, "rendimiento")
        self.config.theme = "matrix"
        self.config.profile = "ahorro"
        self.config.save()
        saved = Config.load()
        self.assertEqual(saved.theme, "matrix")
        self.assertEqual(saved.profile, "ahorro")

    def test_pair_block_pin_token_and_revoke(self):
        pairing = PairingManager(self.config)
        token = pairing.pair(self.config.pin, "Movil")
        self.assertEqual(token, self.config.token)
        self.config.allow_pairing = False
        self.assertIsNone(pairing.pair(self.config.pin, "Otro"))
        self.config.allow_pairing = True
        self.assertIsNotNone(pairing.pair(self.config.pin, "Otro"))
        old = self.config.token
        self.assertNotEqual(pairing.regenerate_token(), old)
        self.assertEqual(pairing.set_pin("654321"), "654321")
        self.assertEqual(len(pairing.reset_pin()), 6)
        self.assertEqual(pairing.revoke_device(0), 1)
        self.assertNotEqual(self.config.token, old)


class TestController(BaseTest):
    def setUp(self):
        super().setUp()
        self.app = FakeApp()
        self.controller = mainmod.ServerController(self.config, self.app)
        self.controller.restart = lambda: None

    def test_settings_and_profiles(self):
        self.controller.set_interval(2.5)
        self.controller.set_alerts(True, 91, 12)
        self.controller.set_tray(False)
        self.controller.set_access_log(True)
        self.controller.set_visible_cards({"cpu": False})
        self.controller.set_allow_pairing(False)
        self.controller.set_notifications(False)
        self.controller.set_theme("red")
        self.controller.apply_profile("silencioso")
        saved = Config.load()
        self.assertEqual(saved.interval_seconds, 2.0)
        self.assertFalse(saved.alerts_enabled)
        self.assertFalse(saved.notifications_enabled)
        self.assertEqual(saved.theme, "red")
        self.assertFalse(saved.visible_cards["cpu"])

    def test_power_schedule_and_cancel(self):
        result = self.controller.schedule_power("lock", 3600)
        self.assertIn("programado", result)
        self.assertTrue(self.controller.power_status()["active"])
        self.assertIn("cancelado", self.controller.cancel_power())
        self.assertFalse(self.controller.power_status()["active"])
        self.assertEqual(self.app.state.neon.calls, [])

    def test_open_drive_and_audio(self):
        self.assertEqual(self.controller.open_drive("C:\\"), "C:\\")
        self.assertEqual(self.app.state.neon.calls[-1], "C:\\")
        self.assertIn("silenciado", self.controller.quick_audio("mute"))

    def test_usb_status_without_adb(self):
        status = self.controller.usb_status()
        self.assertFalse(status["adbAvailable"])
        self.assertFalse(status["device"])


class TestKioskAndUpdate(BaseTest):
    def test_kiosk_toggles_window(self):
        gui = None
        try:
            gui = self._make_gui()
            gui._toggle_kiosk()
            self.assertIsNotNone(gui.kiosk_window)
            gui._toggle_kiosk()
            self.assertIsNone(gui.kiosk_window)
        finally:
            if gui:
                gui.root.destroy()

    def test_update_folder_detects_new_version(self):
        import tempfile
        from pathlib import Path
        folder = Path(tempfile.mkdtemp(prefix="neon_update_"))
        (folder / "version.txt").write_text("9.9.9", encoding="utf-8")
        info = NeonGUI.check_update_folder(str(folder), "1.0.0")
        self.assertTrue(info["available"])
        self.assertEqual(info["version"], "9.9.9")
        (folder / "version.txt").write_text("1.0.0", encoding="utf-8")
        info = NeonGUI.check_update_folder(str(folder), "1.0.0")
        self.assertFalse(info["available"])


class TestWindow(BaseTest):
    def setUp(self):
        super().setUp()
        self.controller = FakeController(self.config)
        self.gui = NeonGUI(self.config, self.controller, FakeState())
        self.gui.root.update()

    def test_tabs_pin_cards_and_shortcuts(self):
        self.assertEqual(len(self.gui.notebook.tabs()), 6)
        self.assertEqual(self.gui._pin_label.cget("text"), self.config.pin)
        self.gui._toggle_pin()
        self.assertEqual(self.gui._pin_label.cget("text"), "••••••")
        self.assertGreater(len(self.gui.bars["cpu"][0].find_all()), 1)
        self.assertTrue(self.gui.root.bind("<F5>"))
        self.assertTrue(self.gui.root.bind("<F6>"))
        self.assertEqual(self.gui.vars["conn"].get(), "USB · Conectado")

    def test_theme_switch_keeps_state(self):
        self.gui.notebook.select(2)
        self.gui._theme_var.set("Claro")
        self.gui._apply_theme()
        self.gui.root.update()
        self.assertEqual(self.controller.theme, "red")
        self.assertEqual(Config.load().theme, "red")
        self.assertEqual(len(self.gui.notebook.tabs()), 6)
        self.assertEqual(self.gui.notebook.index("current"), 2)

    def test_log_colors_filter_and_export(self):
        guimod.LOG_FILE.write_text(
            "INFO servidor iniciado\nWARNING disco lleno\nERROR puerto ocupado\n", encoding="utf-8"
        )
        self.gui._refresh_log()
        self.assertTrue(self.gui._log_text.tag_ranges("error"))
        self.assertTrue(self.gui._log_text.tag_ranges("warn"))
        self.gui._log_filter.insert(0, "error")
        self.gui._refresh_log()
        visible = self.gui._log_text.get("1.0", "end-1c")
        self.assertIn("ERROR", visible)
        self.assertNotIn("WARNING", visible)
        self.gui._log_filter.delete(0, "end")

        desktop = TMP / "Desktop"
        desktop.mkdir(exist_ok=True)
        for old in desktop.glob("NEON_informe_*.txt"):
            old.unlink()
        os.environ["USERPROFILE"] = str(TMP)
        self.gui._export_report()
        report = None
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            self.gui.root.update()
            reports = list(desktop.glob("NEON_informe_*.txt"))
            if reports:
                report = max(reports, key=lambda path: path.stat().st_mtime)
                break
            time.sleep(0.05)
        self.assertIsNotNone(report)
        content = report.read_text(encoding="utf-8")
        self.assertIn("DIAGNÓSTICO", content)
        self.assertIn("HTTP /api/status", content)

    def test_sensors_and_geometry(self):
        self.gui._apply_sensor_status(
            {"task": "Ready", "mode": "Web", "sensors": 246, "cpuTemp": 41.0, "cpuPower": 16.7},
            show=False,
        )
        self.assertIn("246", self.gui.vars["sensor"].get())
        self.gui.root.geometry("800x600+5+5")
        self.gui.root.update()
        self.gui._on_close()
        self.assertIn("900x640", Config.load().window_geometry)
        self.assertTrue(self.controller.shutdown_called)


class TestHardwareStatus(BaseTest):
    def test_lhm_status_shape(self):
        info = lhm_status()
        for key in ("task", "mode", "web", "wmi", "sensors", "cpuTemp", "cpuPower"):
            self.assertIn(key, info)
        self.assertIsInstance(info["sensors"], int)


if __name__ == "__main__":
    unittest.main(verbosity=2)

