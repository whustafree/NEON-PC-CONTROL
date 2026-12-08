"""Telemetría real del hardware de Windows (CPU, GPU, RAM, discos, sistema).

Los datos se obtienen de psutil, WMI (vía PowerShell) y nvidia-smi.
Los campos que el hardware no expone se devuelven como None (la app muestra N/D).
"""
from __future__ import annotations

import csv
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.request
from collections import deque
from pathlib import Path

import psutil

from .config import VERSION

_CREATE_NO_WINDOW = 0x08000000
_MAX_HISTORY = 60


def _run(command: list[str], timeout: int = 8) -> str:
    proc = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=timeout,
        creationflags=_CREATE_NO_WINDOW,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"exit {proc.returncode}")
    return proc.stdout.strip()


def _ps(script: str, timeout: int = 10) -> str:
    return _run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            script,
        ],
        timeout,
    )


def _ps_json(script: str, timeout: int = 10):
    raw = _ps(script, timeout)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _number(value, cast=float):
    try:
        if value is None or value == "" or str(value).upper() in ("N/A", "NA", "NULL"):
            return None
        return cast(str(value).strip())
    except Exception:
        return None


# --------------------------------------------------------------------------
# Información estática (se consulta una sola vez)
# --------------------------------------------------------------------------

def cpu_identity() -> dict:
    result = {
        "name": platform.processor() or "Procesador desconocido",
        "coresPhysical": psutil.cpu_count(logical=False) or 0,
        "threads": psutil.cpu_count(logical=True) or 0,
        "maxGhz": None,
    }
    try:
        data = _ps_json(
            "Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores,"
            "NumberOfLogicalProcessors,MaxClockSpeed | ConvertTo-Json -Compress"
        )
        data = _as_list(data)
        if data:
            item = data[0]
            result["name"] = item.get("Name") or result["name"]
            result["coresPhysical"] = item.get("NumberOfCores") or result["coresPhysical"]
            result["threads"] = item.get("NumberOfLogicalProcessors") or result["threads"]
            result["maxGhz"] = _number(item.get("MaxClockSpeed"), lambda x: round(float(x) / 1000, 2))
    except Exception:
        pass
    return result


def _nvidia_smi_path() -> str | None:
    found = shutil.which("nvidia-smi")
    if found:
        return found
    for candidate in (
        Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        / "NVIDIA Corporation"
        / "NVSMI"
        / "nvidia-smi.exe",
    ):
        if candidate.exists():
            return str(candidate)
    return None


def gpu_identity() -> dict:
    result = {"name": None, "vendor": None, "vramTotalMb": None, "note": None}
    try:
        controllers = _as_list(
            _ps_json(
                "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,"
                "VideoProcessor,DriverVersion | ConvertTo-Json -Compress"
            )
        )
        # Prioriza la GPU discreta: nvidia-smi / AMD / Intel frente a Microsoft Basic.
        preferred = None
        for item in controllers:
            name = item.get("Name") or ""
            low = name.lower()
            if "nvidia" in low or "geforce" in low or "rtx" in low or "gtx" in low or "quadro" in low:
                preferred = (item, "NVIDIA")
                break
            if "amd" in low or "radeon" in low:
                preferred = preferred or (item, "AMD")
            if "intel" in low and "uhd" not in low and "hd graphics" not in low:
                preferred = preferred or (item, "Intel")
        if not preferred and controllers:
            low = str(controllers[0].get("Name", "")).lower()
            vendor = "NVIDIA" if "nvidia" in low else "AMD" if "amd" in low else "Intel" if "intel" in low else "Otro"
            preferred = (controllers[0], vendor)
        if preferred:
            item, vendor = preferred
            result["name"] = item.get("Name")
            result["vendor"] = vendor
            ram = _number(item.get("AdapterRAM"))
            if ram:
                result["vramTotalMb"] = round(ram / (1024 * 1024))
    except Exception as exc:
        result["note"] = f"No se pudo consultar WMI: {exc}"
    return result


