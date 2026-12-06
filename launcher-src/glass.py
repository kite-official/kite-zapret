"""
glass.py — Liquid Glass rendering for Slipuzz Zapret (Pillow, no external deps).

Renders a translucent, blurred "matte glass" card: a region cropped from the
background wallpaper, Gaussian-blurred, covered with a light white-blue (or dark
graphite) translucent layer (alpha ~65-75%), 1px light/dark border and rounded
corners. Background wallpaper is NOT darkened.
"""

from __future__ import annotations

import os
import sys
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter

# Liquid Glass defaults
DEFAULT_GLASS_KIND = "light"          # "light" | "dark"
DEFAULT_GLASS_ALPHA = 0.70            # card tint opacity ~65-75%
DEFAULT_GLASS_BLUR = 18               # GaussianBlur radius
GLASS_RADIUS = 16

# text colours used inside light glass cards
GLASS_TEXT = "#111827"                # dark graphite
GLASS_TEXT_DIM = "#4B5563"            # muted gray
GLASS_TEXT_ON_DARK = "#FFFFFF"
GLASS_TEXT_ON_DARK_DIM = "#CBD5E1"
GLASS_ACCENT = "#0284C7"              # sky-blue buttons (matches the art)
GLASS_ACCENT_HOVER = "#0369A1"

# tint colours
_LIGHT_TINT = (248, 251, 255)         # white-blue
_DARK_TINT = (23, 27, 38)             # graphite
_LIGHT_BORDER = (255, 255, 255, 200)
_DARK_BORDER = (255, 255, 255, 48)

SUPPORTED_WALLPAPER_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def find_default_wallpaper(assets_dir: Optional[str] = None) -> Optional[str]:
    """Locate launcher-src/assets/wallpaper_default.* (any image extension).

    Works when running from source AND inside a PyInstaller bundle
    (sys._MEIPASS/assets). `assets_dir` may be an explicit directory.
    """
    candidates: list[str] = []
    # explicit directory first
    if assets_dir:
        candidates.append(assets_dir)
    # PyInstaller frozen bundle
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "assets"))
    # launcher-src/assets next to this file
    candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"))
    for directory in candidates:
        try:
            if not directory or not os.path.isdir(directory):
                continue
            for name in sorted(os.listdir(directory)):
                low = name.lower()
                if (low.startswith("wallpaper_default") or low.startswith("walpapper_default")) and low.endswith(SUPPORTED_WALLPAPER_EXTS):
                    return os.path.join(directory, name)
        except Exception:
            continue
    return None


