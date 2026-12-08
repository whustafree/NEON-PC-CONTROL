# NEON PC CONTROL — Ampliación v2 (poder, alertas e históricos)

Todas las rutas nuevas requieren `Authorization: Bearer <TOKEN>` salvo que se indique.

## 1. Control de energía

`POST /api/system/power`

```json
{ "action": "shutdown" | "restart" | "sleep" | "lock", "pin": "123456" }
```

Respuesta: `{ "ok": true, "action": "shutdown" }` — 400 si acción no válida, 401 si PIN incorrecto.

Comando WebSocket equivalente:
`{"type":"command","action":"power","payload":{"action":"lock","pin":"123456"}} → {"type":"ack","action":"power","actionDone":"lock"}`

Acciones reales en Windows:
- `shutdown` → `shutdown /s /t 5 /f`
- `restart` → `shutdown /r /t 5 /f`
- `sleep` → `rundll32.exe powrprof.dll,SetSuspendState 0,1,0`
- `lock` → `rundll32.exe user32.dll,LockWorkStation`

## 2. Alertas

`GET /api/settings/alerts` → `{ "enabled": true, "cpuTemp": 80.0, "diskFreePercent": 15.0 }`
`POST /api/settings/alerts` con el mismo cuerpo → configuración guardada.

La trama `stats` incorpora:

```json
"alerts": [
  { "id": "cpu-temp", "level": "warning", "title": "CPU caliente", "message": "82 °C supera el umbral de 80 °C" },
  { "id": "disk-C", "level": "critical", "title": "Poco espacio en C:", "message": "Quedan 12.4 GB libres (8%)" }
]
```

IDs posibles: `cpu-temp`, `disk-<LETRA>`. Reglas:
- `cpuTemp`: dispararse cuando `cpu.temperature >= cpuTemp` (si es null, no alerta).
- `diskFreePercent`: cuando `100 - drive.percent >= diskFreePercent` (usa `freeGb/totalGb`).
- `enabled=false` → array vacío.

## 3. Históricos persistentes

`GET /api/history?range=1h|24h|7d|30d`

```json
{
  "range": "24h",
  "points": [
    { "ts": 1730000000, "cpu": 12.4, "gpu": 8.0, "cpuTemp": 47.0, "ram": 54.0 }
  ],
  "count": 60
}
```

- Muestreo: 1 fila por intervalo de actualización en SQLite `%APPDATA%\NEON PC Control\history.db`.
- Retención: 30 días; se poda automáticamente.
- Agregación: hasta 60 puntos por rango (medias por bucket).
