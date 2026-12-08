"""Icono en la bandeja del sistema con menú de control."""
from __future__ import annotations

from PIL import Image, ImageDraw
import pystray

from .config import APP_NAME


def make_image() -> Image.Image:
    size = 64
    img = Image.new("RGBA", (size, size), (8, 10, 15, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse((8, 8, 56, 56), outline=(0, 229, 255, 255), width=5)
    draw.line((20, 44, 32, 18, 44, 44), fill=(255, 23, 68, 255), width=5, joint="curve")
    return img


def create_icon(config, controller) -> pystray.Icon:
    menu = pystray.Menu(
        pystray.MenuItem("NEON PC CONTROL", lambda: None, enabled=False),
        pystray.MenuItem("Mostrar ventana principal", controller.show_window),
        pystray.MenuItem("Copiar IP local", controller.copy_ip),
        pystray.MenuItem("Copiar PIN", controller.copy_pin),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Reiniciar servidor", controller.restart),
        pystray.MenuItem(
            "Iniciar con Windows",
            controller.toggle_startup,
            checked=lambda _: config.start_with_windows,
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Salir", controller.quit),
    )
    return pystray.Icon("neon_pc_control", make_image(), APP_NAME, menu)
