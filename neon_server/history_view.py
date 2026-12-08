"""Panel de histórico (gráficas de CPU, GPU, RAM y temperatura) para la ventana Tkinter."""
from __future__ import annotations

import threading
import time
import tkinter as tk

from . import history as history_store

RANGES = (("1h", "1 h"), ("24h", "24 h"), ("7d", "7 d"))
RANGE_SECONDS = {"1h": 3600, "24h": 86400, "7d": 7 * 86400}
SERIES = (
    ("cpu", "CPU", "%"),
    ("gpu", "GPU", "%"),
    ("ram", "RAM", "%"),
    ("cpuTemp", "Temp CPU", "°C"),
)
GRID_FRACTIONS = (0.0, 0.25, 0.5, 0.75, 1.0)


def build_history_panel(parent, colors: dict, fonts: dict, schedule) -> dict:
    state = {"range": "1h", "points": [], "req": 0}
    series_colors = {
        "cpu": colors["accent"],
        "gpu": colors["ok"],
        "ram": colors["warn"],
        "cpuTemp": colors["alert"],
    }

    frame = tk.Frame(parent, bg=colors["bg"])

    top = tk.Frame(frame, bg=colors["bg"])
    top.pack(fill="x", pady=(0, 8))

    pill_buttons = {}

    def style_pills():
        for key, button in pill_buttons.items():
            active = key == state["range"]
            button.configure(
                bg=colors["accent"] if active else colors["surface2"],
                fg=colors["bg"] if active else colors["muted"],
                activebackground=colors["accent"] if active else colors["border"],
            )

    def set_range(range_key: str) -> None:
        if range_key not in RANGE_SECONDS:
            range_key = "1h"
        state["range"] = range_key
        style_pills()
        refresh()

    for key, label in RANGES:
        button = tk.Button(
            top,
            text=label,
            font=fonts["label"],
            relief="flat",
            bd=0,
            padx=14,
            pady=3,
            cursor="hand2",
            command=lambda k=key: set_range(k),
        )
        button.pack(side="left", padx=(0, 6))
        pill_buttons[key] = button

    refresh_button = tk.Button(
        top,
        text="Actualizar",
        font=fonts["label"],
        relief="flat",
        bd=0,
        padx=14,
        pady=3,
        cursor="hand2",
        bg=colors["surface2"],
        fg=colors["text"],
        activebackground=colors["border"],
        activeforeground=colors["text"],
        command=lambda: refresh(),
    )
    refresh_button.pack(side="right")

    canvas = tk.Canvas(
        frame,
        bg=colors["surface"],
        highlightthickness=1,
        highlightbackground=colors["border"],
        highlightcolor=colors["border"],
        bd=0,
    )
    canvas.pack(fill="both", expand=True)

    legend = tk.Frame(frame, bg=colors["bg"])
    legend.pack(fill="x", pady=(8, 0))
    legend_values = {}
    for key, name, unit in SERIES:
        cell = tk.Frame(legend, bg=colors["bg"])
        cell.pack(side="left", padx=(0, 18))
        tk.Label(
            cell,
            text="■ " + name,
            font=fonts["small"],
            fg=series_colors[key],
            bg=colors["bg"],
        ).pack(anchor="w")
        value_label = tk.Label(
            cell,
            text="—",
            font=fonts["value"],
            fg=colors["text"],
            bg=colors["bg"],
        )
        value_label.pack(anchor="w")
        legend_values[key] = (value_label, unit)

    def last_value(key):
        for point in reversed(state["points"]):
            value = point.get(key)
            if value is not None:
                return value
        return None

    def format_value(value, unit):
        if value is None:
            return "—"
        if unit == "%":
            return f"{value:.0f}%"
        return f"{value:.0f}{unit}"

    def update_legend():
        for key, (label, unit) in legend_values.items():
            label.configure(text=format_value(last_value(key), unit))

    def time_label(ts, range_key):
        if range_key == "7d":
            return time.strftime("%d/%m", time.localtime(ts))
        return time.strftime("%H:%M", time.localtime(ts))

    def draw():
        canvas.delete("all")
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width < 80 or height < 60:
            return

        left, right, top_pad, bottom = 36, 12, 10, 22
        x0, x1 = left, width - right
        y0, y1 = top_pad, height - bottom

        def y_of(value):
            clamped = min(max(value, 0.0), 100.0)
            return y1 - (clamped / 100.0) * (y1 - y0)

        for fraction in GRID_FRACTIONS:
            y = y1 - fraction * (y1 - y0)
            canvas.create_line(x0, y, x1, y, fill=colors["border"], width=1)
            canvas.create_text(
                x0 - 6,
                y,
                text=f"{int(fraction * 100)}",
                fill=colors["muted"],
                font=fonts["small"],
                anchor="e",
            )

        range_key = state["range"]
        points = state["points"]
        has_data = any(
            point.get(key) is not None for point in points for key, _, _ in SERIES
        )
        if not has_data:
            canvas.create_text(
                (x0 + x1) / 2,
                (y0 + y1) / 2,
                text="Sin datos todavía",
                fill=colors["muted"],
                font=fonts["label"],
            )
            return

        now = time.time()
        span = RANGE_SECONDS.get(range_key, 3600)
        t_start = now - span

        def x_of(ts):
            return x0 + (min(max(ts, t_start), now) - t_start) / span * (x1 - x0)

        for key, _, _ in SERIES:
            color = series_colors[key]
            segment = []
            for point in points + [None]:
                value = point.get(key) if point is not None else None
                if point is not None and value is not None:
                    segment.append((x_of(point["ts"]), y_of(value)))
                    continue
                if len(segment) >= 2:
                    coords = [c for xy in segment for c in xy]
                    canvas.create_line(
                        *coords,
                        fill=color,
                        width=2,
                        smooth=True,
                        splinesteps=12,
                    )
                elif len(segment) == 1:
                    cx, cy = segment[0]
                    canvas.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill=color, outline=color)
                segment = []

        label_times = (t_start, t_start + span / 2, now)
        anchors = ("w", "center", "e")
        for ts, anchor in zip(label_times, anchors):
            canvas.create_text(
                x_of(ts),
                height - 6,
                text=time_label(ts, range_key),
                fill=colors["muted"],
                font=fonts["small"],
                anchor=anchor,
            )

    def on_result(req, range_key, result):
        if req != state["req"] or range_key != state["range"]:
            return
        state["points"] = list((result or {}).get("points") or [])
        update_legend()
        draw()

    def worker(req, range_key):
        try:
            result = history_store.query_history(range_key)
        except Exception:
            result = None
        schedule(on_result, req, range_key, result)

    def refresh() -> None:
        state["req"] += 1
        threading.Thread(
            target=worker,
            args=(state["req"], state["range"]),
            daemon=True,
        ).start()

    canvas.bind("<Configure>", lambda _event: draw())

    style_pills()
    update_legend()
    refresh()

    return {
        "frame": frame,
        "canvas": canvas,
        "refresh": refresh,
        "set_range": set_range,
    }
