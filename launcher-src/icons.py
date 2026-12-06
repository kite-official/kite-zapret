"""
icons.py — crisp minimalist vector icons for Slipuzz Zapret (v2.0).

Everything is drawn with Pillow at 4x supersampling and downsampled with
LANCZOS for smooth anti-aliased edges. No external asset files required.
Brand mark: a minimalist air slipuzz (воздушный змей).
"""

from __future__ import annotations

import math
from typing import Tuple

from PIL import Image, ImageDraw

Color = Tuple[int, int, int, int]

SUPERSAMPLE = 4

# ---------------------------------------------------------------------------
# accent palette — 6 accents, (light_theme_color, dark_theme_color)
# ---------------------------------------------------------------------------

ACCENTS = {
    "blue":    ("#007AFF", "#0A84FF"),   # Синий
    "emerald": ("#34C759", "#30D158"),   # Изумрудный
    "violet":  ("#AF52DE", "#BF5AF2"),   # Фиолетовый
    "coral":   ("#FF6B6B", "#FF7B7B"),   # Коралловый
    "amber":   ("#FF9500", "#FF9F0A"),   # Янтарный
    "teal":    ("#32ADE6", "#64D2FF"),   # Бирюзовый
}

# kept for backwards compatibility with v1 configs
ACCENTS.setdefault("orange", ACCENTS["amber"])

ACCENT_LABELS = {
    "blue": "Синий",
    "emerald": "Изумрудный",
    "violet": "Фиолетовый",
    "coral": "Коралловый",
    "amber": "Янтарный",
    "teal": "Бирюзовый",
}

# accents that are light/bright → use dark text (#0B0F17) on top
BRIGHT_ACCENTS = {"emerald", "amber", "teal", "coral", "orange", "yellow"}

DARK_ON_ACCENT = "#0B0F17"
WHITE_ON_ACCENT = "#FFFFFF"


def accent_text_color(accent_key: str, accent_hex: str | None = None) -> str:
    """Text/icon color for content placed on an accent background."""
    if accent_key in BRIGHT_ACCENTS:
        return DARK_ON_ACCENT
    # luminance check fallback
    if accent_hex:
        try:
            r, g, b, _ = _hex_to_rgba(accent_hex)
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            return DARK_ON_ACCENT if lum > 150 else WHITE_ON_ACCENT
        except Exception:
            pass
    return WHITE_ON_ACCENT


