"""
glass_card.py — Liquid Glass card widget for Slipuzz Zapret (customtkinter + native Windows Acrylic).

A CTkFrame painted with the `#010203` transparent key (`acrylic.TRANSPARENT_KEY`)
so, with `-transparentcolor #010203` + native Windows Acrylic, the card reveals
real system Acrylic. Modern semi-transparent/matte look + 1px border + contrast
text; contents are placed on top. No per-card programmatic GaussianBlur.
"""

from __future__ import annotations

import customtkinter as ctk

TRANSPARENT_KEY = "#010203"


class GlassCard(ctk.CTkFrame):
    def __init__(self, master, app, **kw):
        kw.pop("fg_color", None)
        kw.pop("border_color", None)
        kw.pop("fg_color_transparent", None)
        border_width = kw.pop("border_width", 1)
        radius = kw.pop("corner_radius", None)
        scheme = {}
        try:
            scheme = app._scheme() or {}
        except Exception:
            scheme = {}
        border_color = scheme.get("border", ("#D8E4F2", "#2A3142"))
        super().__init__(master, fg_color=TRANSPARENT_KEY, border_width=border_width,
                         border_color=border_color,
                         corner_radius=(app._radius() if radius is None else radius), **kw)
        self._app = app
        self._cfg_after = None
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, _event=None) -> None:
        # debounce; cards no longer re-render blurred bitmaps per-pixel
        if self._cfg_after is not None:
            try:
                self.after_cancel(self._cfg_after)
            except Exception:
                pass
        self._cfg_after = self.after(40, self._on_configure_done)

    def _on_configure_done(self) -> None:
        self._cfg_after = None

    def refresh(self) -> None:
        # no-op: native Acrylic + #010203 key; nothing to re-render
        pass

    def refresh_all(self) -> None:
        self.refresh()
