"""Instalador todo-en-uno de NEON PC CONTROL.

Se empaqueta como NEON-PC-CONTROL-Setup.exe con PyInstaller. Copia el servidor,
el APK, LibreHardwareMonitor y los scripts; crea accesos directos, reglas de
firewall, inicio con Windows y la tarea elevada de sensores.
"""
from __future__ import annotations

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
import tkinter.messagebox
from pathlib import Path

APP_NAME = "NEON PC CONTROL"
CREATE_NO_WINDOW = 0x08000000


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def package_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "assets"
    return Path(__file__).resolve().parent.parent


def source(*candidates: str) -> Path:
    root = package_root()
    for candidate in candidates:
        path = root / candidate
        if path.exists():
            return path
    return root / candidates[-1]


def default_install_dir() -> Path:
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    return Path(program_files) / APP_NAME


def run(command: list[str], quiet: bool = True) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            creationflags=CREATE_NO_WINDOW if quiet else 0,
            timeout=180,
        )
        return proc.returncode, (proc.stdout or proc.stderr or "").strip()
    except Exception as exc:
        return 1, str(exc)


def shortcut(path: Path, target: Path, icon: Path | None = None) -> None:
    try:
        shell = __import__("win32com.client") if False else None
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        shell_obj = win32com.client.Dispatch("WScript.Shell")
        link = shell_obj.CreateShortcut(str(path))
        link.TargetPath = str(target)
        link.WorkingDirectory = str(target.parent)
        if icon and icon.exists():
            link.IconLocation = f"{icon},0"
        link.Save()
    except Exception:
        # Fallback sin pywin32: WScript.Shell vía COM nativo no disponible aquí.
        try:
            from comtypes.client import CreateObject

            shell_obj = CreateObject("WScript.Shell")
            link = shell_obj.CreateShortcut(str(path))
            link.TargetPath = str(target)
            link.WorkingDirectory = str(target.parent)
            if icon and icon.exists():
                link.IconLocation = f"{icon},0"
            link.Save()
        except Exception:
            pass