def _hex_to_rgba(hex_color: str, alpha: int = 255) -> Color:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) == 4:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def _draw(name: str, size: int, color: Color) -> Image.Image:
    """Draw a simple smooth icon at `size`, supersampled SUPERSAMPLE×."""
    scale = SUPERSAMPLE
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(2, int(1.7 * scale))  # stroke width

    def L(pts, width=w, fill=color, joint="curve"):
        d.line([(x * scale, y * scale) for x, y in pts], fill=fill, width=width, joint=joint)

    def rect(x0, y0, x1, y1, fill=None, outline=None, width=1, radius=0):
        box = [x0 * scale, y0 * scale, x1 * scale, y1 * scale]
        if radius:
            d.rounded_rectangle(box, radius=radius * scale, fill=fill, outline=outline, width=width)
        else:
            d.rectangle(box, fill=fill, outline=outline, width=width)

    def ellipse(x0, y0, x1, y1, fill=None, outline=None, width=1):
        d.ellipse([x0 * scale, y0 * scale, x1 * scale, y1 * scale], fill=fill, outline=outline, width=width)

    def poly(pts, fill=None, outline=None, width=1):
        d.polygon([(x * scale, y * scale) for x, y in pts], fill=fill, outline=outline)

    u = size
    if name == "home":
        L([(u * 0.14, u * 0.5), (u * 0.5, u * 0.15), (u * 0.86, u * 0.5)])
        L([(u * 0.26, u * 0.46), (u * 0.26, u * 0.86), (u * 0.74, u * 0.86), (u * 0.74, u * 0.46)])
        rect(u * 0.42, u * 0.60, u * 0.58, u * 0.86, fill=color)
    elif name == "filters":
        for x, knob in [(0.28, 0.66), (0.5, 0.40), (0.72, 0.58)]:
            L([(x, u * 0.16), (x, u * 0.84)])
            ellipse(x - u * 0.075, knob - u * 0.075, x + u * 0.075, knob + u * 0.075, fill=color)
    elif name == "lists":
        for y in (0.30, 0.50, 0.70):
            ellipse(u * 0.2 - u * 0.028, u * y - u * 0.028, u * 0.2 + u * 0.028, u * y + u * 0.028, fill=color)
            L([(u * 0.34, u * y), (u * 0.82, u * y)])
    elif name == "diagnostics":
        L([(u * 0.12, u * 0.5), (u * 0.34, u * 0.5), (u * 0.44, u * 0.24),
           (u * 0.58, u * 0.76), (u * 0.68, u * 0.5), (u * 0.88, u * 0.5)])
    elif name == "settings":
        cx = cy = u * 0.5
        r_out = u * 0.30
        r_in = u * 0.16
        ellipse(cx - r_out, cy - r_out, cx + r_out, cy + r_out, outline=color, width=int(w))
        ellipse(cx - r_in, cy - r_in, cx + r_in, cy + r_in, outline=color, width=int(w))
        ellipse(cx - u * 0.055, cy - u * 0.055, cx + u * 0.055, cy + u * 0.055, fill=color)
        for k in range(8):
            ang = math.radians(k * 45)
            x1 = cx + (r_out + u * 0.01) * math.cos(ang); y1 = cy + (r_out + u * 0.01) * math.sin(ang)
            x2 = cx + (r_out + u * 0.12) * math.cos(ang); y2 = cy + (r_out + u * 0.12) * math.sin(ang)
            d.line([x1 * scale, y1 * scale, x2 * scale, y2 * scale], fill=color, width=int(w * 1.2))
    elif name == "power":
        ellipse(u * 0.18, u * 0.22, u * 0.82, u * 0.86, outline=color, width=int(w))
        rect(u * 0.5 - w / 2, u * 0.14, u * 0.5 + w / 2, u * 0.5, fill=color)
    elif name == "restart":
        d.arc([u * 0.18 * scale, u * 0.18 * scale, u * 0.82 * scale, u * 0.82 * scale],
              start=300, end=240, fill=color, width=int(w))
        ang = math.radians(240); hx = u * 0.5 + u * 0.32 * math.cos(ang); hy = u * 0.5 + u * 0.32 * math.sin(ang)
        poly([(hx, hy), (hx + u * 0.12, hy - u * 0.02), (hx + u * 0.02, hy + u * 0.12)], fill=color)
    elif name == "magic":
        def star(cx, cy, r, col):
            pts = []
            for k in range(8):
                ang = math.radians(k * 45); rr = r if k % 2 == 0 else r * 0.4
                pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
            d.polygon([(x * scale, y * scale) for x, y in pts], fill=col)
        star(u * 0.42, u * 0.5, u * 0.30, color); star(u * 0.78, u * 0.24, u * 0.12, color); star(u * 0.82, u * 0.78, u * 0.10, color)
    elif name == "telegram":
        # telegram paper-plane
        poly([(u * 0.12, u * 0.5), (u * 0.88, u * 0.14), (u * 0.62, u * 0.86), (u * 0.5, u * 0.58)], fill=color)
        L([(u * 0.5, u * 0.58), (u * 0.88, u * 0.14), (u * 0.3, u * 0.5)], width=max(1, int(w * 0.7)))
    elif name == "slipuzz":
        _draw_slipuzz(d, s, color)
    elif name == "update":
        d.arc([u * 0.18 * scale, u * 0.18 * scale, u * 0.82 * scale, u * 0.82 * scale], start=20, end=300, fill=color, width=int(w))
        poly([(u * 0.82, u * 0.30), (u * 0.86, u * 0.12), (u * 0.68, u * 0.18)], fill=color)
    else:
        ellipse(u * 0.3, u * 0.3, u * 0.7, u * 0.7, fill=color)

    return img.resize((size, size), Image.LANCZOS)


