"""
app.py — Slipuzz Zapret v1.1.0: modern, lightweight Windows desktop launcher.

Rebranded from ZapretGUI v1 (now Slipuzz Zapret). customtkinter, Apple-minimalism / Fluent UI.
Final artifact: ZapretBySlipuzz.exe.

Features v1.1.0:
  - rebranding (Slipuzz Zapret / Zapret By Slipuzz · v1.1.0)
  - contrast-aware text on accent buttons (#0B0F17 on light/bright accents)
  - built-in local Telegram proxy on 127.0.0.1:1080
    (embedded Flowseal/tg-ws-proxy v1.12.0 engine, `tg_engine.py`, MTProto-over-WSS, no external servers)
  - core update from GitHub (Flowseal/zapret-discord-youtube)
  - theme presets, 6 accents, corner radius (6/12/18), saved to gui-config.json
  - minimalist slipuzz branding (app icon + tray)
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Optional

import ctypes
import tkinter as tk
import customtkinter as ctk

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import core  # noqa: E402
import tg_engine  # noqa: E402
import glass  # noqa: E402
from glass import LiquidGlassRenderer, find_default_wallpaper  # noqa: E402
from glass_card import GlassCard  # noqa: E402
import acrylic  # noqa: E402
from acrylic import TRANSPARENT_KEY  # noqa: E402
from ui.icons import make_ctk_icon, make_ctk_image as svg_ctk_image  # noqa: E402
from icons import (  # noqa: E402
    ACCENTS, ACCENT_LABELS, BRIGHT_ACCENTS, DARK_ON_ACCENT, WHITE_ON_ACCENT,
    accent_text_color, make_ctk_image, make_app_icon_ico, make_tray_image,
)
from tray import TrayIcon  # noqa: E402

APP_NAME = "Slipuzz Zapret"
APP_TITLE = "Slipuzz Zapret"
APP_SUBTITLE = "Zapret By Slipuzz · v1.1.0"
APP_VERSION = "1.1.0"
CORE_VERSION = core.CORE_VERSION

WINDOW_W = 740
WINDOW_H = 520

# ---------------------------------------------------------------------------
# Lists editing
# ---------------------------------------------------------------------------

LIST_TABS = [
    ("list-general-user.txt", "Общие домены (пользователь)"),
    ("list-general.txt", "Общие домены (основной)"),
    ("list-exclude-user.txt", "Исключения доменов"),
    ("ipset-all.txt", "IPSet"),
    ("ipset-exclude-user.txt", "Исключения IPSet"),
]

# one-click presets (additive, no duplicates / empty lines)
LIST_PRESETS = {
    "+ YouTube (полный)": [
        "youtube.com", "youtu.be", "googlevideo.com", "ytimg.com", "ggpht.com",
        "youtubei.googleapis.com", "yt3.ggpht.com", "play.google.com",
    ],
    "+ YouTube с превью": [
        "youtube.com", "youtu.be", "googlevideo.com", "ytimg.com", "ggpht.com",
        "i.ytimg.com", "yt3.ggpht.com", "youtubei.googleapis.com",
    ],
    "+ Discord (чат и голос)": [
        "discord.com", "discordapp.com", "discordapp.net", "discord.gg",
        "discord.media", "cdn.discordapp.com", "media.discordapp.net", "gateway.discord.gg",
    ],
    "+ ИИ-сервисы": [
        "chatgpt.com", "openai.com", "oaistatic.com", "oaiusercontent.com",
        "claude.ai", "anthropic.com", "gemini.google.com",
    ],
    "+ Telegram": [
        "telegram.org", "t.me", "telegram.me", "web.telegram.org", "telesco.pe",
        "core.telegram.org", "api.telegram.org", "cdn.telegram.org",
    ],
}

MONO_FONT = "Cascadia Code"  # falls back to Consolas

THEME_OPTIONS = ["Светлая", "Тёмная", "Системная"]
THEME_TO_MODE = {"Светлая": "light", "Тёмная": "dark", "Системная": "system"}
MODE_TO_THEME = {v: k for k, v in THEME_TO_MODE.items()}

IPSET_OPTIONS = ["none", "loaded", "any"]

# live latency targets (ms)
PING_TARGETS = {
    "YouTube": "https://www.youtube.com",
    "Cloudflare": "https://www.cloudflare.com",
    "Discord": "https://discord.com",
}

# ---------------------------------------------------------------------------
# Theme presets
# ---------------------------------------------------------------------------

THEME_PRESETS = {
    "Apple Minimal": {
        "mode": "system",
        "light": {"bg": "#F5F5F7", "card": "#FFFFFF", "nav": "#ECECEE", "border": "#E2E2E6", "text": "#1D1D1F"},
        "dark":  {"bg": "#1C1C1E", "card": "#2C2C2E", "nav": "#1A1A1C", "border": "#3A3A3C", "text": "#F5F5F7"},
    },
    "OLED Black": {
        "mode": "dark",
        "dark":  {"bg": "#000000", "card": "#111111", "nav": "#000000", "border": "#1C1C1E", "text": "#FFFFFF"},
        "light": {"bg": "#000000", "card": "#111111", "nav": "#000000", "border": "#1C1C1E", "text": "#FFFFFF"},
    },
    "Midnight Blue": {
        "mode": "dark",
        "dark":  {"bg": "#0B1220", "card": "#111B2E", "nav": "#0A1020", "border": "#1E2A44", "text": "#E6EDF7"},
        "light": {"bg": "#0B1220", "card": "#111B2E", "nav": "#0A1020", "border": "#1E2A44", "text": "#E6EDF7"},
    },
    "Graphite Slate": {
        "mode": "dark",
        "dark":  {"bg": "#1C1C1E", "card": "#2C2C2E", "nav": "#232325", "border": "#3A3A3C", "text": "#F2F2F7"},
        "light": {"bg": "#1C1C1E", "card": "#2C2C2E", "nav": "#232325", "border": "#3A3A3C", "text": "#F2F2F7"},
    },
}

CORNER_RADII = {"Острый": 6, "Средний": 12, "Мягкий": 18}
RADIUS_OPTIONS = list(CORNER_RADII.keys())

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "theme": "system",
    "preset": "Apple Minimal",
    "accent": "blue",
    "corner_radius": "Средний",            # 12px
    "last_strategy": "",
    "minimize_to_tray": True,
    "autostart_windows": False,
    "auto_connect": False,
    "quic_reset": True,
    # TG proxy
    "tg_proxy_enabled": False,
    "tg_proxy_port": core.DEFAULT_TG_PROXY_PORT,
    "tg_proxy_autostart": False,
    "app_autostart": False,
    "auto_activate_profile": False,
    "routing_mode": "selected_only",
    # ---- Liquid Glass (defaults: light matte glass over light art) ----
    "glass_kind": "light",               # "light" | "dark"
    "glass_alpha": 0.70,                 # card tint opacity ~65-75%
    "glass_blur": 18,                    # GaussianBlur radius
    "wallpaper_path": "",                # custom character/wallpaper; "" = launcher-src/assets/wallpaper_default.*
    # ---- native Windows Acrylic ----
    "background_mode": "Acrylic + Персонаж",   # Acrylic + Персонаж | Чистый Acrylic | Сплошной
    "acrylic_theme": "Тёмная",                 # Тёмная | Светлая
    "acrylic_opacity": 0.75,                   # DWM GradientColor alpha 0..1
    "character_path": "",                      # custom character image; "" = default
    "remove_light_bg": True,                   # drop white/near-white pixels (R>240,G>240,B>240 -> a=0)
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _resource_path(name: str) -> Path:
    base = getattr(sys, "_MEIPASS", None)
    if base:
        p = Path(base) / name
        if p.exists():
            return p
    return _HERE / name


def _test_https(urls, timeout: float = 4.0) -> int:
    ok = 0
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 SlipuzzZapret"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if 200 <= getattr(resp, "status", 200) < 500:
                    ok += 1
        except Exception:
            pass
    return ok


def _format_log_line(msg: str) -> str:
    return f"[{time.strftime('%H:%M:%S')}] {msg}"


# ===========================================================================
# Application
# ===========================================================================

class SlipuzzZapretApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        # no flicker: stay hidden until UI is fully built + Acrylic applied
        try:
            self.withdraw()
        except Exception:
            pass

        self.core = core.ZapretCore(log=self._log_from_any_thread)
        self.config_path = self.core.root / "gui-config.json"
        # --minimized: start hidden in system tray (no window flash)
        self._minimized = ("--minimized" in sys.argv) or os.environ.get("SLIPPUZZZAPRET_MINIMIZED", "").lower() in ("1", "true")
        # %APPDATA%\SlipuzzZapret durable user store + safe migration
        try:
            core.restore_user_data_from_appdata(self.core.root, self._log_from_any_thread)
        except Exception:
            pass
        self.config = self._load_config()

        ctk.set_default_color_theme("blue")

        self.title(APP_TITLE)
        self.geometry(f"{WINDOW_W}x{WINDOW_H}")
        self.minsize(WINDOW_W, WINDOW_H)
        self.resizable(False, False)
        try:
            ico = _resource_path("app.ico")
            if ico.exists():
                self.iconbitmap(str(ico))
        except Exception:
            pass

        # state
        self._log_queue: list[str] = []
        self._log_lock = threading.Lock()
        self._accent_widgets: list[tuple[ctk.CTkBaseClass, dict]] = []
        self._cards: list[ctk.CTkFrame] = []
        self._round_widgets: list[ctk.CTkBaseClass] = []
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._nav_icons: dict[str, str] = {}
        self._current_section = "Главная"
        self._running = False
        self._busy = False
        self._strategies: list[Path] = []
        self._list_widgets: dict[str, ctk.CTkTextbox] = {}
        self._list_data: dict[str, str] = {}
        self._list_counts: dict[str, ctk.CTkLabel] = {}
        self._list_files: dict[str, str] = {}
        self._log_visible = True
        self._accent_buttons: dict[str, ctk.CTkButton] = {}

        # TG proxy — embedded Flowseal/tg-ws-proxy v1.12.0 engine (tg_engine.py)
        self.tg_proxy = tg_engine.make_engine(host="127.0.0.1", port=int(self.config.get("tg_proxy_port", 1080)),
                                              log=self._log_from_any_thread)

        # ---- Liquid Glass renderer ----
        assets_dir = str(_resource_path("assets"))
        default_wallpaper = find_default_wallpaper(assets_dir)
        custom_wallpaper = (self.config.get("wallpaper_path") or "").strip()
        wallpaper = custom_wallpaper if custom_wallpaper and os.path.isfile(custom_wallpaper) else default_wallpaper
        self._default_wallpaper = default_wallpaper
        self._glass = LiquidGlassRenderer(wallpaper_path=wallpaper)
        self._glass.kind = "dark" if self.config.get("glass_kind") == "dark" else "light"
        try:
            self._glass.alpha = float(self.config.get("glass_alpha", 0.70))
        except Exception:
            self._glass.alpha = 0.70
        try:
            self._glass.blur = int(self.config.get("glass_blur", 18))
        except Exception:
            self._glass.blur = 18

        self.core.quic_reset = bool(self.config.get("quic_reset", True))
        self.core.ensure_user_lists()
        self._apply_appearance()
        self._build_ui()
        self._apply_style()
        self._populate_strategies()
        self._load_all_lists()

        self.after(400, self._poll_status)
        self.after(150, self._drain_logs)

        self.tray = TrayIcon(
            app_name=APP_TITLE,
            accent_hex=self._accent_light(),
            on_toggle=self._tray_toggle,
            on_open=self._tray_open,
            on_exit=self._tray_exit,
        )
        self.tray.start()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # native Acrylic + character, once UI has real sizes; then show window
        try:
            self.update_idletasks()
        except Exception:
            pass
        try:
            self._render_all_glass()
        except Exception:
            pass
        try:
            self._apply_acrylic()
        except Exception:
            pass
        try:
            self._apply_character()
        except Exception:
            pass
        # --minimized: start hidden in tray (no window flash)
        if self._minimized:
            try:
                self.withdraw()
            except Exception:
                pass
        else:
            try:
                self.deiconify()
            except Exception:
                pass

        # auto-connect + tg proxy autostart
        if self.config.get("tg_proxy_autostart"):
            self.after(600, self._start_tg_proxy_async)
        # «Автоматически активировать выбранный профиль при запуске программы»
        if self.config.get("auto_activate_profile") or self.config.get("auto_connect"):
            self.after(900, self._toggle_connect)

        # ---- watchdog ----
        self._watchdog = core.WinwsWatchdog(self.core, self._watchdog_restart, self._log_from_any_thread)
        self._watchdog.start()

        self._log(f"{APP_TITLE} запущен. zapret v{CORE_VERSION}")
        self._log(f"Папка zapret: {self.core.root}")
        if not core.is_admin():
            self._log("Внимание: запущено без прав администратора. Управление службами и WinDivert может не работать.")

    # ==================================================================
    # CONFIG
    # ==================================================================

    def _load_config(self) -> dict:
        cfg = dict(DEFAULT_CONFIG)
        try:
            if self.config_path.is_file():
                data = json.loads(self.config_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    # migrate v1 accent 'orange' -> 'amber'
                    if data.get("accent") == "orange":
                        data["accent"] = "amber"
                    cfg.update(data)
        except Exception:
            pass
        # sanitize
        if cfg.get("accent") not in ACCENTS:
            cfg["accent"] = "blue"
        if cfg.get("preset") not in THEME_PRESETS:
            cfg["preset"] = "Apple Minimal"
        if cfg.get("corner_radius") not in CORNER_RADII:
            cfg["corner_radius"] = "Средний"
        try:
            cfg["tg_proxy_port"] = int(cfg.get("tg_proxy_port", 1080))
        except Exception:
            cfg["tg_proxy_port"] = 1080
        return cfg

    def _save_config(self) -> None:
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            self.config_path.write_text(json.dumps(self.config, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
        # durable mirror + auto-backup in %APPDATA%\SlipuzzZapret
        try:
            core.sync_user_data_to_appdata(self.core.root)
            core.backup_user_data(self.core.root)
        except Exception:
            pass

    # ==================================================================
    # THEME / ACCENT / STYLE
    # ==================================================================

    def _effective_mode(self) -> str:
        preset = THEME_PRESETS.get(self.config.get("preset", "Apple Minimal"), THEME_PRESETS["Apple Minimal"])
        theme = self.config.get("theme", "system")
        if preset["mode"] != "system":
            return preset["mode"]
        return theme if theme in ("light", "dark", "system") else "system"

    def _apply_appearance(self) -> None:
        # Native Windows Acrylic + beautiful blurred Liquid Glass wallpaper
        try:
            glass_kind = "dark" if self.config.get("glass_kind") == "dark" else "light"
            if hasattr(self, "_glass"):
                self._glass.kind = glass_kind
            ctk.set_appearance_mode("dark" if glass_kind == "dark" else "light")
            # NOTE: do NOT paint the window with a transparent key (#010203);
            # that hides everything and leaves only the tray icon.
            self.configure(fg_color=TRANSPARENT_KEY)
            self.wm_attributes("-transparentcolor", "")
        except Exception:
            pass

    def _scheme(self) -> dict:
        preset = THEME_PRESETS.get(self.config.get("preset", "Apple Minimal"), THEME_PRESETS["Apple Minimal"])
        mode = ctk.get_appearance_mode().lower()
        key = "dark" if mode == "dark" else "light"
        # OLED/Midnight/Graphite only define dark; fall back
        return preset.get(key) or preset.get("dark") or preset.get("light") or {}

    def _accent_pair(self) -> tuple[str, str]:
        return ACCENTS.get(self.config.get("accent", "blue"), ACCENTS["blue"])

    def _accent_light(self) -> str:
        return self._accent_pair()[0]

    def _accent_current(self) -> str:
        light, dark = self._accent_pair()
        return dark if ctk.get_appearance_mode().lower() == "dark" else light

    def _on_accent_text(self) -> str:
        return accent_text_color(self.config.get("accent", "blue"), self._accent_current())

    def _radius(self) -> int:
        return CORNER_RADII.get(self.config.get("corner_radius", "Средний"), 12)

    def _apply_style(self) -> None:
        self._apply_appearance()
        pair = self._accent_pair()
        on_accent = self._on_accent_text()
        radius = self._radius()
        scheme = self._scheme()

        # frames — content transparent (#010203 key) so native Acrylic shows
        try:
            self.nav.configure(fg_color="transparent")
            self.content.configure(fg_color="transparent")
            self.configure(fg_color=TRANSPARENT_KEY)
        except Exception:
            pass
        for card in list(self._cards):
            try:
                if isinstance(card, GlassCard):
                    card.configure(corner_radius=radius)
                    card.refresh()
                    continue
                card.configure(fg_color=scheme.get("card", ("white", "gray16")),
                               border_color=scheme.get("border", ("gray88", "gray24")),
                               corner_radius=radius)
            except Exception:
                pass

        # accent widgets
        for widget, props in list(self._accent_widgets):
            try:
                kwargs = {}
                for k, kind in props.items():
                    if kind == "pair":
                        kwargs[k] = pair
                    elif kind == "light":
                        kwargs[k] = pair[0]
                    elif kind == "on_accent":
                        kwargs[k] = on_accent
                widget.configure(**kwargs)
            except Exception:
                pass

        # rounded widgets
        for widget in list(self._round_widgets):
            try:
                widget.configure(corner_radius=radius)
            except Exception:
                pass

        self._highlight_nav()
        if hasattr(self, "tray"):
            self.tray.set_accent(pair[0])
        self._update_accent_buttons()

    def _apply_accent(self) -> None:  # back-compat
        self._apply_style()

    def _track(self, widget, **props):
        self._accent_widgets.append((widget, props))
        return widget

    def _track_round(self, widget):
        self._round_widgets.append(widget)
        return widget

    # ---- Liquid Glass background + Telegram ----
    def _render_background(self) -> None:
        if not hasattr(self, "_bg_label"):
            return
        if not hasattr(self, "_glass"):
            return
        try:
            w = max(1, int(self.winfo_width())); h = max(1, int(self.winfo_height()))
        except Exception:
            return
        if w <= 1 or h <= 1:
            return
        try:
            img = self._glass.scaled_wallpaper(w, h)
            if img is None:
                return
            self._bg_img = ctk.CTkImage(light_image=img, dark_image=img, size=(w, h))
            self._bg_label.place(x=0, y=0, relx=0, rely=0, relwidth=1, relheight=1)
            self._bg_label.configure(image=self._bg_img)
            self._bg_label.lower()
        except Exception:
            pass
        # cards recompute glass on resize
        for card in list(self._cards):
            try:
                card.refresh()
            except Exception:
                pass

    # ---- native Windows Acrylic + character overlay ----
    def _apply_acrylic(self) -> None:
        """Enable system Windows Acrylic on the top-level window.

        IMPORTANT: do NOT use `-transparentcolor` / `#010203` key here.
        Painting the whole window with a transparent key hides the app
        (only the tray icon remains). Real blur is provided by native
        Windows Acrylic + the beautiful programmatically-blurred Liquid
        Glass wallpaper (`_render_background` + `GlassCard`).
        """
        # ensure no color-key transparency remains on the window
        try:
            self.wm_attributes("-transparentcolor", "")
        except Exception:
            pass
        # NOTE: no `-transparentcolor`; keep window opaque so it is visible
        mode = (self.config.get("background_mode") or "Acrylic + Персонаж")
        if mode == "Сплошной":
            accent_state = acrylic.ACCENT_DISABLED
        else:
            accent_state = acrylic.ACCENT_ENABLE_ACRYLICBLURBEHIND
        theme = "dark" if (self.config.get("acrylic_theme") or "Тёмная") != "Светлая" else "light"
        try:
            opacity = float(self.config.get("acrylic_opacity", 0.75))
        except Exception:
            opacity = 0.75
        try:
            acrylic.set_accent(self, accent_state, theme, opacity)
        except Exception:
            pass

    def _apply_character(self) -> None:
        """Place the character (Ванилла) bottom-right over Acrylic, no bg."""
        if not hasattr(self, "_char_label"):
            try:
                self._char_label = tk.Label(self, image="", bg=TRANSPARENT_KEY,
                                            borderwidth=0, highlightthickness=0)
            except Exception:
                self._char_label = None
        if self._char_label is None:
            return
        mode = (self.config.get("background_mode") or "Acrylic + Персонаж")
        show = (mode == "Acrylic + Персонаж")
        if not show:
            try:
                self._char_label.place_forget()
            except Exception:
                pass
            return
        img = self._load_character_image()
        if img is None:
            try:
                self._char_label.place_forget()
            except Exception:
                pass
            return
        try:
            self._char_img = img  # keep reference
            self._char_label.configure(image=img, bg=TRANSPARENT_KEY)
            self._char_label.configure(image=img)
            self._char_label.place(relx=1.0, rely=1.0, anchor="se", relwidth=0, relheight=0)
            self._char_label.lift()
        except Exception:
            pass

    def _character_path(self) -> Optional[str]:
        custom = (self.config.get("wallpaper_path") or self.config.get("character_path") or "").strip()
        if custom and os.path.isfile(custom):
            return custom
        d = getattr(self, "_default_wallpaper", None)
        if d and os.path.isfile(d):
            return d
        try:
            return find_default_wallpaper(str(_resource_path("assets")))
        except Exception:
            return None

    def _load_character_image(self):
        """Pillow: optional white-bg removal + trim, return a Tk PhotoImage."""
        path = self._character_path()
        if not path:
            return None
        try:
            from PIL import Image, ImageTk
            with Image.open(path) as im:
                img = im.convert("RGBA")
            if bool(self.config.get("remove_light_bg", True)):
                img = _remove_light_bg(img)
            img = _trim(img)
            # cap size so it sits in the right area without covering cards
            max_h = max(120, int(self.winfo_height() * 0.92))
            if img.height > max_h:
                ratio = max_h / img.height
                img = img.resize((max(1, int(img.width * ratio)), max_h), Image.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception:
            return None

    def _schedule_render_background(self, _event=None) -> None:
        # debounce (<Configure> fires many times during startup/resize)
        prev = getattr(self, "_bg_after", None)
        if prev is not None:
            try:
                self.after_cancel(prev)
            except Exception:
                pass
        self._bg_after = self.after(40, self._render_all_glass)

    def _render_all_glass(self) -> None:
        """Force redraw once widgets have real sizes (startup / resize)."""
        # reentrancy guard: don't recurse via <Configure> triggered by configure()/wm_attributes
        if getattr(self, "_rendering_glass", False):
            return
        self._rendering_glass = True
        self._bg_after = None
        try:
            try:
                self.update_idletasks()
            except Exception:
                pass
            try:
                self._render_background()
            except Exception:
                pass
            for card in list(self._cards):
                try:
                    card.refresh()
                except Exception:
                    pass
            # re-apply native Acrylic + character (never fatal)
            try:
                self._apply_acrylic()
            except Exception:
                pass
            try:
                self._apply_character()
            except Exception:
                pass
        finally:
            self._rendering_glass = False

    def _open_telegram(self) -> None:
        url = "https://t.me/slipuzz"
        try:
            os.startfile(url)  # noqa: S606
        except Exception:
            try:
                import webbrowser; webbrowser.open(url)
            except Exception as e:
                self._log(f"Не удалось открыть Telegram: {e}")

    # ------------------------------ navigation ------------------------------
    def _highlight_nav(self) -> None:
        pair = self._accent_pair()
        on_accent = self._on_accent_text()
        scheme = self._scheme()
        for name, btn in self._nav_buttons.items():
            active = (name == self._current_section)
            try:
                btn.configure(
                    fg_color=pair if active else "transparent",
                    text_color=on_accent if active else scheme.get("text", ("gray15", "gray85")),
                    image=self._nav_icon(name, active),
                    compound="left",
                )
            except Exception:
                pass

    def _nav_icon(self, name: str, active: bool):
        icon_name = self._nav_icons.get(name, "home")
        if active:
            color = self._on_accent_text()
            return make_ctk_image(icon_name, 20, color, color)
        scheme = self._scheme()
        dim = scheme.get("text", "#8E8E93")
        return make_ctk_image(icon_name, 20, "#8E8E93", "#98989D")

    def show_section(self, name: str) -> None:
        self._current_section = name
        for n, frame in self._sections.items():
            frame.grid_forget()
        frame = self._sections.get(name)
        if frame is not None:
            frame.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav()
        if name == "Фильтры и сеть":
            self._sync_filters()
        elif name == "Списки":
            self._load_all_lists(); self._refresh_ipset_seg()
        elif name == "Диагностика":
            self._refresh_diagnostics()

    # ==================================================================
    # UI CONSTRUCTION
    # ==================================================================

    def _section(self, name: str) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self.content, corner_radius=0, fg_color="transparent")
        self._sections[name] = frame
        return frame

    def _card(self, master, **kw) -> ctk.CTkFrame:
        card = GlassCard(master, self, corner_radius=self._radius(), **kw)
        self._cards.append(card)
        return card

    def _title(self, master, text: str, subtitle: Optional[str] = None) -> None:
        wrap = ctk.CTkFrame(master, fg_color="transparent")
        wrap.pack(fill="x", padx=24, pady=(20, 6))
        ctk.CTkLabel(wrap, text=text, font=ctk.CTkFont(size=22, weight="bold"), anchor="w").pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(wrap, text=subtitle, font=ctk.CTkFont(size=12),
                         text_color=("gray45", "gray60"), anchor="w").pack(anchor="w", pady=(2, 0))

    def _build_ui(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # full-window wallpaper background (not darkened), behind everything
        self._bg_label = ctk.CTkLabel(self, text="", image=None, fg_color="transparent")
        self._bg_label.place(x=0, y=0, relx=0, rely=0, relwidth=1, relheight=1)
        try:
            self._bg_label.lower()
        except Exception:
            pass
        self.bind("<Configure>", self._schedule_render_background, add="+")

        scheme = self._scheme()
        # compact narrow icon navigation rail (transparent so wallpaper shows)
        self.nav = ctk.CTkFrame(self, width=64, corner_radius=0, fg_color="transparent")
        self.nav.grid(row=0, column=0, sticky="nsew")
        self.nav.grid_propagate(False)
        self.nav.grid_rowconfigure(99, weight=1)
        self.nav.grid_columnconfigure(0, weight=1)

        logo = ctk.CTkLabel(self.nav, text="", image=make_ctk_image("home", 24, glass.GLASS_ACCENT, glass.GLASS_ACCENT))
        logo.grid(row=0, column=0, sticky="ew", pady=(14, 10))

        # icon-only navigation (compact gamer rail)
        sections = [
            ("Главная", "home"),
            ("Списки", "lists"),
            ("Диагностика", "diagnostics"),
            ("Настройки", "settings"),
        ]
        self._nav_icons["_logo"] = "home"
        for i, (name, icon_name) in enumerate(sections, start=1):
            btn = ctk.CTkButton(self.nav, text="", width=48, height=44, corner_radius=self._radius(),
                                fg_color="transparent", text_color=("gray15", "gray85"),
                                hover_color=("gray85", "gray22"),
                                command=lambda n=name: self.show_section(n))
            btn.grid(row=i, column=0, sticky="ew", padx=8, pady=3)
            self._nav_buttons[name] = btn
            self._nav_icons[name] = icon_name

        # Telegram link at the very bottom of the rail
        tg_btn = ctk.CTkButton(self.nav, text="", width=48, height=44, corner_radius=self._radius(),
                               fg_color="transparent", hover_color=("gray85", "gray22"),
                               image=make_ctk_image("telegram", 22, glass.GLASS_ACCENT, glass.GLASS_ACCENT),
                               command=self._open_telegram)
        tg_btn.grid(row=100, column=0, sticky="ew", padx=8, pady=10)
        self._tg_nav_button = tg_btn

        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self._sections: dict[str, ctk.CTkFrame] = {}
        self._build_home()
        self._build_filters()
        self._build_lists()
        self._build_diagnostics()
        self._build_settings()
        self.show_section("Главная")

        # after real layout, force a full redraw once widgets have sizes
        try:
            self.update_idletasks()
        except Exception:
            pass
        self.after(50, self._render_all_glass)

    # ==================================================================
    # SECTION: ГЛАВНАЯ
    # ==================================================================

    def _build_home(self) -> None:
        s = self._section("Главная")
        self._title(s, "Главная", "Подключение и выбор стратегии")

        # gamer layout: cards left + centered; right side stays open for the wallpaper art
        body = ctk.CTkFrame(s, fg_color="transparent")
        body.pack(side="left", fill="y", anchor="nw", padx=20, pady=8)
        body.configure(width=430); body.pack_propagate(False)

        # ---- ZAPRET ----
        card = self._card(body); card.pack(fill="x", pady=8)
        ctk.CTkLabel(card, text="ZAPRET", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=glass.GLASS_ACCENT, anchor="w").pack(anchor="w", padx=18, pady=(12, 0))
        row = ctk.CTkFrame(card, fg_color="transparent"); row.pack(fill="x", padx=18, pady=12)
        self.status_dot = ctk.CTkLabel(row, text="", width=44)
        self.status_dot.pack(side="left")
        info = ctk.CTkFrame(row, fg_color="transparent"); info.pack(side="left", fill="x", expand=True)
        self.status_label = ctk.CTkLabel(info, text="Отключено", font=ctk.CTkFont(size=18, weight="bold"), anchor="w")
        self.status_label.pack(anchor="w")
        self.status_sub = ctk.CTkLabel(info, text="winws.exe не запущен", font=ctk.CTkFont(size=11),
                                       text_color=("gray45", "gray60"), anchor="w")
        self.status_sub.pack(anchor="w")
        # keep ping label (legacy) but visible pills below
        self.ping_label = ctk.CTkLabel(info, text="", font=ctk.CTkFont(size=11),
                                       text_color=("gray45", "gray60"), anchor="w")
        self.ping_label.pack(anchor="w", pady=(2, 0))

        self.main_button = ctk.CTkButton(body, text="ВКЛЮЧИТЬ", height=52, corner_radius=self._radius(),
                                         font=ctk.CTkFont(size=17, weight="bold"), command=self._toggle_connect)
        self.main_button.pack(fill="x", pady=(8, 10))
        self._track(self.main_button, fg_color="pair", hover_color="pair", text_color="on_accent")
        self._track_round(self.main_button)

        scard = self._card(body); scard.pack(fill="x", pady=6)
        srow = ctk.CTkFrame(scard, fg_color="transparent"); srow.pack(fill="x", padx=14, pady=12)
        ctk.CTkLabel(srow, text="Стратегия", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.strategy_menu = ctk.CTkOptionMenu(srow, values=["—"], command=self._on_strategy_change, width=240, corner_radius=self._radius())
        self.strategy_menu.pack(side="right")
        self._track(self.strategy_menu, fg_color="pair", button_color="pair", button_hover_color="pair", text_color="on_accent")
        self._track_round(self.strategy_menu)

        btn_row = ctk.CTkFrame(body, fg_color="transparent"); btn_row.pack(fill="x", pady=6)
        btn_row.grid_columnconfigure((0, 1), weight=1)
        self.auto_button = ctk.CTkButton(btn_row, text="Автоподбор лучшей стратегии", height=42, corner_radius=self._radius(),
                                         font=ctk.CTkFont(size=13, weight="bold"), command=self._auto_select)
        self.auto_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._track(self.auto_button, fg_color="pair", hover_color="pair", text_color="on_accent")
        self._track_round(self.auto_button)
        self.restart_button = ctk.CTkButton(btn_row, text="Перезапустить", height=42, corner_radius=self._radius(),
                                            font=ctk.CTkFont(size=13), command=self._restart,
                                            fg_color=("gray80", "gray24"), text_color=("gray15", "gray85"), hover_color=("gray72", "gray30"))
        self.restart_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self._track_round(self.restart_button)

        self.auto_progress = ctk.CTkProgressBar(body, height=8, corner_radius=4); self.auto_progress.pack(fill="x", pady=(8, 0))
        self.auto_progress.set(0); self._track(self.auto_progress, progress_color="pair")
        self.auto_status = ctk.CTkLabel(body, text="", font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"), anchor="w")
        self.auto_status.pack(fill="x", pady=(4, 0))

        # ---- TG WS PROXY ----
        tcard = self._card(body); tcard.pack(fill="x", pady=(10, 8))
        trow = ctk.CTkFrame(tcard, fg_color="transparent"); trow.pack(fill="x", padx=14, pady=12)
        tinfo = ctk.CTkFrame(trow, fg_color="transparent"); tinfo.pack(side="left", fill="x", expand=True)
        port = int(self.config.get("tg_proxy_port", 1080))
        ctk.CTkLabel(tinfo, text="TG WS PROXY", font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w")
        self.tg_status_label = ctk.CTkLabel(tinfo, text=f"127.0.0.1:{port} · выключен", font=ctk.CTkFont(size=11),
                                            text_color=("gray45", "gray60"), anchor="w")
        self.tg_status_label.pack(anchor="w")
        # switch: tg-ws-proxy
        self.tg_switch = ctk.CTkSwitch(trow, text="tg-ws-proxy", width=46, command=self._toggle_tg_proxy)
        self.tg_switch.pack(side="right", padx=(0, 6))
        self._track(self.tg_switch, progress_color="pair", button_color="pair", button_hover_color="pair")
        if self.tg_proxy.is_running:
            self.tg_switch.select()
        # tg-ws-proxy switch wired
        self.tg_button = self.tg_switch
        # one-click connect — enough room so no letters are cut off
        self.tg_connect_btn = ctk.CTkButton(tcard, text="Подключить Telegram в 1 клик", height=40, corner_radius=self._radius(),
                                            command=self._connect_telegram, font=ctk.CTkFont(size=12, weight="bold"))
        self.tg_connect_btn.pack(fill="x", padx=14, pady=(0, 12))
        self._track(self.tg_connect_btn, fg_color="pair", hover_color="pair", text_color="on_accent")
        self._track_round(self.tg_connect_btn)

        # ---- gamer quick toggles: Game Filter (UDP) + IPSet Filter ----
        gcard = self._card(body); gcard.pack(fill="x", pady=6)
        grow = ctk.CTkFrame(gcard, fg_color="transparent"); grow.pack(fill="x", padx=14, pady=12)
        grow.grid_columnconfigure((0, 1), weight=1)
        gf = ctk.CTkFrame(grow, fg_color="transparent"); gf.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(gf, text="Игровой фильтр (UDP)", font=ctk.CTkFont(size=12, weight="bold"), anchor="w").pack(anchor="w")
        self.game_switch = ctk.CTkSwitch(gf, text="", width=46, command=self._on_game_toggle)
        self.game_switch.pack(anchor="w", pady=(4, 0))
        self._track(self.game_switch, progress_color="pair", button_color="pair", button_hover_color="pair")
        try:
            if self.core.game_filter().enabled:
                self.game_switch.select()
        except Exception:
            pass
        ipf = ctk.CTkFrame(grow, fg_color="transparent"); ipf.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        ctk.CTkLabel(ipf, text="Фильтр IPSet", font=ctk.CTkFont(size=12, weight="bold"), anchor="w").pack(anchor="w")
        self.ipset_switch = ctk.CTkSwitch(ipf, text="", width=46, command=self._on_ipset_toggle)
        self.ipset_switch.pack(anchor="w", pady=(4, 0))
        self._track(self.ipset_switch, progress_color="pair", button_color="pair", button_hover_color="pair")
        try:
            if self.core.ipset_mode() != "none":
                self.ipset_switch.select()
        except Exception:
            pass

        # ---- 3 even live-ping pills ----
        ping_row = ctk.CTkFrame(body, fg_color="transparent"); ping_row.pack(fill="x", pady=(8, 8))
        ping_row.grid_columnconfigure((0, 1, 2), weight=1, uniform="ping")
        self.ping_pills = {}
        for i, name in enumerate(PING_TARGETS.keys()):
            pill = ctk.CTkLabel(ping_row, text=f"{name} —", font=ctk.CTkFont(size=11, weight="bold"),
                                anchor="center", corner_radius=self._radius(),
                                fg_color=("gray92", "gray16"), height=34)
            pill.grid(row=0, column=i, sticky="ew", padx=3)
            self.ping_pills[name] = pill

    # ==================================================================
    # SECTION: ФИЛЬТРЫ И СЕТЬ
    # ==================================================================

    def _build_filters(self) -> None:
        s = self._section("Фильтры и сеть")
        self._title(s, "Фильтры и сеть", "Game Filter, IPSet Filter и сетевые действия")

        gcard = self._card(s); gcard.pack(fill="x", padx=24, pady=8)
        grow = ctk.CTkFrame(gcard, fg_color="transparent"); grow.pack(fill="x", padx=16, pady=14)
        ginfo = ctk.CTkFrame(grow, fg_color="transparent"); ginfo.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(ginfo, text="Game Filter", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(anchor="w")
        ctk.CTkLabel(ginfo, text="Расширенный перехват игрового трафика (TCP+UDP 1024-65535)",
                     font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"), anchor="w").pack(anchor="w")
        self.game_switch_filters = ctk.CTkSwitch(grow, text="", width=46, command=self._on_game_toggle_filters)
        self.game_switch_filters.pack(side="right")
        self._track(self.game_switch_filters, progress_color="pair", button_color="pair", button_hover_color="pair")

        # ---- QUIC reset (UDP 443) ----
        qcard = self._card(s); qcard.pack(fill="x", padx=24, pady=8)
        qrow = ctk.CTkFrame(qcard, fg_color="transparent"); qrow.pack(fill="x", padx=16, pady=14)
        qinfo = ctk.CTkFrame(qrow, fg_color="transparent"); qinfo.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(qinfo, text="Сброс QUIC (UDP 443)", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(anchor="w")
        ctk.CTkLabel(qinfo, text="для мгновенной загрузки YouTube и превью (добавляет правило фильтрации UDP 443)",
                     font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"), anchor="w").pack(anchor="w")
        self.quic_switch = ctk.CTkSwitch(qrow, text="", width=46, command=self._on_quic_toggle)
        self.quic_switch.pack(side="right")
        if self.config.get("quic_reset", True):
            self.quic_switch.select()
        self._track(self.quic_switch, progress_color="pair", button_color="pair", button_hover_color="pair")

        icard = self._card(s); icard.pack(fill="x", padx=24, pady=8)
        irow = ctk.CTkFrame(icard, fg_color="transparent"); irow.pack(fill="x", padx=16, pady=14)
        iinfo = ctk.CTkFrame(irow, fg_color="transparent"); iinfo.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(iinfo, text="IPSet Filter", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(anchor="w")
        ctk.CTkLabel(iinfo, text="none — пусто · loaded — загружен · any — без фильтрации по IP",
                     font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"), anchor="w").pack(anchor="w")
        self.ipset_seg = ctk.CTkSegmentedButton(irow, values=IPSET_OPTIONS, command=self._on_ipset_change, width=200, corner_radius=self._radius())
        self.ipset_seg.pack(side="right")
        self._track(self.ipset_seg, selected_color="pair", selected_hover_color="pair", text_color="on_accent")
        self._track_round(self.ipset_seg)

        ncard = self._card(s); ncard.pack(fill="x", padx=24, pady=8)
        nrow = ctk.CTkFrame(ncard, fg_color="transparent"); nrow.pack(fill="x", padx=14, pady=14)
        nrow.grid_columnconfigure((0, 1), weight=1)
        dns_btn = ctk.CTkButton(nrow, text="Очистить DNS-кэш", height=40, corner_radius=self._radius(),
                                command=self._flush_dns, fg_color=("gray80", "gray24"), text_color=("gray15", "gray85"), hover_color=("gray72", "gray30"))
        dns_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        hosts_btn = ctk.CTkButton(nrow, text="Проверить обновления hosts", height=40, corner_radius=self._radius(),
                                  command=self._check_hosts, fg_color=("gray80", "gray24"), text_color=("gray15", "gray85"), hover_color=("gray72", "gray30"))
        hosts_btn.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self._track_round(dns_btn); self._track_round(hosts_btn)
        self.net_status = ctk.CTkLabel(s, text="", font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"), anchor="w")
        self.net_status.pack(fill="x", padx=24, pady=(8, 0))

    # ==================================================================
    # SECTION: СПИСКИ
    # ==================================================================

    def _build_lists(self) -> None:
        s = self._section("Списки")
        self._title(s, "Списки", "Редактирование пользовательских списков zapret")

        q = self._card(s); q.pack(fill="x", padx=24, pady=(4, 8))
        qrow = ctk.CTkFrame(q, fg_color="transparent"); qrow.pack(fill="x", padx=14, pady=12)
        self.quick_domain = ctk.CTkEntry(qrow, placeholder_text="Добавить домен (например, example.com)", height=38, corner_radius=self._radius())
        self.quick_domain.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.quick_domain.bind("<Return>", lambda e: self._quick_add())
        save_btn = ctk.CTkButton(qrow, text="Сохранить", width=110, height=38, corner_radius=self._radius(), command=self._quick_add)
        save_btn.pack(side="right")
        self._track(save_btn, fg_color="pair", hover_color="pair", text_color="on_accent")
        self._track_round(self.quick_domain); self._track_round(save_btn)

        # ---- quick presets (1-click, no duplicates / empty lines) ----
        pcard = self._card(s); pcard.pack(fill="x", padx=24, pady=(0, 8))
        prow = ctk.CTkFrame(pcard, fg_color="transparent"); prow.pack(fill="x", padx=14, pady=10)
        ctk.CTkLabel(prow, text="Готовые наборы:", font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(0, 8))
        for preset_name in LIST_PRESETS:
            pb = ctk.CTkButton(prow, text=preset_name, height=30, corner_radius=8, font=ctk.CTkFont(size=11),
                               command=lambda p=preset_name: self._apply_preset(p))
            pb.pack(side="left", padx=4); self._track(pb, fg_color="pair", hover_color="pair", text_color="on_accent"); self._track_round(pb)

        # ---- clean + sort + search toolbar ----
        tbar = ctk.CTkFrame(s, fg_color="transparent"); tbar.pack(fill="x", padx=24, pady=(0, 6))
        clean_btn = ctk.CTkButton(tbar, text="Очистить и отсортировать", height=32, corner_radius=8, font=ctk.CTkFont(size=12),
                                  command=self._clean_sort_current, fg_color=("gray80", "gray24"), text_color=("gray15", "gray85"), hover_color=("gray72", "gray30"))
        clean_btn.pack(side="left"); self._track_round(clean_btn)
        self.list_search = ctk.CTkEntry(tbar, placeholder_text="Поиск по тексту списка…", height=32, corner_radius=8, width=240)
        self.list_search.pack(side="left", padx=(8, 0)); self._track_round(self.list_search)
        self.list_search.bind("<KeyRelease>", lambda e: self._apply_list_search())

        # ---- tabs ----
        self.tabs = ctk.CTkTabview(s, corner_radius=self._radius(),
                                   segmented_button_selected_color=self._accent_pair(),
                                   segmented_button_selected_hover_color=self._accent_pair(),
                                   command=self._on_tab_change)
        self.tabs.pack(fill="both", expand=True, padx=24, pady=(4, 16))
        self._track_round(self.tabs)
        for filename, label in LIST_TABS:
            self.tabs.add(label)
            page = self.tabs.tab(label); page.grid_columnconfigure(0, weight=1); page.grid_rowconfigure(0, weight=1)
            tb = ctk.CTkTextbox(page, corner_radius=self._radius(), font=ctk.CTkFont(family=MONO_FONT, size=12), wrap="none")
            tb.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
            self._list_widgets[label] = tb
            self._list_data[label] = ""
            tb.bind("<KeyRelease>", lambda e, l=label: self._on_list_edit(l))
            bar = ctk.CTkFrame(page, fg_color="transparent"); bar.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 6))
            ctk.CTkLabel(bar, text="lists\\" + filename, font=ctk.CTkFont(size=10), text_color=("gray45", "gray60"), anchor="w").pack(side="left")
            count = ctk.CTkLabel(bar, text="0 строк", font=ctk.CTkFont(size=10), text_color=("gray45", "gray60"))
            count.pack(side="left", padx=(10, 0))
            sb = ctk.CTkButton(bar, text="Сохранить", width=110, height=28, corner_radius=8, command=lambda l=label, f=filename: self._save_list(l, f))
            sb.pack(side="right"); self._track(sb, fg_color="pair", hover_color="pair", text_color="on_accent")
            self._list_counts[label] = count
            self._list_files[label] = filename

    def _list_path(self, filename: str) -> Path:
        return self.core.lists / filename

    def _load_all_lists(self) -> None:
        self.core.ensure_user_lists()
        for label, tb in self._list_widgets.items():
            filename = self._list_files.get(label, label)
            try:
                text = self._list_path(filename).read_text(encoding="utf-8", errors="replace")
            except Exception:
                text = ""
            self._list_data[label] = text
            self._render_list(label)
            self._update_count(label)

    def _current_list_label(self) -> str:
        try:
            return self.tabs.get()
        except Exception:
            return LIST_TABS[0][1]

    def _quick_add(self) -> None:
        domain = self.quick_domain.get().strip()
        if not domain:
            return
        label = self._current_list_label()
        filename = self._list_files.get(label, label)
        self._add_domains(label, [domain])
        self.quick_domain.delete(0, "end")
        self._save_list(label, filename)
        if filename == "ipset-all.txt":
            self._refresh_ipset_seg()

    def _add_domains(self, label: str, domains: list[str]) -> int:
        """Add domains (column-paste supported) without duplicates or empty lines."""
        current = self._list_data.get(label, "")
        existing_lines = current.split("\n")
        existing_keys = {l.strip().lower() for l in existing_lines if l.strip() and not l.strip().startswith("#")}
        added = 0
        for raw in domains:
            for piece in str(raw).replace("\r", "\n").split("\n"):
                d = _clean_domain(piece)
                if not d:
                    continue
                if d.lower() in existing_keys:
                    continue
                existing_keys.add(d.lower())
                # append
                existing_lines.append(d)
                added += 1
        if added:
            new_text = "\n".join(existing_lines)
            # strip leading blanks
            self._list_data[label] = new_text.strip("\n") + "\n"
            self._render_list(label)
            self._update_count(label)
        return added

    def _apply_preset(self, preset_name: str) -> None:
        label = self._current_list_label()
        filename = self._list_files.get(label, label)
        items = LIST_PRESETS.get(preset_name, [])
        added = self._add_domains(label, items)
        self._log(f"Пресет «{preset_name}»: добавлено {added}")
        self._save_list(label, filename)
        if filename == "ipset-all.txt":
            self._refresh_ipset_seg()

    def _clean_sort_current(self) -> None:
        label = self._current_list_label()
        filename = self._list_files.get(label, label)
        current = self._current_full_text(label)
        cleaned = core.clean_sort_domains(current)
        self._list_data[label] = cleaned
        self._render_list(label)
        self._update_count(label)
        self._save_list(label, filename)
        if filename == "ipset-all.txt":
            self._refresh_ipset_seg()
        self._log("Список очищен и отсортирован")

    def _on_list_edit(self, label: str) -> None:
        tb = self._list_widgets.get(label)
        if tb is None:
            return
        # if not currently filtered, treat editor content as source of truth
        if not self._current_search_query():
            self._list_data[label] = tb.get("1.0", "end-1c")
        self._update_count(label)

    def _current_search_query(self) -> str:
        try:
            return self.list_search.get().strip().lower()
        except Exception:
            return ""

    def _current_full_text(self, label: str) -> str:
        # prefer live editor content when not filtered
        tb = self._list_widgets.get(label)
        q = self._current_search_query()
        if tb is not None and not q:
            return tb.get("1.0", "end-1c")
        return self._list_data.get(label, "")

    def _render_list(self, label: str) -> None:
        tb = self._list_widgets.get(label)
        if tb is None:
            return
        text = self._list_data.get(label, "")
        q = self._current_search_query()
        if q:
            shown = "\n".join(ln for ln in text.split("\n") if q in ln.lower())
        else:
            shown = text
        tb.delete("1.0", "end"); tb.insert("1.0", shown)

    def _apply_list_search(self) -> None:
        # sync current editing before filtering
        for label in list(self._list_widgets.keys()):
            if not self._current_search_query():
                tb = self._list_widgets.get(label)
                if tb is not None and label == self._current_list_label():
                    self._list_data[label] = tb.get("1.0", "end-1c")
        self._render_list(self._current_list_label())

    def _on_tab_change(self, *_args) -> None:
        self._apply_list_search()
        self._update_count(self._current_list_label())

    def _update_count(self, label: str) -> None:
        text = self._list_data.get(label, "")
        # use live content if not filtered
        tb = self._list_widgets.get(label)
        if tb is not None and not self._current_search_query() and label == self._current_list_label():
            try:
                text = tb.get("1.0", "end-1c")
            except Exception:
                pass
        lines = [l for l in text.split("\n") if l.strip() and not l.strip().startswith("#")]
        widget = self._list_counts.get(label)
        if widget is not None:
            try:
                widget.configure(text=f"{len(lines)} строк" + (f" · {len(text.splitlines())} всего" if len(text.splitlines()) != len(lines) else ""))
            except Exception:
                pass

    def _save_list(self, label: str, filename: str) -> None:
        tb = self._list_widgets.get(label)
        if tb is None:
            return
        # full (unfiltered) text is source of truth; sync from editor if not searching
        if self._current_search_query():
            text = self._list_data.get(label, "")
        else:
            text = tb.get("1.0", "end-1c")
            self._list_data[label] = text
        path = self._list_path(filename)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            # UTF-8 without BOM, \n line endings
            normalized = text.replace("\r\n", "\n").replace("\r", "\n")
            out = normalized + ("\n" if normalized and not normalized.endswith("\n") else "")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(out)
            self._log("Список сохранён")
            self._flash_saved(label)
        except Exception as e:
            self._log(f"Ошибка сохранения lists\\{filename}: {e}")
        self._update_count(label)
        if filename == "ipset-all.txt":
            self._refresh_ipset_seg()

    def _flash_saved(self, label: str) -> None:
        widget = self._list_counts.get(label)
        if widget is None:
            return
        try:
            prev = widget.cget("text")
            widget.configure(text="Список сохранён")
            self.after(1400, lambda: (widget.configure(text=prev) if widget.winfo_exists() else None))
        except Exception:
            pass

    # ==================================================================
    # SECTION: ДИАГНОСТИКА
    # ==================================================================

    def _build_diagnostics(self) -> None:
        s = self._section("Диагностика")
        self._title(s, "Диагностика", "Состояние системы и служб")

        cards = ctk.CTkFrame(s, fg_color="transparent"); cards.pack(fill="x", padx=24, pady=4)
        cards.grid_columnconfigure((0, 1, 2), weight=1, uniform="diag")
        self.diag_cards = {}
        specs = [
            ("winws", "Процесс winws.exe", "не запущен"),
            ("windivert", "Служба WinDivert", "не установлена"),
            ("zapret", "Служба zapret", "не установлена"),
        ]
        for i, (key, title, sub) in enumerate(specs):
            card = self._card(cards); card.grid(row=0, column=i, sticky="ew", padx=4, pady=4)
            dot = ctk.CTkLabel(card, text="", font=ctk.CTkFont(size=20), text_color=("gray60", "gray45")); dot.pack(anchor="w", padx=12, pady=(12, 0))
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12, weight="bold"), anchor="w").pack(anchor="w", padx=12, pady=(2, 0))
            st = ctk.CTkLabel(card, text=sub, font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"), anchor="w"); st.pack(anchor="w", padx=12, pady=(2, 12))
            self.diag_cards[key] = {"dot": dot, "status": st}

        clean = ctk.CTkButton(s, text="Глобальная очистка служб", height=42, corner_radius=self._radius(),
                              font=ctk.CTkFont(size=13, weight="bold"), command=self._global_cleanup,
                              fg_color=("#FF3B30", "#FF453A"), hover_color=("#D70015", "#C0342E"), text_color="#FFFFFF")
        clean.pack(fill="x", padx=24, pady=(10, 8)); self._track_round(clean)
        ctk.CTkLabel(s, text="Остановить и удалить зависшие службы zapret и WinDivert",
                     font=ctk.CTkFont(size=11), text_color=("gray45", "gray60")).pack(padx=24, anchor="w")

        logbar = ctk.CTkFrame(s, fg_color="transparent"); logbar.pack(fill="x", padx=24, pady=(12, 4))
        self.log_toggle_btn = ctk.CTkButton(logbar, text="Логи в реальном времени", height=30, corner_radius=8,
                                            fg_color=("gray85", "gray22"), text_color=("gray15", "gray85"),
                                            hover_color=("gray78", "gray30"), command=self._toggle_log, anchor="w")
        self.log_toggle_btn.pack(side="left", fill="x", expand=True)
        clear_btn = ctk.CTkButton(logbar, text="Очистить", width=90, height=30, corner_radius=8,
                                  fg_color=("gray85", "gray22"), text_color=("gray15", "gray85"), hover_color=("gray78", "gray30"), command=self._clear_log)
        clear_btn.pack(side="right", padx=(8, 0))

        self.log_box = ctk.CTkTextbox(s, height=120, corner_radius=self._radius(), font=ctk.CTkFont(family="Consolas", size=11),
                                      fg_color=("gray96", "gray9"), wrap="none")
        self.log_box.pack(fill="both", expand=True, padx=24, pady=(0, 14)); self.log_box.configure(state="disabled")

    def _toggle_log(self) -> None:
        self._log_visible = not self._log_visible
        if self._log_visible:
            self.log_box.pack(fill="both", expand=True, padx=24, pady=(0, 14)); self.log_toggle_btn.configure(text="Логи в реальном времени")
        else:
            self.log_box.pack_forget(); self.log_toggle_btn.configure(text="Логи в реальном времени")

    def _clear_log(self) -> None:
        self.log_box.configure(state="normal"); self.log_box.delete("1.0", "end"); self.log_box.configure(state="disabled")

    # ==================================================================
    # SECTION: НАСТРОЙКИ
    # ==================================================================

    def _build_settings(self) -> None:
        s = self._section("Настройки")
        self._title(s, "Настройки", "Внешний вид и поведение")

        # ---- Liquid Glass card ----
        lgcard = self._card(s); lgcard.pack(fill="x", padx=24, pady=8)
        ctk.CTkLabel(lgcard, text="Liquid Glass", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(anchor="w", padx=16, pady=(12, 4))

        # «Стиль стекла: Светлое / Тёмное»
        krow = ctk.CTkFrame(lgcard, fg_color="transparent"); krow.pack(fill="x", padx=16, pady=(4, 8))
        ctk.CTkLabel(krow, text="Стиль стекла", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.glass_kind_seg = ctk.CTkSegmentedButton(krow, values=["Светлое", "Тёмное"], command=self._on_glass_kind,
                                                     width=200, corner_radius=self._radius())
        self.glass_kind_seg.set("Тёмное" if self.config.get("glass_kind") == "dark" else "Светлое")
        self.glass_kind_seg.pack(side="right")
        self._track(self.glass_kind_seg, selected_color="pair", selected_hover_color="pair", text_color="on_accent")

        # «Режим фона»
        mrow = ctk.CTkFrame(lgcard, fg_color="transparent"); mrow.pack(fill="x", padx=16, pady=(4, 8))
        ctk.CTkLabel(mrow, text="Режим фона", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.background_mode_seg = ctk.CTkSegmentedButton(
            mrow, values=["Acrylic + Персонаж", "Чистый Acrylic", "Сплошной"], command=self._on_background_mode,
            width=300, corner_radius=self._radius())
        self.background_mode_seg.set(self.config.get("background_mode", "Acrylic + Персонаж"))
        self.background_mode_seg.pack(side="right")
        self._track(self.background_mode_seg, selected_color="pair", selected_hover_color="pair", text_color="on_accent")

        # «Тема Acrylic»
        atrow = ctk.CTkFrame(lgcard, fg_color="transparent"); atrow.pack(fill="x", padx=16, pady=(4, 8))
        ctk.CTkLabel(atrow, text="Тема Acrylic", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.acrylic_theme_seg = ctk.CTkSegmentedButton(atrow, values=["Тёмная", "Светлая"], command=self._on_acrylic_theme,
                                                        width=200, corner_radius=self._radius())
        self.acrylic_theme_seg.set(self.config.get("acrylic_theme", "Тёмная"))
        self.acrylic_theme_seg.pack(side="right")
        self._track(self.acrylic_theme_seg, selected_color="pair", selected_hover_color="pair", text_color="on_accent")

        # «Прозрачность Acrylic»
        aorow = ctk.CTkFrame(lgcard, fg_color="transparent"); aorow.pack(fill="x", padx=16, pady=(2, 4))
        ctk.CTkLabel(aorow, text="Прозрачность Acrylic", font=ctk.CTkFont(size=12)).pack(side="left")
        self.acrylic_op_val = ctk.CTkLabel(aorow, text=f"{int(float(self.config.get('acrylic_opacity',0.75))*100)}%", font=ctk.CTkFont(size=11))
        self.acrylic_op_val.pack(side="right")
        self.acrylic_opacity_slider = ctk.CTkSlider(lgcard, from_=0.0, to=1.0, number_of_steps=100, command=self._on_acrylic_opacity)
        self.acrylic_opacity_slider.set(float(self.config.get("acrylic_opacity", 0.75)))
        self.acrylic_opacity_slider.pack(fill="x", padx=16, pady=(0, 8))
        self._track(self.acrylic_opacity_slider, progress_color="pair", button_color="pair", button_hover_color="pair")

        # wallpaper buttons
        wrow = ctk.CTkFrame(lgcard, fg_color="transparent"); wrow.pack(fill="x", padx=16, pady=(0, 8))
        wrow.grid_columnconfigure((0, 1), weight=1)
        choose_btn = ctk.CTkButton(wrow, text="Выбрать своего персонажа (.png / .jpg)", height=34, corner_radius=self._radius(),
                                   command=self._choose_character, fg_color=("gray80", "gray24"),
                                   text_color=("gray15", "gray85"), hover_color=("gray72", "gray30"))
        choose_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        reset_btn = ctk.CTkButton(wrow, text="Сбросить на стандартного", height=34, corner_radius=self._radius(),
                                  command=self._reset_character, fg_color=("gray80", "gray24"),
                                  text_color=("gray15", "gray85"), hover_color=("gray72", "gray30"))
        reset_btn.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self._track_round(choose_btn); self._track_round(reset_btn)
        # «Убирать белый фон картинки»
        self.remove_light_bg_switch = ctk.CTkSwitch(lgcard, text="Убирать белый фон картинки",
                                                    command=self._on_remove_light_bg, corner_radius=self._radius())
        if bool(self.config.get("remove_light_bg", True)):
            self.remove_light_bg_switch.select()
        self.remove_light_bg_switch.pack(anchor="w", padx=16, pady=(2, 8))
        self._track(self.remove_light_bg_switch, progress_color="pair", button_color="pair", button_hover_color="pair")
        self.wallpaper_label = ctk.CTkLabel(lgcard, text=self._wallpaper_display(), font=ctk.CTkFont(size=11),
                                            text_color=("gray45", "gray60"), anchor="w")
        self.wallpaper_label.pack(fill="x", padx=16, pady=(0, 6))

        # «Прозрачность стекла»
        arow = ctk.CTkFrame(lgcard, fg_color="transparent"); arow.pack(fill="x", padx=16, pady=(2, 4))
        ctk.CTkLabel(arow, text="Прозрачность стекла", font=ctk.CTkFont(size=12)).pack(side="left")
        self.alpha_val_label = ctk.CTkLabel(arow, text=f"{int(float(self.config.get('glass_alpha',0.70))*100)}%", font=ctk.CTkFont(size=11))
        self.alpha_val_label.pack(side="right")
        self.alpha_slider = ctk.CTkSlider(lgcard, from_=0.30, to=1.0, number_of_steps=70, command=self._on_glass_alpha)
        self.alpha_slider.set(float(self.config.get("glass_alpha", 0.70)))
        self.alpha_slider.pack(fill="x", padx=16, pady=(0, 8))
        self._track(self.alpha_slider, progress_color="pair", button_color="pair", button_hover_color="pair")

        # «Размытие»
        brow = ctk.CTkFrame(lgcard, fg_color="transparent"); brow.pack(fill="x", padx=16, pady=(2, 4))
        ctk.CTkLabel(brow, text="Размытие", font=ctk.CTkFont(size=12)).pack(side="left")
        self.blur_val_label = ctk.CTkLabel(brow, text=str(int(self.config.get("glass_blur", 18))), font=ctk.CTkFont(size=11))
        self.blur_val_label.pack(side="right")
        self.blur_slider = ctk.CTkSlider(lgcard, from_=0, to=40, number_of_steps=40, command=self._on_glass_blur)
        self.blur_slider.set(int(self.config.get("glass_blur", 18)))
        self.blur_slider.pack(fill="x", padx=16, pady=(0, 12))
        self._track(self.blur_slider, progress_color="pair", button_color="pair", button_hover_color="pair")

        # ---- appearance card ----
        acard = self._card(s); acard.pack(fill="x", padx=24, pady=8)

        # preset
        prow = ctk.CTkFrame(acard, fg_color="transparent"); prow.pack(fill="x", padx=16, pady=(14, 8))
        ctk.CTkLabel(prow, text="Тема-пресет", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.preset_menu = ctk.CTkOptionMenu(prow, values=list(THEME_PRESETS.keys()), command=self._on_preset_change, width=180, corner_radius=self._radius())
        self.preset_menu.set(self.config.get("preset", "Apple Minimal")); self.preset_menu.pack(side="right")
        self._track(self.preset_menu, fg_color="pair", button_color="pair", button_hover_color="pair", text_color="on_accent")

        # theme
        trow = ctk.CTkFrame(acard, fg_color="transparent"); trow.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(trow, text="Тема", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.theme_seg = ctk.CTkSegmentedButton(trow, values=THEME_OPTIONS, command=self._on_theme_change, width=230, corner_radius=self._radius())
        self.theme_seg.set(MODE_TO_THEME.get(self.config.get("theme", "system"), "Системная")); self.theme_seg.pack(side="right")
        self._track(self.theme_seg, selected_color="pair", selected_hover_color="pair", text_color="on_accent")

        # accent (6)
        arow = ctk.CTkFrame(acard, fg_color="transparent"); arow.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(arow, text="Акцентный цвет", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.accent_frame = ctk.CTkFrame(arow, fg_color="transparent"); self.accent_frame.pack(side="right")
        for key, (light, dark) in ACCENTS.items():
            if key == "orange":
                continue
            b = ctk.CTkButton(self.accent_frame, text="", width=30, height=30, corner_radius=15,
                              fg_color=light, hover_color=dark, border_width=2, border_color=("gray80", "gray30"),
                              command=lambda k=key: self._on_accent_change(k))
            b.pack(side="left", padx=4); self._accent_buttons[key] = b
        self.accent_name_label = ctk.CTkLabel(arow, text="", font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"))
        self.accent_name_label.pack(side="right", padx=(8, 0))

        # radius
        rrow = ctk.CTkFrame(acard, fg_color="transparent"); rrow.pack(fill="x", padx=16, pady=(8, 14))
        ctk.CTkLabel(rrow, text="Скругление", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.radius_seg = ctk.CTkSegmentedButton(rrow, values=RADIUS_OPTIONS, command=self._on_radius_change, width=230, corner_radius=self._radius())
        self.radius_seg.set(self.config.get("corner_radius", "Средний")); self.radius_seg.pack(side="right")
        self._track(self.radius_seg, selected_color="pair", selected_hover_color="pair", text_color="on_accent")

        # ---- TG proxy card ----
        tcard = self._card(s); tcard.pack(fill="x", padx=24, pady=8)
        ctk.CTkLabel(tcard, text="Локальный TG-прокси", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(anchor="w", padx=16, pady=(12, 4))
        portrow = ctk.CTkFrame(tcard, fg_color="transparent"); portrow.pack(fill="x", padx=16, pady=(0, 6))
        ctk.CTkLabel(portrow, text="Порт", font=ctk.CTkFont(size=12)).pack(side="left")
        self.tg_port_entry = ctk.CTkEntry(portrow, width=100, height=30, corner_radius=8)
        self.tg_port_entry.insert(0, str(self.config.get("tg_proxy_port", 1080))); self.tg_port_entry.pack(side="left", padx=(8, 0))
        self.tg_port_entry.bind("<FocusOut>", lambda e: self._on_tg_port_change())
        self._track_round(self.tg_port_entry)
        self._tg_autostart_switch = self._make_switch(
            tcard, "Запускать TG-прокси автоматически вместе с Zapret",
            "Поднимать TG-прокси (tg-ws-proxy) 127.0.0.1 при старте лаунчера",
            bool(self.config.get("tg_proxy_autostart", False)), self._on_tg_autostart_toggle)

        # ---- Windows autostart (Task Scheduler, no runtime UAC) + auto-activate ----
        self.sw_app_autostart = self._make_switch(
            tcard, "Запускать Slipuzz Zapret вместе с Windows (свёрнутым в трей)",
            "Планировщик задач: /sc onlogon /rl highest, --minimized; без запроса UAC при старте",
            bool(self.config.get("app_autostart", False)), self._on_app_autostart_toggle)
        self.sw_auto_activate = self._make_switch(
            tcard, "Автоматически активировать выбранный профиль при запуске программы",
            "При старте сразу запускать последний активный профиль winws.exe",
            bool(self.config.get("auto_activate_profile", False)), self._on_auto_activate_toggle)

        # ---- core update card (v1.1.0) ----
        ucard = self._card(s); ucard.pack(fill="x", padx=24, pady=8)
        ctk.CTkLabel(ucard, text="Обновление Slipuzz Zapret", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(anchor="w", padx=16, pady=(12, 4))
        urow = ctk.CTkFrame(ucard, fg_color="transparent"); urow.pack(fill="x", padx=16, pady=(0, 8))
        self.core_version_label = ctk.CTkLabel(urow, text=f"Текущая версия: v{CORE_VERSION}", font=ctk.CTkFont(size=12), anchor="w")
        self.core_version_label.pack(side="left")
        self.check_update_btn = ctk.CTkButton(urow, text="Проверить обновления", width=180, height=34, corner_radius=self._radius(),
                                              command=self._check_self_update)
        self.check_update_btn.pack(side="right"); self._track(self.check_update_btn, fg_color="pair", hover_color="pair", text_color="on_accent")
        self.update_status = ctk.CTkLabel(ucard, text="", font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"), anchor="w", justify="left")
        self.update_status.pack(fill="x", padx=16, pady=(0, 8))
        # confirm-major button (hidden until needed)
        self.confirm_major_btn = ctk.CTkButton(ucard, text="Подтвердить крупное обновление", height=34, corner_radius=self._radius(),
                                               fg_color=("#FF3B30", "#FF453A"), hover_color=("#D70015", "#C0342E"), text_color="#FFFFFF",
                                               command=self._confirm_major_update)
        # not packed until needed

        # ---- behaviour card ----
        bcard = self._card(s); bcard.pack(fill="x", padx=24, pady=8)
        self.sw_autostart = self._make_switch(bcard, "Запускать вместе с Windows", "Установить/удалить службу Windows zapret (автозапуск при загрузке)",
                                              bool(self.config.get("autostart_windows", False)), self._on_autostart_toggle)
        self.sw_tray = self._make_switch(bcard, "Сворачивать в трей при закрытии", "Закрытие окна скрывает приложение в системный трей",
                                         bool(self.config.get("minimize_to_tray", True)), self._on_tray_toggle)
        self.sw_autoconnect = self._make_switch(bcard, "Автоподключение при запуске лаунчера", "Автоматически включать обход при старте",
                                                bool(self.config.get("auto_connect", False)), self._on_autoconnect_toggle)

        # footer
        foot = ctk.CTkFrame(s, fg_color="transparent"); foot.pack(fill="x", padx=24, pady=(4, 10))
        ctk.CTkLabel(foot, text=f"{APP_TITLE} · {APP_SUBTITLE} · zapret v{CORE_VERSION}", font=ctk.CTkFont(size=10),
                     text_color=("gray45", "gray60"), anchor="w").pack(anchor="w")

    def _make_switch(self, master, title: str, subtitle: str, initial: bool, command) -> ctk.CTkSwitch:
        row = ctk.CTkFrame(master, fg_color="transparent"); row.pack(fill="x", padx=16, pady=10)
        info = ctk.CTkFrame(row, fg_color="transparent"); info.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(info, text=title, font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w")
        ctk.CTkLabel(info, text=subtitle, font=ctk.CTkFont(size=11), text_color=("gray45", "gray60"), anchor="w").pack(anchor="w")
        sw = ctk.CTkSwitch(row, text="", width=46, command=command); sw.pack(side="right")
        if initial:
            sw.select()
        self._track(sw, progress_color="pair", button_color="pair", button_hover_color="pair")
        return sw

    def _update_accent_buttons(self) -> None:
        current = self.config.get("accent", "blue")
        for key, b in self._accent_buttons.items():
            try:
                b.configure(border_color=(self._accent_current() if key == current else ("gray80", "gray30")))
            except Exception:
                pass
        if hasattr(self, "accent_name_label"):
            self.accent_name_label.configure(text=ACCENT_LABELS.get(current, ""))

    # ==================================================================
    # SETTINGS callbacks
    # ==================================================================

    def _on_theme_change(self, label: str) -> None:
        self.config["theme"] = THEME_TO_MODE.get(label, "system")
        self._apply_style(); self._save_config()

    def _on_preset_change(self, name: str) -> None:
        self.config["preset"] = name
        self._apply_style(); self._save_config()

    # ---- Liquid Glass callbacks ----
    def _wallpaper_display(self) -> str:
        p = (self.config.get("wallpaper_path") or "").strip()
        if p:
            return "Обои: " + os.path.basename(p)
        d = getattr(self, "_default_wallpaper", None)
        return "Обои: " + (os.path.basename(d) if d else "wallpaper_default")

    def _refresh_glass_view(self) -> None:
        self._apply_style()
        self._render_all_glass()
        self._save_config()
        try:
            self.wallpaper_label.configure(text=self._wallpaper_display())
        except Exception:
            pass

    def _on_glass_kind(self, label: str) -> None:
        kind = "dark" if label == "Тёмное" else "light"
        self.config["glass_kind"] = kind
        self._glass.kind = kind
        self._refresh_glass_view()

    def _on_glass_alpha(self, value: float) -> None:
        a = max(0.0, min(1.0, float(value)))
        self.config["glass_alpha"] = round(a, 3)
        self._glass.alpha = a
        try:
            self.alpha_val_label.configure(text=f"{int(a*100)}%")
        except Exception:
            pass
        self._refresh_glass_view()

    def _on_glass_blur(self, value: float) -> None:
        b = max(0, int(round(float(value))))
        self.config["glass_blur"] = b
        self._glass.blur = b
        try:
            self.blur_val_label.configure(text=str(b))
        except Exception:
            pass
        self._refresh_glass_view()

    def _choose_wallpaper(self) -> None:
        try:
            from tkinter import filedialog
            path = filedialog.askopenfilename(
                title="Выбрать свои обои",
                filetypes=[("Изображения", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Все файлы", "*.*")])
        except Exception:
            path = ""
        if not path:
            return
        if self._glass.set_wallpaper(path):
            self.config["wallpaper_path"] = path
            self._refresh_glass_view()

    def _reset_wallpaper(self) -> None:
        self.config["wallpaper_path"] = ""
        self._glass.reset_wallpaper(getattr(self, "_default_wallpaper", None))
        self._refresh_glass_view()

    # ---- character + acrylic settings ----
    def _on_background_mode(self, mode: str) -> None:
        self.config["background_mode"] = mode
        self._save_config(); self._apply_acrylic(); self._apply_character()

    def _on_acrylic_theme(self, label: str) -> None:
        self.config["acrylic_theme"] = label
        self._save_config(); self._apply_acrylic()

    def _on_acrylic_opacity(self, value: float) -> None:
        v = max(0.0, min(1.0, float(value)))
        self.config["acrylic_opacity"] = round(v, 3)
        try:
            self.acrylic_op_val.configure(text=f"{int(v*100)}%")
        except Exception:
            pass
        self._save_config(); self._apply_acrylic()

    def _on_remove_light_bg(self) -> None:
        sw = getattr(self, "remove_light_bg_switch", None)
        self.config["remove_light_bg"] = bool(sw.get()) if sw is not None else True
        self._save_config(); self._apply_character()

    def _choose_character(self) -> None:
        try:
            from tkinter import filedialog
            path = filedialog.askopenfilename(
                title="Выбрать своего персонажа",
                filetypes=[("Изображения", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Все файлы", "*.*")])
        except Exception:
            path = ""
        if not path:
            return
        self.config["wallpaper_path"] = path
        self.config["character_path"] = path
        if self._glass.set_wallpaper(path):
            pass
        self._save_config(); self._apply_character(); self._render_all_glass()

    def _reset_character(self) -> None:
        self.config["wallpaper_path"] = ""
        self.config["character_path"] = ""
        self._glass.reset_wallpaper(getattr(self, "_default_wallpaper", None))
        self._save_config(); self._apply_character(); self._render_all_glass()

    def _on_accent_change(self, key: str) -> None:
        self.config["accent"] = key
        self._apply_style(); self._save_config()

    def _on_radius_change(self, label: str) -> None:
        self.config["corner_radius"] = label
        self._apply_style(); self._save_config()

    def _on_autostart_toggle(self) -> None:
        enabled = bool(self.sw_autostart.get())
        self.config["autostart_windows"] = enabled; self._save_config()
        self._set_autostart_async(enabled)

    def _on_tray_toggle(self) -> None:
        self.config["minimize_to_tray"] = bool(self.sw_tray.get()); self._save_config()

    def _on_autoconnect_toggle(self) -> None:
        self.config["auto_connect"] = bool(self.sw_autoconnect.get()); self._save_config()

    def _set_autostart_async(self, enabled: bool) -> None:
        def work():
            try:
                if enabled:
                    strategy = self._current_strategy_path()
                    if strategy is None:
                        self._log("Автозапуск: стратегия не выбрана"); return
                    ok = self.core.install_service(strategy)
                    self._log("Служба Windows zapret установлена" if ok else "Не удалось установить службу zapret")
                else:
                    self.core.remove_services(); self._log("Служба Windows zapret удалена")
                self.after(300, self._refresh_diagnostics)
            except Exception as e:
                self._log(f"Автозапуск: ошибка {e}")
        threading.Thread(target=work, daemon=True).start()

    # ==================================================================
    # TG PROXY (v1.1.0)
    # ==================================================================

    def _on_tg_port_change(self) -> None:
        try:
            port = int(self.tg_port_entry.get().strip())
            assert 1 <= port <= 65535
        except Exception:
            port = int(self.config.get("tg_proxy_port", 1080))
        self.config["tg_proxy_port"] = port
        self.tg_port_entry.delete(0, "end"); self.tg_port_entry.insert(0, str(port))
        self.tg_proxy.port = port
        self._save_config(); self._refresh_tg_status()

    def _on_tg_autostart_toggle(self) -> None:
        sw = self._tg_autostart_switch
        self.config["tg_proxy_autostart"] = bool(sw.get()); self._save_config()

    def _on_app_autostart_toggle(self) -> None:
        enabled = bool(self.sw_app_autostart.get())
        self.config["app_autostart"] = enabled; self._save_config()
        def work():
            ok = core.set_autostart_task(enabled, log=self._log)
            self._log("Автозапуск Slipuzz Zapret (свёрнутым в трей) " + ("включён" if enabled and ok else "выключен"))
        threading.Thread(target=work, daemon=True).start()

    def _on_auto_activate_toggle(self) -> None:
        self.config["auto_activate_profile"] = bool(self.sw_auto_activate.get()); self._save_config()

    def _toggle_tg_proxy(self) -> None:
        if self.tg_proxy.is_running:
            self._stop_tg_proxy_async()
        else:
            self._start_tg_proxy_async()

    def _start_tg_proxy_async(self) -> None:
        self._on_tg_port_change()
        port = int(self.config.get("tg_proxy_port", 1080))
        def work():
            ok = self.tg_proxy.start(port=port)
            self.after(0, self._refresh_tg_status)
            self._log(f"TG-прокси {'запущен' if ok else 'не запустился'} на 127.0.0.1:{port}")
        threading.Thread(target=work, daemon=True).start()

    def _stop_tg_proxy_async(self) -> None:
        def work():
            self.tg_proxy.stop(); self.after(0, self._refresh_tg_status)
        threading.Thread(target=work, daemon=True).start()

    def _refresh_tg_status(self) -> None:
        port = int(self.config.get("tg_proxy_port", 1080))
        running = self.tg_proxy.is_running
        try:
            self.tg_status_label.configure(text=f"127.0.0.1:{port} · " + ("включён" if running else "выключен"))
        except Exception:
            pass
        # sync tg-ws-proxy switch state
        try:
            if running:
                self.tg_switch.select()
            else:
                self.tg_switch.deselect()
        except Exception:
            pass

    def _connect_telegram(self) -> None:
        """Включить встроенный TG-прокси (tg-ws-proxy) и открыть Telegram с готовой ссылкой."""
        self._on_tg_port_change()  # подхватить актуальный порт из поля настроек
        port = int(self.config.get("tg_proxy_port", 1080))
        def work():
            try:
                # ensure proxy is running (tg-ws-proxy MTProto engine)
                if not self.tg_proxy.is_running:
                    ok = self.tg_proxy.start(port=port)
                    self.after(0, self._refresh_tg_status)
                    if not ok:
                        self._log("TG-прокси не запустился, подключение Telegram отменено")
                        return
                url = self.tg_proxy.telegram_link()
                os.startfile(url)  # noqa: S606
                self._log(f"Открыто {url}")
            except Exception as e:
                self._log(f"Не удалось открыть Telegram: {e}")
        threading.Thread(target=work, daemon=True).start()

    # ==================================================================
    # CORE UPDATE (v1.1.0)
    # ==================================================================

    def _check_core_update(self) -> None:
        self.update_status.configure(text="Проверка обновлений ядра…")
        self.check_update_btn.configure(state="disabled")

        def work():
            info = core.check_core_update(CORE_VERSION)
            self.after(0, lambda: self._apply_update_info(info))
        threading.Thread(target=work, daemon=True).start()

    def _check_self_update(self) -> None:
        """«Проверить обновления на GitHub» -> slipuzz/slipuzz-zapret + «Скачать и обновить автоматически»."""
        self.update_status.configure(text="Проверка обновлений Slipuzz Zapret…")
        self.check_update_btn.configure(state="disabled")

        def work():
            info = core.check_self_update(APP_VERSION)
            self.after(0, lambda: self._apply_self_update_info(info))
        threading.Thread(target=work, daemon=True).start()

    def _apply_self_update_info(self, info: dict) -> None:
        self.check_update_btn.configure(state="normal")
        self._pending_self_update = info
        if not info.get("ok"):
            self.update_status.configure(text=info.get("message", "Ошибка проверки")); return
        if info.get("update_available"):
            self.update_status.configure(text=info.get("message", "") + " · настройки и списки будут сохранены")
            self.check_update_btn.configure(text="Скачать и обновить автоматически", command=self._download_self_update)
        else:
            self.update_status.configure(text=info.get("message", ""))

    def _download_self_update(self) -> None:
        info = getattr(self, "_pending_self_update", {}) or {}
        url = info.get("download_url")
        if not url:
            self.update_status.configure(text="Нет ссылки на скачивание обновления."); return
        self.update_status.configure(text="Скачивание и установка обновления… (сохраняем настройки и списки)")
        self.check_update_btn.configure(state="disabled")

        def work():
            # preserve gui-config.json + lists/*-user.txt + profiles
            core.backup_user_data(self.core.root)
            core.sync_user_data_to_appdata(self.core.root)
            res = core.apply_self_update(self.core.root, url, log=self._log,
                                         current_version=APP_VERSION, latest_version=info.get("latest_version"))
            self.after(0, lambda: self._apply_self_update_result(res))
        threading.Thread(target=work, daemon=True).start()

    def _apply_self_update_result(self, res: dict) -> None:
        if res.get("ok"):
            self.update_status.configure(text=res.get("message", "Обновление установлено. Перезапуск…"))
            self._log("Настройки и пользовательские списки сохранены. Перезапуск на новой версии…")
            self.after(1500, self._restart_program)
        else:
            self.check_update_btn.configure(state="normal", text="Скачать и обновить автоматически")
            self.update_status.configure(text=res.get("message", "Ошибка обновления"))

    def _restart_program(self) -> None:
        try:
            self._save_config()
        except Exception:
            pass
        try:
            if hasattr(self, "_watchdog"):
                self._watchdog.stop()
        except Exception:
            pass
        try:
            self.tray.stop()
        except Exception:
            pass
        try:
            self.tg_proxy.stop()
        except Exception:
            pass
        # relaunch new exe (no window flash), then exit current process
        core.restart_program()
        try:
            self.destroy()
        except Exception:
            pass
        os._exit(0)

    def _apply_update_info(self, info: dict) -> None:
        self.check_update_btn.configure(state="normal")
        self._pending_update = info
        if not info.get("ok"):
            self.update_status.configure(text=info.get("message", "Ошибка проверки")); return
        msg = info.get("message", "")
        if info.get("update_available"):
            self.update_status.configure(text=msg + " · нажмите «Проверить обновления» ещё раз для скачивания…")
            # transform button into "download"
            self.check_update_btn.configure(text="Скачать и установить", command=self._download_core_update)
        else:
            self.update_status.configure(text=msg)
        # major warning
        if info.get("major_upgrade") and info.get("update_available"):
            self._show_major_warning(info)

    def _show_major_warning(self, info: dict) -> None:
        self.update_status.configure(
            text=("Крупное обновление (v%s). Ядро может переключиться на winws2.exe. "
                  "Пользовательские списки и настройки будут сохранены. "
                  "Нажмите «Подтвердить крупное обновление»." % (info.get("latest_version") or "")))
        try:
            self.confirm_major_btn.pack(fill="x", padx=16, pady=(0, 12))
        except Exception:
            pass

    def _confirm_major_update(self) -> None:
        info = getattr(self, "_pending_update", {}) or {}
        self._download_core_update(confirm_major=True)

    def _download_core_update(self, confirm_major: bool = False) -> None:
        info = getattr(self, "_pending_update", {}) or {}
        url = info.get("download_url")
        if not url:
            self.update_status.configure(text="Нет ссылки на скачивание обновления."); return
        self.update_status.configure(text="Скачивание и установка обновления ядра…")
        try:
            self.confirm_major_btn.pack_forget()
        except Exception:
            pass

        def work():
            res = core.apply_core_update(
                self.core.root, url, log=self._log,
                confirm_major=confirm_major,
                current_version=CORE_VERSION, latest_version=info.get("latest_version"),
            )
            self.after(0, lambda: self._apply_update_result(res, info, confirm_major))
        threading.Thread(target=work, daemon=True).start()

    def _apply_update_result(self, res: dict, info: dict, confirm_major: bool) -> None:
        if res.get("major") and not confirm_major and not res.get("ok"):
            self._show_major_warning(info); self.update_status.configure(text=res.get("message", "")); return
        if res.get("ok"):
            self.update_status.configure(text=res.get("message", "Обновление установлено"))
            self._log("Ядро обновлено. Перезапустите приложение для применения.")
            # refresh strategies
            self._populate_strategies()
        else:
            self.update_status.configure(text=res.get("message", "Ошибка обновления"))

    # ==================================================================
    # STRATEGY
    # ==================================================================

    def _populate_strategies(self) -> None:
        self._strategies = self.core.list_strategies()
        names = [self.core.strategy_display_name(p) for p in self._strategies] or ["—"]
        self.strategy_menu.configure(values=names)
        last = self.config.get("last_strategy", "")
        chosen = last if last in names else names[0]
        self.strategy_menu.set(chosen)

    def _on_strategy_change(self, name: str) -> None:
        self.config["last_strategy"] = name; self._save_config()

    def _current_strategy_path(self) -> Optional[Path]:
        name = self.strategy_menu.get()
        for p in self._strategies:
            if self.core.strategy_display_name(p) == name:
                return p
        return None

    # ==================================================================
    # CONNECT / DISCONNECT / RESTART
    # ==================================================================

    def _toggle_connect(self) -> None:
        if self._busy:
            return
        if self._running:
            self._disconnect_async()
        else:
            self._connect_async()

    def _tray_toggle(self) -> None:
        self.after(0, self._toggle_connect)

    def _connect_async(self) -> None:
        strategy = self._current_strategy_path()
        if strategy is None:
            self._log("Стратегия не найдена (нет general*.bat в корне zapret)"); return
        self._busy = True; self.main_button.configure(text="Подключение…", state="disabled")
        self._log(f"Запуск стратегии: {self.core.strategy_display_name(strategy)}")

        def work():
            ok = False
            try:
                ok = self.core.start(strategy)
            except Exception as e:
                self._log(f"Ошибка запуска: {e}")
            self.after(0, lambda: self._after_connect(ok))
        threading.Thread(target=work, daemon=True).start()

    def _after_connect(self, ok: bool) -> None:
        self._busy = False; self.main_button.configure(state="normal")
        if not ok:
            self._log("Не удалось запустить winws.exe")
        self.after(500, self._refresh_status_once)

    def _disconnect_async(self) -> None:
        self._busy = True; self.main_button.configure(text="Отключение…", state="disabled")
        self._log("Остановка winws.exe…")
        def work():
            try:
                self.core.stop()
            except Exception as e:
                self._log(f"Ошибка остановки: {e}")
            self.after(0, self._after_disconnect)
        threading.Thread(target=work, daemon=True).start()

    def _after_disconnect(self) -> None:
        self._busy = False; self.main_button.configure(state="normal"); self.after(400, self._refresh_status_once)

    def _restart(self) -> None:
        if self._busy:
            return
        strategy = self._current_strategy_path()
        if strategy is None:
            return
        self._busy = True; self._log(f"Перезапуск стратегии: {self.core.strategy_display_name(strategy)}")
        def work():
            try:
                self.core.restart(strategy)
            except Exception as e:
                self._log(f"Ошибка перезапуска: {e}")
            self.after(0, lambda: self._after_connect(True))
        threading.Thread(target=work, daemon=True).start()

    # ==================================================================
    # AUTO STRATEGY SELECTION
    # ==================================================================

    def _auto_select(self) -> None:
        if self._busy:
            return
        strategies = self._strategies
        if not strategies:
            self._log("Нет стратегий для автоподбора"); return
        self._busy = True
        self.auto_button.configure(state="disabled", text="Автоподбор…"); self.main_button.configure(state="disabled")
        self.auto_progress.set(0); self.auto_status.configure(text="Подготовка…")
        threading.Thread(target=self._auto_select_worker, args=(list(strategies),), daemon=True).start()

    def _auto_select_worker(self, strategies: list[Path]) -> None:
        chosen: Optional[Path] = None
        total = len(strategies)
        urls = list(core.TEST_HTTPS_URLS)
        working: list[tuple[Path, int, float]] = []   # (strategy, ok_count, avg_ms)
        try:
            self.core.stop()
            for idx, st in enumerate(strategies):
                name = self.core.strategy_display_name(st)
                self.after(0, lambda f=idx / total, n=name, i=idx: self._set_auto_progress(f, f"[{i+1}/{total}] Проверка «{n}»…"))
                try:
                    self.core.stop(); time.sleep(0.3)
                    if not self.core.start(st):
                        continue
                    time.sleep(1.6)
                    need = max(1, len(urls) // 2)
                    t0 = time.perf_counter()
                    ok = _test_https(urls, timeout=4.0)
                    dt = (time.perf_counter() - t0) * 1000.0 / max(1, len(urls))
                    self._log(f"Автоподбор «{name}»: доступно {ok}/{len(urls)} HTTPS, ~{round(dt)} ms")
                    if ok >= need:
                        working.append((st, ok, dt))
                except Exception as e:
                    self._log(f"Автоподбор «{name}»: ошибка {e}")
                finally:
                    self.core.stop()
        except Exception as e:
            self._log(f"Автоподбор: {e}")
        finally:
            self.core.stop()

        # pick fastest working: most reachable, then lowest latency
        if working:
            working.sort(key=lambda t: (-t[1], t[2]))
            chosen = working[0][0]

        def finish():
            self._busy = False
            self.auto_button.configure(state="normal", text="Автоподбор лучшей стратегии"); self.main_button.configure(state="normal")
            self.auto_progress.set(1 if chosen else 0)
            if chosen is not None:
                name = self.core.strategy_display_name(chosen)
                self.auto_status.configure(text=f"Выбрана стратегия «{name}»")
                self.strategy_menu.set(name); self._on_strategy_change(name)
                self._log(f"Автоподбор: выбрана стратегия «{name}»")
                self._busy = True
                def start_chosen():
                    try:
                        self.core.start(chosen)
                    except Exception as e:
                        self._log(f"Не удалось запустить «{name}»: {e}")
                    self.after(0, self._after_connect_final)
                threading.Thread(target=start_chosen, daemon=True).start()
            else:
                self.auto_status.configure(text="Рабочая стратегия не найдена"); self._log("Автоподбор: ни одна стратегия не прошла проверку HTTPS")
            self.after(500, self._refresh_status_once)
        self.after(0, finish)

    def _after_connect_final(self) -> None:
        self._busy = False; self.main_button.configure(state="normal"); self.after(400, self._refresh_status_once)

    def _set_auto_progress(self, frac: float, text: str) -> None:
        self.auto_progress.set(frac); self.auto_status.configure(text=text)

    # ==================================================================
    # FILTERS callbacks
    # ==================================================================

    def _on_quic_toggle(self) -> None:
        enabled = bool(self.quic_switch.get())
        self.config["quic_reset"] = enabled
        self.core.quic_reset = enabled
        self._save_config()
        self._log(f"Сброс QUIC (UDP 443): {'включён' if enabled else 'выключен'} (перезапустите обход)")

    def _on_game_toggle(self, *_args) -> None:
        self._set_game_enabled(bool(self.game_switch.get()))

    def _on_game_toggle_filters(self, *_args) -> None:
        sw = getattr(self, "game_switch_filters", None)
        self._set_game_enabled(bool(sw.get()) if sw is not None else not self.core.game_filter().enabled)

    def _set_game_enabled(self, enabled: bool) -> None:
        self.core.set_game_filter_enabled(enabled)
        self._refresh_game_switch()
        self._log(f"Game Filter: {'включён' if enabled else 'выключен'} (перезапустите обход)")

    def _on_ipset_change(self, mode: str) -> None:
        try:
            self.core.set_ipset_mode(mode); self._log(f"IPSet Filter: {mode}")
        except Exception as e:
            self._log(f"IPSet Filter: ошибка {e}")
        self._refresh_ipset_seg()

    def _on_ipset_toggle(self) -> None:
        """Геймерский тумблер «Фильтр IPSet»: включить (loaded) / выключить (none)."""
        enabled = bool(self.ipset_switch.get())
        self._on_ipset_change("loaded" if enabled else "none")

    def _refresh_ipset_seg(self) -> None:
        try:
            mode = self.core.ipset_mode()
        except Exception:
            mode = "none"
        try:
            self.ipset_seg.set(mode)
        except Exception:
            pass
        try:
            if mode != "none":
                self.ipset_switch.select()
            else:
                self.ipset_switch.deselect()
        except Exception:
            pass

    def _refresh_game_switch(self) -> None:
        try:
            enabled = self.core.game_filter().enabled
        except Exception:
            enabled = False
        for sw in (getattr(self, "game_switch", None), getattr(self, "game_switch_filters", None)):
            try:
                if sw is None:
                    continue
                if enabled:
                    sw.select()
                else:
                    sw.deselect()
            except Exception:
                pass

    def _sync_filters(self) -> None:
        self._refresh_ipset_seg(); self._refresh_game_switch()

    def _flush_dns(self) -> None:
        self.net_status.configure(text="Очистка DNS-кэша…")
        def work():
            ok = self.core.flush_dns()
            self.after(0, lambda: self.net_status.configure(text="DNS-кэш очищен" if ok else "Не удалось очистить DNS-кэш"))
        threading.Thread(target=work, daemon=True).start()

    def _check_hosts(self) -> None:
        self.net_status.configure(text="Проверка hosts…")
        def work():
            res = self.core.check_hosts_update()
            def apply():
                if not res.get("ok"):
                    self.net_status.configure(text=res.get("message", "Ошибка проверки hosts")); self._log("hosts: " + res.get("message", ""))
                elif res.get("needs_update"):
                    self.net_status.configure(text="hosts требует обновления"); self._log("hosts: нужно обновление — открываю редактор")
                    core.open_hosts_editor(res.get("temp_file", ""), res.get("hosts_file", ""))
                else:
                    self.net_status.configure(text="hosts актуален"); self._log("hosts: файл актуален")
            self.after(0, apply)
        threading.Thread(target=work, daemon=True).start()

    # ==================================================================
    # GLOBAL CLEANUP
    # ==================================================================

    def _global_cleanup(self) -> None:
        self._log("Глобальная очистка служб…")
        def work():
            try:
                self.core.global_cleanup()
            except Exception as e:
                self._log(f"Очистка: ошибка {e}")
            self.after(300, self._refresh_diagnostics); self.after(400, self._refresh_status_once)
        threading.Thread(target=work, daemon=True).start()

    # ==================================================================
    # STATUS POLLING / DIAGNOSTICS
    # ==================================================================

    def _poll_status(self) -> None:
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        self._refresh_status_once(); self._refresh_tg_status()
        if hasattr(self, "_watchdog"):
            try:
                self._watchdog.tick()
            except Exception:
                pass
        self.after(2000, self._poll_status)

    def _refresh_status_once(self) -> None:
        threading.Thread(target=self._collect_status, daemon=True).start()

    def _collect_status(self) -> None:
        try:
            info = self.core.diagnostics()
        except Exception:
            info = {"winws_running": False, "windivert_state": None, "zapret_state": None}
        self.after(0, lambda: self._apply_status(info))

    def _apply_status(self, info: dict) -> None:
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        running = bool(info.get("winws_running"))
        self._running = running
        green = self._accent_current(); red = ("#FF3B30", "#FF453A")

        dot_color = green if running else "#6E6E73"
        try:
            self.status_dot.configure(image=make_ctk_icon("shield", 34, dot_color))
        except Exception:
            pass
        self.status_label.configure(text="Защита активна" if running else "Отключено")
        if running:
            strat = self.core.current_strategy or ""
            self.status_sub.configure(text="winws.exe работает" + (f" · {strat}" if strat else ""))
        else:
            self.status_sub.configure(text="winws.exe не запущен")
        if not self._busy:
            self.main_button.configure(text="ВЫКЛЮЧИТЬ" if running else "ВКЛЮЧИТЬ", state="normal")
        self._schedule_ping()

        if hasattr(self, "diag_cards"):
            self._set_card("winws", running, "работает" if running else "не запущен", green, red)
            wd = info.get("windivert_state"); self._set_card("windivert", wd == "RUNNING", (wd or "не установлена"), green, red)
            zp = info.get("zapret_state"); self._set_card("zapret", zp == "RUNNING", (zp or "не установлена"), green, red)

        if hasattr(self, "tray"):
            self.tray.set_running(running)

    def _set_card(self, key: str, ok: bool, status: str, green, red) -> None:
        card = self.diag_cards.get(key)
        if not card:
            return
        col = green if ok else "#6E6E73"
        try:
            card["dot"].configure(image=make_ctk_icon("check" if ok else "shield", 18, col if ok else "#6E6E73"))
        except Exception:
            pass
        card["status"].configure(text=status)

    def _refresh_diagnostics(self) -> None:
        self._refresh_status_once()

    def _watchdog_restart(self) -> None:
        """Watchdog: restart last active standalone profile."""
        try:
            strategy = self._current_strategy_path()
            if strategy is not None and self.core._proc is not None:
                self.core.start(strategy)
        except Exception as e:
            self._log(f"watchdog restart error: {e}")

    # ---- live latency test ----
    def _schedule_ping(self) -> None:
        if getattr(self, "_ping_busy", False):
            return
        self._ping_busy = True
        threading.Thread(target=self._measure_ping_async, daemon=True).start()

    def _measure_ping_async(self) -> None:
        results = {}
        for name, url in PING_TARGETS.items():
            t0 = time.perf_counter()
            ok = _test_https([url], timeout=3.0)
            dt = (time.perf_counter() - t0) * 1000.0
            results[name] = round(dt) if ok else None
        try:
            self.after(0, lambda: self._apply_ping(results))
        except Exception:
            pass
        self._ping_busy = False

    def _apply_ping(self, results: dict) -> None:
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        parts = []
        for name in PING_TARGETS:
            v = results.get(name)
            parts.append(f"{name} {v} ms" if v is not None else f"{name} —")
        if hasattr(self, "ping_label"):
            self.ping_label.configure(text="   ".join(parts))
        # three even pills
        pills = getattr(self, "ping_pills", None) or {}
        for name, pill in pills.items():
            try:
                v = results.get(name)
                pill.configure(text=f"{name} {v} ms" if v is not None else f"{name} —")
            except Exception:
                pass

    # ==================================================================
    # LOGGING
    # ==================================================================

    def _log(self, msg: str) -> None:
        with self._log_lock:
            self._log_queue.append(msg)

    def _log_from_any_thread(self, msg: str) -> None:
        self._log(msg)

    def _drain_logs(self) -> None:
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        with self._log_lock:
            pending = self._log_queue; self._log_queue = []
        if pending and hasattr(self, "log_box"):
            self.log_box.configure(state="normal")
            for msg in pending:
                self.log_box.insert("end", _format_log_line(msg) + "\n")
            try:
                content = self.log_box.get("1.0", "end-1c").splitlines()
                if len(content) > 2000:
                    self.log_box.delete("1.0", f"{len(content)-2000}.0")
            except Exception:
                pass
            self.log_box.see("end"); self.log_box.configure(state="disabled")
        self.after(150, self._drain_logs)

    # ==================================================================
    # TRAY + CLOSE
    # ==================================================================

    def _tray_open(self) -> None:
        self.after(0, self._show_window)

    def _show_window(self) -> None:
        self.deiconify(); self.lift(); self.focus_force()

    def _tray_exit(self) -> None:
        self.after(0, self._quit_app)

    def _on_close(self) -> None:
        if self.config.get("minimize_to_tray", True):
            self.withdraw()
        else:
            self._quit_app()

    def _quit_app(self) -> None:
        try:
            self.tray.stop()
        except Exception:
            pass
        try:
            self.tg_proxy.stop()
        except Exception:
            pass
        try:
            self._save_config()
        except Exception:
            pass
        self.destroy()


# ---------------------------------------------------------------------------
# Crash handling — never exit silently
# ---------------------------------------------------------------------------

def _appdata_dir() -> str:
    base = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA") or str(Path.home())
    d = Path(base) / "SlipuzzZapret"
    try:
        d.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return str(d)


def _format_traceback(exc_type, exc_value, exc_tb) -> str:
    import traceback
    try:
        return "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    except Exception:
        try:
            return f"{exc_type.__name__}: {exc_value}\n"
        except Exception:
            return "Unknown error\n"


def _write_crash_log(text: str) -> Optional[str]:
    try:
        log_path = Path(_appdata_dir()) / "crash.log"
        with open(log_path, "a", encoding="utf-8") as f:
            f.write("\n" + "=" * 70 + "\n")
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
            f.write(text + "\n")
        return str(log_path)
    except Exception:
        return None


def _message_box(text: str, title: str = "Slipuzz Zapret — критическая ошибка") -> None:
    try:
        ctypes.windll.user32.MessageBoxW(None, text, title, 0x10)  # MB_ICONERROR
    except Exception:
        pass


def _report_crash(exc_type, exc_value, exc_tb) -> None:
    try:
        tb = _format_traceback(exc_type, exc_value, exc_tb)
        log_path = _write_crash_log(tb)
        msg = f"Произошла критическая ошибка.\n\n{exc_type.__name__}: {exc_value}"
        if log_path:
            msg += f"\n\nПодробности записаны в:\n{log_path}"
        _message_box(msg)
    except Exception:
        pass


def _sys_excepthook(exc_type, exc_value, exc_tb) -> None:
    _report_crash(exc_type, exc_value, exc_tb)


def _install_crash_handler() -> None:
    try:
        sys.excepthook = _sys_excepthook
    except Exception:
        pass


def _tk_callback_error(self, exc_type, exc_value, exc_tb) -> None:
    """Route Tk callback exceptions to crash.log + MessageBox instead of silently dying."""
    _report_crash(exc_type, exc_value, exc_tb)


def main() -> None:
    _install_crash_handler()
    app = None
    try:
        app = SlipuzzZapretApp()
        # never silently die on a Tk callback error
        try:
            app.report_callback_exception = _tk_callback_error  # type: ignore[assignment]
        except Exception:
            pass
        app.mainloop()
    except Exception:
        exc_type, exc_value, exc_tb = sys.exc_info()
        _report_crash(exc_type, exc_value, exc_tb)
    finally:
        try:
            if app is not None:
                app.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    main()


def _remove_light_bg(img):
    """Make white / near-white pixels transparent (R>240,G>240,B>240 -> a=0)."""
    img = img.convert("RGBA")
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if r > 240 and g > 240 and b > 240:
                px[x, y] = (r, g, b, 0)
    return img


def _trim(img):
    """Crop transparent / empty margins around the figure."""
    try:
        bbox = img.getbbox()
        if bbox:
            return img.crop(bbox)
    except Exception:
        pass
    return img


def _clean_domain(line: str) -> str:
    """Strip http(s)://, www., paths after /, whitespace; return cleaned domain."""
    s = (line or "").strip()
    if not s or s.startswith("#"):
        return ""
    low = s.lower()
    for prefix in ("http://", "https://", "ftp://", "ws://", "wss://"):
        if low.startswith(prefix):
            s = s[len(prefix):]; low = s.lower()
    if low.startswith("www."):
        s = s[4:]
    for sep in ("/", "?", "#"):
        if sep in s:
            s = s.split(sep)[0]
    s = s.strip().strip(".").strip()
    s = "".join(s.split())
    return s
