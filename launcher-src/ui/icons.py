"""
ui/icons.py — Slipuzz Zapret v1.0.0 custom vector SVG icons (no text emoji).

Crisp SVG sources rasterized with `resvg-py` (native, no cairo), rendered at
4x supersampling + LANCZOS for smooth anti-aliasing, wrapped as customtkinter
`CTkImage`. All icons are simple line/fill SVGs using `currentColor`, so they
recolor for light/dark themes and accent contrast.

Icon set: shield, bolt, lists, settings, search, tray, check/connectivity,
update, power, restart, magic(auto), telegram, slipuzz, filters, diagnostics,
save, clear, plus, external, check, warn, dns, ...
"""

from __future__ import annotations

import io
from typing import Optional

from PIL import Image

SUPERSAMPLE = 4
ACCENT = "#0A84FF"
ON_LIGHT = "#1C1C1E"
ON_DARK = "#F5F5F7"

# ---------------------------------------------------------------------------
# SVG sources (viewBox 0 0 24 24, stroke/fill currentColor)
# ---------------------------------------------------------------------------

_S = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24"'

SVG_ICONS = {
    "shield": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.5l7.5 3v6c0 4.5-3.2 8.2-7.5 10-4.3-1.8-7.5-5.5-7.5-10v-6l7.5-3z"/><path d="M9 12l2 2 4-4"/></svg>',
    "bolt": f'<svg {_S} fill="currentColor"><path d="M13 2L4.5 13.5H11l-1 8.5L19.5 10.5H13l0-8.5z"/></svg>',
    "lists": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M8 6h13M8 12h13M8 18h13"/><circle cx="4" cy="6" r="1.4" fill="currentColor" stroke="none"/><circle cx="4" cy="12" r="1.4" fill="currentColor" stroke="none"/><circle cx="4" cy="18" r="1.4" fill="currentColor" stroke="none"/></svg>',
    "settings": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M4.5 12h-3M22.5 12h-3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1" stroke-linecap="round"/></svg>',
    "search": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M20 20l-4.6-4.6"/></svg>',
    "tray": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M9 20h6M12 16v4"/></svg>',
    "check": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 13l4 4L19 7"/></svg>',
    "connectivity": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M2.5 8.5a16 16 0 0121 0M5.5 12a11 11 0 0113 0M8.5 15.5a6 6 0 017 0"/><circle cx="12" cy="19" r="1.4" fill="currentColor" stroke="none"/></svg>',
    "update": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 11-3-6.7L21 8"/><path d="M21 3v5h-5"/></svg>',
    "power": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M12 3v9"/><path d="M6.5 6.5a8 8 0 1011 0"/></svg>',
    "restart": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 109-9"/><path d="M3 4v5h5"/></svg>',
    "magic": f'<svg {_S} fill="currentColor"><path d="M11 3l1.6 4.4L17 9l-4.4 1.6L11 15l-1.6-4.4L5 9l4.4-1.6L11 3z"/><path d="M18 14l.9 2.1L21 17l-2.1.9L18 20l-.9-2.1L15 17l2.1-.9L18 14z"/><path d="M6 15l.7 1.8L8.5 17.5l-1.8.7L6 20l-.7-1.8L3.5 17.5l1.8-.7L6 15z"/></svg>',
    "telegram": f'<svg {_S} fill="currentColor"><path d="M21.5 4.5L2.8 11.4c-.9.4-.9 1.6.1 1.9l4.6 1.4 1.8 5.6c.3.9 1.4 1.1 2 .4l2.6-2.6 4.7 3.4c.8.6 2 .2 2.2-.8l2.4-14.4c.2-.9-.7-1.6-1.7-1.2zM9.3 14.9l8.4-5.9-6.6 7.3-.3 3-1.5-4.4z"/></svg>',
    "slipuzz": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 8-7 5-7-5 7-8z"/><path d="M12 3v13M5 11h14"/><path d="M12 16l1.5 5-1.5-2-1.5 2 1.5-5z"/></svg>',
    "filters": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2.2" fill="currentColor" stroke="none"/><circle cx="10" cy="17" r="2.2" fill="currentColor" stroke="none"/></svg>',
    "diagnostics": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h4l2-6 4 12 2-6h6"/></svg>',
    "save": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 3h12l3 3v15H4V3z"/><path d="M8 3v6h8V3M7 21v-7h10v7"/></svg>',
    "clear": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M3 6h18M9 6V4h6v2M6 6l1 14h10l1-14M10 11v6M14 11v6"/></svg>',
    "sort": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h13M4 12h9M4 17h5"/><path d="M17 8l3 3 3-3M20 11V5"/></svg>',
    "plus": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
    "external": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 4h6v6M20 4l-9 9M18 13v6H5V6h6"/></svg>',
    "warn": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l9.5 17H2.5L12 3z"/><path d="M12 9v5M12 17h.01"/></svg>',
    "dns": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="7" rx="1.5"/><rect x="3" y="13" width="18" height="7" rx="1.5"/><path d="M7 7.5h.01M7 16.5h.01"/></svg>',
    "clean": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 5l14 14M19 5L5 19"/></svg>',
    "ping": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1" fill="currentColor" stroke="none"/></svg>',
    "home": f'<svg {_S} fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 11L12 4l8.5 7"/><path d="M5.5 9.5V20h13V9.5"/><path d="M9.5 20v-6h5v6"/></svg>',
}