def _draw_slipuzz(d: ImageDraw.ImageDraw, s: int, color: Color) -> None:
    """Minimalist air slipuzz drawn into a `s`×`s` supersampled canvas."""
    scale = SUPERSAMPLE
    w = max(2, int(1.5 * scale))
    # slipuzz body (diamond)
    cx = s * 0.5
    top = s * 0.10; mid = s * 0.46; bot = s * 0.74
    left = s * 0.18; right = s * 0.82
    body = [(cx, top), (right, mid), (cx, bot), (left, mid)]
    d.polygon(body, outline=color, fill=None, width=w)
    # cross struts
    d.line([cx, top, cx, bot], fill=color, width=max(1, int(w * 0.7)))
    d.line([left, mid, right, mid], fill=color, width=max(1, int(w * 0.7)))
    # tail with bows
    tail = s * 0.86
    d.line([cx, bot, cx + s * 0.06, tail], fill=color, width=max(1, int(w * 0.8)))
    d.line([cx + s * 0.06, tail, cx - s * 0.02, s * 0.93], fill=color, width=max(1, int(w * 0.8)))
    d.ellipse([cx + s * 0.02, tail - s * 0.02, cx + s * 0.10, tail + s * 0.02], fill=color)


def make_icon(name: str, size: int, color_hex: str, alpha: int = 255) -> Image.Image:
    return _draw(name, size, _hex_to_rgba(color_hex, alpha))


def make_ctk_image(name: str, size: int, light_color: str, dark_color: str):
    import customtkinter as ctk
    light = _draw(name, size, _hex_to_rgba(light_color))
    dark = _draw(name, size, _hex_to_rgba(dark_color))
    return ctk.CTkImage(light_image=light, dark_image=dark, size=(size, size))


# ---------------------------------------------------------------------------
# app icon (slipuzz) + tray icon
# ---------------------------------------------------------------------------

def _slipuzz_mark(s: int, color: Color, scale: int = SUPERSAMPLE) -> Image.Image:
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _draw_slipuzz(d, s, color)
    return img


def _gradient_squircle(s: int, top_hex: str, bottom_hex: str, radius_frac: float = 0.22) -> Image.Image:
    """Apple-style squircle with smooth multi-stop vertical gradient."""
    top = _hex_to_rgba(top_hex); bot = _hex_to_rgba(bottom_hex)
    grad = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(s):
        t = y / max(1, s - 1)
        ts = t * t * (3 - 2 * t)  # smoothstep
        r = int(top[0] + (bot[0] - top[0]) * ts)
        g = int(top[1] + (bot[1] - top[1]) * ts)
        b = int(top[2] + (bot[2] - top[2]) * ts)
        gd.line([(0, y), (s, y)], fill=(r, g, b, 255))
    mask = Image.new("L", (s, s), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * radius_frac), fill=255)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out


def _draw_slipuzz_3d(s: int, inset: float = 0.20) -> Image.Image:
    """Volumetric white slipuzz silhouette with facets + soft drop shadow."""
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx = s * 0.5
    top = s * inset; mid = s * 0.50; bot = s * (1 - inset - 0.10)
    left = s * inset; right = s * (1 - inset)
    body = [(cx, top), (right, mid), (cx, bot), (left, mid)]
    w = max(2, int(s * 0.012))
    shadow = [(x + s * 0.02, y + s * 0.025) for (x, y) in body]
    sl = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sl)
    sd.polygon(shadow, fill=(11, 15, 23, 90))
    d.polygon(body, fill=(255, 255, 255, 255))
    d.polygon([(cx, top), (right, mid), (cx, bot)], fill=(236, 242, 255, 255))
    d.polygon([(cx, top), (left, mid), (cx, bot)], fill=(255, 255, 255, 255))
    d.polygon([(cx, top), (cx, bot), (left, mid)], fill=(244, 248, 255, 255))
    d.line([cx, top, cx, bot], fill=(210, 222, 245, 255), width=max(1, int(w * 0.7)))
    d.line([left, mid, right, mid], fill=(210, 222, 245, 255), width=max(1, int(w * 0.7)))
    d.polygon(body, outline=(11, 15, 23, 70), width=w)
    tx = cx + s * 0.02; tail = bot + s * 0.10
    d.line([cx, bot, tx, tail], fill=(255, 255, 255, 255), width=max(1, int(w * 0.9)))
    d.line([tx, tail, cx - s * 0.02, s * (1 - inset) + s * 0.02], fill=(255, 255, 255, 255), width=max(1, int(w * 0.9)))
    d.ellipse([tx - s * 0.02, tail - s * 0.02, tx + s * 0.04, tail + s * 0.02], fill=(255, 255, 255, 255))
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.alpha_composite(sl); out.alpha_composite(layer)
    return out