def disk_identity() -> dict[str, dict]:
    """Devuelve {letra: {type, busType, model, label, removable}}."""
    mapping: dict[str, dict] = {}
    try:
        parts = _as_list(
            _ps_json(
                "Get-Partition | Where-Object { $_.DriveLetter } | ForEach-Object { "
                "$num = $_.DiskNumber; "
                "$disk = Get-PhysicalDisk | Where-Object { $_.DeviceId -eq [string]$num } | Select-Object -First 1; "
                "[pscustomobject]@{ Letter = $_.DriveLetter; MediaType = $disk.MediaType; "
                "BusType = $disk.BusType; Model = $disk.FriendlyName } } | ConvertTo-Json -Compress"
            )
        )
        for item in parts:
            letter = str(item.get("Letter") or "").upper()
            if letter:
                mapping[letter] = {
                    "type": item.get("MediaType"),
                    "busType": str(item.get("BusType") or "") or None,
                    "model": item.get("Model"),
                }
    except Exception:
        pass
    try:
        volumes = _as_list(
            _ps_json(
                "Get-Volume | Where-Object { $_.DriveLetter } | Select-Object DriveLetter,"
                "DriveType,FileSystemLabel,FileSystemType | ConvertTo-Json -Compress"
            )
        )
        for item in volumes:
            letter = str(item.get("DriveLetter") or "").upper()
            if not letter:
                continue
            entry = mapping.setdefault(letter, {"type": None, "busType": None, "model": None})
            if not entry.get("type"):
                drive_type = item.get("DriveType")
                entry["type"] = (
                    "Fijo" if drive_type == "Fixed"
                    else "USB" if drive_type == "Removable"
                    else drive_type
                )
            entry["label"] = item.get("FileSystemLabel") or None
            entry["fileSystem"] = item.get("FileSystemType")
    except Exception:
        pass
    return mapping


# Datos SMART: se consultan poco (caché de 60 s) porque son costosos y casi
# estáticos. Si PowerShell no está disponible se devuelve un dict vacío.
_SMART_CACHE_SECONDS = 60
_smart_info_time = 0.0
_smart_info: dict[str, dict] = {}


def _smart_int(value):
    """Normaliza a int tolerando tanto '1234' como '1234.0' desde PowerShell."""
    return _number(value, lambda x: int(float(x)))


def smart_identity() -> dict[str, dict]:
    """Devuelve {letra: {health, temperatureC, powerOnHours, wear,
    readErrors, writeErrors, startStopCycles}} con caché de 60 s.

    Los campos que el hardware no expone se devuelven como None.
    """
    global _smart_info_time, _smart_info
    now = time.time()
    if now - _smart_info_time < _SMART_CACHE_SECONDS:
        return _smart_info
    _smart_info_time = now

    mapping: dict[str, dict] = {}
    try:
        partitions = _as_list(
            _ps_json(
                "Get-Partition | Where-Object { $_.DriveLetter } | "
                "Select-Object DriveLetter,DiskNumber | ConvertTo-Json -Compress"
            )
        )
        disks = _as_list(
            _ps_json(
                "Get-PhysicalDisk | Select-Object DeviceId,FriendlyName,HealthStatus "
                "| ConvertTo-Json -Compress"
            )
        )
        counters = _as_list(
            _ps_json(
                "Get-PhysicalDisk | Get-StorageReliabilityCounter | Select-Object DeviceId,"
                "Temperature,TemperatureMax,ReadErrorsTotal,WriteErrorsTotal,Wear,"
                "PowerOnHours,StartStopCycleCount,LoadUnloadCycleCount "
                "| ConvertTo-Json -Compress"
            )
        )

        health_by_id: dict[str, str | None] = {}
        for disk in disks:
            device_id = str(disk.get("DeviceId") or "").strip()
            if not device_id:
                continue
            health = disk.get("HealthStatus")
            health_by_id[device_id] = str(health).strip() if health else None

        counter_by_id: dict[str, dict] = {}
        for counter in counters:
            device_id = str(counter.get("DeviceId") or "").strip()
            if device_id:
                counter_by_id[device_id] = counter

        for part in partitions:
            letter = str(part.get("DriveLetter") or "").upper().strip()
            if not letter:
                continue
            disk_number = part.get("DiskNumber")
            device_id = "" if disk_number is None else str(disk_number).strip()
            counter = counter_by_id.get(device_id, {})

            temperature = _number(counter.get("Temperature"))
            if temperature is not None and temperature > 200:  # Kelvin -> Celsius
                temperature -= 273.15
            wear = _number(counter.get("Wear"))
            if wear is not None and wear <= 1:  # 0-1 -> 0-100
                wear *= 100

            mapping[letter] = {
                "health": health_by_id.get(device_id),
                "temperatureC": round(temperature, 1) if temperature is not None else None,
                "powerOnHours": _smart_int(counter.get("PowerOnHours")),
                "wear": round(wear, 1) if wear is not None else None,
                "readErrors": _smart_int(counter.get("ReadErrorsTotal")),
                "writeErrors": _smart_int(counter.get("WriteErrorsTotal")),
                "startStopCycles": _smart_int(counter.get("StartStopCycleCount")),
            }
    except Exception:
        pass

    _smart_info = mapping
    return mapping


