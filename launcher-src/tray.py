"""
tray.py — system tray icon (pystray) with state indication + context menu.

App name: Slipuzz Zapret. Menu: Включить/Выключить · Открыть · Выход.
Icon color: accent/green when running, gray when stopped.
"""

from __future__ import annotations

import threading
from typing import Callable, Optional

import pystray

from icons import make_tray_image


class TrayIcon:
    def __init__(
        self,
        *,
        app_name: str = "Slipuzz Zapret",
        accent_hex: str = "#007AFF",
        on_toggle: Callable[[], None],
        on_open: Callable[[], None],
        on_exit: Callable[[], None],
        on_ready: Optional[Callable[[], None]] = None,
    ):
        self.app_name = app_name
        self.accent_hex = accent_hex
        self._on_toggle = on_toggle
        self._on_open = on_open
        self._on_exit = on_exit
        self._on_ready = on_ready
        self._running = False
        self._started = False

        menu = pystray.Menu(
            pystray.MenuItem("Включить", lambda icon, item: self._on_toggle(), default=True),
            pystray.MenuItem("Выключить", lambda icon, item: self._on_toggle()),
            pystray.MenuItem("Сменить профиль", lambda icon, item: self._on_open()),
            pystray.MenuItem("Открыть", lambda icon, item: self._on_open()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Выход", lambda icon, item: self._on_exit()),
        )
        self.icon = pystray.Icon(
            app_name,
            make_tray_image(False, self.accent_hex),
            app_name,
            menu,
        )

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        def _setup(icon):
            icon.visible = True
            if self._on_ready:
                try:
                    self._on_ready()
                except Exception:
                    pass
        try:
            self.icon.run(setup=_setup)
        except Exception:
            pass

    def stop(self) -> None:
        try:
            self.icon.stop()
        except Exception:
            pass
        self._started = False

    def set_running(self, running: bool) -> None:
        self._running = running
        try:
            self.icon.icon = make_tray_image(running, self.accent_hex)
            self.icon.title = f"{self.app_name} — " + ("Подключено" if running else "Отключено")
        except Exception:
            pass

    def set_accent(self, accent_hex: str) -> None:
        self.accent_hex = accent_hex
        self.set_running(self._running)
