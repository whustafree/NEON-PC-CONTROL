"""Descubrimiento del servidor en la LAN mediante UDP broadcast."""
from __future__ import annotations

import json
import platform
import socket
import threading

from .config import VERSION, Config

MAGIC = b"NEON_DISCOVER"


class DiscoveryService(threading.Thread):
    daemon = True

    def __init__(self, config: Config):
        super().__init__(name="neon-discovery", daemon=True)
        self.config = config
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    def _local_ip_for(self, remote_ip: str) -> str:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect((remote_ip, self.config.port))
            return sock.getsockname()[0]
        except Exception:
            from .hardware import local_ip

            return local_ip()
        finally:
            sock.close()

    def run(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            sock.bind(("0.0.0.0", self.config.discovery_port))
        except Exception:
            return
        sock.settimeout(1.0)
        while not self._stop_event.is_set():
            try:
                data, addr = sock.recvfrom(1024)
            except socket.timeout:
                continue
            except OSError:
                break
            if data.strip().upper() != MAGIC:
                continue
            reply = json.dumps(
                {
                    "name": platform.node(),
                    "ip": self._local_ip_for(addr[0]),
                    "port": self.config.port,
                    "version": VERSION,
                    "pinRequired": True,
                }
            ).encode("utf-8")
            try:
                sock.sendto(reply, addr)
            except Exception:
                pass
        sock.close()
