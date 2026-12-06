"""
glass_card.py — simple robust card widget for Slipuzz Zapret.

A plain CTkFrame with a 1px border and readable contrast; NO transparency
key, NO per-card rendering, NO blur. Safe on any Windows.
"""

from __future__ import annotations

import customtkinter as ctk


class GlassCard(ctk.CTkFrame):
    def __init__(self, master, app, **kw):
        kw.pop("fg_color", None)
        kw.pop("border_color", None)
        kw.pop("fg_color_transparent", None)
        kw.pop("border_width", None)
        radius = kw.pop("corner_radius", None)
        scheme = {}
        try:
            scheme = app._scheme() or {}
        except Exception:
            scheme = {}
        fg = scheme.get("card", ("white", "gray16"))
        border = scheme.get("border", ("gray88", "gray24"))
        super().__init__(master, fg_color=fg, border_width=1, border_color=border,
                         corner_radius=(app._radius() if radius is None else radius), **kw)
        self._app = app
        self._cfg_after = None

    def refresh(self) -> None:
        pass

    def refresh_all(self) -> None:
        pass