# alias names
SVG_ICONS["connect"] = SVG_ICONS["connectivity"]
SVG_ICONS["check_connectivity"] = SVG_ICONS["connectivity"]
SVG_ICONS["network"] = SVG_ICONS["connectivity"]
SVG_ICONS["lightning"] = SVG_ICONS["bolt"]
SVG_ICONS["sort_clean"] = SVG_ICONS["sort"]
SVG_ICONS["trash"] = SVG_ICONS["clear"]
SVG_ICONS["airslipuzz"] = SVG_ICONS["slipuzz"]

# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render_svg(svg: str, size: int, color: str = ACCENT, *, scale: int = SUPERSAMPLE) -> Image.Image:
    """Rasterize SVG string to PIL RGBA at `size`, 4x supersampled + LANCZOS."""
    s = svg.replace("currentColor", color)
    px = max(1, size * scale)
    img: Optional[Image.Image] = None
    try:
        import resvg_py  # type: ignore
        png = resvg_py.svg_to_bytes(svg_string=s, width=px, height=px)
        img = Image.open(io.BytesIO(png)).convert("RGBA")
    except Exception:
        img = _fallback_render(s, px, color)
    out = img.resize((size, size), Image.Resampling.LANCZOS)
    return out


def _fallback_render(svg: str, px: int, color: str) -> Image.Image:
    """Last-resort blank transparent tile if no SVG renderer is available."""
    return Image.new("RGBA", (px, px), (0, 0, 0, 0))


def make_icon(name: str, size: int, color: str = ACCENT) -> Image.Image:
    svg = SVG_ICONS.get(name, SVG_ICONS["shield"])
    return render_svg(svg, size, color)


def make_ctk_image(name: str, size: int, light_color: str = ON_LIGHT, dark_color: str = ON_DARK):
    """customtkinter CTkImage (light/dark variants)."""
    import customtkinter as ctk
    light = make_icon(name, size, light_color)
    dark = make_icon(name, size, dark_color)
    return ctk.CTkImage(light_image=light, dark_image=dark, size=(size, size))


def make_ctk_icon(name: str, size: int, color: str):
    import customtkinter as ctk
    img = make_icon(name, size, color)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


def svg_source(name: str) -> str:
    return SVG_ICONS.get(name, SVG_ICONS["shield"])


def available_icons() -> list[str]:
    return sorted(SVG_ICONS.keys())
