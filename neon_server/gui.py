"""Ventana de escritorio de NEON PC CONTROL (Tkinter, sin navegador)."""
from __future__ import annotations

import ctypes
import math
import os
import queue
import tempfile
import threading
import time
import tkinter as tk
from collections import deque
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

from .config import APP_NAME, LOG_FILE, VERSION
from .history_view import build_history_panel

PALETTES = {
    # Mezcla macOS (superficies redondeadas, acento azul) y Linux (grafito, líneas finas, cabecera sobria).
    "hud": dict(bg="#111317", surface="#191C22", surface2="#1F232B", border="#2B3039",
                accent="#4C8DFF", alert="#F0524A", ok="#4CC38A", text="#E8EAEE", muted="#8A9099",
                sidebar="#15171C", hover="#252A33"),
    # macOS claro.
    "red": dict(bg="#F2F2F7", surface="#FFFFFF", surface2="#F7F7FA", border="#D9DAE0",
                accent="#0A84FF", alert="#FF453A", ok="#30D158", text="#1D1D1F", muted="#86868B",
                sidebar="#EDEDF2", hover="#E3E3EA"),
    # macOS oscuro con acento verde (identidad NEON, sin neón intenso).
    "matrix": dict(bg="#0B0D12", surface="#1A1F2B", surface2="#141720", border="#2C313D",
                   accent="#30D158", alert="#FF453A", ok="#0A84FF", text="#F5F5F7", muted="#989BA5",
                   sidebar="#141720", hover="#232936"),
}
THEME_LABELS = {"hud": "Oscuro", "red": "Claro", "matrix": "NEON verde"}


def set_palette(name: str) -> None:
    """Actualiza la paleta global usada por todos los widgets (se aplica al reconstruir)."""
    global BG, SURFACE, SURFACE_2, BORDER, BLUE, RED, GREEN, TEXT, MUTED, SIDEBAR, HOVER
    palette = PALETTES.get(name, PALETTES["hud"])
    BG = palette["bg"]
    SURFACE = palette["surface"]
    SURFACE_2 = palette["surface2"]
    BORDER = palette["border"]
    BLUE = palette["accent"]
    RED = palette["alert"]
    GREEN = palette["ok"]
    TEXT = palette["text"]
    MUTED = palette["muted"]
    SIDEBAR = palette["sidebar"]
    HOVER = palette["hover"]


set_palette("hud")

# SF Pro no está disponible en Windows; Segoe UI es la equivalente más cercana.
_FONT_FAMILY = "Segoe UI"
FONT_TITLE = (_FONT_FAMILY, 20, "bold")
FONT_SUB = (_FONT_FAMILY, 10)
FONT_LABEL = (_FONT_FAMILY, 10, "bold")
FONT_VALUE = ("Consolas", 26, "bold")
FONT_PIN = ("Consolas", 28, "bold")
FONT_SMALL = (_FONT_FAMILY, 9)
FONT_SECTION = (_FONT_FAMILY, 10, "bold")

CARD_KEYS = ("cpu", "gpu", "ram", "temps", "pc")


def _fmt(value, decimals: int = 1, suffix: str = "") -> str:
    if value is None:
        return "N/D"
    try:
        return f"{float(value):.{decimals}f}{suffix}"
    except Exception:
        return "N/D"