def make_app_icon_image(size: int, accent_hex: str | None = None,
                        top_hex: str = "#0066FF", bottom_hex: str = "#00C6FF") -> Image.Image:
    """Crystal-clear app icon rendered high-res then LANCZOS-downsampled."""
    RES = getattr(Image, "Resampling", Image)
    scale = SUPERSAMPLE
    s = size * scale
    if accent_hex:
        img = _gradient_squircle(s, accent_hex, accent_hex)
    else:
        img = _gradient_squircle(s, top_hex, bottom_hex)
    img.alpha_composite(_draw_slipuzz_3d(s))
    return img.resize((size, size), RES.LANCZOS)


def make_app_icon_png(size: int, accent_hex: str, path: str) -> None:
    make_app_icon_image(size, accent_hex).save(path, "PNG")


def make_app_icon_ico(size: int, accent_hex: str, path: str,
                      top_hex: str = "#0066FF", bottom_hex: str = "#00C6FF") -> None:
    """Multi-size .ico; each size rendered separately with LANCZOS (no pixelation)."""
    RES = getattr(Image, "Resampling", Image)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    # master rendered at 1024x1024 with supersampling; each size rendered
    # separately and LANCZOS-downsampled (no pixelation)
    master = make_app_icon_image(1024, accent_hex, top_hex, bottom_hex)
    imgs = [master.resize((w, h), RES.LANCZOS) for (w, h) in sizes]
    imgs[-1].save(path, format="ICO", sizes=sizes, append_images=imgs[:-1])


