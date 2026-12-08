"""Histórico persistente de telemetría en SQLite (máximo 30 días)."""
from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path

from .config import APPDATA_DIR

DB_FILE = APPDATA_DIR / "history.db"
RETENTION_SECONDS = 30 * 24 * 3600
MAX_POINTS = 60
_LOCK = threading.RLock()
_last_prune = 0.0


def _connect() -> sqlite3.Connection:
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_FILE), timeout=5)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS samples ("
        "ts INTEGER PRIMARY KEY, cpu REAL, gpu REAL, cpuTemp REAL, ram REAL)"
    )
    return conn


def _number(value):
    try:
        return float(value) if value is not None else None
    except Exception:
        return None


def add_sample(snapshot: dict) -> None:
    global _last_prune
    cpu = snapshot.get("cpu") or {}
    gpu = snapshot.get("gpu") or {}
    system = snapshot.get("system") or {}
    ts = int(snapshot.get("ts") or time.time())
    try:
        with _LOCK:
            with _connect() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO samples (ts, cpu, gpu, cpuTemp, ram) VALUES (?,?,?,?,?)",
                    (
                        ts,
                        _number(cpu.get("usage")),
                        _number(gpu.get("usage")),
                        _number(cpu.get("temperature")),
                        _number(system.get("ramPercent")),
                    ),
                )
                if time.time() - _last_prune > 3600:
                    conn.execute("DELETE FROM samples WHERE ts < ?", (int(time.time()) - RETENTION_SECONDS,))
                    _last_prune = time.time()
    except Exception:
        # El historial nunca debe romper el servidor ni la transmisión en vivo.
        pass


def query_history(range_key: str = "1h") -> dict:
    ranges = {"1h": 3600, "24h": 86400, "7d": 7 * 86400, "30d": RETENTION_SECONDS}
    key = range_key if range_key in ranges else "1h"
    seconds = ranges[key]
    since = int(time.time()) - seconds
    try:
        with _LOCK:
            with _connect() as conn:
                rows = conn.execute(
                    "SELECT ts, cpu, gpu, cpuTemp, ram FROM samples WHERE ts >= ? ORDER BY ts",
                    (since,),
                ).fetchall()
    except Exception:
        rows = []

    points = [
        {
            "ts": int(row[0]),
            "cpu": row[1],
            "gpu": row[2],
            "cpuTemp": row[3],
            "ram": row[4],
        }
        for row in rows
    ]
    if len(points) > MAX_POINTS:
        bucket = (len(points) + MAX_POINTS - 1) // MAX_POINTS
        reduced = []
        for index in range(0, len(points), bucket):
            chunk = points[index : index + bucket]
            reduced.append(
                {
                    "ts": chunk[len(chunk) // 2]["ts"],
                    **{
                        field: round(
                            sum(item[field] or 0 for item in chunk) / len(chunk), 1
                        )
                        for field in ("cpu", "gpu", "cpuTemp", "ram")
                    },
                }
            )
        points = reduced
    return {"range": key, "points": points, "count": len(points)}