def local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"
    finally:
        sock.close()


# --------------------------------------------------------------------------
# Sensores dinámicos
# --------------------------------------------------------------------------

def _lhm_web_sensors() -> list[dict]:
    """Lee el servidor web local de LibreHardwareMonitor (localhost:8085/data.json)."""
    sensors: list[dict] = []

    def walk(node: dict) -> None:
        if not isinstance(node, dict):
            return
        name = node.get("Text") or node.get("Name")
        # LibreHardwareMonitor web usa "Type"; WMI usa "SensorType".
        sensor_type = node.get("Type") or node.get("SensorType")
        raw = node.get("Value")
        if name and sensor_type and raw is not None:
            match = re.search(r"[-+]?\d+(?:[.,]\d+)?", str(raw))
            value = match.group(0).replace(",", ".") if match else None
            sensors.append({"Name": name, "SensorType": sensor_type, "Value": value})
        for child in node.get("Children") or []:
            walk(child)

    try:
        with urllib.request.urlopen("http://127.0.0.1:8085/data.json", timeout=2) as response:
            payload = json.load(response)
        walk(payload.get("Root", payload))
    except Exception:
        return []
    return sensors


def lhm_status() -> dict:
    """Estado de LibreHardwareMonitor para el panel de diagnóstico de Windows."""
    result = {
        "task": "No encontrada",
        "mode": "Sin datos",
        "web": False,
        "wmi": False,
        "sensors": 0,
        "cpuTemp": None,
        "cpuPower": None,
    }
    try:
        output = _run(["schtasks", "/query", "/tn", "NEON-LHM", "/fo", "csv", "/nh"], timeout=5)
        if output.strip():
            row = next(csv.reader([output.strip().splitlines()[0]]), [])
            if len(row) > 3:
                result["task"] = row[3].strip()
    except Exception:
        pass

    sensors = _lhm_web_sensors()
    if sensors:
        result.update(web=True, mode="Servidor web local")
    else:
        try:
            sensors = _as_list(
                _ps_json(
                    "Get-CimInstance -Namespace root/LibreHardwareMonitor -ClassName Sensor "
                    "-ErrorAction SilentlyContinue | Select-Object Name,Parent,SensorType,Value "
                    "| ConvertTo-Json -Compress",
                    timeout=6,
                )
            )
            if sensors:
                result.update(wmi=True, mode="WMI")
        except Exception:
            sensors = []
    result["sensors"] = len(sensors)
    result["cpuTemp"] = cpu_temperature(sensors)
    result["cpuPower"] = _lhm_value(
        sensors, ("Package", "CPU Package", "CPU Total", "CPU Power"), "Power"
    )
    return result