def _cover(img: Image.Image, width: int, height: int) -> Image.Image:
    """Resize + center-crop `img` to exactly width x height (CSS `cover`)."""
    img = img.convert("RGB")
    if width <= 0 or height <= 0:
        return img
    src_w, src_h = img.size
    if src_w == 0 or src_h == 0:
        return img.resize((max(1, width), max(1, height)))
    scale = max(width / src_w, height / src_h)
    new_w = max(1, int(round(src_w * scale)))
    new_h = max(1, int(round(src_h * scale)))
    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = max(0, (new_w - width) // 2)
    top = max(0, (new_h - height) // 2)
    return img.crop((left, top, left + width, top + height))


def _rounded_mask(size: Tuple[int, int], radius: int) -> Image.Image:
    w, h = size
    mask = Image.new("L", (max(1, w), max(1, h)), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle((0, 0, max(1, w) - 1, max(1, h) - 1), radius=max(0, radius), fill=255)
    return mask


class LiquidGlassRenderer:
    """Holds the wallpaper + glass settings and renders card backgrounds."""

    def __init__(self, wallpaper_path: Optional[str] = None):
        self.kind = DEFAULT_GLASS_KIND
        self.alpha = DEFAULT_GLASS_ALPHA
        self.blur = DEFAULT_GLASS_BLUR
        self.radius = GLASS_RADIUS
        self.wallpaper_path = wallpaper_path
        self._orig: Optional[Image.Image] = None
        self._scaled_key: Optional[Tuple[int, int]] = None
        self._scaled: Optional[Image.Image] = None
        # blurred canvas cache: blur ONCE on the whole scaled wallpaper
        self._blurred_key = None
        self._blurred: Optional[Image.Image] = None
        if wallpaper_path:
            self.set_wallpaper(wallpaper_path)

    # ---- wallpaper ----
    def set_wallpaper(self, path: Optional[str]) -> bool:
        try:
            if not path or not os.path.isfile(path):
                return False
            with Image.open(path) as im:
                self._orig = im.convert("RGB").copy()
            self.wallpaper_path = path
            self._scaled = None
            self._scaled_key = None
            self._blurred = None
            self._blurred_key = None
            return True
        except Exception:
            return False

    def reset_wallpaper(self, default_path: Optional[str]) -> bool:
        self._orig = None
        self._scaled = None
        self._scaled_key = None
        self._blurred = None
        self._blurred_key = None
        self.wallpaper_path = default_path
        if default_path and os.path.isfile(default_path):
            return self.set_wallpaper(default_path)
        return False

    @property
    def has_wallpaper(self) -> bool:
        return self._orig is not None

    def scaled_wallpaper(self, width: int, height: int) -> Optional[Image.Image]:
        if self._orig is None:
            return None
        key = (max(1, width), max(1, height))
        if self._scaled is None or self._scaled_key != key:
            self._scaled = _cover(self._orig, key[0], key[1])
            self._scaled_key = key
            # scaled canvas changed -> invalidate blurred cache
            self._blurred = None
            self._blurred_key = None
        return self._scaled

    def blurred_wallpaper(self, width: int, height: int) -> Optional[Image.Image]:
        """Whole-canvas blur computed ONCE and cached; recomputed only on
        window resize, wallpaper change, or `glass_blur` change."""
        scaled = self.scaled_wallpaper(width, height)
        if scaled is None:
            return None
        w = max(1, int(width)); h = max(1, int(height))
        key = (w, h, int(self.blur), self._scaled_key)
        if self._blurred is None or self._blurred_key != key:
            src = scaled.convert("RGBA")
            self._blurred = src.filter(ImageFilter.GaussianBlur(self.blur)) if self.blur > 0 else src.copy()
            self._blurred_key = key
        return self._blurred

    # ---- card rendering ----
    def render_card(self, x: int, y: int, w: int, h: int,
                    window_w: int, window_h: int) -> Image.Image:
        w = max(1, int(w)); h = max(1, int(h))
        window_w = max(1, int(window_w)); window_h = max(1, int(window_h))

        wall = self.blurred_wallpaper(window_w, window_h)
        if wall is not None:
            left = max(0, min(int(x), wall.width - 1))
            top = max(0, min(int(y), wall.height - 1))
            crop = wall.crop((left, top, left + w, top + h))
            if crop.size != (w, h):
                crop = crop.resize((w, h), Image.LANCZOS)
            crop = crop.convert("RGBA")
        else:
            crop = Image.new("RGBA", (w, h), (255, 255, 255, 255))

        if self.kind == "dark":
            tint = _DARK_TINT
            border = _DARK_BORDER
        else:
            tint = _LIGHT_TINT
            border = _LIGHT_BORDER

        overlay = Image.new("RGBA", (w, h), (*tint, int(max(0.0, min(1.0, self.alpha)) * 255)))
        glass = Image.alpha_composite(crop, overlay)

        # 1px border + rounded corners
        mask = _rounded_mask((w, h), self.radius)
        border_layer = Image.new("RGBA", (w, h), border)
        glass = Image.alpha_composite(glass, border_layer)
        # thin inner edge highlight
        edge = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ed = ImageDraw.Draw(edge)
        ed.rounded_rectangle((0, 0, w - 1, h - 1), radius=self.radius, outline=border, width=1)
        glass = Image.alpha_composite(glass, edge)

        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        out.paste(glass, (0, 0), mask)
        return out

    # ---- colours ----
    @property
    def is_dark(self) -> bool:
        return self.kind == "dark"

    @property
    def text(self) -> str:
        return GLASS_TEXT_ON_DARK if self.is_dark else GLASS_TEXT

    @property
    def text_dim(self) -> str:
        return GLASS_TEXT_ON_DARK_DIM if self.is_dark else GLASS_TEXT_DIM

    @property
    def accent(self) -> str:
        return GLASS_ACCENT

    @property
    def accent_hover(self) -> str:
        return GLASS_ACCENT_HOVER