def make_tray_image(running: bool, accent_hex: str, size: int = 64) -> Image.Image:
    """System-tray icon: accent rounded square + white slipuzz + green/gray status dot."""
    scale = SUPERSAMPLE
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = _hex_to_rgba(accent_hex if running else "#8E8E93")
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=base)
    slipuzz = _slipuzz_mark(s, (255, 255, 255, 255)).resize((int(s * 0.72), int(s * 0.72)), Image.LANCZOS)
    img.alpha_composite(slipuzz, (int(s * 0.14), int(s * 0.12)))
    dot = (52, 199, 89, 255) if running else (142, 142, 147, 255)
    r = int(s * 0.15); cx = cy = s - r - int(s * 0.05)
    d.ellipse([cx - r - int(s * 0.03), cy - r - int(s * 0.03), cx + r + int(s * 0.03), cy + r + int(s * 0.03)], fill=(255, 255, 255, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dot)
    return img.resize((size, size), Image.LANCZOS)


# ---------------------------------------------------------------------------
# Windows Explorer folder icons (Apple squircle style)
# ---------------------------------------------------------------------------

def _draw_chip(d, s, color):
    """microchip / core glyph."""
    w = max(2, int(s * 0.05))
    x0, y0, x1, y1 = s * 0.26, s * 0.26, s * 0.74, s * 0.74
    d.rounded_rectangle([x0, y0, x1, y1], radius=int(s * 0.06), outline=color, width=w)
    d.rectangle([s * 0.40, s * 0.40, s * 0.60, s * 0.60], outline=color, width=max(1, int(w * 0.7)))
    n = 4
    for i in range(n):
        t = x0 + (x1 - x0) * (i + 0.5) / n
        d.line([t, s * 0.14, t, y0], fill=color, width=max(1, int(w * 0.7)))
        d.line([t, y1, t, s * 0.86], fill=color, width=max(1, int(w * 0.7)))
        d.line([s * 0.14, t, x0, t], fill=color, width=max(1, int(w * 0.7)))
        d.line([x1, t, s * 0.86, t], fill=color, width=max(1, int(w * 0.7)))


def _draw_lists_glyph(d, s, color):
    """shield + list lines glyph."""
    w = max(2, int(s * 0.05))
    cx = s * 0.5
    shield = [(cx, s * 0.20), (s * 0.76, s * 0.32), (s * 0.70, s * 0.66), (cx, s * 0.82), (s * 0.30, s * 0.66), (s * 0.24, s * 0.32)]
    d.polygon(shield, outline=color, width=w)
    for y in (0.42, 0.52, 0.62):
        d.line([s * 0.40, s * y, s * 0.62, s * y], fill=color, width=max(1, int(w * 0.8)))
        d.ellipse([s * 0.35 - s * 0.018, s * y - s * 0.018, s * 0.35 + s * 0.018, s * y + s * 0.018], fill=color)


def _draw_code_glyph(d, s, color):
    """</> glyph."""
    w = max(2, int(s * 0.05))
    d.line([s * 0.40, s * 0.30, s * 0.24, s * 0.50, s * 0.40, s * 0.70], fill=color, width=w, joint="curve")
    d.line([s * 0.60, s * 0.30, s * 0.76, s * 0.50, s * 0.60, s * 0.70], fill=color, width=w, joint="curve")
    d.line([s * 0.54, s * 0.24, s * 0.46, s * 0.76], fill=color, width=max(1, int(w * 0.9)))


def _draw_sliders_glyph(d, s, color):
    """two toggle/slider tracks glyph."""
    w = max(2, int(s * 0.05))
    # track 1
    y1 = s * 0.40; y2 = s * 0.60
    d.line([s * 0.24, y1, s * 0.76, y1], fill=color, width=w)
    d.line([s * 0.24, y2, s * 0.76, y2], fill=color, width=w)
    # knobs
    r = s * 0.075
    kx1 = s * 0.34; kx2 = s * 0.64
    d.ellipse([kx1 - r, y1 - r, kx1 + r, y1 + r], fill=color)
    d.ellipse([kx2 - r, y2 - r, kx2 + r, y2 + r], fill=color)


def make_folder_icon(kind: str, size: int, scale: int = SUPERSAMPLE) -> Image.Image:
    """kind in {main, engine, lists, src, utils}. Apple-squircle gradient + glyph."""
    RES = getattr(Image, "Resampling", Image)
    s = size * scale
    presets = {
        "main":   ("#0066FF", "#00C6FF", "slipuzz"),
        "engine": ("#3A3A3C", "#636366", "chip"),
        "lists":  ("#34C759", "#30D158", "lists"),
        "src":    ("#AF52DE", "#BF5AF2", "code"),
        "utils":  ("#FF9F0A", "#FF5E3A", "sliders"),   # amber-orange
    }
    top, bot, glyph = presets.get(kind, presets["main"])
    img = _gradient_squircle(s, top, bot)
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    color = (255, 255, 255, 255)
    if glyph == "slipuzz":
        k = _draw_slipuzz_3d(int(s * 0.72)).resize((int(s * 0.72), int(s * 0.72)), RES.LANCZOS)
        img.alpha_composite(k, (int(s * 0.14), int(s * 0.12)))
    elif glyph == "chip":
        _draw_chip(d, s, color); img.alpha_composite(layer)
    elif glyph == "lists":
        _draw_lists_glyph(d, s, color); img.alpha_composite(layer)
    elif glyph == "code":
        _draw_code_glyph(d, s, color); img.alpha_composite(layer)
    elif glyph == "sliders":
        _draw_sliders_glyph(d, s, color); img.alpha_composite(layer)
    return img.resize((size, size), RES.LANCZOS)


def make_folder_icon_ico(kind: str, path: str,
                         sizes=(16, 24, 32, 48, 64, 128, 256)) -> None:
    imgs = [make_folder_icon(kind, w) for w in sizes]
    size_list = [(w, w) for w in sizes]
    imgs[-1].save(path, format="ICO", sizes=size_list, append_images=imgs[:-1])