def advanced_sensors() -> dict:
    """Sensores adicionales de LibreHardwareMonitor (placa, ventiladores, voltajes, clocks).

    Se devuelven agrupados por tipo para que la ventana muestre los básicos siempre y los
    avanzados solo al ampliar la información.
    """
    result = {"temperatures": {}, "fans": {}, "voltages": {}, "clocks": {}, "loads": {}}
    for sensor in _lhm_web_sensors():
        name = str(sensor.get("Name") or "").strip()
        sensor_type = str(sensor.get("SensorType") or "").strip()
        value = _number(sensor.get("Value"))
        if not name or value is None:
            continue
        if sensor_type == "Temperature":
            result["temperatures"][name] = round(value, 1)
        elif sensor_type == "Fan":
            result["fans"][name] = round(value, 0)
        elif sensor_type == "Voltage":
            result["voltages"][name] = round(value, 3)
        elif sensor_type == "Clock":
            result["clocks"][name] = round(value, 0)
        elif sensor_type == "Load":
            result["loads"][name] = round(value, 1)
    return result


def lhm_available() -> bool:
    try:
        with urllib.request.urlopen("http://127.0.0.1:8085/", timeout=1) as response:
            return response.status == 200
    except Exception:
        try:
            return bool(_ps_json("Get-CimInstance -Namespace root/LibreHardwareMonitor -ClassName Sensor -ErrorAction SilentlyContinue | Select-Object -First 1 Name | ConvertTo-Json -Compress", 3))
        except Exception:
            return False


def _lhm_sensors() -> list[dict]:
    """Sensores de LibreHardwareMonitor: servidor web local, luego WMI."""
    sensors = _lhm_web_sensors()
    if sensors:
        return sensors
    try:
        data = _ps_json(
            "Get-CimInstance -Namespace root/LibreHardwareMonitor -ClassName Sensor "
            "-ErrorAction SilentlyContinue | Select-Object Name,Parent,SensorType,Value "
            "| ConvertTo-Json -Compress",
            timeout=6,
        )
        return _as_list(data)
    except Exception:
        return []


def _lhm_value(sensors: list[dict], names: tuple[str, ...], sensor_type: str | None = None) -> float | None:
    for sensor in sensors:
        name = str(sensor.get("Name") or "")
        if not any(n.lower() in name.lower() for n in names):
            continue
        if sensor_type and str(sensor.get("SensorType") or "").lower() != sensor_type.lower():
            continue
        value = _number(sensor.get("Value"))
        if value is not None:
            return value
    return None


def cpu_temperature(sensors: list[dict]) -> float | None:
    value = _lhm_value(
        sensors,
        ("CPU Package", "CPU Total", "Core Max", "CPU"),
        "Temperature",
    )
    if value is not None:
        return round(value, 1)
    try:
        data = _as_list(
            _ps_json(
                "Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature "
                "-ErrorAction SilentlyContinue | Select-Object -First 1 CurrentTemperature "
                "| ConvertTo-Json -Compress",
                timeout=5,
            )
        )
        if data:
            kelvin_tenths = _number(data[0].get("CurrentTemperature"))
            if kelvin_tenths and kelvin_tenths > 0:
                return round(kelvin_tenths / 10.0 - 273.15, 1)
    except Exception:
        pass
    return None


def nvidia_stats() -> dict | None:
    exe = _nvidia_smi_path()
    if not exe:
        return None
    try:
        raw = _run(
            [
                exe,
                "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total,"
                "clocks.sm,fan.speed,power.draw",
                "--format=csv,noheader,nounits",
            ],
            timeout=6,
        )
        line = raw.splitlines()[0]
        fields = [x.strip() for x in line.split(",")]
        if len(fields) < 8:
            return None
        return {
            "name": fields[0],
            "vendor": "NVIDIA",
            "usage": _number(fields[1]),
            "temperature": _number(fields[2]),
            "vramUsedMb": _number(fields[3], int),
            "vramTotalMb": _number(fields[4], int),
            "frequencyMhz": _number(fields[5]),
            "fanPercent": _number(fields[6]),
            "powerWatts": _number(fields[7]),
        }
    except Exception:
        return None


