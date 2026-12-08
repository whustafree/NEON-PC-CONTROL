"""Aplicación FastAPI: REST + WebSocket, autenticación y difusión de telemetría."""
from __future__ import annotations

import asyncio
import json
import math
import os
import platform
import re
import subprocess
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

from . import audio as audio_ctl
from . import history as history_store
from . import remote as remote_ctl
from .auth import PairingManager
from .config import APP_NAME, VERSION, Config
from .hardware import TelemetryCollector

_DRIVE_RE = re.compile(r"^[A-Za-z]:\\?$")
_CREATE_NO_WINDOW = 0x08000000

POWER_COMMANDS: dict[str, list[str]] = {
    "shutdown": ["shutdown.exe", "/s", "/t", "5", "/f"],
    "restart": ["shutdown.exe", "/r", "/t", "5", "/f"],
    "sleep": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
    "lock": ["rundll32.exe", "user32.dll,LockWorkStation"],
}


class PairRequest(BaseModel):
    pin: str
    deviceName: str = "Dispositivo Android"


class VolumeRequest(BaseModel):
    level: float


class MuteRequest(BaseModel):
    mute: bool


class DeviceRequest(BaseModel):
    deviceId: str


class PathRequest(BaseModel):
    path: str


class IntervalRequest(BaseModel):
    intervalSeconds: float


class StartupRequest(BaseModel):
    enabled: bool


class PowerRequest(BaseModel):
    action: str
    pin: str = ""


class AlertsRequest(BaseModel):
    enabled: bool
    cpuTemp: float
    diskFreePercent: float


class InputRequest(BaseModel):
    type: str
    x: float | None = None
    y: float | None = None
    button: str | None = None
    key: str | None = None


class AppState:
    def __init__(self, config: Config, pairing: PairingManager, collector: TelemetryCollector):
        self.config = config
        self.pairing = pairing
        self.collector = collector
        self.clients: set[WebSocket] = set()
        self._send_locks: dict[WebSocket, asyncio.Lock] = {}
        self.last_snapshot: dict[str, Any] | None = None
        self.broadcast_task: asyncio.Task | None = None
        self.sampler_task: asyncio.Task | None = None

    def _alerts(self, snap: dict) -> list[dict]:
        if not self.config.alerts_enabled:
            return []
        alerts: list[dict] = []
        cpu = snap.get("cpu") or {}
        temperature = cpu.get("temperature")
        threshold = self.config.alert_cpu_temp
        if temperature is not None and temperature >= threshold:
            critical = temperature >= threshold + 10
            alerts.append(
                {
                    "id": "cpu-temp",
                    "level": "critical" if critical else "warning",
                    "title": "CPU caliente",
                    "message": f"{temperature:.0f} °C supera el umbral de {threshold:.0f} °C",
                }
            )
        free_limit = self.config.alert_disk_free_percent
        for drive in snap.get("storage") or []:
            total = drive.get("totalGb") or 0
            free = drive.get("freeGb")
            percent = (free / total * 100) if total and free is not None else (100 - (drive.get("percent") or 0))
            if percent <= free_limit:
                letter = drive.get("letter") or "?"
                alerts.append(
                    {
                        "id": f"disk-{letter}",
                        "level": "critical" if percent < free_limit / 2 else "warning",
                        "title": f"Poco espacio en {letter}:",
                        "message": f"Quedan {free:.1f} GB libres ({percent:.0f}%)" if free is not None else f"Sólo {percent:.0f}% libre",
                    }
                )
        return alerts

    def build_snapshot(self) -> dict:
        audio = audio_ctl.audio_snapshot()
        snap = self.collector.snapshot(
            connected_clients=len(self.clients),
            interval=self.config.interval_seconds,
            audio=audio,
        )
        snap["alerts"] = self._alerts(snap)
        history_store.add_sample(snap)
        self.last_snapshot = snap
        return snap

    async def safe_send(self, client: WebSocket, message: str) -> bool:
        lock = self._send_locks.setdefault(client, asyncio.Lock())
        try:
            async with lock:
                await client.send_text(message)
            return True
        except Exception:
            self.clients.discard(client)
            self._send_locks.pop(client, None)
            return False

    async def sampler(self) -> None:
        """Mantiene la última lectura siempre disponible (GUI, REST y WebSocket)."""
        while True:
            try:
                await asyncio.to_thread(self.build_snapshot)
            except Exception:
                pass
            await asyncio.sleep(max(0.2, self.config.interval_seconds))

    async def broadcaster(self) -> None:
        while True:
            await asyncio.sleep(max(0.2, self.config.interval_seconds))
            if not self.clients or not self.last_snapshot:
                continue
            try:
                message = json.dumps(self.last_snapshot, ensure_ascii=False)
            except Exception:
                continue
            await asyncio.gather(
                *(self.safe_send(client, message) for client in list(self.clients)),
                return_exceptions=True,
            )

    def start_background(self) -> None:
        if self.sampler_task is None or self.sampler_task.done():
            self.sampler_task = asyncio.create_task(self.sampler())
        if self.broadcast_task is None or self.broadcast_task.done():
            self.broadcast_task = asyncio.create_task(self.broadcaster())

    def stop_background(self) -> None:
        for task in (self.sampler_task, self.broadcast_task):
            if task and not task.done():
                task.cancel()

    def open_drive(self, path: str) -> str:
        normalized = path.strip().replace("/", "\\")
        if not _DRIVE_RE.match(normalized):
            raise ValueError("Sólo se pueden abrir unidades de disco (por ejemplo C:\\)")
        target = normalized[:2] + "\\"
        if not os.path.exists(target):
            raise ValueError(f"La unidad {target} no existe")
        os.startfile(target)  # Abre el Explorador en la raíz de la unidad.
        return target

    def power_action(self, action: str, pin: str) -> str:
        if action not in POWER_COMMANDS:
            raise ValueError("Acción de energía no válida")
        if not self.pairing.verify_pin(pin):
            raise PermissionError("PIN incorrecto")
        subprocess.Popen(POWER_COMMANDS[action], creationflags=_CREATE_NO_WINDOW)
        return action


