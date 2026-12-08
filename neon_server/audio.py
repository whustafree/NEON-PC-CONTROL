"""Control de audio real de Windows: dispositivos, volumen, mute y salida predeterminada."""
from __future__ import annotations

import threading

import comtypes
from pycaw.api.policyconfig import IPolicyConfig
from pycaw.constants import CLSID_CPolicyConfigClient, DEVICE_STATE, EDataFlow, ERole
from pycaw.pycaw import AudioUtilities

_local = threading.local()


def ensure_com() -> None:
    """COM debe inicializarse en cada hilo que lo utiliza."""
    if not getattr(_local, "com_ready", False):
        comtypes.CoInitializeEx(comtypes.COINIT_APARTMENTTHREADED)
        _local.com_ready = True


def _device_type(name: str) -> str:
    low = name.lower()
    if any(word in low for word in ("auricular", "audífono", "audifono", "headphone", "headset", "casco")):
        return "headphones"
    if any(word in low for word in ("altavoz", "speaker", "altavoces", "monitor", "display", "hdmi", "displayport")):
        return "speakers"
    if any(word in low for word in ("bluetooth", "manos libres", "hands-free")):
        return "bluetooth"
    return "other"


def audio_snapshot() -> dict:
    ensure_com()
    try:
        speakers = AudioUtilities.GetSpeakers()
        current_id = speakers.id if speakers else None
        volume = None
        muted = None
        if speakers:
            endpoint = speakers.EndpointVolume
            volume = round(endpoint.GetMasterVolumeLevelScalar() * 100)
            muted = bool(endpoint.GetMute())
    except Exception:
        current_id, volume, muted = None, None, None

    devices = []
    try:
        for device in AudioUtilities.GetAllDevices(
            data_flow=EDataFlow.eRender.value, device_state=DEVICE_STATE.ACTIVE.value
        ):
            name = device.FriendlyName or device.id
            devices.append(
                {
                    "id": device.id,
                    "name": name,
                    "type": _device_type(name),
                    "isDefault": device.id == current_id,
                }
            )
    except Exception:
        pass
    return {
        "devices": devices,
        "currentDeviceId": current_id,
        "volume": volume,
        "muted": muted,
    }


def set_volume(level: float) -> int:
    ensure_com()
    speakers = AudioUtilities.GetSpeakers()
    if speakers is None:
        raise RuntimeError("No hay dispositivo de salida activo")
    value = max(0.0, min(100.0, float(level))) / 100.0
    speakers.EndpointVolume.SetMasterVolumeLevelScalar(value, None)
    return round(value * 100)


def set_mute(mute: bool) -> bool:
    ensure_com()
    speakers = AudioUtilities.GetSpeakers()
    if speakers is None:
        raise RuntimeError("No hay dispositivo de salida activo")
    speakers.EndpointVolume.SetMute(bool(mute), None)
    return bool(speakers.EndpointVolume.GetMute())


def set_default_device(device_id: str) -> str:
    """Establece el dispositivo de reproducción predeterminado (rol Multimedia)."""
    ensure_com()
    if not device_id:
        raise ValueError("deviceId vacío")
    policy = comtypes.CoCreateInstance(
        CLSID_CPolicyConfigClient,
        IPolicyConfig,
        comtypes.CLSCTX_ALL,
    )
    if policy is None:
        raise RuntimeError("No se pudo crear IPolicyConfig")
    hr = policy.SetDefaultEndpoint(device_id, ERole.eMultimedia.value)
    # COM devuelve HRESULT negativos como excepción OSError/COMError en comtypes.
    if isinstance(hr, int) and hr < 0:
        raise OSError(f"SetDefaultEndpoint devolvió 0x{hr & 0xFFFFFFFF:08X}")
    return device_id