def _rounded_points(x1: float, y1: float, x2: float, y2: float, radius: int, steps: int = 6):
    r = max(1, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    points: list[float] = []
    for cx, cy, start in (
        (x2 - r, y1 + r, -90),
        (x2 - r, y2 - r, 0),
        (x1 + r, y2 - r, 90),
        (x1 + r, y1 + r, 180),
    ):
        for step in range(steps + 1):
            angle = math.radians(start + step * 90 / steps)
            points.extend((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return points


class RoundedFrame(tk.Frame):
    """Tarjeta con esquinas redondeadas y borde sutil; mantiene la API de pack()."""

    def __init__(self, parent: tk.Widget, fill: str | None = None, outline: str | None = None,
                 radius: int = 14, accent: str | None = None) -> None:
        super().__init__(parent, bg=parent.cget("bg"), bd=0, highlightthickness=0)
        self._fill = fill or SURFACE
        self._outline = outline or BORDER
        self._radius = radius
        self._accent = accent
        self._canvas = tk.Canvas(self, bg=parent.cget("bg"), bd=0, highlightthickness=0)
        self._canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._canvas.bind("<Configure>", self._redraw)

    def _redraw(self, _event=None) -> None:
        canvas = self._canvas
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 6 or height < 6:
            return
        x1, y1, x2, y2 = 1, 1, width - 2, height - 2
        radius = max(1, min(self._radius, (x2 - x1) // 2, (y2 - y1) // 2))
        corners = (
            (x1, y1, 90), (x2 - 2 * radius, y1, 0),
            (x1, y2 - 2 * radius, 180), (x2 - 2 * radius, y2 - 2 * radius, 270),
        )
        canvas.create_rectangle(x1 + radius, y1, x2 - radius, y2, fill=self._fill, outline="")
        canvas.create_rectangle(x1, y1 + radius, x2, y2 - radius, fill=self._fill, outline="")
        for cx, cy, start in corners:
            canvas.create_arc(
                (cx, cy, cx + 2 * radius, cy + 2 * radius),
                start=start, extent=90, style="pieslice",
                fill=self._fill, outline="",
            )
        for cx, cy, start in corners:
            canvas.create_arc(
                (cx, cy, cx + 2 * radius, cy + 2 * radius),
                start=start, extent=90, style="arc", outline=self._outline, width=1,
            )
        canvas.create_line(x1 + radius, y1, x2 - radius, y1, fill=self._outline)
        canvas.create_line(x1 + radius, y2, x2 - radius, y2, fill=self._outline)
        canvas.create_line(x1, y1 + radius, x1, y2 - radius, fill=self._outline)
        canvas.create_line(x2, y1 + radius, x2, y2 - radius, fill=self._outline)
        if self._accent:
            canvas.create_rectangle(14, 1, 30, 3, fill=self._accent, outline="")


class Gauge(tk.Canvas):
    """Medidor circular animado con valor real en el centro."""

    def __init__(self, parent: tk.Widget, color: str, label: str = "", size: int = 118) -> None:
        super().__init__(parent, width=size, height=size, bg=SURFACE, highlightthickness=0)
        self._color = color
        self._label = label
        self._value: float | None = None
        self._detail = ""
        self.bind("<Configure>", self._draw)

    def set(self, value, detail: str = "") -> None:
        self._value = value
        self._detail = detail
        self._draw()

    def _draw(self, _event=None) -> None:
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if width < 10 or height < 10:
            return
        pad = 10
        box = (pad, pad, width - pad, height - pad)
        self.create_arc(box, start=110, extent=320, style="arc", outline=BORDER, width=9)
        try:
            pct = max(0.0, min(100.0, float(self._value)))
        except Exception:
            pct = 0.0
        if pct > 0:
            self.create_arc(box, start=110, extent=int(320 * pct / 100), style="arc",
                            outline=self._color, width=9)
        text = "N/D" if self._value is None else f"{pct:.0f}%"
        self.create_text(width / 2, height / 2 - 6, text=text, fill=TEXT,
                         font=("Consolas", 18, "bold"))
        self.create_text(width / 2, height / 2 + 14, text=self._label or self._detail,
                         fill=MUTED, font=FONT_SMALL)


class Switch(tk.Canvas):
    """Interruptor tipo macOS enlazado a un BooleanVar."""

    def __init__(self, parent: tk.Widget, variable: tk.BooleanVar, command=None) -> None:
        super().__init__(parent, width=44, height=24, bg=parent.cget("bg"),
                         bd=0, highlightthickness=0, cursor="hand2")
        self._var = variable
        self._command = command
        self._trace = variable.trace_add("write", lambda *_: self._draw())
        self.bind("<Button-1>", self._click)
        self.bind("<Destroy>", lambda _e: self._forget())
        self._draw()

    def _forget(self) -> None:
        try:
            self._var.trace_remove("write", self._trace)
        except Exception:
            pass

    def _click(self, _event=None) -> None:
        self._var.set(not self._var.get())
        if self._command:
            self._command()

    def _draw(self) -> None:
        try:
            self.delete("all")
            on = bool(self._var.get())
            track = BLUE if on else BORDER
            self.create_oval(0, 0, 24, 24, fill=track, outline="")
            self.create_oval(20, 0, 44, 24, fill=track, outline="")
            self.create_rectangle(12, 0, 32, 24, fill=track, outline="")
            cx = 32 if on else 12
            self.create_oval(cx - 9, 3, cx + 9, 21, fill="#FFFFFF", outline="")
        except tk.TclError:
            pass


class TabHost(tk.Frame):
    """Contenedor de secciones con la API mínima de Notebook, sin tira de pestañas."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=BG)
        self._tabs: list[tk.Widget] = []
        self._current = 0

    def add(self, child: tk.Widget, text: str = "") -> None:
        self._tabs.append(child)

    def tabs(self) -> list[tk.Widget]:
        return list(self._tabs)

    def index(self, _what: str = "current") -> int:
        return self._current

    def select(self, index: int | None = None):
        if index is not None and 0 <= index < len(self._tabs):
            self._current = index
            for tab in self._tabs:
                tab.pack_forget()
            self._tabs[index].pack(fill="both", expand=True)
            self.event_generate("<<NotebookTabChanged>>")
        return (self._tabs[self._current],) if self._tabs else ()


class ScrollableFrame(tk.Frame):
    """Contenedor con scroll vertical para cada pestaña."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=BG)
        canvas = tk.Canvas(self, bg=BG, bd=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.inner = tk.Frame(canvas, bg=BG)
        self.inner.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.bind(
            "<MouseWheel>",
            lambda event: canvas.yview_scroll(int(-1 * (event.delta / 120)), "units"),
        )
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.canvas = canvas


class NeonGUI:
    """Panel nativo: PIN, estado, ajustes y telemetría en vivo; servidor en segundo plano."""

    def __init__(self, config, controller, state):
        self.config = config
        self.controller = controller
        self.state = state
        self._set_dpi_awareness()
        set_palette(config.theme)
        self.root = tk.Tk()
        self.root.title(f"{APP_NAME} v{VERSION}")
        self.root.geometry(config.window_geometry or "1040x780+80+40")
        self.root.minsize(900, 640)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.vars: dict[str, tk.StringVar] = {}
        self.bars: dict[str, tk.Canvas] = {}
        self.cards: dict[str, tuple[tk.Widget, dict]] = {}
        self.gauges: dict[str, Gauge] = {}
        self._pin_visible = tk.BooleanVar(value=True)
        self._pin_hide_job: str | None = None
        self._prev_clients = 0
        self._prev_alert_ids: set[str] = set()
        self._conn_last_check = 0.0
        self._conn_info: dict = {}
        self._ram_history: deque[float] = deque(maxlen=60)
        self._tooltip_window: tk.Toplevel | None = None
        self.kiosk_window: tk.Toplevel | None = None
        self._kiosk_labels: dict[str, tk.Label] = {}
        self._suppress_toasts = False
        self._sensor_last_check = 0.0
        self._sensors_ok: bool | None = None
        self._ui_queue: queue.Queue = queue.Queue()
        self._poll_job: str | None = None
        self._hide_job: str | None = None
        self._nav_job: str | None = None

        self._startup_var = tk.BooleanVar(value=config.start_with_windows)
        self._alerts_var = tk.BooleanVar(value=config.alerts_enabled)
        self._cpu_temp_var = tk.DoubleVar(value=config.alert_cpu_temp)
        self._disk_var = tk.DoubleVar(value=config.alert_disk_free_percent)
        self._interval_var = tk.DoubleVar(value=config.interval_seconds)
        self._usb_var = tk.BooleanVar(value=config.usb_watchdog)
        self._discovery_var = tk.BooleanVar(value=config.discovery_enabled)
        self._tray_var = tk.BooleanVar(value=config.tray)
        self._access_var = tk.BooleanVar(value=config.access_log)
        self._usb_only_var = tk.BooleanVar(value=config.usb_only)
        self._allow_pairing_var = tk.BooleanVar(value=config.allow_pairing)
        self._notifications_var = tk.BooleanVar(value=config.notifications_enabled)
        self._pin_lock_var = tk.BooleanVar(value=config.pin_locked)
        self._theme_var = tk.StringVar(value=THEME_LABELS.get(config.theme, THEME_LABELS["hud"]))
        self._profile_var = tk.StringVar(value=config.profile)
        self._card_vars = {
            key: tk.BooleanVar(value=bool(config.visible_cards.get(key, True))) for key in CARD_KEYS
        }

        self._build()
        try:
            self.notebook.select(max(0, min(3, int(config.active_tab))))
        except Exception:
            pass
        self._apply_cards()
        self._install_shortcuts()
        self._install_tooltips()
        self._poll()
        self._hide_job = self.root.after(150, self._hide_from_taskbar)

    @staticmethod
    def _set_dpi_awareness() -> None:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

    def _hide_from_taskbar(self) -> None:
        """Estilo WS_EX_TOOLWINDOW: sin botón en la barra de tareas; minimizar oculta en bandeja."""
        try:
            hwnd = int(self.root.frame(), 16)
            user32 = ctypes.windll.user32
            gwl_exstyle = -20
            style = user32.GetWindowLongW(hwnd, gwl_exstyle)
            user32.SetWindowLongW(hwnd, gwl_exstyle, style | 0x80)  # WS_EX_TOOLWINDOW
        except Exception:
            pass

    def hide_to_tray(self) -> None:
        self.root.withdraw()

    # ------------------------------------------------------------------ UI
    def _card(self, parent: tk.Widget, title: str, accent: str = BLUE) -> tk.Frame:
        frame = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER,
                         highlightthickness=1, bd=0)
        heading = tk.Frame(frame, bg=SURFACE)
        heading.pack(fill="x", padx=16, pady=(14, 4))
        tk.Label(heading, text="●", bg=SURFACE, fg=accent, font=("Segoe UI", 8)).pack(side="left")
        tk.Label(
            heading,
            text=title.upper(),
            bg=SURFACE,
            fg=TEXT,
            font=FONT_SECTION,
            anchor="w",
        ).pack(side="left", padx=(9, 0))
        return frame

    def _var(self, key: str, initial: str = "—") -> tk.StringVar:
        var = tk.StringVar(value=initial)
        self.vars[key] = var
        return var

    def _bar(self, parent: tk.Widget, key: str, color: str) -> tk.Canvas:
        canvas = tk.Canvas(parent, width=300, height=24, bg=SURFACE_2, bd=0, highlightthickness=0)
        canvas.pack(fill="x", padx=12, pady=(4, 8))
        self.bars[key] = (canvas, color)
        return canvas

    def _set_bar(self, key: str, value, history=None) -> None:
        item = self.bars.get(key)
        if not item:
            return
        canvas, color = item
        canvas.delete("all")
        width = max(1, canvas.winfo_width())
        height = 24
        canvas.create_line(0, height - 1, width, height - 1, fill=MUTED, width=1)
        values = []
        for point in list(history or [])[-60:]:
            try:
                values.append(max(0.0, min(100.0, float(point or 0))))
            except Exception:
                continue
        if len(values) > 1:
            step = width / (len(values) - 1)
            points: list[float] = []
            for index, percent in enumerate(values):
                points.extend((index * step, height - (percent / 100.0) * (height - 2)))
            canvas.create_line(points, fill=color, width=2, smooth=True)
            canvas.create_polygon(
                points + [width, height, 0, height], fill=color, outline="", stipple="gray50"
            )
            return
        pct = 0.0 if value is None else max(0.0, min(100.0, float(value))) / 100.0
        canvas.create_rectangle(0, 0, int(width * pct), height, fill=color, outline="")

    def _hint(self, text: str) -> None:
        self.vars["hint"].set(text)
        if text:
            self._notify(text)

    def _notify(self, message: str) -> None:
        """Toast discreto estilo macOS para confirmar acciones."""
        try:
            toast = tk.Toplevel(self.root)
            toast.overrideredirect(True)
            toast.configure(bg=BG)
            card = RoundedFrame(toast, fill=SURFACE, outline=BORDER, radius=14)
            card.pack(padx=1, pady=1)
            tk.Label(
                card, text=message, bg=SURFACE, fg=TEXT, font=FONT_SMALL,
                wraplength=320, justify="left",
            ).pack(padx=16, pady=12)
            toast.update_idletasks()
            x = self.root.winfo_screenwidth() - toast.winfo_width() - 24
            y = self.root.winfo_screenheight() - toast.winfo_height() - 44
            toast.geometry(f"+{x}+{y}")
            toast.after(2600, toast.destroy)
        except Exception:
            pass

    def _enqueue(self, callback, *args) -> None:
        """Entrega resultados de hilos secundarios al bucle principal de Tkinter."""
        self._ui_queue.put((callback, args))

    def _neon_button(self, parent: tk.Widget, text: str, command, color: str = BLUE,
                     primary: bool = False) -> tk.Button:
        """Botón de estilo mixto: principal relleno (macOS) o fantasma con borde fino (Linux)."""
        if primary:
            return tk.Button(
                parent, text=text, command=command, bg=color, fg="#FFFFFF",
                activebackground=color, activeforeground="#FFFFFF", bd=0,
                highlightthickness=0, font=FONT_LABEL, padx=14, pady=7, cursor="hand2",
            )
        return tk.Button(
            parent, text=text, command=command, bg=SURFACE_2, fg=color,
            activebackground=HOVER, activeforeground=color, highlightbackground=BORDER,
            highlightcolor=BORDER, highlightthickness=1, bd=0, font=FONT_SMALL,
            padx=12, pady=6, cursor="hand2",
        )

    def _toggle(
        self,
        parent: tk.Widget,
        text: str,
        variable: tk.BooleanVar,
        command,
        note: str = "",
    ) -> tk.Frame:
        row = tk.Frame(parent, bg=SURFACE)
        row.pack(fill="x", pady=5)
        left = tk.Frame(row, bg=SURFACE)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=text, bg=SURFACE, fg=TEXT, font=FONT_SMALL, anchor="w").pack(anchor="w")
        if note:
            tk.Label(left, text=note, bg=SURFACE, fg=MUTED, font=FONT_SMALL, anchor="w").pack(anchor="w")
        Switch(row, variable, command).pack(side="right")
        return row

    def _row(self, parent: tk.Widget, label: str) -> tk.Frame:
        """Fila etiqueta + control, con el mismo espaciado que los interruptores."""
        row = tk.Frame(parent, bg=SURFACE)
        row.pack(fill="x", pady=5)
        tk.Label(row, text=label, bg=SURFACE, fg=TEXT, font=FONT_SMALL, anchor="w").pack(side="left")
        return row

    def _scale(
        self,
        parent: tk.Widget,
        text: str,
        variable: tk.DoubleVar,
        from_: float,
        to: float,
        resolution: float,
        command,
    ) -> None:
        decimals = 2 if resolution < 1 else 0
        head = tk.Frame(parent, bg=SURFACE)
        head.pack(fill="x", pady=(8, 0))
        tk.Label(head, text=text, bg=SURFACE, fg=TEXT, font=FONT_SMALL, anchor="w").pack(side="left")
        value = tk.StringVar(value="")

        def refresh(*_args) -> None:
            try:
                value.set(f"{float(variable.get()):.{decimals}f}")
            except (tk.TclError, ValueError):
                pass

        variable.trace_add("write", refresh)
        refresh()
        tk.Label(head, textvariable=value, bg=SURFACE, fg=BLUE, font=FONT_SMALL).pack(side="right")
        tk.Scale(
            parent,
            from_=from_,
            to=to,
            resolution=resolution,
            orient="horizontal",
            variable=variable,
            command=lambda _: command(),
            showvalue=0,
            bd=0,
            bg=SURFACE,
            fg=BLUE,
            activebackground=BLUE,
            troughcolor=SURFACE_2,
            highlightthickness=0,
            sliderrelief="flat",
            sliderlength=18,
            width=6,
            relief="flat",
        ).pack(fill="x", pady=(2, 6))

    def _build(self) -> None:
        # ---------------------------------------------------------- barra superior
        header = tk.Frame(self.root, bg=SURFACE_2)
        header.pack(fill="x")
        bar = tk.Frame(header, bg=SURFACE_2)
        bar.pack(fill="x", padx=18, pady=10)
        brand = tk.Frame(bar, bg=SURFACE_2)
        brand.pack(side="left")
        logo = tk.Canvas(brand, width=30, height=30, bg=SURFACE_2, highlightthickness=0)
        logo.pack(side="left", padx=(0, 10))
        logo.create_polygon(
            _rounded_points(1, 1, 29, 29, 8), smooth=True, fill=BLUE, outline=""
        )
        logo.create_text(15, 16, text="N", fill="#FFFFFF", font=(_FONT_FAMILY, 13, "bold"))
        titles = tk.Frame(brand, bg=SURFACE_2)
        titles.pack(side="left")
        tk.Label(titles, text="NEON PC CONTROL", bg=SURFACE_2, fg=TEXT,
                 font=(_FONT_FAMILY, 12, "bold")).pack(anchor="w")
        tk.Label(
            titles, text=f"Centro de control · v{VERSION}", bg=SURFACE_2, fg=MUTED, font=FONT_SMALL
        ).pack(anchor="w")
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill="x")

        right = tk.Frame(bar, bg=SURFACE_2)
        right.pack(side="right")
        self._var("server_pill", "● Servidor activo")
        self._var("conn_pill", "● Sin conexión")
        for variable, color in ((self.vars["server_pill"], GREEN), (self.vars["conn_pill"], BLUE)):
            capsule = tk.Frame(right, bg=SURFACE, highlightbackground=BORDER,
                               highlightthickness=1, bd=0)
            capsule.pack(side="left", padx=(0, 8), pady=4)
            tk.Label(capsule, textvariable=variable, bg=SURFACE, fg=color, font=FONT_SMALL, padx=12, pady=5).pack()
        self._var("interval_chip", "◉ EN VIVO · 1,0 s")
        chip = tk.Frame(right, bg=SIDEBAR, highlightbackground=BORDER,
                        highlightthickness=1, bd=0)
        chip.pack(side="left", padx=(0, 8), pady=4)
        tk.Label(chip, textvariable=self.vars["interval_chip"], bg=SIDEBAR, fg=GREEN,
                 font=FONT_SMALL, padx=12, pady=5).pack()
        self._neon_button(right, "⚙", lambda: self.notebook.select(1), BLUE).pack(side="left", padx=(0, 8))
        self._sidebar_toggle = self._neon_button(right, "☰", self._toggle_sidebar, BLUE)
        self._sidebar_toggle.pack(side="left")

        self._var("hint", "")
        self._apply_ttk_style()

        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True, padx=18, pady=(12, 4))

        self._sidebar = RoundedFrame(main, fill=SIDEBAR, outline=BORDER, radius=16)
        self._sidebar.pack(side="left", fill="y", padx=(0, 12))
        self._sidebar.pack_propagate(False)
        self._sidebar.configure(width=212)
        self._sidebar_expanded = True
        lights = tk.Frame(self._sidebar, bg=SIDEBAR)
        lights.pack(fill="x", padx=14, pady=(16, 6))
        for color in ("#FF5F57", "#FEBC2E", "#28C840"):
            dot = tk.Canvas(lights, width=12, height=12, bg=SIDEBAR, highlightthickness=0)
            dot.pack(side="left", padx=(0, 6))
            dot.create_oval(2, 2, 10, 10, fill=color, outline="")

        self._nav_buttons: list[tk.Button] = []
        self._nav_bars: list[tk.Frame] = []
        self._nav_targets: list[tuple[int, str | None]] = []
        groups = (
            ("MONITORIZACIÓN", (
                ("Dashboard", "◉", 0, None),
                ("CPU", "▣", 0, "cpu"),
                ("Memoria", "▤", 0, "ram"),
                ("GPU", "◆", 0, "gpu"),
                ("Discos", "▦", 0, "disk"),
                ("Temperatura", "◍", 0, "temps"),
                ("Conexión", "⇄", 0, "pc"),
                ("Histórico", "◷", 4, None),
            )),
            ("SISTEMA", (
                ("Sensores", "Σ", 5, None),
                ("Audio", "♪", 0, "audio"),
                ("Ajustes", "⚙", 1, None),
                ("Dispositivos", "▣", 2, None),
                ("Registro", "≡", 3, None),
            )),
        )
        for heading, items in groups:
            tk.Label(self._sidebar, text=heading, bg=SIDEBAR, fg=MUTED,
                     font=FONT_SECTION, anchor="w").pack(fill="x", padx=14, pady=(10, 4))
            for name, icon, tab, section in items:
                index = len(self._nav_buttons)
                row = tk.Frame(self._sidebar, bg=SIDEBAR)
                row.pack(fill="x", padx=8, pady=1)
                bar = tk.Frame(row, bg=SIDEBAR, width=3)
                bar.pack(side="left", fill="y", padx=(0, 8))
                button = tk.Button(
                    row,
                    text=f"  {icon}    {name}",
                    anchor="w",
                    bg=SIDEBAR,
                    fg=MUTED,
                    activebackground=HOVER,
                    activeforeground=TEXT,
                    bd=0,
                    font=FONT_SMALL,
                    padx=6,
                    pady=7,
                    cursor="hand2",
                    command=lambda i=index: self._open_section(i),
                )
                button.pack(side="left", fill="x", expand=True)
                self._nav_buttons.append(button)
                self._nav_bars.append(bar)
                self._nav_targets.append((tab, section))
        tk.Frame(self._sidebar, bg=BORDER, height=1).pack(fill="x", padx=14, pady=14)
        tk.Label(
            self._sidebar,
            text="Servidor local · sin nube\nF5 reiniciar · F6 prueba",
            bg=SIDEBAR,
            fg=MUTED,
            font=FONT_SMALL,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 14))

        body = tk.Frame(main, bg=BG)
        body.pack(side="left", fill="both", expand=True)
        self.notebook = TabHost(body)
        self.notebook.pack(fill="both", expand=True)
        self.tab_status = ScrollableFrame(self.notebook)
        self.tab_settings = ScrollableFrame(self.notebook)
        self.tab_devices = ScrollableFrame(self.notebook)
        self.tab_log = ScrollableFrame(self.notebook)
        self.notebook.add(self.tab_status, text=" Estado ")
        self.notebook.add(self.tab_settings, text=" Ajustes ")
        self.notebook.add(self.tab_devices, text=" Dispositivos ")
        self.notebook.add(self.tab_log, text=" Registro ")
        self.tab_history = ScrollableFrame(self.notebook)
        self.notebook.add(self.tab_history, text=" Histórico ")
        self._build_history(self.tab_history.inner)
        self.tab_advanced = ScrollableFrame(self.notebook)
        self.notebook.add(self.tab_advanced, text=" Sensores ")
        self._build_advanced(self.tab_advanced.inner)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        self.notebook.select(0)

        self._build_status(self.tab_status.inner)
        self._build_settings(self.tab_settings.inner)
        self._build_devices(self.tab_devices.inner)
        self._build_log(self.tab_log.inner)
        self._update_nav(0)

        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=24, pady=(2, 12))
        self._var("timer", "")
        tk.Label(bar, textvariable=self.vars["timer"], bg=BG, fg=RED, font=FONT_LABEL, anchor="w").pack(side="left")
        tk.Label(bar, textvariable=self.vars["hint"], bg=BG, fg=GREEN, font=FONT_SMALL, anchor="w").pack(
            side="left", fill="x", expand=True, padx=(8, 0)
        )

    @staticmethod
    def _level_color(free_pct: float | None) -> str:
        if free_pct is None:
            return MUTED
        if free_pct <= 7:
            return RED
        if free_pct <= 15:
            return "#FF9F0A"
        return GREEN

    @staticmethod
    def _draw_bar(canvas: tk.Canvas, pct: float | None, color: str) -> None:
        canvas.delete("all")
        width, height = max(canvas.winfo_width(), 60), 8
        canvas.create_rectangle(0, 0, width, height, fill=SURFACE_2, outline="")
        fill = 0 if pct is None else width * max(0.0, min(100.0, float(pct))) / 100.0
        if fill > 0:
            canvas.create_rectangle(0, 0, fill, height, fill=color, outline="")

    def _update_disks(self, drives: list) -> None:
        signature = tuple(str(drive.get("letter")) for drive in drives)
        if signature != self._disk_sig:
            self._disk_sig = signature
            for child in self._disk_box.winfo_children():
                child.destroy()
            self._disk_rows = []
            for drive in drives:
                line = tk.Frame(self._disk_box, bg=SURFACE)
                line.pack(fill="x", pady=4)
                head = tk.Frame(line, bg=SURFACE)
                head.pack(fill="x")
                name = tk.Label(head, text=str(drive.get("letter") or "?"), bg=SURFACE, fg=TEXT,
                                font=FONT_LABEL, anchor="w")
                name.pack(side="left")
                text_var = tk.StringVar(value="")
                tk.Label(head, textvariable=text_var, bg=SURFACE, fg=MUTED,
                         font=FONT_SMALL, anchor="e").pack(side="right")
                bar = tk.Canvas(line, height=8, bg=SURFACE_2, bd=0, highlightthickness=0)
                bar.pack(fill="x", pady=(4, 0))
                self._disk_rows.append((bar, text_var, str(drive.get("letter"))))
        for (bar, text_var, letter), drive in zip(self._disk_rows, drives):
            total = drive.get("totalGb")
            free = drive.get("freeGb")
            if free is not None and total:
                free_pct = max(0.0, min(100.0, float(free) / float(total) * 100))
            elif drive.get("percent") is not None:
                free_pct = max(0.0, 100.0 - float(drive.get("percent")))
            else:
                free_pct = None
            used_pct = None if free_pct is None else 100.0 - free_pct
            color = self._level_color(free_pct)
            text_var.set(
                "Sin datos" if free_pct is None
                else f"{free_pct:.0f}% libre · {_fmt(free, 0)} GB de {_fmt(total, 0)} GB"
            )
            self._draw_bar(bar, used_pct, color)
        if not drives:
            self.vars["disk_empty"].set("Sin unidades detectadas")
        else:
            self.vars["disk_empty"].set("")

    def _update_audio(self, audio: dict) -> None:
        devices = audio.get("devices") or []
        current = audio.get("currentDeviceId")
        signature = (tuple((d.get("id"), d.get("name")) for d in devices), current)
        if signature != self._audio_sig:
            self._audio_sig = signature
            for child in self._audio_devices_box.winfo_children():
                child.destroy()
            for device in devices:
                is_current = device.get("id") == current
                name = str(device.get("name") or "Dispositivo")
                label = name if len(name) <= 34 else name[:31] + "…"
                self._neon_button(
                    self._audio_devices_box,
                    ("● " if is_current else "○ ") + label,
                    lambda device_id=device.get("id"): self._set_audio_device(device_id),
                    BLUE if is_current else MUTED,
                ).pack(side="left", padx=(0, 8), pady=2)
            if not devices:
                tk.Label(self._audio_devices_box, text="No hay salidas de audio activas",
                         bg=SURFACE, fg=MUTED, font=FONT_SMALL).pack(side="left")
        volume = audio.get("volume")
        muted = bool(audio.get("muted"))
        if volume is not None and not self._audio_dragging:
            self._audio_volume_var.set(float(volume))
        self._audio_mute_var.set(muted)
        self.vars["audio_label"].set(
            "Sin datos" if volume is None
            else f"{int(volume)} %" + ("  ·  silenciado" if muted else "")
        )

    def _set_audio_volume(self, _event=None) -> None:
        level = int(self._audio_volume_var.get())
        threading.Thread(target=self._run_audio, args=(self.controller.set_audio_volume, level),
                         daemon=True).start()

    def _set_audio_mute(self) -> None:
        mute = bool(self._audio_mute_var.get())
        threading.Thread(target=self._run_audio, args=(self.controller.set_audio_mute, mute),
                         daemon=True).start()

    def _set_audio_device(self, device_id) -> None:
        if not device_id:
            return
        threading.Thread(target=self._run_audio, args=(self.controller.set_audio_device, device_id),
                         daemon=True).start()

    def _run_audio(self, action, value) -> None:
        try:
            action(value)
            self._enqueue(self._hint, "Audio actualizado")
        except Exception as exc:
            self._enqueue(self._hint, f"No se pudo cambiar el audio: {exc}")

    def _toggle_sidebar(self) -> None:
        self._sidebar_expanded = not self._sidebar_expanded
        if self._sidebar_expanded:
            self._sidebar.pack(side="left", fill="y", padx=(0, 12), before=self.notebook.master)
        else:
            self._sidebar.pack_forget()

    def _update_nav(self, index: int) -> None:
        for position, button in enumerate(getattr(self, "_nav_buttons", [])):
            active = position == index
            button.configure(
                bg=HOVER if active else SIDEBAR,
                fg=BLUE if active else MUTED,
                font=FONT_LABEL if active else FONT_SMALL,
            )
        for position, bar in enumerate(getattr(self, "_nav_bars", [])):
            try:
                bar.configure(bg=BLUE if position == index else SIDEBAR)
            except tk.TclError:
                pass

    def _nav_index_for_tab(self, tab: int) -> int:
        targets = getattr(self, "_nav_targets", [])
        for index, (target_tab, section) in enumerate(targets):
            if target_tab == tab and section is None:
                return index
        return 0

    def _open_section(self, index: int) -> None:
        targets = getattr(self, "_nav_targets", [])
        if index >= len(targets):
            return
        tab, section = targets[index]
        self._active_nav = index
        self.notebook.select(tab)
        self._update_nav(index)
        if section:
            self._scroll_to(section)

    def _scroll_to(self, key: str) -> None:
        card = getattr(self, "section_cards", {}).get(key)
        if card is None:
            return

        def jump() -> None:
            try:
                inner = self.tab_status.inner
                total = max(1, inner.winfo_reqheight())
                fraction = max(0.0, min(1.0, card.winfo_y() / total))
                self.tab_status.canvas.yview_moveto(fraction)
                try:
                    card.configure(highlightbackground=BLUE, highlightthickness=2)
                    self.root.after(700, lambda: card.configure(
                        highlightbackground=BORDER, highlightthickness=1))
                except Exception:
                    pass
            except Exception:
                pass

        self.root.after(80, jump)

    # ------------------------------------------------------------ pestañas
    def _build_status(self, parent: tk.Widget) -> None:
        head = tk.Frame(parent, bg=BG)
        head.pack(fill="x", pady=(0, 10))
        tk.Label(head, text="Dashboard", bg=BG, fg=TEXT, font=FONT_TITLE).pack(anchor="w")
        tk.Label(head, text="Estado en tiempo real de tu equipo", bg=BG, fg=MUTED, font=FONT_SUB).pack(anchor="w")

        self.section_cards: dict[str, tk.Widget] = {}

        def pack_card(container, card, key=None, padx=5):
            kwargs = dict(side="left", fill="both", expand=True, padx=padx)
            card.pack(**kwargs)
            if key:
                self.cards[key] = (card, kwargs)
            return card

        # ------------------------------------------------------ fila superior
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(0, 12))

        insights = pack_card(row, self._card(row, "Insights", BLUE))
        self.section_cards["insights"] = insights
        self._var("insight", "Sin alertas activas")
        tk.Label(insights, textvariable=self.vars["insight"], bg=SURFACE, fg=TEXT,
                 font=FONT_SMALL, wraplength=280, justify="left", anchor="w").pack(
                     fill="x", padx=16, pady=(2, 10))
        for label, key in (("IP local", "ip"), ("Puerto", "port"), ("Estado", "status")):
            line = tk.Frame(insights, bg=SURFACE)
            line.pack(fill="x", padx=16, pady=1)
            tk.Label(line, text=label, bg=SURFACE, fg=MUTED, font=FONT_SMALL, width=10, anchor="w").pack(side="left")
            self._var(key)
            tk.Label(line, textvariable=self.vars[key], bg=SURFACE, fg=TEXT, font=FONT_SMALL).pack(side="left")

        cpu_card = pack_card(row, self._card(row, "CPU", BLUE), "cpu")
        self.section_cards["cpu"] = cpu_card
        gauge = Gauge(cpu_card, BLUE, "USO")
        gauge.pack(side="left", padx=(14, 8), pady=12)
        self.gauges["cpu"] = gauge
        cpu_info = tk.Frame(cpu_card, bg=SURFACE)
        cpu_info.pack(side="left", fill="both", expand=True, pady=12)
        self._var("cpu", "—")
        tk.Label(cpu_info, textvariable=self.vars["cpu"], bg=SURFACE, fg=BLUE,
                 font=FONT_VALUE, anchor="w").pack(anchor="w")
        self._var("cpu_freq", "—")
        self._var("cpu_cores", "—")
        tk.Label(cpu_info, textvariable=self.vars["cpu_freq"], bg=SURFACE, fg=MUTED,
                 font=FONT_SMALL, anchor="w").pack(anchor="w")
        tk.Label(cpu_info, textvariable=self.vars["cpu_cores"], bg=SURFACE, fg=MUTED,
                 font=FONT_SMALL, anchor="w").pack(anchor="w")
        self._bar(cpu_card, "cpu", BLUE)

        ram_card = pack_card(row, self._card(row, "Memoria", GREEN), "ram")
        self.section_cards["ram"] = ram_card
        gauge = Gauge(ram_card, GREEN, "RAM")
        gauge.pack(side="left", padx=(14, 8), pady=12)
        self.gauges["ram"] = gauge
        ram_info = tk.Frame(ram_card, bg=SURFACE)
        ram_info.pack(side="left", fill="both", expand=True, pady=12)
        self._var("ram", "—")
        tk.Label(ram_info, textvariable=self.vars["ram"], bg=SURFACE, fg=GREEN,
                 font=FONT_VALUE, anchor="w").pack(anchor="w")
        self._var("ram_used", "—")
        self._var("ram_total", "—")
        tk.Label(ram_info, textvariable=self.vars["ram_used"], bg=SURFACE, fg=MUTED,
                 font=FONT_SMALL, anchor="w").pack(anchor="w")
        tk.Label(ram_info, textvariable=self.vars["ram_total"], bg=SURFACE, fg=MUTED,
                 font=FONT_SMALL, anchor="w").pack(anchor="w")
        self._bar(ram_card, "ram", GREEN)

        # ------------------------------------------------------ PIN y conexión
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(0, 12))
        pin_card = pack_card(row, self._card(row, "PIN de emparejamiento", RED))
        self._pin_label = tk.Label(pin_card, text="", bg=SURFACE, fg=TEXT, font=FONT_PIN)
        self._pin_label.pack(pady=(2, 6))
        pin_actions = tk.Frame(pin_card, bg=SURFACE)
        pin_actions.pack(fill="x", padx=16, pady=(0, 12))
        self._pin_button = self._neon_button(pin_actions, "◉  Ocultar", self._toggle_pin, BLUE)
        self._pin_button.pack(side="left", padx=(0, 8))
        self._neon_button(pin_actions, "⧉  Copiar PIN", self._copy_pin, GREEN).pack(side="left")
        self._update_pin()

        conn_card = pack_card(row, self._card(row, "Conexión", BLUE), "pc")
        self.section_cards["pc"] = conn_card
        self._var("conn", "Desconectado")
        self._var("clients", "0")
        self._var("last_device", "Último dispositivo: —")
        tk.Label(conn_card, textvariable=self.vars["conn"], bg=SURFACE, fg=GREEN,
                 font=FONT_LABEL, anchor="w").pack(fill="x", padx=16, pady=(0, 4))
        tk.Label(conn_card, textvariable=self.vars["last_device"], bg=SURFACE, fg=MUTED,
                 font=FONT_SMALL, anchor="w").pack(fill="x", padx=16, pady=(0, 4))
        self._var("pc", "—")
        tk.Label(conn_card, textvariable=self.vars["pc"], bg=SURFACE, fg=TEXT,
                 font=("Consolas", 14, "bold"), anchor="w").pack(fill="x", padx=16, pady=(0, 12))

        gpu_card = pack_card(row, self._card(row, "GPU", RED), "gpu")
        self.section_cards["gpu"] = gpu_card
        gauge = Gauge(gpu_card, RED, "GPU")
        gauge.pack(side="left", padx=(14, 8), pady=12)
        self.gauges["gpu"] = gauge
        gpu_info = tk.Frame(gpu_card, bg=SURFACE)
        gpu_info.pack(side="left", fill="both", expand=True, pady=12)
        self._var("gpu", "—")
        tk.Label(gpu_info, textvariable=self.vars["gpu"], bg=SURFACE, fg=RED,
                 font=FONT_VALUE, anchor="w").pack(anchor="w")
        self._var("gpu_name", "—")
        tk.Label(gpu_info, textvariable=self.vars["gpu_name"], bg=SURFACE, fg=MUTED,
                 font=FONT_SMALL, anchor="w", wraplength=180).pack(anchor="w")
        self._bar(gpu_card, "gpu", RED)

        # ------------------------------------------------------ segunda fila
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(0, 12))
        disk_card = pack_card(row, self._card(row, "Discos", GREEN))
        self.section_cards["disk"] = disk_card
        self._disk_box = tk.Frame(disk_card, bg=SURFACE)
        self._disk_box.pack(fill="x", padx=16, pady=(0, 14))
        self._disk_sig: tuple = ()
        self._disk_rows: list[tuple[tk.Canvas, tk.StringVar, str]] = []
        self._var("disk_empty", "")
        tk.Label(disk_card, textvariable=self.vars["disk_empty"], bg=SURFACE, fg=MUTED,
                 font=FONT_SMALL).pack(anchor="w", padx=16, pady=(0, 12))

        temps = pack_card(row, self._card(row, "Temperatura", BLUE), "temps")
        self.section_cards["temps"] = temps
        gauge = Gauge(temps, BLUE, "CPU °C")
        gauge.pack(side="left", padx=(14, 8), pady=12)
        self.gauges["temps"] = gauge
        temp_info = tk.Frame(temps, bg=SURFACE)
        temp_info.pack(side="left", fill="both", expand=True, pady=12)
        self._temp_labels: dict[str, tk.Label] = {}
        for title, key in (("CPU", "cpu_temp"), ("GPU", "gpu_temp")):
            self._var(key, "N/D")
            label = tk.Label(temp_info, textvariable=self.vars[key], bg=SURFACE, fg=TEXT,
                             font=("Consolas", 15, "bold"), anchor="w")
            label.pack(anchor="w", pady=2)
            tk.Label(temp_info, text=title, bg=SURFACE, fg=MUTED, font=FONT_SMALL, anchor="w").pack(anchor="w")
            self._temp_labels[key] = label

        system_card = pack_card(row, self._card(row, "Sistema", GREEN))
        self.section_cards["system"] = system_card
        self._var("uptime", "—")
        self._var("os_name", "—")
        for label, key in (("Equipo", "pc"), ("Sistema", "os_name"), ("Tiempo activo", "uptime")):
            line = tk.Frame(system_card, bg=SURFACE)
            line.pack(fill="x", padx=16, pady=2)
            tk.Label(line, text=label, bg=SURFACE, fg=MUTED, font=FONT_SMALL, width=14, anchor="w").pack(side="left")
            tk.Label(line, textvariable=self.vars[key], bg=SURFACE, fg=TEXT, font=FONT_SMALL,
                     anchor="w").pack(side="left")

        audio_card = self._card(parent, "Audio", GREEN)
        audio_card.pack(fill="x", pady=(0, 12))
        self.section_cards["audio"] = audio_card
        self._audio_sig: tuple = ()
        self._audio_dragging = False
        self._audio_volume_var = tk.DoubleVar(value=0.0)
        self._audio_mute_var = tk.BooleanVar(value=False)
        self._var("audio_label", "—")
        body = tk.Frame(audio_card, bg=SURFACE)
        body.pack(fill="x", padx=16, pady=(0, 16))
        self._audio_devices_box = tk.Frame(body, bg=SURFACE)
        self._audio_devices_box.pack(fill="x", pady=(0, 12))
        volume_row = tk.Frame(body, bg=SURFACE)
        volume_row.pack(fill="x")
        slider = tk.Scale(
            volume_row, from_=0, to=100, resolution=1, orient="horizontal",
            variable=self._audio_volume_var, showvalue=0, bd=0, bg=SURFACE, fg=GREEN,
            activebackground=GREEN, troughcolor=SURFACE_2, highlightthickness=0,
            sliderrelief="flat", sliderlength=18, width=6, relief="flat",
            command=lambda _v: self._set_audio_volume(),
        )
        slider.pack(side="left", fill="x", expand=True)
        slider.bind("<ButtonPress-1>", lambda _e: setattr(self, "_audio_dragging", True))
        slider.bind("<ButtonRelease-1>", lambda _e: setattr(self, "_audio_dragging", False))
        tk.Label(volume_row, textvariable=self.vars["audio_label"], bg=SURFACE, fg=TEXT,
                 font=FONT_LABEL, width=18, anchor="e").pack(side="left", padx=(14, 14))
        Switch(volume_row, self._audio_mute_var, self._set_audio_mute).pack(side="right")
        tk.Label(volume_row, text="Silenciar", bg=SURFACE, fg=MUTED,
                 font=FONT_SMALL).pack(side="right", padx=(0, 10))

        actions = self._card(parent, "Centro de acciones", BLUE)
        actions.pack(fill="x")
        grid = tk.Frame(actions, bg=SURFACE)
        grid.pack(fill="x", padx=16, pady=(0, 18))
        self.section_cards["actions"] = actions

        def audio_action(name: str):
            return lambda: threading.Thread(target=self._quick_audio, args=(name,), daemon=True).start()

        groups = (
            ("Conexión", (
                ("⧉  Copiar IP", self._copy_ip, BLUE),
                ("⧉  Copiar conexión", self._copy_connection, GREEN),
                ("▦  Ver QR", self._show_qr, GREEN),
            )),
            ("Sistema", (
                ("↻  Reiniciar", self._restart, BLUE),
                ("↙  Minimizar", self.hide_to_tray, MUTED),
                ("▤  Abrir unidades", self._open_drives_menu, BLUE),
                ("▣  Modo kiosco", self._toggle_kiosk, BLUE),
                ("↥  Buscar actualización", self._check_update, GREEN),
                ("ⓘ  Acerca de", self._show_about, MUTED),
            )),
            ("Audio", (
                ("⊘  Silenciar", audio_action("mute"), RED),
                ("◐  Volumen 20 %", audio_action("volume20"), GREEN),
                ("☾  Modo noche", audio_action("night"), BLUE),
            )),
            ("Energía", (
                ("⏻  Programar apagado", self._schedule_power, RED),
            )),
        )
        for title, items in groups:
            column = tk.Frame(grid, bg=SURFACE)
            column.pack(side="left", fill="both", expand=True, padx=(0, 12))
            tk.Label(column, text=title.upper(), bg=SURFACE, fg=MUTED,
                     font=FONT_SECTION, anchor="w").pack(fill="x", pady=(0, 8))
            for label, command, color in items:
                self._neon_button(column, label, command, color).pack(fill="x", pady=3)
        tk.Checkbutton(
            grid, text="Iniciar con Windows", variable=self._startup_var,
            command=self._toggle_startup, bg=SURFACE, fg=TEXT, selectcolor=SURFACE_2,
            activebackground=SURFACE, font=FONT_SMALL,
        ).pack(anchor="w", pady=(12, 0))

    def _page_header(self, parent: tk.Widget, title: str, subtitle: str) -> None:
        head = tk.Frame(parent, bg=BG)
        head.pack(fill="x", padx=4, pady=(4, 12))
        tk.Label(head, text=title, bg=BG, fg=TEXT, font=FONT_TITLE).pack(anchor="w")
        tk.Label(head, text=subtitle, bg=BG, fg=MUTED, font=FONT_SUB).pack(anchor="w")

    def _build_settings(self, parent: tk.Widget) -> None:
        self._page_header(parent, "Ajustes", "Configura el servidor, las alertas y la conexión")
        grid = tk.Frame(parent, bg=BG)
        grid.pack(fill="both", expand=True, padx=4)
        grid.columnconfigure(0, weight=1, uniform="settings")
        grid.columnconfigure(1, weight=1, uniform="settings")

        def section(row: int, col: int, title: str, accent: str) -> tk.Frame:
            card = self._card(grid, title, accent)
            card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
            inner = tk.Frame(card, bg=SURFACE)
            inner.pack(fill="both", expand=True, padx=16, pady=(0, 14))
            return inner

        server = section(0, 0, "Servidor", BLUE)
        self._row_text(server, f"Host {self.config.host} · Puerto {self.config.port} · UDP {self.config.discovery_port}")
        self._toggle(server, "Registro detallado", self._access_var, self._apply_access, "requiere reiniciar")

        perf = section(0, 1, "Rendimiento", BLUE)
        profile_row = self._row(perf, "Perfil")
        profile_combo = ttk.Combobox(
            profile_row, textvariable=self._profile_var,
            values=["rendimiento", "ahorro", "silencioso"], state="readonly", width=16,
        )
        profile_combo.pack(side="right")
        profile_combo.bind("<<ComboboxSelected>>", lambda _: self._apply_profile())
        self._scale(perf, "Intervalo de muestreo (s)", self._interval_var, 0.25, 60.0, 0.25, self._apply_interval)

        alerts = section(1, 0, "Alertas", RED)
        self._toggle(alerts, "Alertas activas", self._alerts_var, self._apply_alerts)
        self._scale(alerts, "Temperatura CPU (°C)", self._cpu_temp_var, 40.0, 110.0, 1.0, self._apply_alerts)
        self._scale(alerts, "Espacio libre mínimo (%)", self._disk_var, 1.0, 50.0, 1.0, self._apply_alerts)

        conn = section(1, 1, "Conectividad", GREEN)
        self._toggle(conn, "Vigilante USB", self._usb_var, self._apply_usb_watch, "restaura adb reverse")
        self._toggle(conn, "Descubrimiento UDP", self._discovery_var, self._apply_discovery, "anuncia el PC en la red")
        self._toggle(conn, "Icono en bandeja", self._tray_var, self._apply_tray, "requiere reiniciar")
        self._toggle(conn, "Modo solo USB", self._usb_only_var, self._apply_usb_only, "reinicia el servidor")

        security = section(2, 0, "Seguridad", RED)
        self._toggle(security, "Permitir nuevas vinculaciones", self._allow_pairing_var, self._apply_pairing)
        self._toggle(security, "Notificaciones", self._notifications_var, self._apply_notifications)
        self._toggle(security, "Mantener mi PIN", self._pin_lock_var, self._toggle_pin_lock,
                     "no se regenera solo")
        pin_row = self._row(security, "PIN propio (6 dígitos)")
        self._custom_pin_var = tk.StringVar(value=self.config.custom_pin or "")
        tk.Entry(
            pin_row, textvariable=self._custom_pin_var, width=10, show="*",
            bg=SURFACE_2, fg=TEXT, insertbackground=BLUE, relief="flat", bd=0,
        ).pack(side="right", padx=(8, 0))
        buttons = tk.Frame(security, bg=SURFACE)
        buttons.pack(fill="x", pady=(8, 0))
        self._neon_button(buttons, "Usar mi PIN", self._apply_custom_pin, BLUE).pack(side="left", padx=(0, 8))
        self._neon_button(buttons, "Cambiar PIN", self._change_pin, RED).pack(side="left", padx=(0, 8))
        self._neon_button(buttons, "Regenerar token", self._regenerate_token, RED).pack(side="left")

        view = section(2, 1, "Vista", BLUE)
        self._toggle(view, "Mostrar PIN", self._pin_visible, self._toggle_pin)
        labels = {"cpu": "CPU", "gpu": "GPU", "ram": "Memoria", "temps": "Temperaturas", "pc": "Conexión"}
        for key in CARD_KEYS:
            self._toggle(view, f"Tarjeta {labels[key]}", self._card_vars[key], self._apply_cards)
        theme_row = self._row(view, "Tema")
        combo = ttk.Combobox(
            theme_row, textvariable=self._theme_var,
            values=list(THEME_LABELS.values()), state="readonly", width=16,
        )
        combo.pack(side="right")
        combo.bind("<<ComboboxSelected>>", lambda _: self._apply_theme())

    def _row_text(self, parent: tk.Widget, text: str) -> None:
        tk.Label(parent, text=text, bg=SURFACE, fg=MUTED, font=FONT_SMALL,
                 anchor="w", justify="left").pack(fill="x", pady=(0, 4))

    def _build_history(self, parent: tk.Widget) -> None:
        self._page_header(parent, "Histórico", "CPU, GPU, memoria y temperatura en el tiempo")
        colors = dict(bg=BG, surface=SURFACE, surface2=SURFACE_2, border=BORDER, text=TEXT,
                      muted=MUTED, accent=BLUE, ok=GREEN, alert=RED, warn="#FF9F0A")
        fonts = dict(label=FONT_SMALL, small=FONT_SMALL, value=FONT_VALUE)
        self._history = build_history_panel(parent, colors, fonts, self._enqueue_schedule)
        self._history["frame"].pack(fill="both", expand=True, padx=4)

    def _enqueue_schedule(self, callback, *args) -> None:
        self._enqueue(callback, *args)

    def _build_advanced(self, parent: tk.Widget) -> None:
        self._page_header(parent, "Sensores", "Todo lo que expone LibreHardwareMonitor")
        self._advanced_groups: dict[str, tk.Frame] = {}
        self._advanced_rows: dict[str, dict[str, tk.Label]] = {}
        self._advanced_last = 0.0
        self._advanced_box = tk.Frame(parent, bg=BG)
        self._advanced_box.pack(fill="both", expand=True)

        groups = (
            ("Temperaturas", "temperatures", "°C", 100.0, BLUE),
            ("Ventiladores", "fans", "RPM", 10000.0, GREEN),
            ("Voltajes", "voltages", "V", 15.0, RED),
            ("Frecuencias", "clocks", "MHz", 5000.0, BLUE),
            ("Cargas", "loads", "%", 100.0, GREEN),
        )

        for title, key, unit, maximum, color in groups:
            card = self._card(self._advanced_box, title, color)
            card.pack(fill="x", padx=4, pady=6)
            grid = tk.Frame(card, bg=SURFACE)
            grid.pack(fill="x", padx=16, pady=(0, 14))
            grid.columnconfigure(0, weight=1, uniform=key)
            grid.columnconfigure(1, weight=1, uniform=key)
            grid.columnconfigure(2, weight=1, uniform=key)
            self._advanced_groups[key] = (grid, unit, maximum, color)
            self._advanced_rows[key] = {}

        self._advanced_refresh_button = self._neon_button(parent, "Actualizar", self._fetch_advanced, BLUE)
        self._advanced_refresh_button.pack(anchor="w", padx=4, pady=(4, 12))

        self._fetch_advanced()

    def _apply_ttk_style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Treeview", background=SURFACE_2, fieldbackground=SURFACE_2,
                        foreground=TEXT, bordercolor=BORDER, rowheight=26, font=FONT_SMALL)
        style.configure("Treeview.Heading", background=SURFACE, foreground=MUTED,
                        bordercolor=BORDER, font=FONT_SECTION, relief="flat")
        style.map("Treeview", background=[("selected", BLUE)], foreground=[("selected", "#FFFFFF")])
        style.configure("Vertical.TScrollbar", background=SURFACE_2, troughcolor=SURFACE,
                        bordercolor=SURFACE, arrowcolor=MUTED, relief="flat")
        style.configure("TCombobox", fieldbackground=SURFACE_2, background=SURFACE_2,
                        foreground=TEXT, arrowcolor=BLUE, bordercolor=BORDER)
        style.map("TCombobox", fieldbackground=[("readonly", SURFACE_2)],
                  foreground=[("readonly", TEXT)])

    def _update_pin(self) -> None:
        self._pin_label.configure(text=str(self.config.pin) if self._pin_visible.get() else "••••••")
        self._pin_button.configure(text="Ocultar PIN" if self._pin_visible.get() else "Mostrar PIN")

    def _toggle_pin(self) -> None:
        visible = not self._pin_visible.get()
        self._pin_visible.set(visible)
        if self._pin_hide_job:
            try:
                self.root.after_cancel(self._pin_hide_job)
            except Exception:
                pass
        if visible:
            self._pin_hide_job = self.root.after(30000, self._auto_hide_pin)
        self._update_pin()
        self._hint("PIN visible durante 30 segundos" if visible else "PIN oculto")

    def _auto_hide_pin(self) -> None:
        self._pin_visible.set(False)
        self._pin_hide_job = None
        self._update_pin()
        self._hint("PIN oculto automáticamente")

    def _build_devices(self, parent: tk.Widget) -> None:
        self._page_header(parent, "Dispositivos", "Móviles vinculados a este PC")
        card = self._card(parent, "Dispositivos vinculados", BLUE)
        card.pack(fill="both", expand=True, padx=4, pady=6)
        frame = tk.Frame(card, bg=SURFACE)
        frame.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        tree = ttk.Treeview(frame, columns=("name", "date"), show="headings", height=14)
        tree.heading("name", text="Dispositivo")
        tree.heading("date", text="Vinculado")
        tree.column("name", width=300, anchor="w")
        tree.column("date", width=200, anchor="w")
        tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scrollbar.pack(side="right", fill="y")
        tree.configure(yscrollcommand=scrollbar.set)
        self._devices_tree = tree
        dev_buttons = tk.Frame(card, bg=SURFACE)
        dev_buttons.pack(fill="x", padx=14, pady=(0, 10))
        self._neon_button(dev_buttons, "Actualizar lista", self._refresh_devices).pack(side="left", padx=(0, 8))
        self._neon_button(dev_buttons, "Revocar seleccionado", self._revoke_device, RED).pack(side="left")
        tk.Label(
            card,
            text="Revocar rota el token: todos los móviles tendrán que emparejar de nuevo.",
            bg=SURFACE, fg=MUTED, font=FONT_SMALL,
        ).pack(anchor="w", padx=14, pady=(0, 12))

    def _refresh_devices(self) -> None:
        tree = getattr(self, "_devices_tree", None)
        if tree is None:
            return
        for item in tree.get_children():
            tree.delete(item)
        for index, device in enumerate(self.config.paired_devices):
            tree.insert("", "end", iid=str(index),
                        values=(device.get("name", "?"), device.get("pairedAt", "?")))

    def _build_log(self, parent: tk.Widget) -> None:
        self._page_header(parent, "Registro", "Diagnóstico, sensores y actividad del servidor")
        diag = self._card(parent, "Diagnóstico", BLUE)
        diag.pack(fill="x", padx=4, pady=6)
        d_inner = tk.Frame(diag, bg=SURFACE)
        d_inner.pack(fill="x", padx=14, pady=(0, 12))
        self._var("sensor", "Sensores: sin consultar")
        tk.Label(
            d_inner, textvariable=self.vars["sensor"], bg=SURFACE, fg=TEXT,
            font=FONT_SMALL, anchor="w",
        ).pack(fill="x")
        d_buttons = tk.Frame(d_inner, bg=SURFACE)
        d_buttons.pack(fill="x", pady=(6, 0))
        self._neon_button(d_buttons, "Prueba de conexión", self._run_diagnostics, GREEN).pack(side="left", padx=(0, 8))
        self._neon_button(d_buttons, "Ver sensores", lambda: self._refresh_sensors(show=True)).pack(side="left", padx=(0, 8))
        self._neon_button(d_buttons, "Reinstalar sensores", self._reinstall_sensors, RED).pack(side="left")

        card = self._card(parent, "Registro del servidor", GREEN)
        card.pack(fill="both", expand=True, padx=4, pady=6)
        frow = tk.Frame(card, bg=SURFACE)
        frow.pack(fill="x", padx=14, pady=(2, 6))
        tk.Label(frow, text="Filtrar:", bg=SURFACE, fg=MUTED, font=FONT_SMALL).pack(side="left")
        self._log_filter = tk.Entry(
            frow, bg=BG, fg=TEXT, insertbackground=BLUE, font=FONT_SMALL,
            relief="flat", bd=1, highlightbackground=SURFACE_2,
        )
        self._log_filter.pack(side="left", fill="x", expand=True, padx=6)
        self._log_filter.bind("<KeyRelease>", lambda _: self._refresh_log())
        frame = tk.Frame(card, bg=SURFACE)
        frame.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        self._log_text = tk.Text(frame, bg=BG, fg=TEXT, font=("Consolas", 9), wrap="none", height=16, bd=0)
        self._log_text.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self._log_text.yview)
        scrollbar.pack(side="right", fill="y")
        self._log_text.configure(yscrollcommand=scrollbar.set, state="disabled")
        self._log_text.tag_configure("error", foreground=RED)
        self._log_text.tag_configure("warn", foreground="#FF9F0A")
        self._log_text.tag_configure("info", foreground=TEXT)
        buttons = tk.Frame(card, bg=SURFACE)
        buttons.pack(fill="x", padx=14, pady=(0, 12))
        for text, command in (
            ("Actualizar", self._refresh_log),
            ("Copiar", self._copy_log),
            ("Limpiar vista", self._clear_log_view),
            ("Exportar informe", self._export_report),
            ("Abrir carpeta de datos", self._open_log_folder),
        ):
            self._neon_button(buttons, text, command, GREEN).pack(side="left", padx=(0, 8))

    @staticmethod
    def _log_tag(line: str) -> str:
        upper = line.upper()
        if "ERROR" in upper or "TRACEBACK" in upper or "EXCEPTION" in upper:
            return "error"
        if "WARN" in upper:
            return "warn"
        return "info"

    def _refresh_log(self) -> None:
        try:
            lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-300:]
        except Exception:
            lines = ["(sin registro todavía)"]
        query = self._log_filter.get().strip().lower() if hasattr(self, "_log_filter") else ""
        if query:
            lines = [line for line in lines if query in line.lower()]
        self._log_text.configure(state="normal")
        self._log_text.delete("1.0", "end")
        for line in lines:
            self._log_text.insert("end", line + "\n", self._log_tag(line))
        self._log_text.configure(state="disabled")
        self._log_text.see("end")

    def _copy_log(self) -> None:
        try:
            import pyperclip
            pyperclip.copy(self._log_text.get("1.0", "end-1c"))
            self._hint("Registro visible copiado al portapapeles")
        except Exception:
            self._hint("No se pudo copiar el registro")

    def _clear_log_view(self) -> None:
        self._log_text.configure(state="normal")
        self._log_text.delete("1.0", "end")
        self._log_text.configure(state="disabled")
        self._hint("Vista limpiada (el archivo en disco no se ha borrado)")

    def _open_log_folder(self) -> None:
        try:
            os.startfile(str(LOG_FILE.parent))
            self._hint("Carpeta de datos abierta")
        except Exception:
            self._hint("No se pudo abrir la carpeta de datos")

    def _run_diagnostics(self) -> None:
        self._hint("Probando conexión…")
        def worker() -> None:
            try:
                results = self.controller.run_diagnostics()
            except Exception as exc:
                results = [{"name": "Diagnóstico", "ok": False, "detail": str(exc)}]
            self._enqueue(self._show_diagnostics, results)
        threading.Thread(target=worker, daemon=True).start()

    def _show_diagnostics(self, results: list[dict]) -> None:
        top = tk.Toplevel(self.root)
        top.title("Prueba de conexión")
        top.configure(bg=BG)
        text = tk.Text(top, bg=BG, fg=TEXT, font=("Consolas", 10), width=66, height=10, bd=0)
        text.pack(fill="both", expand=True, padx=14, pady=14)
        text.tag_configure("ok", foreground=GREEN)
        text.tag_configure("bad", foreground=RED)
        for item in results:
            ok = bool(item.get("ok"))
            text.insert("end", f"[{'OK  ' if ok else 'FAIL'}] {item.get('name')}: {item.get('detail')}\n",
                        "ok" if ok else "bad")
        text.configure(state="disabled")
        buttons = tk.Frame(top, bg=BG)
        buttons.pack(fill="x", padx=14, pady=(0, 12))
        self._neon_button(buttons, "Repetir", lambda: (top.destroy(), self._run_diagnostics()), GREEN).pack(
            side="left", padx=(0, 8))
        self._neon_button(buttons, "Cerrar", top.destroy).pack(side="left")
        self._hint("Prueba de conexión terminada")

    def _refresh_sensors(self, show: bool = False) -> None:
        def worker() -> None:
            try:
                info = self.controller.sensor_status()
            except Exception as exc:
                info = {"error": str(exc)}
            self._enqueue(self._apply_sensor_status, info, show)
        threading.Thread(target=worker, daemon=True).start()

    def _apply_sensor_status(self, info: dict, show: bool) -> None:
        info = info or {}
        task = info.get("task", "?")
        mode = info.get("mode", "?")
        count = info.get("sensors", 0)
        temp = _fmt(info.get("cpuTemp"), 1, " °C")
        power = _fmt(info.get("cpuPower"), 1, " W")
        self.vars["sensor"].set(f"Sensores: {count} · Tarea {task} · {mode} · CPU {temp} / {power}")
        if show:
            messagebox.showinfo("Estado de sensores",
                f"Tarea NEON-LHM: {task}\nModo: {mode}\nSensores: {count}\n"
                f"CPU: {temp} / {power}\nWeb local: {info.get('web')}\nWMI: {info.get('wmi')}",
                parent=self.root)

    def _reinstall_sensors(self) -> None:
        if not messagebox.askyesno("Reinstalar sensores",
            "Se abrirá instalar_sensores.bat. Ejecútalo como administrador y vuelve a abrir la app.",
            parent=self.root):
            return
        self._hint(self.controller.reinstall_sensors())

    def _quick_audio(self, action: str) -> None:
        try:
            result = self.controller.quick_audio(action)
        except Exception as exc:
            result = f"No se pudo aplicar el audio: {exc}"
        self._enqueue(self._hint, result)

    def _show_about(self) -> None:
        pin = str(self.config.pin)
        masked = pin[:2] + "••••" + pin[-2:] if len(pin) >= 4 else "••••"
        top = tk.Toplevel(self.root)
        top.title("Acerca de")
        top.configure(bg=BG)
        info = (
            f"{APP_NAME} v{VERSION}\n\n"
            f"Equipo: {self.vars['pc'].get()}\n"
            f"IP local: {self.vars['ip'].get()}\n"
            f"Puerto: {self.config.port}\n"
            f"PIN: {masked}\n"
            f"Tema: {self._theme_var.get()}\n\n"
            "Telemetría y comandos reales, sin servidores externos.\n"
            "Documentación: README.md y carpeta docs\\ del proyecto."
        )
        tk.Label(top, text=info, bg=BG, fg=TEXT, font=FONT_SMALL, justify="left", anchor="w").pack(
            fill="x", padx=16, pady=16)
        buttons = tk.Frame(top, bg=BG)
        buttons.pack(fill="x", padx=16, pady=(0, 14))
        self._neon_button(buttons, "Abrir documentación", self._open_docs, GREEN).pack(side="left", padx=(0, 8))
        self._neon_button(buttons, "Cerrar", top.destroy).pack(side="left")

    def _open_docs(self) -> None:
        target = Path(__file__).resolve().parents[1] / "README.md"
        try:
            if target.exists():
                os.startfile(str(target))
                self._hint("Documentación abierta")
            else:
                messagebox.showinfo("Documentación",
                    "Los archivos están en la carpeta docs\\ del proyecto NEON-PC-CONTROL.",
                    parent=self.root)
        except Exception:
            self._hint("No se pudo abrir la documentación")

    def _apply_profile(self) -> None:
        name = self._profile_var.get()
        def worker() -> None:
            try:
                result = self.controller.apply_profile(name)
            except Exception as exc:
                result = str(exc)
            self._enqueue(self._profile_applied, result)
        threading.Thread(target=worker, daemon=True).start()

    def _profile_applied(self, result: str) -> None:
        self._sync_toggles()
        self._hint(result)

    def _schedule_power(self) -> None:
        top = tk.Toplevel(self.root)
        top.title("Programar apagado")
        top.configure(bg=BG)
        tk.Label(top, text="Acción", bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(14, 2))
        action_var = tk.StringVar(value="Apagar")
        ttk.Combobox(
            top, textvariable=action_var,
            values=["Apagar", "Reiniciar", "Suspender", "Bloquear"],
            state="readonly", width=18,
        ).pack(anchor="w", padx=16)
        tk.Label(top, text="Minutos", bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(8, 2))
        minutes_var = tk.IntVar(value=5)
        tk.Spinbox(top, from_=1, to=120, textvariable=minutes_var, width=8).pack(anchor="w", padx=16)
        tk.Label(
            top, text="Se ejecutará en este PC. Puedes cancelarlo antes de tiempo.",
            bg=BG, fg=MUTED, font=FONT_SMALL,
        ).pack(anchor="w", padx=16, pady=10)

        mapping = {"Apagar": "shutdown", "Reiniciar": "restart", "Suspender": "sleep", "Bloquear": "lock"}

        def apply() -> None:
            action = mapping.get(action_var.get(), "shutdown")
            seconds = max(1, int(minutes_var.get())) * 60
            def worker() -> None:
                try:
                    result = self.controller.schedule_power(action, seconds)
                except Exception as exc:
                    result = str(exc)
                self._enqueue(self._hint, result)
            threading.Thread(target=worker, daemon=True).start()
            top.destroy()

        def cancel() -> None:
            self._hint(self.controller.cancel_power())

        buttons = tk.Frame(top, bg=BG)
        buttons.pack(fill="x", padx=16, pady=(0, 14))
        self._neon_button(buttons, "Programar", apply, RED).pack(side="left", padx=(0, 8))
        self._neon_button(buttons, "Cancelar temporizador", cancel).pack(side="left", padx=(0, 8))
        self._neon_button(buttons, "Cerrar", top.destroy).pack(side="left")

    def _open_drives_menu(self) -> None:
        menu = tk.Menu(
            self.root, tearoff=0, bg=SURFACE, fg=TEXT,
            activebackground=HOVER, activeforeground=TEXT, font=FONT_SMALL,
        )
        drives = (self.state.last_snapshot or {}).get("storage") or []
        added = False
        for drive in drives:
            letter = str(drive.get("letter") or "").strip().rstrip(":")
            if not letter:
                continue
            menu.add_command(
                label=f"Abrir {letter}:\\",
                command=lambda value=letter: self._open_drive(value),
            )
            added = True
        if not added:
            menu.add_command(label="Sin unidades detectadas", state="disabled")
        menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def _open_drive(self, letter: str) -> None:
        threading.Thread(
            target=self.controller.open_drive, args=(f"{letter}:\\",), daemon=True
        ).start()
        self._hint(f"Abriendo unidad {letter}:")

    def _export_report(self) -> None:
        self._hint("Generando informe…")
        pc = self.vars["pc"].get()
        ip = self.vars["ip"].get()
        pin = str(self.config.pin)
        profile = self.config.profile
        theme = self.config.theme
        port = self.config.port

        def worker() -> None:
            try:
                checks = self.controller.run_diagnostics()
            except Exception as exc:
                checks = [{"name": "Diagnóstico", "ok": False, "detail": str(exc)}]
            try:
                sensors = self.controller.sensor_status()
            except Exception:
                sensors = {}
            masked = pin[:2] + "••••" + pin[-2:] if len(pin) >= 4 else "••••"
            lines = [
                f"{APP_NAME} v{VERSION} - Informe",
                f"Fecha: {datetime.now():%Y-%m-%d %H:%M:%S}",
                f"Equipo: {pc} · IP: {ip} · Puerto: {port} · PIN: {masked}",
                f"Perfil: {profile} · Tema: {theme}",
                "",
                "== DIAGNÓSTICO ==",
            ]
            for item in checks:
                mark = "OK" if item.get("ok") else "FAIL"
                lines.append(f"[{mark}] {item.get('name')}: {item.get('detail')}")
            lines += [
                "",
                "== SENSORES ==",
                f"Tarea NEON-LHM: {sensors.get('task', '?')} · Modo: {sensors.get('mode', '?')}",
                f"Sensores: {sensors.get('sensors', 0)} · CPU: "
                f"{_fmt(sensors.get('cpuTemp'), 1, ' °C')} / {_fmt(sensors.get('cpuPower'), 1, ' W')}",
                "",
                "== REGISTRO (últimas 100 líneas) ==",
            ]
            try:
                lines.extend(LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-100:])
            except Exception:
                pass
            desktop = Path(os.getenv("USERPROFILE", str(Path.home()))) / "Desktop"
            path = desktop / f"NEON_informe_{datetime.now():%Y%m%d_%H%M%S}.txt"
            try:
                path.write_text("\n".join(lines), encoding="utf-8")
                self._enqueue(self._hint, f"Informe guardado: {path}")
            except Exception as exc:
                self._enqueue(self._hint, f"No se pudo guardar el informe: {exc}")

        threading.Thread(target=worker, daemon=True).start()

    def _check_sensors_alive(self) -> None:
        def worker() -> None:
            try:
                alive = bool(self.controller.sensors_alive())
            except Exception:
                alive = False
            self._enqueue(self._apply_sensor_alive, alive)
        threading.Thread(target=worker, daemon=True).start()

    def _apply_sensor_alive(self, alive: bool) -> None:
        if self._notifications_var.get():
            if self._sensors_ok is True and not alive:
                self._toast("Sensores caídos", "LibreHardwareMonitor no responde")
            elif self._sensors_ok is False and alive:
                self._toast("Sensores restaurados", "LibreHardwareMonitor responde de nuevo")
        self._sensors_ok = alive
        if not alive:
            self.vars["sensor"].set("Sensores: LibreHardwareMonitor no responde")

    def _copy_ip(self) -> None:
        try:
            import pyperclip
            pyperclip.copy(self.vars["ip"].get())
            self._hint("IP copiada al portapapeles")
        except Exception:
            self._hint("No se pudo copiar la IP")

    def _copy_pin(self) -> None:
        try:
            import pyperclip
            pyperclip.copy(self.config.pin)
            self._hint("PIN copiado al portapapeles")
        except Exception:
            self._hint("No se pudo copiar el PIN")

    def _restart(self) -> None:
        self._hint("Reiniciando servidor…")
        threading.Thread(target=self.controller.restart, daemon=True).start()

    def _toggle_startup(self) -> None:
        threading.Thread(target=self.controller.toggle_startup, daemon=True).start()
        self._hint("Inicio con Windows actualizado")
        self.root.after(300, lambda: self._startup_var.set(self.config.start_with_windows))

    def _on_tab_changed(self, _event=None) -> None:
        tab = self.notebook.index("current")
        active = getattr(self, "_active_nav", None)
        targets = getattr(self, "_nav_targets", [])
        if active is not None and active < len(targets) and targets[active][0] == tab:
            index = active
        else:
            index = self._nav_index_for_tab(tab)
        self._active_nav = None
        self._update_nav(index)
        buttons = getattr(self, "_nav_buttons", [])
        if 0 <= index < len(buttons):
            button = buttons[index]
            button.configure(bg=BLUE, fg="#FFFFFF")
            if self._nav_job:
                try:
                    self.root.after_cancel(self._nav_job)
                except Exception:
                    pass
            self._nav_job = self.root.after(180, self._update_nav, index)
        if tab == 4 and getattr(self, "_history", None):
            self._history["refresh"]()
        if tab == 5 and getattr(self, "_advanced_box", None) is not None:
            self._fetch_advanced()
        if tab == 2:
            self._refresh_devices()
        elif tab == 3:
            self._refresh_log()

    def _sync_toggles(self) -> None:
        self._startup_var.set(self.config.start_with_windows)
        self._alerts_var.set(self.config.alerts_enabled)
        self._cpu_temp_var.set(self.config.alert_cpu_temp)
        self._disk_var.set(self.config.alert_disk_free_percent)
        self._interval_var.set(self.config.interval_seconds)
        self._usb_var.set(self.config.usb_watchdog)
        self._discovery_var.set(self.config.discovery_enabled)
        self._tray_var.set(self.config.tray)
        self._access_var.set(self.config.access_log)
        self._usb_only_var.set(self.config.usb_only)
        self._allow_pairing_var.set(self.config.allow_pairing)
        self._notifications_var.set(self.config.notifications_enabled)
        self._theme_var.set(THEME_LABELS.get(self.config.theme, THEME_LABELS["hud"]))
        self._profile_var.set(self.config.profile)
        self._pin_lock_var.set(self.config.pin_locked)
        if hasattr(self, "_custom_pin_var"):
            self._custom_pin_var.set(self.config.custom_pin or "")
        self._hint("Ajustes sincronizados con el servidor")

    def _apply_cards(self) -> None:
        self.controller.set_visible_cards({key: bool(var.get()) for key, var in self._card_vars.items()})
        for key, (frame, kwargs) in self.cards.items():
            if self._card_vars[key].get():
                frame.pack(**kwargs)
            else:
                frame.pack_forget()

    def _apply_interval(self) -> None:
        self.controller.set_interval(self._interval_var.get())
        self._hint(f"Intervalo de muestreo: {self._interval_var.get():.2f} s")

    def _apply_alerts(self) -> None:
        self.controller.set_alerts(
            self._alerts_var.get(),
            self._cpu_temp_var.get(),
            self._disk_var.get(),
        )
        self._hint("Alertas actualizadas")

    def _apply_usb_watch(self) -> None:
        self.controller.set_usb_watchdog(self._usb_var.get())
        self._hint("Vigilante USB activado" if self._usb_var.get() else "Vigilante USB desactivado")

    def _apply_discovery(self) -> None:
        self.controller.set_discovery(self._discovery_var.get())
        self._hint("Descubrimiento UDP activado" if self._discovery_var.get() else "Descubrimiento UDP desactivado")

    def _apply_tray(self) -> None:
        self.controller.set_tray(self._tray_var.get())
        self._hint("Icono en bandeja: reinicia el servidor para aplicar")

    def _apply_access(self) -> None:
        self.controller.set_access_log(self._access_var.get())
        self._hint("Registro detallado: reinicia el servidor para aplicar")

    def _apply_usb_only(self) -> None:
        enabled = self._usb_only_var.get()
        threading.Thread(target=self.controller.set_usb_only, args=(enabled,), daemon=True).start()
        self._hint("Modo solo USB aplicando…")
        self.root.after(1500, self._sync_toggles)

    def _apply_pairing(self) -> None:
        self.controller.set_allow_pairing(self._allow_pairing_var.get())
        self._hint("Nuevas vinculaciones permitidas" if self._allow_pairing_var.get() else "Nuevas vinculaciones bloqueadas")

    def _apply_notifications(self) -> None:
        self.controller.set_notifications(self._notifications_var.get())
        self._hint("Notificaciones activadas" if self._notifications_var.get() else "Notificaciones desactivadas")

    def _toggle_pin_lock(self) -> None:
        self.controller.set_pin_lock(self._pin_lock_var.get())
        self._hint("Tu PIN se conservará" if self._pin_lock_var.get() else "El PIN podrá regenerarse")

    def _apply_custom_pin(self) -> None:
        value = self._custom_pin_var.get().strip()
        if len(value) != 6 or not value.isdigit():
            messagebox.showerror("PIN", "Escribe exactamente 6 dígitos.", parent=self.root)
            return
        self.controller.set_pin(value)
        self._pin_lock_var.set(True)
        self.controller.set_pin_lock(True)
        self._custom_pin_var.set(value)
        self._update_pin()
        self._hint("PIN propio aplicado y protegido")

    def _change_pin(self) -> None:
        if not messagebox.askyesno("Cambiar PIN",
            "¿Cambiar el PIN de emparejamiento?\nLos móviles ya vinculados seguirán conectados con su token.",
            parent=self.root):
            return
        value = simpledialog.askstring("Nuevo PIN", "6 dígitos (vacío = generar uno nuevo):",
                                      parent=self.root, show="*")
        if value is None:
            return
        value = value.strip()
        if value and (not value.isdigit() or len(value) != 6):
            messagebox.showerror("PIN", "Debe tener 6 dígitos o dejarse vacío", parent=self.root)
            return
        if value:
            self.controller.set_pin(value)
        else:
            self.controller.regenerate_pin()
        self._update_pin()
        self._hint("PIN actualizado")

    def _regenerate_token(self) -> None:
        if not messagebox.askyesno("Regenerar token",
            "Esto desconectará TODOS los móviles. Tendrán que emparejar de nuevo con el PIN. ¿Continuar?",
            parent=self.root):
            return
        threading.Thread(target=self.controller.regenerate_token, daemon=True).start()
        self._hint("Token regenerado; vuelve a emparejar los móviles")

    def _revoke_device(self) -> None:
        selected = self._devices_tree.selection()
        if not selected:
            self._hint("Selecciona un dispositivo de la lista")
            return
        index = int(selected[0])
        name = str(self._devices_tree.item(selected[0], "values")[0])
        if not messagebox.askyesno("Revocar dispositivo",
            f"¿Revocar '{name}'?\nSe rotará el token y todos los móviles tendrán que emparejar de nuevo.",
            parent=self.root):
            return
        threading.Thread(target=self.controller.revoke_device, args=(index,), daemon=True).start()
        self.root.after(400, self._refresh_devices)
        self._hint(f"Dispositivo '{name}' revocado")

    def _copy_connection(self) -> None:
        text = (f"{APP_NAME}\nIP: {self.vars['ip'].get()}\n"
                f"Puerto: {self.config.port}\nPIN: {self.config.pin}")
        try:
            import pyperclip
            pyperclip.copy(text)
            self._hint("Datos de conexión copiados")
        except Exception:
            self._hint("No se pudieron copiar los datos de conexión")

    def _show_qr(self) -> None:
        try:
            import qrcode
        except Exception:
            messagebox.showerror("QR", "Falta la librería qrcode (requirements.txt)", parent=self.root)
            return
        data = (f"{APP_NAME}\nIP: {self.vars['ip'].get()}\n"
                f"Puerto: {self.config.port}\nPIN: {self.config.pin}")
        try:
            qr = qrcode.QRCode(box_size=6, border=2)
            qr.add_data(data)
            qr.make(fit=True)
            image = qr.make_image(fill_color="black", back_color="white")
            path = Path(tempfile.gettempdir()) / "neon_conexion_qr.png"
            image.save(path)
            os.startfile(str(path))
            self._hint(f"QR generado: {path}")
        except Exception as exc:
            messagebox.showerror("QR", f"No se pudo generar el QR: {exc}", parent=self.root)

    def _toast(self, title: str, message: str) -> None:
        try:
            top = tk.Toplevel(self.root)
            top.overrideredirect(True)
            top.configure(bg=SURFACE)
            width, height = 320, 86
            x = self.root.winfo_screenwidth() - width - 24
            y = self.root.winfo_screenheight() - height - 40
            top.geometry(f"{width}x{height}+{x}+{y}")
            tk.Label(top, text=title, bg=SURFACE, fg=BLUE, font=FONT_LABEL, anchor="w").pack(
                fill="x", padx=12, pady=(10, 2))
            tk.Label(
                top, text=str(message)[:90], bg=SURFACE, fg=TEXT, font=FONT_SMALL,
                anchor="w", wraplength=width - 24, justify="left",
            ).pack(fill="x", padx=12)
            top.after(4500, top.destroy)
        except Exception:
            pass

    def _apply_theme(self) -> None:
        label = self._theme_var.get()
        name = next((key for key, text in THEME_LABELS.items() if text == label), "hud")
        self.controller.set_theme(name)
        set_palette(name)
        try:
            selected = self.notebook.index("current")
        except Exception:
            selected = 0
        self._hide_tooltip() if hasattr(self, "_hide_tooltip") else None
        for child in list(self.root.winfo_children()):
            child.destroy()
        self.vars.clear()
        self.bars.clear()
        self.cards.clear()
        self.gauges.clear()
        self.section_cards.clear()
        self._nav_buttons.clear()
        self._nav_bars.clear()
        self._nav_targets.clear()
        self._pin_hide_job = None
        self._build()
        try:
            self.notebook.select(selected)
        except Exception:
            pass
        self._apply_cards()
        self._install_tooltips()
        self._sync_toggles()
        self._hint(f"Tema: {label}")

    def _install_shortcuts(self) -> None:
        self.root.bind("<F5>", lambda _: self._restart())
        self.root.bind("<F6>", lambda _: self._run_diagnostics())
        self.root.bind("<Control-i>", lambda _: self._copy_ip())
        self.root.bind("<Control-p>", lambda _: self._copy_pin())
        self.root.bind("<Escape>", lambda _: self.hide_to_tray())

    def _install_tooltips(self) -> None:
        hints = {
            "Copiar IP": "Copia la IP local al portapapeles (Ctrl+I)",
            "Copiar PIN": "Copia el PIN de emparejamiento (Ctrl+P)",
            "Reiniciar servidor": "Reinicia HTTP + WebSocket (F5)",
            "Minimizar a bandeja": "Oculta la ventana; el icono sigue en la bandeja (Esc)",
            "Copiar conexión": "Copia IP, puerto y PIN en un solo texto",
            "Ver QR": "Genera un QR local con los datos de conexión",
            "Cambiar PIN": "Cambia el PIN sin desconectar los móviles ya vinculados",
            "Regenerar token": "Desconecta todos los móviles; vuelven a emparejar con el PIN",
            "Revocar seleccionado": "Quita el móvil seleccionado y rota el token",
            "Actualizar lista": "Vuelve a leer los dispositivos vinculados",
            "Prueba de conexión": "Comprueba HTTP, WebSocket, UDP y adb reverse",
            "Ver sensores": "Consulta el estado de LibreHardwareMonitor",
            "Reinstalar sensores": "Abre el instalador de sensores del PC",
            "Silenciar": "Silencia el dispositivo de salida actual",
            "Volumen 20 %": "Deja el volumen al 20 %",
            "Modo noche": "Baja el volumen al 15 %",
            "Acerca de": "Versión, equipo, IP y PIN enmascarado",
            "Copiar": "Copia el registro visible al portapapeles",
            "Limpiar vista": "Vacía el visor sin borrar el archivo de log",
            "Exportar informe": "Guarda diagnóstico, sensores y registro en el escritorio",
            "Abrir unidades": "Abre el Explorador en una unidad detectada",
            "Programar apagado": "Apaga/reinicia/suspende el PC tras unos minutos",
        }

        def visit(widget: tk.Widget) -> None:
            if isinstance(widget, (tk.Button, tk.Checkbutton, ttk.Button)):
                try:
                    text = str(widget.cget("text")).strip()
                except Exception:
                    text = ""
                if text in hints:
                    widget.bind("<Enter>", lambda _e, tip=hints[text]: self._show_tooltip(tip))
                    widget.bind("<Leave>", lambda _e: self._hide_tooltip())
            for child in widget.winfo_children():
                visit(child)

        visit(self.root)

    def _show_tooltip(self, text: str) -> None:
        self._hide_tooltip()
        try:
            top = tk.Toplevel(self.root)
            top.overrideredirect(True)
            top.configure(bg=SURFACE, highlightbackground=BLUE, highlightthickness=1)
            tk.Label(
                top, text=text, bg=SURFACE, fg=TEXT, font=FONT_SMALL,
                wraplength=300, justify="left",
            ).pack(padx=8, pady=5)
            top.update_idletasks()
            top.geometry(f"+{self.root.winfo_pointerx() + 14}+{self.root.winfo_pointery() + 18}")
            self._tooltip_window = top
        except Exception:
            pass

    def _hide_tooltip(self) -> None:
        try:
            if self._tooltip_window is not None:
                self._tooltip_window.destroy()
        except Exception:
            pass
        self._tooltip_window = None

    def _profile_applied(self, result: str) -> None:
        self._sync_toggles()
        self._hint(result)

    def _schedule_power(self) -> None:
        top = tk.Toplevel(self.root)
        top.title("Programar apagado")
        top.configure(bg=BG)
        tk.Label(top, text="Acción", bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(14, 2))
        action_var = tk.StringVar(value="Apagar")
        ttk.Combobox(
            top, textvariable=action_var,
            values=["Apagar", "Reiniciar", "Suspender", "Bloquear"],
            state="readonly", width=18,
        ).pack(anchor="w", padx=16)
        tk.Label(top, text="Minutos", bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", padx=16, pady=(8, 2))
        minutes_var = tk.IntVar(value=5)
        tk.Spinbox(top, from_=1, to=120, textvariable=minutes_var, width=8).pack(anchor="w", padx=16)
        tk.Label(
            top, text="Se ejecutará en este PC. Puedes cancelarlo antes de tiempo.",
            bg=BG, fg=MUTED, font=FONT_SMALL,
        ).pack(anchor="w", padx=16, pady=10)

        mapping = {"Apagar": "shutdown", "Reiniciar": "restart", "Suspender": "sleep", "Bloquear": "lock"}

        def apply() -> None:
            action = mapping.get(action_var.get(), "shutdown")
            seconds = max(1, int(minutes_var.get())) * 60

            def worker() -> None:
                try:
                    result = self.controller.schedule_power(action, seconds)
                except Exception as exc:
                    result = str(exc)
                self._enqueue(self._hint, result)

            threading.Thread(target=worker, daemon=True).start()
            top.destroy()

        def cancel() -> None:
            self._hint(self.controller.cancel_power())

        buttons = tk.Frame(top, bg=BG)
        buttons.pack(fill="x", padx=16, pady=(0, 14))
        self._neon_button(buttons, "Programar", apply, RED).pack(side="left", padx=(0, 8))
        self._neon_button(buttons, "Cancelar temporizador", cancel).pack(side="left", padx=(0, 8))
        self._neon_button(buttons, "Cerrar", top.destroy).pack(side="left")

    def _open_drives_menu(self) -> None:
        menu = tk.Menu(
            self.root, tearoff=0, bg=SURFACE, fg=TEXT,
            activebackground=HOVER, activeforeground=TEXT, font=FONT_SMALL,
        )
        drives = (self.state.last_snapshot or {}).get("storage") or []
        added = False
        for drive in drives:
            letter = str(drive.get("letter") or "").strip().rstrip(":")
            if not letter:
                continue
            menu.add_command(
                label=f"Abrir {letter}:\\",
                command=lambda value=letter: self._open_drive(value),
            )
            added = True
        if not added:
            menu.add_command(label="Sin unidades detectadas", state="disabled")
        menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def _open_drive(self, letter: str) -> None:
        threading.Thread(
            target=self.controller.open_drive, args=(f"{letter}:\\",), daemon=True
        ).start()
        self._hint(f"Abriendo unidad {letter}:")

    def _export_report(self) -> None:
        self._hint("Generando informe…")
        pc = self.vars["pc"].get()
        ip = self.vars["ip"].get()
        pin = str(self.config.pin)
        profile = self.config.profile
        theme = self.config.theme
        port = self.config.port

        def worker() -> None:
            try:
                checks = self.controller.run_diagnostics()
            except Exception as exc:
                checks = [{"name": "Diagnóstico", "ok": False, "detail": str(exc)}]
            try:
                sensors = self.controller.sensor_status()
            except Exception:
                sensors = {}
            masked = pin[:2] + "••••" + pin[-2:] if len(pin) >= 4 else "••••"
            lines = [
                f"{APP_NAME} v{VERSION} - Informe",
                f"Fecha: {datetime.now():%Y-%m-%d %H:%M:%S}",
                f"Equipo: {pc} · IP: {ip} · Puerto: {port} · PIN: {masked}",
                f"Perfil: {profile} · Tema: {theme}",
                "",
                "== DIAGNÓSTICO ==",
            ]
            for item in checks:
                mark = "OK" if item.get("ok") else "FAIL"
                lines.append(f"[{mark}] {item.get('name')}: {item.get('detail')}")
            lines += [
                "",
                "== SENSORES ==",
                f"Tarea NEON-LHM: {sensors.get('task', '?')} · Modo: {sensors.get('mode', '?')}",
                f"Sensores: {sensors.get('sensors', 0)} · CPU: "
                f"{_fmt(sensors.get('cpuTemp'), 1, ' °C')} / {_fmt(sensors.get('cpuPower'), 1, ' W')}",
                "",
                "== REGISTRO (últimas 100 líneas) ==",
            ]
            try:
                lines.extend(LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-100:])
            except Exception:
                pass
            desktop = Path(os.getenv("USERPROFILE", str(Path.home()))) / "Desktop"
            path = desktop / f"NEON_informe_{datetime.now():%Y%m%d_%H%M%S}.txt"
            try:
                path.write_text("\n".join(lines), encoding="utf-8")
                self._enqueue(self._hint, f"Informe guardado: {path}")
            except Exception as exc:
                self._enqueue(self._hint, f"No se pudo guardar el informe: {exc}")

        threading.Thread(target=worker, daemon=True).start()

    def _check_sensors_alive(self) -> None:
        def worker() -> None:
            try:
                alive = bool(self.controller.sensors_alive())
            except Exception:
                alive = False
            self._enqueue(self._apply_sensor_alive, alive)
        threading.Thread(target=worker, daemon=True).start()

    def _apply_sensor_alive(self, alive: bool) -> None:
        if self._notifications_var.get():
            if self._sensors_ok is True and not alive:
                self._toast("Sensores caídos", "LibreHardwareMonitor no responde")
            elif self._sensors_ok is False and alive:
                self._toast("Sensores restaurados", "LibreHardwareMonitor responde de nuevo")
        self._sensors_ok = alive
        if not alive:
            self.vars["sensor"].set("Sensores: LibreHardwareMonitor no responde")

    def _fetch_advanced(self) -> None:
        self._advanced_last = time.monotonic()

        def worker() -> None:
            try:
                info = self.controller.advanced_sensors()
            except Exception as exc:
                info = {"error": str(exc)}
            self._enqueue(self._apply_advanced, info)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_advanced(self, info: dict) -> None:
        info = info or {}
        for grid, unit, maximum, color in self._advanced_groups.values():
            for child in grid.winfo_children():
                child.destroy()
        if info.get("error"):
            for grid, unit, maximum, color in [g[1:] for g in self._advanced_groups.values()]:
                tk.Label(grid, text=str(info["error"]), bg=SURFACE, fg=RED,
                         font=FONT_SMALL, anchor="w").grid(row=0, column=0, sticky="w")
            return
        for key, (grid, unit, maximum, color) in self._advanced_groups.items():
            for child in grid.winfo_children():
                child.destroy()
            data = info.get(key, {}) or {}
            if not data:
                tk.Label(grid, text="Sin datos", bg=SURFACE, fg=MUTED,
                         font=FONT_SMALL, anchor="w").grid(row=0, column=0, sticky="w")
                continue
            for index, (name, value) in enumerate(data.items()):
                row, column = divmod(index, 3)
                tile = tk.Frame(grid, bg=SURFACE_2, highlightbackground=BORDER,
                                highlightthickness=1, bd=0)
                tile.grid(row=row, column=column, sticky="nsew", padx=4, pady=4)
                try:
                    pct = max(0.0, min(100.0, float(value) / maximum * 100))
                except (TypeError, ValueError):
                    pct = 0.0
                tk.Label(tile, text=name, bg=SURFACE_2, fg=MUTED, font=FONT_SMALL,
                         anchor="w", wraplength=150, justify="left").pack(
                             fill="x", padx=8, pady=(6, 2))
                tk.Label(tile, text=f"{value} {unit}", bg=SURFACE_2, fg=color,
                         font=("Consolas", 13, "bold"), anchor="w").pack(fill="x", padx=8)
                bar = tk.Canvas(tile, height=6, bg=SURFACE_2, bd=0, highlightthickness=0)
                bar.pack(fill="x", padx=8, pady=(4, 8))
                bar.create_rectangle(0, 0, 1000, 6, fill=SURFACE, outline="")
                bar.create_rectangle(0, 0, 1000 * pct / 100, 6, fill=color, outline="")

    @staticmethod
    def check_update_folder(folder: str, current_version: str) -> dict:
        path = Path(folder)
        setup = str(path / "NEON-PC-CONTROL-Setup.exe")
        version_file = path / "version.txt"
        if version_file.exists():
            try:
                version = version_file.read_text(encoding="utf-8").strip()
            except Exception:
                version = ""
            return {
                "available": bool(version and version != current_version),
                "version": version or current_version,
                "setup": setup,
            }
        return {"available": False, "version": current_version, "setup": setup}

    def _check_update(self) -> None:
        folder = str(Path.home() / "Desktop" / "NEON PC CONTROL - Instalador")
        info = self.check_update_folder(folder, VERSION)
        if info["available"]:
            self._offer_update(info)
        else:
            self._hint(f"Sin actualizaciones · v{VERSION}")

    def _offer_update(self, info: dict) -> None:
        if not messagebox.askyesno(
            "Actualización disponible",
            f"Hay una versión nueva ({info['version']}). ¿Abrir el instalador?",
            parent=self.root,
        ):
            self._hint("Actualización pospuesta")
            return
        try:
            os.startfile(info["setup"])
            self._hint("Instalador abierto")
        except Exception:
            self._hint("No se pudo abrir el instalador")

    @staticmethod
    def _kiosk_geometry() -> tuple[int, int, int, int]:
        try:
            rect_type = ctypes.c_long * 4
            callback_type = ctypes.WINFUNCTYPE(
                ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.POINTER(rect_type), ctypes.c_void_p,
            )
            monitors: list[tuple[int, int, int, int]] = []

            def collect(_hmon, _hdc, rect_ptr, _data):
                rect = rect_ptr.contents
                monitors.append((rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1]))
                return True

            user32 = ctypes.windll.user32
            user32.EnumDisplayMonitors(None, None, callback_type(collect), 0)
            if monitors:
                return monitors[1] if len(monitors) > 1 else monitors[0]
            return (0, 0, user32.GetSystemMetrics(0), user32.GetSystemMetrics(1))
        except Exception:
            return (0, 0, 1920, 1080)

    def _toggle_kiosk(self) -> None:
        if self.kiosk_window is not None:
            try:
                self.kiosk_window.destroy()
            except Exception:
                pass
            self.kiosk_window = None
            self._kiosk_labels.clear()
            self._hint("Modo kiosco desactivado")
            return

        top = tk.Toplevel(self.root)
        top.title("NEON · Kiosk")
        top.configure(bg=BG)
        x, y, width, height = self._kiosk_geometry()
        top.geometry(f"{width}x{height}+{x}+{y}")
        top.attributes("-fullscreen", True)
        top.bind("<Escape>", lambda _event: self._toggle_kiosk())

        head = tk.Frame(top, bg=BG)
        head.pack(fill="x", padx=48, pady=(36, 20))
        tk.Label(head, text="NEON PC CONTROL", bg=BG, fg=TEXT, font=(_FONT_FAMILY, 28, "bold")).pack(anchor="w")
        tk.Label(head, text="Panel de telemetría · pulsa Esc para salir", bg=BG, fg=MUTED,
                 font=FONT_SUB).pack(anchor="w")

        grid = tk.Frame(top, bg=BG)
        grid.pack(fill="both", expand=True, padx=48)
        grid.columnconfigure(0, weight=1, uniform="kiosk")
        grid.columnconfigure(1, weight=1, uniform="kiosk")
        grid.columnconfigure(2, weight=1, uniform="kiosk")
        for column, (title, key, color) in enumerate(
            (("CPU", "cpu", BLUE), ("GPU", "gpu", RED), ("RAM", "ram", GREEN))
        ):
            card = self._card(grid, title, color)
            card.grid(row=0, column=column, sticky="nsew", padx=10, pady=10)
            label = tk.Label(card, text="—", bg=SURFACE, fg=color,
                             font=("Consolas", 52, "bold"), anchor="w")
            label.pack(fill="x", padx=24, pady=24)
            self._kiosk_labels[key] = label

        footer = tk.Frame(top, bg=BG)
        footer.pack(fill="x", padx=48, pady=(10, 36))
        for key, title in (("cpu_temp", "Temperatura CPU"), ("os_name", "Sistema")):
            label = tk.Label(footer, text=f"{title}: —", bg=BG, fg=MUTED,
                             font=(_FONT_FAMILY, 14), anchor="w")
            label.pack(fill="x", pady=4)
            self._kiosk_labels[key] = label
        self._neon_button(footer, "Salir del modo kiosco", self._toggle_kiosk, RED).pack(anchor="w", pady=(20, 0))

        self.kiosk_window = top
        self._update_kiosk()
        self._hint("Modo kiosco activado")

    def _update_kiosk(self) -> None:
        if self.kiosk_window is None:
            return
        values = {
            "cpu": self.vars.get("cpu"),
            "gpu": self.vars.get("gpu"),
            "ram": self.vars.get("ram"),
            "cpu_temp": self.vars.get("cpu_temp"),
            "os_name": self.vars.get("os_name"),
        }
        titles = {
            "cpu": "CPU",
            "gpu": "GPU",
            "ram": "RAM",
            "cpu_temp": "Temperatura CPU",
            "os_name": "Sistema",
        }
        for key, label in self._kiosk_labels.items():
            var = values.get(key)
            text = var.get() if var is not None else "—"
            label.configure(text=text if key in ("cpu", "gpu", "ram") else f"{titles[key]}: {text}")

    def _on_close(self) -> None:
        try:
            self.config.window_geometry = self.root.geometry()
            self.config.active_tab = max(0, min(5, int(self.notebook.index("current"))))
            self.config.save()
        except Exception:
            pass
        if self.kiosk_window is not None:
            try:
                self.kiosk_window.destroy()
            except Exception:
                pass
        self.controller.shutdown()

    def show(self) -> None:
        self._enqueue(self._bring_front)

    def _bring_front(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(400, lambda: self.root.attributes("-topmost", False))

    # ---------------------------------------------------------------- loop
    def _poll(self) -> None:
        while True:
            try:
                callback, args = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                callback(*args)
            except Exception:
                pass

        snap = self.state.last_snapshot or {}
        cpu = snap.get("cpu") or {}
        gpu = snap.get("gpu") or {}
        system = snap.get("system") or {}
        clients = len(self.state.clients)

        if self._notifications_var.get() and not self._suppress_toasts:
            if clients > self._prev_clients:
                self._toast("Dispositivo conectado", f"{clients} cliente(s) conectado(s)")
            elif clients < self._prev_clients and self._prev_clients > 0:
                self._toast("Dispositivo desconectado", f"Quedan {clients} cliente(s)")
            alerts = snap.get("alerts") or []
            alert_ids = {str(a.get("id")) for a in alerts}
            for alert in alerts:
                if str(alert.get("id")) not in self._prev_alert_ids:
                    self._toast(str(alert.get("title", "Alerta")), str(alert.get("message", "")))
            self._prev_alert_ids = alert_ids
        self._prev_clients = clients

        self._update_pin()
        self.vars["ip"].set(str(system.get("ip") or "—"))
        self.vars["port"].set(str(self.config.port))
        self.vars["clients"].set(str(clients))
        self.vars["status"].set(" Activo" if self.controller.running else " Detenido")
        self.vars["server_pill"].set("● Servidor activo" if self.controller.running else "● Servidor detenido")
        self.vars["conn_pill"].set("● En línea" if clients else "● Sin dispositivos")
        self.vars["interval_chip"].set(f"◉ EN VIVO · {self.config.interval_seconds:.1f} s")
        self.vars["cpu"].set(_fmt(cpu.get("usage"), 1, " %"))
        self.vars["gpu"].set(_fmt(gpu.get("usage"), 0, " %"))
        self.vars["ram"].set(_fmt(system.get("ramPercent"), 1, " %"))
        self.vars["cpu_temp"].set(_fmt(cpu.get("temperature"), 1, " °C"))
        self.vars["gpu_temp"].set(_fmt(gpu.get("temperature"), 1, " °C"))
        for key, data in (("cpu_temp", cpu.get("temperature")), ("gpu_temp", gpu.get("temperature"))):
            label = getattr(self, "_temp_labels", {}).get(key)
            if label is None:
                continue
            try:
                value = float(data)
                color = RED if value >= 80 else ("#FF9F0A" if value >= 65 else GREEN)
            except Exception:
                color = MUTED
            label.configure(fg=color)
        self.vars["pc"].set(str(system.get("pcName") or "—"))

        for name, value in (
            ("cpu", cpu.get("usage")), ("gpu", gpu.get("usage")),
            ("ram", system.get("ramPercent")), ("temps", cpu.get("temperature")),
        ):
            gauge = self.gauges.get(name)
            if gauge:
                gauge.set(value)

        self._update_disks(snap.get("storage") or [])
        self._update_audio(snap.get("audio") or {})

        now = time.monotonic()
        if getattr(self, "_advanced_expanded", False) and now - getattr(self, "_advanced_last", 0) >= 10:
            self._fetch_advanced()
        if self.kiosk_window is not None:
            self._update_kiosk()
        self.vars["cpu_freq"].set(_fmt(cpu.get("frequencyGhz"), 2, " GHz"))
        self.vars["cpu_cores"].set(
            f"{cpu.get('cores') or '?'} núcleos / {cpu.get('threads') or '?'} hilos"
        )
        self.vars["ram_used"].set(f"{_fmt(system.get('ramUsedGb'), 1)} GB en uso")
        self.vars["ram_total"].set(f"{_fmt(system.get('ramTotalGb'), 1)} GB totales")
        self.vars["gpu_name"].set(str(gpu.get("name") or "—"))
        self.vars["os_name"].set(str(system.get("os") or "—"))
        uptime = system.get("uptimeSeconds")
        self.vars["uptime"].set(
            f"{int(uptime) // 3600} h {int(uptime) % 3600 // 60} min" if uptime else "—"
        )
        active_alerts = snap.get("alerts") or []
        self.vars["insight"].set(
            " · ".join(str(alert.get("title")) for alert in active_alerts[:3])
            if active_alerts else "Sin alertas activas"
        )

        ram = system.get("ramPercent")
        if ram is not None:
            self._ram_history.append(float(ram))
        self._set_bar("cpu", cpu.get("usage"), cpu.get("history"))
        self._set_bar("gpu", gpu.get("usage"), gpu.get("history"))
        self._set_bar("ram", ram, list(self._ram_history))

        now = time.monotonic()
        if now - self._conn_last_check >= 5:
            self._conn_last_check = now
            try:
                self._conn_info = self.controller.usb_status()
            except Exception:
                self._conn_info = {}
        info = self._conn_info or {}
        if info.get("device") and info.get("reverse"):
            conn_text = "USB · Conectado"
        elif clients > 0:
            conn_text = f"Wi-Fi · {clients} cliente(s)"
        else:
            conn_text = "Desconectado"
        self.vars["conn"].set(conn_text)
        devices = self.config.paired_devices
        last_name = devices[-1].get("name") if devices else None
        self.vars["last_device"].set(f"Último dispositivo: {last_name or '—'}")

        try:
            power = self.controller.power_status() or {}
        except Exception:
            power = {}
        if power.get("active"):
            minutes, seconds = divmod(int(power.get("remaining", 0)), 60)
            self.vars["timer"].set(
                f"⏱ {power.get('action', 'apagado')} en {minutes:02d}:{seconds:02d}"
            )
        else:
            self.vars["timer"].set("")

        if now - self._sensor_last_check >= 60:
            self._sensor_last_check = now
            self._check_sensors_alive()
        self._poll_job = self.root.after(1000, self._poll)

    def run(self) -> None:
        self.root.mainloop()

    def _shutdown_ui(self) -> None:
        """Cancela temporizadores pendientes y cierra la ventana en el hilo de Tkinter."""
        for job in (self._poll_job, self._hide_job, self._pin_hide_job, self._nav_job):
            if job:
                try:
                    self.root.after_cancel(job)
                except Exception:
                    pass
        self.root.destroy()

    def destroy(self) -> None:
        try:
            self._enqueue(self._shutdown_ui)
        except Exception:
            pass
