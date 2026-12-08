# NEON PC CONTROL — API CONTRACT (v1)

Base URL: `http://<PC-IP>:8765`  (port configurable, default 8765)
WebSocket: `ws://<PC-IP>:8765/ws?token=<TOKEN>`

All REST calls except `/`, `/api/status`, `/api/pair`, `/api/discover` require header:
`Authorization: Bearer <TOKEN>`

## REST

| Method | Path | Body | Response |
|---|---|---|---|
| GET | `/` | — | Setup HTML page showing PIN + PC name |
| GET | `/api/status` | — | `{app, version, pcName, port, requiresPairing, paired, timestamp}` |
| POST | `/api/pair` | `{"pin":"123456","deviceName":"Pixel 8"}` | `{token, pcName}` — 401 if PIN wrong |
| GET | `/api/overview` | — | full snapshot (same as WS stats frame) |
| GET | `/api/cpu` | — | CPU object |
| GET | `/api/gpu` | — | GPU object |
| GET | `/api/audio` | — | Audio object |
| GET | `/api/storage` | — | array of drive objects |
| GET | `/api/system` | — | System object |
| POST | `/api/audio/device` | `{"deviceId":"..."}` | `{ok:true, currentDeviceId}` |
| POST | `/api/audio/volume` | `{"level":0..100}` | `{ok:true, level}` |
| POST | `/api/audio/mute` | `{"mute":true}` | `{ok:true, mute}` |
| POST | `/api/storage/open` | `{"path":"C:\\"}` | `{ok:true, path}` |
| POST | `/api/settings/interval` | `{"intervalSeconds":1.0}` | `{ok:true, intervalSeconds}` |
| GET | `/api/discover` | — | LAN discovery hint `{pcName, port, version}` (no auth) |

UDP discovery: send ASCII `NEON_DISCOVER` to broadcast `255.255.255.255:8766`;
receive JSON `{"name","ip","port","version","pinRequired"}`.

## WebSocket

Server pushes frames (JSON) every intervalSeconds:

```json
{
  "type": "stats",
  "ts": 1730000000,
  "cpu": {
    "name": "AMD Ryzen 7 5800X 8-Core Processor",
    "usage": 23.4,
    "temperature": 54.0,
    "frequencyGhz": 3.6,
    "coresPhysical": 8, "threads": 16,
    "powerWatts": null,
    "perCore": [12.0, ...],
    "history": [20.1, ...]
  },
  "gpu": {
    "name": "NVIDIA GeForce RTX 3060",
    "vendor": "NVIDIA",
    "usage": 45.0,
    "temperature": 48.0,
    "vramUsedMb": 2500,
    "vramTotalMb": 12288,
    "frequencyMhz": 1800,
    "fanPercent": 40,
    "powerWatts": 120.5,
    "available": true,
    "note": null,
    "history": [30.0, ...]
  },
  "audio": {
    "devices": [{"id":"...","name":"Altavoces (Realtek)","type":"speakers","isDefault":true}],
    "currentDeviceId": "...",
    "volume": 65,
    "muted": false
  },
  "storage": [
    {"device":"C:","letter":"C","label":"Windows","totalGb":512.0,"usedGb":200.0,"freeGb":312.0,"percent":39.1,"type":"SSD","removable":false,"busType":"NVMe"}
  ],
  "system": {
    "pcName": "MI-PC", "os": "Windows 11 Pro 10.0.22631",
    "ramTotalGb": 32.0, "ramUsedGb": 12.4, "ramFreeGb": 19.6, "ramPercent": 38.7,
    "uptimeSeconds": 123456, "ip": "192.168.1.10",
    "connectedClients": 1
  },
  "connection": {"serverVersion":"1.0.0","intervalSeconds":1.0}
}
```

Client → server commands (optional; REST is preferred):

```json
{"type":"command","action":"setVolume","payload":{"level":50}}
{"type":"command","action":"setMute","payload":{"mute":true}}
{"type":"command","action":"setDevice","payload":{"deviceId":"..."}}
{"type":"command","action":"openDrive","payload":{"path":"C:\\"}}
{"type":"ping"}
```

Server replies `{"type":"ack","action":...}` or `{"type":"pong"}` or `{"type":"error","message":...}`.
Auth failure closes socket with code 4401.

Null fields mean "not available on this hardware" — the UI must show `N/D` instead of inventing values.
