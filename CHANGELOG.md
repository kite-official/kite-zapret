# Changelog

All notable changes to **Kite Zapret** are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versioning is [SemVer](https://semver.org/).

## [v1.0.0] — 2026-12-05

First public release.

### Added
- **Kite Zapret v1.0.0** modern lightweight Windows desktop launcher (GUI shell)
  over open-source **`bol-van/zapret`** (`winws.exe`, v1.10.3), PyInstaller
  **single `ZapretByKite.exe`**, `--onefile --noconsole --uac-admin`.
- **Pure OLED Black** interface + **Carbon Dark** + Apple Minimal, accent
  **`#0A84FF`**, corner-radius control, **no text emoji**, custom crisp
  **vector SVG icons** (`ui/icons.py`, `resvg`, 4x supersampling):
  shield, bolt, lists, settings, search, tray, check/connectivity, update.
- **No remote servers, no telemetry.** Local DPI-bypass only.
- **Главная / Home:** big **ВКЛЮЧИТЬ / ВЫКЛЮЧИТЬ**, status
  **Защита активна / Отключено**, active profile, **live latency** (YouTube /
  Cloudflare / Discord, ms), quick strategy picker, **restart**.
- **Автоподбор лучшей стратегии / Auto-pick best strategy:** background scan of
  all `general*.bat`, HTTPS reachability test, selects fastest working profile.
- **Сброс QUIC (UDP 443)** toggle for instant YouTube + thumbnails.
- **Faithful `service.bat` reproduction** in Python (`winws.exe` args, `%BIN%`,
  `%LISTS%`, `--wf-*`, `--filter-*`, `--dpi-desync-*`, `^`, `!`, `sni/host/altorder`,
  `GameFilter*`, `IPSet`, `tcp timestamps`, `sc.exe`, `WinDivert`, `hosts`, `ipset`,
  natural sort); `service.bat` not required and removed.
- **Списки доменов / Domain lists:** monospace `CTkTextbox`, live count, multi-line
  paste, URL auto-cleaning (`https://`,`www.`,`/path`), dedupe, sort, 1-click presets
  (**YouTube + `i.ytimg.com`/`yt3.ggpht.com`**, **Discord**, **Telegram**),
  **exclusions** (`.ru`,`.рф`,`.su`,`.by`, banks, Госуслуги, Яндекс, VK → direct);
  `list-general-user.txt`, `list-general.txt`, `list-exclude-user.txt`, `ipset-all.txt`,
  `ipset-exclude-user.txt`; **UTF-8 no BOM `\n`**; **Список сохранён**.
- **Диагностика / Diagnostics:** `winws.exe`, `WinDivert`, `zapret`,
  **Глобальная очистка служб**, collapsible **real-time logs**,
  **«Проверить доступность» / Check availability** (real HTTPS, cache-bypassing, per-service).
- **Built-in local TG-прокси / TG proxy:** asyncio **SOCKS5** `127.0.0.1:1080`,
  **no external deps / no external servers**; MTProto-over-WSS to
  `kwsN.web.telegram.org` + per-DC fallbacks; **TCP-фрагментация** fallback;
  **Telegram IPv6 → IPv4 WSS** (`149.154.*`,`91.108.*`,`95.161.*`,`185.76.151.*`,
  `2001:67c:4e8:`,`2001:b28:f23d:`,`2001:b28:f23f:`,`2a0a:f280:`; `ATYP 0x04`);
  `origin`, `Sec-WebSocket-Protocol: binary`, `family=AF_INET`, `open_timeout=8`;
  **one-click `tg://socks?server=127.0.0.1&port=1080`**; auto-start option;
  logs `[WSS -> kwsN]` vs `[TCP-frag]`.
- **System tray** (kite icon, green/gray): **Включить / Выключить / Сменить профиль /
  Открыть / Выход**; minimize-to-tray.
- **«Запускать вместе с Windows» / Start with Windows:** install/remove `zapret`
  Windows service (`sc.exe create ... start=auto`, `sc delete`).
- **Settings:** theme (Pure OLED Black `#000000`, Carbon Dark `#0E0E10`/`#111111`,
  Apple Minimal), `#0A84FF`, `gui-config.json`, version **v1.0.0**,
  **«Проверить обновления на GitHub»**.
- **Core update from GitHub:** `Flowseal/zapret-discord-youtube` latest release,
  preserve `*-user.txt` + `gui-config.json`, major `winws2.exe` warning + confirm.
- **Windows Explorer icons:** `desktop.ini`, folder icons (`bin`,`lists`,
  `launcher-src`,`utils`, root), icon-cache reset.
- **No console windows:** `CREATE_NO_WINDOW` + `STARTUPINFO(SW_HIDE)`.
- **Public transparent release:** `README.md` (RU+EN), **MIT `LICENSE`**,
  `SHA256SUMS.txt`, `.github/workflows/release-windows.yml` (PyInstaller on
  `windows-latest`, `GITHUB_TOKEN`, no secrets, checksum + GitHub Release),
  `build.ps1` (English, UTF-8 BOM).

### Fixed
- Pixelated app icon → 1024 render, 4x supersampling, LANCZOS, multi-size `.ico`.
- `sc.exe` localized/OEM output parsing; `ipset-all.txt` backup/restore data safety.
- `sc.exe` `STATE` parsing; `save_game_filter_settings` parity.
- `websockets` `idna` handling.
- **Telegram `WinError 1231` (IPv6):** no direct IPv6 socket; IPv6 Telegram → IPv4 WSS.
- **Telegram `WinError 121`:** WSS `origin`/UA/`family=AF_INET`/`open_timeout=8`,
  `kwsN-1` + per-DC reserve hosts, TCP-fragmentation fallback.

[v1.0.0]: https://github.com/Flowseal/zapret-discord-youtube
