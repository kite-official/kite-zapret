"""
acrylic.py — native Windows system Acrylic for Slipuzz Zapret.

Uses ctypes + user32.SetWindowCompositionAttribute with
AccentState = ACCENT_ENABLE_ACRYLICBLURBEHIND (4) on the top-level HWND.
Combined with Tk `-transparentcolor #010203`, a root `fg_color="#010203"`
and transparent containers, pixels painted `#010203` are 100% transparent
and reveal the real Windows Acrylic blur of the desktop behind the window.

No external dependencies. Safe no-op on non-Windows / on any failure.
"""

from __future__ import annotations

import ctypes
import sys
from typing import Optional

TRANSPARENT_KEY = "#010203"

# DWM ACCENT_STATE
ACCENT_DISABLED = 0
ACCENT_ENABLE_GRADIENT = 1
ACCENT_ENABLE_TRANSPARENTGRADIENT = 2
ACCENT_ENABLE_BLURBEHIND = 3
ACCENT_ENABLE_ACRYLICBLURBEHIND = 4

# WINDOWCOMPOSITIONATTRIB
WCA_ACCENT_POLICY = 19


class ACCENT_POLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_int),   # 0xAABBGGRR
        ("AnimationId", ctypes.c_int),
    ]


class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.c_void_p),
        ("SizeOfData", ctypes.c_size_t),
    ]


def _clamp01(v) -> float:
    try:
        v = float(v)
    except Exception:
        v = 0.0
    return max(0.0, min(1.0, v))


def gradient_color(theme: str = "dark", opacity: float = 0.75) -> int:
    """DWM GradientColor as 0xAABBGGRR. A = Acrylic opacity/alpha."""
    a = int(round(_clamp01(opacity) * 255))
    if str(theme).lower() in ("light", "светлая", "white"):
        r, g, b = 255, 255, 255
    else:
        r, g, b = 0, 0, 0
    return ((a & 0xFF) << 24) | ((b & 0xFF) << 16) | ((g & 0xFF) << 8) | (r & 0xFF)


def _top_hwnd(widget) -> int:
    """HWND of the top-level window (`GetParent(winfo_id())`, fallback winfo_id)."""
    hwnd = int(widget.winfo_id())
    try:
        parent = ctypes.windll.user32.GetParent(ctypes.c_void_p(hwnd))
        if parent:
            hwnd = int(parent)
    except Exception:
        pass
    return hwnd


def set_accent(widget, accent_state: int = ACCENT_ENABLE_ACRYLICBLURBEHIND,
               theme: str = "dark", opacity: float = 0.75,
               accent_flags: int = 2, animation_id: int = 0) -> bool:
    """Apply native Windows Acrylic/accent to a Tk widget's top-level window."""
    if sys.platform != "win32":
        return False
    try:
        hwnd = _top_hwnd(widget)
        if not hwnd:
            return False
        policy = ACCENT_POLICY(
            int(accent_state),
            int(accent_flags),
            gradient_color(theme, opacity),
            int(animation_id),
        )
        data = WINDOWCOMPOSITIONATTRIBDATA(
            WCA_ACCENT_POLICY,
            ctypes.cast(ctypes.byref(policy), ctypes.c_void_p),
            ctypes.sizeof(policy),
        )
        user32 = ctypes.windll.user32
        try:
            user32.SetWindowCompositionAttribute.restype = ctypes.c_bool
            user32.SetWindowCompositionAttribute.argtypes = [
                ctypes.c_void_p, ctypes.POINTER(WINDOWCOMPOSITIONATTRIBDATA)]
        except Exception:
            pass
        return bool(user32.SetWindowCompositionAttribute(
            ctypes.c_void_p(hwnd), ctypes.byref(data)))
    except Exception:
        return False


def enable_acrylic(widget, theme: str = "dark", opacity: float = 0.75) -> bool:
    return set_accent(widget, ACCENT_ENABLE_ACRYLICBLURBEHIND, theme, opacity)


def disable_acrylic(widget) -> bool:
    return set_accent(widget, ACCENT_DISABLED)