class InstallerApp:
    def __init__(self, install_dir: Path, admin: bool):
        self.install_dir = install_dir
        self.admin = admin
        self.root = tk.Tk()
        self.root.title(f"{APP_NAME} · Instalador")
        self.root.geometry("640x520")
        self.root.configure(bg="#080A0F")
        self.root.resizable(False, False)
        self.log = tk.StringVar(value="Listo para instalar.")
        self.var_firewall = tk.BooleanVar(value=True)
        self.var_startup = tk.BooleanVar(value=True)
        self.var_sensors = tk.BooleanVar(value=True)
        self.var_apk_desktop = tk.BooleanVar(value=True)
        self._build()

    def _card(self, title: str) -> tk.Frame:
        frame = tk.Frame(self.root, bg="#0D121C", highlightbackground="#00E5FF", highlightthickness=1)
        frame.pack(fill="x", padx=18, pady=(10, 0))
        tk.Label(frame, text=title, bg="#0D121C", fg="#00E5FF", font=("Segoe UI", 10, "bold")).pack(
            anchor="w", padx=12, pady=(10, 2)
        )
        return frame

    def _build(self) -> None:
        tk.Label(self.root, text=APP_NAME, bg="#080A0F", fg="#00E5FF", font=("Segoe UI", 22, "bold")).pack(
            anchor="w", padx=18, pady=(16, 0)
        )
        tk.Label(
            self.root,
            text="Instalador completo · servidor + APK + sensores",
            bg="#080A0F",
            fg="#7F93A8",
            font=("Segoe UI", 10),
        ).pack(anchor="w", padx=18)

        card = self._card("Destino")
        tk.Label(card, text=str(self.install_dir), bg="#0D121C", fg="#DFF3FF", font=("Consolas", 10)).pack(
            anchor="w", padx=12, pady=6
        )

        opts = self._card("Opciones")
        for text, var in (
            ("Reglas de firewall (TCP 8765 / UDP 8766)", self.var_firewall),
            ("Iniciar NEON con Windows", self.var_startup),
            ("Instalar y activar sensores avanzados (LibreHardwareMonitor + PawnIO)", self.var_sensors),
            ("Copiar el APK también al escritorio", self.var_apk_desktop),
        ):
            tk.Checkbutton(
                opts,
                text=text,
                variable=var,
                bg="#0D121C",
                fg="#DFF3FF",
                selectcolor="#111827",
                activebackground="#0D121C",
                font=("Segoe UI", 9),
                anchor="w",
            ).pack(fill="x", padx=12, pady=2)

        log_card = self._card("Progreso")
        tk.Label(
            log_card,
            textvariable=self.log,
            bg="#0D121C",
            fg="#39FF14",
            font=("Consolas", 9),
            justify="left",
            anchor="w",
            wraplength=580,
        ).pack(fill="x", padx=12, pady=8)

        tk.Button(
            self.root,
            text="INSTALAR TODO",
            command=self._start,
            bg="#00E5FF",
            fg="#080A0F",
            font=("Segoe UI", 11, "bold"),
            padx=18,
            pady=8,
            cursor="hand2",
        ).pack(pady=(16, 8))

    def _say(self, message: str) -> None:
        self.log.set(message)
        self.root.update_idletasks()

    def _start(self) -> None:
        threading.Thread(target=self._install, daemon=True).start()

    def _install(self) -> None:
        try:
            dest = self.install_dir
            dest.mkdir(parents=True, exist_ok=True)
            self._say("Copiando servidor…")
            server_src = source("NEON-PC-CONTROL.exe", "build/NEON-PC-CONTROL.exe")
            server = dest / "NEON-PC-CONTROL.exe"
            shutil.copy2(server_src, server)

            self._say("Copiando APK…")
            apk_src = source("NEON-PC-CONTROL.apk", "build/NEON-PC-CONTROL.apk")
            apk = dest / "NEON-PC-CONTROL.apk"
            shutil.copy2(apk_src, apk)

            self._say("Copiando LibreHardwareMonitor y scripts…")
            lhm_src = source("LibreHardwareMonitor", "vendor/LibreHardwareMonitor")
            lhm_dest = dest / "LibreHardwareMonitor"
            if lhm_dest.exists():
                shutil.rmtree(lhm_dest)
            shutil.copytree(lhm_src, lhm_dest)

            usb_src = source("usb", "usb")
            usb_dest = dest / "usb"
            if usb_dest.exists():
                shutil.rmtree(usb_dest)
            shutil.copytree(usb_src, usb_dest)

            docs_src = source("docs", "docs")
            if docs_src.exists():
                docs_dest = dest / "docs"
                if docs_dest.exists():
                    shutil.rmtree(docs_dest)
                shutil.copytree(docs_src, docs_dest)

            self._say("Creando accesos directos…")
            desktop = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
            shortcut(desktop / f"{APP_NAME}.lnk", server, server)
            start_menu = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs"
            shortcut(start_menu / f"{APP_NAME}.lnk", server, server)

            if self.var_apk_desktop.get() and desktop.exists():
                shutil.copy2(apk, desktop / "NEON-PC-CONTROL.apk")

            if self.var_startup.get() and self.admin:
                self._say("Registrando inicio con Windows…")
                import winreg

                key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"Software\Microsoft\Windows\CurrentVersion\Run",
                    0,
                    winreg.KEY_SET_VALUE,
                )
                winreg.SetValueEx(key, "NeonPcControl", 0, winreg.REG_SZ, f'"{server}" --minimized')
                winreg.CloseKey(key)

            if self.var_firewall.get() and self.admin:
                self._say("Configurando firewall…")
                for name, proto, port in (
                    ("NEON PC CONTROL TCP", "TCP", "8765"),
                    ("NEON PC CONTROL UDP", "UDP", "8766"),
                ):
                    run(
                        [
                            "netsh",
                            "advfirewall",
                            "firewall",
                            "add",
                            "rule",
                            f'name={name}',
                            "dir=in",
                            f"protocol={proto}",
                            f"localport={port}",
                            "action=allow",
                            "profile=private",
                        ]
                    )

            lhm_exe = lhm_dest / "LibreHardwareMonitor.exe"
            if self.var_sensors.get() and self.admin and lhm_exe.exists():
                self._say("Instalando PawnIO…")
                code, _ = run(["winget", "list", "--id", "namazso.PawnIO"])
                if code != 0:
                    run(
                        [
                            "winget",
                            "install",
                            "--id",
                            "namazso.PawnIO",
                            "--exact",
                            "--silent",
                            "--accept-package-agreements",
                            "--accept-source-agreements",
                        ]
                    )
                self._say("Registrando sensores avanzados…")
                user = os.environ.get("USERNAME", "")
                domain = os.environ.get("USERDOMAIN", "")
                powershell = (
                    "$a = New-ScheduledTaskAction -Execute "
                    f"'{lhm_exe}'; "
                    "$t = New-ScheduledTaskTrigger -AtLogOn; "
                    f"$p = New-ScheduledTaskPrincipal -UserId '{domain}\\{user}' -RunLevel Highest; "
                    "Register-ScheduledTask -TaskName 'NEON-LHM' -Action $a -Trigger $t -Principal $p -Force | Out-Null"
                )
                run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", powershell])
                subprocess.Popen([str(lhm_exe)], cwd=str(lhm_dest), creationflags=CREATE_NO_WINDOW)

            self._say("Instalación completada. Puedes cerrar esta ventana.")
            tk.messagebox.showinfo(
                APP_NAME,
                "Instalación completada.\n\n"
                f"Programa: {server}\n"
                f"APK: {apk}\n\n"
                "El acceso directo está en el escritorio. Si marcaste sensores, "
                "LibreHardwareMonitor se iniciará con Windows.",
            )
        except Exception as exc:
            self._say(f"ERROR: {exc}")
            tk.messagebox.showerror(APP_NAME, f"No se pudo completar la instalación:\n{exc}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default=None, help="Carpeta de destino (para pruebas)")
    parser.add_argument("--no-elevate", action="store_true", help="No pedir permisos de administrador")
    parser.add_argument("--auto", action="store_true", help="Instalar sin mostrar la ventana")
    args = parser.parse_args()

    install_dir = Path(args.dir) if args.dir else default_install_dir()
    admin = is_admin()
    if not admin and not args.no_elevate:
        try:
            ctypes.windll.shell32.ShellExecuteW(
                None,
                "runas",
                sys.executable,
                " ".join(sys.argv[1:]),
                None,
                1,
            )
            sys.exit(0)
        except Exception:
            pass

    if args.auto:
        tkinter.messagebox.showinfo = lambda *a, **k: None
        tkinter.messagebox.showerror = lambda *a, **k: None
    app = InstallerApp(install_dir, admin)
    if args.auto:
        threading.Thread(target=app._install, daemon=True).start()
        app.root.after(1500, app.root.destroy)
    app.root.mainloop()


if __name__ == "__main__":
    main()
