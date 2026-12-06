"""
glass_card.py — Liquid Glass card widget for Slipuzz Zapret (customtkinter + Pillow).

A transparent CTkFrame whose own region is rendered as a blurred translucent
glass layer cropped from the app wallpaper (via `glass.LiquidGlassRenderer`),
with a 1px border and rounded corners; contents are placed on top.
"""

from __future__ import annotations

from typing import Optional

import customtkinter as ctk


class GlassCard(ctk.CTkFrame):
    def __init__(self, master, app, **kw):
        kw.pop("fg_color", None)
        kw.pop("border_color", None)
        kw.pop("border_width", None)
        kw.pop("fg_color_transparent", None)
        radius = kw.pop("corner_radius", None)
        super().__init__(master, fg_color="transparent", border_width=0,
                         corner_radius=(app._radius() if radius is None else radius), **kw)
        self._app = app
        self._glass_img: Optional[ctk.CTkImage] = None
        self._bg = ctk.CTkLabel(self, text="", image=None, fg_color="transparent", width=1, height=1)
        self._bg.place(x=0, y=0, relx=0, rely=0, relwidth=1, relheight=1)
        try:
            self._bg.lower()
        except Exception:
            pass
        self._cfg_after = None
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, _event=None) -> None:
        # debounce: don't re-render on every pixel during startup/resize
        if self._cfg_after is not None:
            try:
                self.after_cancel(self._cfg_after)
            except Exception:
                pass
        self._cfg_after = self.after(40, self.refresh)

    def refresh(self) -> None:
        self._cfg_after = None
        app = self._app
        glass = getattr(app, "_glass", None)
        if glass is None:
            return
        try:
            w = int(self.winfo_width()); h = int(self.winfo_height())
        except Exception:
            return
        if w <= 1 or h <= 1:
            return
        try:
            root_x = int(app.winfo_rootx()); root_y = int(app.winfo_rooty())
            x = int(self.winfo_rootx()) - root_x
            y = int(self.winfo_rooty()) - root_y
            win_w = max(1, int(app.winfo_width())); win_h = max(1, int(app.winfo_height()))
            img = glass.render_card(x, y, w, h, win_w, win_h)
            self._glass_img = ctk.CTkImage(light_image=img, dark_image=img, size=(w, h))
            self._bg.configure(image=self._glass_img)
            self._bg.lower()
        except Exception:
            pass

    def refresh_all(self) -> None:
        self.refresh()