def create_app(config: Config, pairing: PairingManager, collector: TelemetryCollector) -> FastAPI:
    state = AppState(config, pairing, collector)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        state.start_background()
        try:
            yield
        finally:
            state.stop_background()

    app = FastAPI(title=APP_NAME, version=VERSION, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.neon = state

    def require_token(authorization: str | None = Header(default=None)) -> None:
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(401, "Token requerido")
        if not pairing.verify(authorization[7:].strip()):
            raise HTTPException(401, "Token inválido")

    @app.get("/", response_class=HTMLResponse)
    async def setup_page() -> str:
        ip = collector._system(len(state.clients), config.interval_seconds).get("ip", "")
        return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{APP_NAME} · Emparejamiento</title><style>
body{{background:#080a0f;color:#dfefff;font-family:Segoe UI,system-ui;margin:0;display:grid;place-items:center;min-height:100vh}}
.card{{background:#0d121c;border:1px solid #00e5ff55;border-radius:18px;padding:36px;box-shadow:0 0 32px #00e5ff22;width:min(520px,90vw)}}
h1{{color:#00e5ff;text-shadow:0 0 16px #00e5ff88;margin:0 0 6px;font-size:28px}} .pin{{font-size:56px;letter-spacing:12px;color:#ff1744;text-shadow:0 0 22px #ff174488;margin:24px 0}}
small{{color:#7f93a8}} code{{color:#00e5ff}} .row{{margin:10px 0}}
</style></head><body><div class="card"><h1>NEON PC CONTROL</h1>
<small>Servidor activo en {ip}:{config.port}</small><div class="pin">{config.pin}</div>
<div class="row">Introduce este <b>PIN</b> en la app Android para vincular el equipo.</div>
<div class="row">Equipo: <code>{collector._identity_cpu.get('name', 'PC')}</code></div>
<div class="row"><small> Versión {VERSION} · No compartas este PIN fuera de tu red local.</small></div>
</div></body></html>"""

    @app.get("/api/status")
    async def status() -> dict:
        return {
            "app": APP_NAME,
            "version": VERSION,
            "pcName": platform.node(),
            "port": config.port,
            "requiresPairing": not bool(config.paired_devices),
            "paired": bool(config.paired_devices),
            "pairedDevices": len(config.paired_devices),
            "pairingAllowed": config.allow_pairing,
            "timestamp": int(time.time()),
        }

    @app.get("/api/discover")
    async def discover_hint() -> dict:
        return {"name": platform.node(), "port": config.port, "version": VERSION}

    @app.post("/api/pair")
    async def pair(req: PairRequest) -> dict:
        token = await asyncio.to_thread(pairing.pair, req.pin, req.deviceName)
        if not token:
            detail = (
                "Vinculaciones bloqueadas desde el panel de Windows"
                if not config.allow_pairing
                else "PIN incorrecto o bloqueo temporal por intentos fallidos"
            )
            raise HTTPException(401, detail)
        return {"token": token, "pcName": platform.node()}

    @app.get("/api/overview")
    async def overview(_: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        return await asyncio.to_thread(state.build_snapshot)

    @app.get("/api/cpu")
    async def cpu(_: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        snap = state.last_snapshot or await asyncio.to_thread(state.build_snapshot)
        return snap["cpu"]

    @app.get("/api/gpu")
    async def gpu(_: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        snap = state.last_snapshot or await asyncio.to_thread(state.build_snapshot)
        return snap["gpu"]

    @app.get("/api/audio")
    async def get_audio(_: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        return await asyncio.to_thread(audio_ctl.audio_snapshot)

    @app.get("/api/storage")
    async def storage(_: str | None = Header(default=None, alias="Authorization")) -> list[dict]:
        require_token(_)
        snap = state.last_snapshot or await asyncio.to_thread(state.build_snapshot)
        return snap["storage"]

    @app.get("/api/system")
    async def system(_: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        snap = state.last_snapshot or await asyncio.to_thread(state.build_snapshot)
        return snap["system"]

    @app.post("/api/audio/volume")
    async def volume(req: VolumeRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        level = await asyncio.to_thread(audio_ctl.set_volume, req.level)
        return {"ok": True, "level": level}

    @app.post("/api/audio/mute")
    async def mute(req: MuteRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        value = await asyncio.to_thread(audio_ctl.set_mute, req.mute)
        return {"ok": True, "mute": value}

    @app.post("/api/audio/device")
    async def device(req: DeviceRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        result = await asyncio.to_thread(audio_ctl.set_default_device, req.deviceId)
        return {"ok": True, "currentDeviceId": result}

    @app.post("/api/storage/open")
    async def open_drive(req: PathRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        try:
            target = await asyncio.to_thread(state.open_drive, req.path)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        except Exception as exc:
            raise HTTPException(500, f"No se pudo abrir la unidad: {exc}")
        return {"ok": True, "path": target}

    @app.post("/api/settings/interval")
    async def interval(req: IntervalRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        config.interval_seconds = max(0.25, min(60.0, float(req.intervalSeconds)))
        config.save()
        return {"ok": True, "intervalSeconds": config.interval_seconds}

    @app.post("/api/settings/startup")
    async def startup(req: StartupRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        await asyncio.to_thread(config.set_run_at_startup, req.enabled)
        return {"ok": True, "startWithWindows": config.start_with_windows}

    @app.post("/api/system/power")
    async def power(req: PowerRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        try:
            action = await asyncio.to_thread(state.power_action, req.action, req.pin)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        except PermissionError as exc:
            raise HTTPException(401, str(exc))
        except Exception as exc:
            raise HTTPException(500, f"No se pudo ejecutar la acción: {exc}")
        return {"ok": True, "action": action}

    @app.get("/api/settings/alerts")
    async def get_alerts(_: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        return {
            "enabled": config.alerts_enabled,
            "cpuTemp": config.alert_cpu_temp,
            "diskFreePercent": config.alert_disk_free_percent,
        }

    @app.post("/api/settings/alerts")
    async def set_alerts(req: AlertsRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        config.alerts_enabled = bool(req.enabled)
        config.alert_cpu_temp = max(40.0, min(110.0, float(req.cpuTemp)))
        config.alert_disk_free_percent = max(1.0, min(50.0, float(req.diskFreePercent)))
        config.save()
        return {
            "ok": True,
            "enabled": config.alerts_enabled,
            "cpuTemp": config.alert_cpu_temp,
            "diskFreePercent": config.alert_disk_free_percent,
        }

    @app.get("/api/history")
    async def history(range: str = Query("1h"), _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        return await asyncio.to_thread(history_store.query_history, range)

    @app.get("/api/screenshot")
    async def screenshot(
        _: str | None = Header(default=None, alias="Authorization"),
        quality: int = Query(80, ge=10, le=100),
    ) -> Response:
        require_token(_)
        try:
            jpeg = await asyncio.to_thread(remote_ctl.capture_screenshot, quality)
        except Exception as exc:
            raise HTTPException(500, f"No se pudo capturar la pantalla: {exc}")
        return Response(content=jpeg, media_type="image/jpeg")

    @app.post("/api/input")
    async def remote_input(req: InputRequest, _: str | None = Header(default=None, alias="Authorization")) -> dict:
        require_token(_)
        action = req.type
        try:
            if action == "move":
                if req.x is None or req.y is None:
                    raise ValueError("move requiere x e y")
                if not (math.isfinite(req.x) and math.isfinite(req.y)) or not (0.0 <= req.x <= 1.0 and 0.0 <= req.y <= 1.0):
                    raise ValueError("x e y deben estar entre 0 y 1")
                await asyncio.to_thread(remote_ctl.move_mouse, req.x, req.y)
            elif action == "click":
                if req.button is None or req.button not in remote_ctl.BUTTONS:
                    raise ValueError("button debe ser 'left' o 'right'")
                await asyncio.to_thread(remote_ctl.click, req.button)
            elif action == "key":
                if req.key is None or req.key not in remote_ctl.VK_KEYS:
                    raise ValueError("key no válida")
                await asyncio.to_thread(remote_ctl.press_key, req.key)
            else:
                raise ValueError("type debe ser 'move', 'click' o 'key'")
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        except Exception as exc:
            raise HTTPException(500, f"No se pudo ejecutar la acción: {exc}")
        return {"ok": True, "action": action}

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket, token: str | None = None) -> None:
        await websocket.accept()
        if not pairing.verify(token):
            await websocket.close(code=4401, reason="Token inválido")
            return
        state.clients.add(websocket)
        try:
            snap = await asyncio.to_thread(state.build_snapshot)
            await state.safe_send(websocket, json.dumps(snap, ensure_ascii=False))
            while True:
                raw = await websocket.receive_text()
                try:
                    msg = json.loads(raw)
                except Exception:
                    await state.safe_send(websocket, json.dumps({"type": "error", "message": "JSON inválido"}))
                    continue
                kind = msg.get("type")
                if kind == "ping":
                    await state.safe_send(websocket, json.dumps({"type": "pong"}))
                    continue
                if kind != "command":
                    continue
                action = msg.get("action")
                payload = msg.get("payload") or {}
                try:
                    if action == "setVolume":
                        value = await asyncio.to_thread(audio_ctl.set_volume, payload.get("level", 0))
                        reply = {"type": "ack", "action": action, "level": value}
                    elif action == "setMute":
                        value = await asyncio.to_thread(audio_ctl.set_mute, payload.get("mute", False))
                        reply = {"type": "ack", "action": action, "mute": value}
                    elif action == "setDevice":
                        value = await asyncio.to_thread(audio_ctl.set_default_device, payload.get("deviceId", ""))
                        reply = {"type": "ack", "action": action, "deviceId": value}
                    elif action == "openDrive":
                        value = await asyncio.to_thread(state.open_drive, payload.get("path", ""))
                        reply = {"type": "ack", "action": action, "path": value}
                    elif action == "power":
                        value = await asyncio.to_thread(
                            state.power_action,
                            payload.get("action", ""),
                            payload.get("pin", ""),
                        )
                        reply = {"type": "ack", "action": action, "actionDone": value}
                    else:
                        reply = {"type": "error", "message": f"Acción desconocida: {action}"}
                except Exception as exc:
                    reply = {"type": "error", "action": action, "message": str(exc)}
                await state.safe_send(websocket, json.dumps(reply, ensure_ascii=False))
        except WebSocketDisconnect:
            pass
        except Exception:
            pass
        finally:
            state.clients.discard(websocket)
            state._send_locks.pop(websocket, None)

    return app