class TelemetryCollector:
    """Único punto de muestreo: evita llamadas concurrentes a contadores de psutil."""

    def __init__(self):
        self._lock = threading.RLock()
        self._cpu_history: deque[float] = deque(maxlen=_MAX_HISTORY)
        self._gpu_history: deque[float] = deque(maxlen=_MAX_HISTORY)
        self._last_cpu_times = None
        self._last_cpu_stamp = time.time()
        self._last_core_times = None
        self._identity_cpu = cpu_identity()
        self._identity_gpu = gpu_identity()
        self._disk_info_time = 0.0
        self._disk_info: dict[str, dict] = {}
        self._smart_info_time = 0.0
        self._smart_info: dict[str, dict] = {}

    def _cpu_usage(self) -> tuple[float, list[float]]:
        now = time.time()
        times = psutil.cpu_times()
        core_times = psutil.cpu_times(percpu=True)
        elapsed = now - self._last_cpu_stamp
        total = sum(times)
        if self._last_cpu_times is not None and elapsed > 0:
            # psutil.cpu_percent(): ocupado = (total - idle) / tiempo_disponible.
            # Incluir el tiempo idle en "total" daría siempre 100 %.
            delta = total - sum(self._last_cpu_times)
            idle_delta = times.idle - self._last_cpu_times.idle
            busy = max(0.0, delta - idle_delta)
            available = elapsed * max(1, len(core_times))
            usage = max(0.0, min(100.0, busy / available * 100))
            cores = []
            if self._last_core_times and len(self._last_core_times) == len(core_times):
                for before, after in zip(self._last_core_times, core_times):
                    core_busy = (sum(after) - sum(before)) - (after.idle - before.idle)
                    cores.append(
                        max(0.0, min(100.0, core_busy / elapsed * 100))
                    )
        else:
            usage = 0.0
            cores = [0.0] * len(core_times)
        self._last_cpu_times = times
        self._last_core_times = core_times
        self._last_cpu_stamp = now
        return round(usage, 1), [round(x, 1) for x in cores]

    def _cpu(self, sensors: list[dict]) -> dict:
        usage, cores = self._cpu_usage()
        freq = None
        try:
            current = psutil.cpu_freq()
            if current and current.current:
                freq = round(current.current / 1000, 2)
        except Exception:
            pass
        if freq is None and self._identity_cpu.get("maxGhz"):
            freq = self._identity_cpu["maxGhz"]
        cpu = dict(self._identity_cpu)
        cpu.update(
            {
                "usage": usage,
                "temperature": cpu_temperature(sensors),
                "frequencyGhz": freq,
                "powerWatts": next(
                    (
                        _number(sensor.get("Value"))
                        for sensor in sensors
                        if str(sensor.get("SensorType") or "").lower() == "power"
                        and str(sensor.get("Name") or "").strip().lower() in ("package", "cpu package", "cpu total", "cpu power")
                    ),
                    None,
                ),
                "perCore": cores,
                "history": list(self._cpu_history),
            }
        )
        self._cpu_history.append(usage)
        return cpu

    def _gpu(self, sensors: list[dict]) -> dict:
        stats = nvidia_stats()
        if stats is None:
            gpu = dict(self._identity_gpu)
            gpu.update(
                {
                    "usage": _lhm_value(sensors, ("GPU Core", "GPU 3D", "GPU"), "Load"),
                    "temperature": _lhm_value(sensors, ("GPU Core", "GPU"), "Temperature"),
                    "vramUsedMb": _lhm_value(sensors, ("GPU Memory Used",), "SmallData"),
                    "frequencyMhz": _lhm_value(sensors, ("GPU Core",), "Clock"),
                    "fanPercent": _lhm_value(sensors, ("GPU Fan",), "Control")
                    or _lhm_value(sensors, ("GPU Fan",), "Load"),
                    "powerWatts": _lhm_value(sensors, ("GPU Power", "GPU"), "Power"),
                    "available": bool(gpu.get("name") and gpu["name"] != "Microsoft Basic Display Adapter"),
                }
            )
            if not gpu.get("note"):
                gpu["note"] = (
                    "Métricas avanzadas de AMD/Intel requiere LibreHardwareMonitor (instalar módulo WMI)."
                    if gpu.get("available")
                    else "No se detectó una GPU dedicada compatible."
                )
        else:
            gpu = dict(stats)
            gpu["available"] = True
            gpu["note"] = None
        gpu["history"] = list(self._gpu_history)
        self._gpu_history.append(gpu.get("usage") or 0.0)
        return gpu

    def _storage(self) -> list[dict]:
        now = time.time()
        if now - self._disk_info_time > 60:
            self._disk_info = disk_identity()
            self._disk_info_time = now
        if now - self._smart_info_time > 60:
            self._smart_info = smart_identity()
            self._smart_info_time = now
        drives: list[dict] = []
        for part in psutil.disk_partitions(all=False):
            mount = part.mountpoint
            try:
                usage = psutil.disk_usage(mount)
            except Exception:
                continue
            if usage.total <= 0:
                continue
            letter = mount.rstrip("\\/").split(":")[0].upper() if ":" in mount else mount
            info = self._disk_info.get(letter, {})
            smart = self._smart_info.get(letter, {})
            drives.append(
                {
                    "device": mount.rstrip("\\"),
                    "letter": letter,
                    "label": info.get("label") or part.label or None,
                    "totalGb": round(usage.total / (1024**3), 1),
                    "usedGb": round(usage.used / (1024**3), 1),
                    "freeGb": round(usage.free / (1024**3), 1),
                    "percent": round(usage.percent, 1),
                    "type": info.get("type"),
                    "busType": info.get("busType"),
                    "model": info.get("model"),
                    "removable": bool(info.get("type") in ("Removable", "USB", "Extraíble") or "removable" in part.opts),
                    "fileSystem": part.fstype,
                    "health": smart.get("health"),
                    "temperatureC": smart.get("temperatureC"),
                    "powerOnHours": smart.get("powerOnHours"),
                    "wear": smart.get("wear"),
                    "readErrors": smart.get("readErrors"),
                    "writeErrors": smart.get("writeErrors"),
                    "startStopCycles": smart.get("startStopCycles"),
                    "lowSpace": (usage.free / usage.total) < 0.15,
                }
            )
        return drives

    def _system(self, connected_clients: int, interval: float) -> dict:
        memory = psutil.virtual_memory()
        return {
            "pcName": platform.node(),
            "os": platform.platform(),
            "ramTotalGb": round(memory.total / (1024**3), 1),
            "ramUsedGb": round(memory.used / (1024**3), 1),
            "ramFreeGb": round(memory.available / (1024**3), 1),
            "ramPercent": round(memory.percent, 1),
            "uptimeSeconds": int(time.time() - psutil.boot_time()),
            "ip": local_ip(),
            "connectedClients": connected_clients,
            "cpuCount": psutil.cpu_count(logical=True),
            "connection": "online",
        }

    def snapshot(self, connected_clients: int = 0, interval: float = 1.0, audio: dict | None = None) -> dict:
        with self._lock:
            sensors = _lhm_sensors()
            return {
                "type": "stats",
                "ts": int(time.time()),
                "cpu": self._cpu(sensors),
                "gpu": self._gpu(sensors),
                "audio": audio or {"devices": [], "currentDeviceId": None, "volume": None, "muted": None},
                "storage": self._storage(),
                "system": self._system(connected_clients, interval),
                "connection": {"serverVersion": VERSION, "intervalSeconds": interval},
            }
