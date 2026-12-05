# Kite Zapret — launcher-src

**Kite Zapret v2.0** (`Zapret By Kite · v2.0`). Modern, lightweight Windows
desktop launcher (GUI shell) for the local **zapret** build. Apple-minimalism /
Fluent UI, light/dark/system + theme presets, 6 accents, corner-radius control,
system tray, **built-in local SOCKS5 proxy for Telegram**, **core update from
GitHub**. Brand mark: minimalist air kite.

Built as **one standalone `ZapretByKite.exe`** (no Python needed at runtime).

> **Rebranded from `ZapretGUI` (v1)**. `service.bat` is **not required** by the
> Python app and is removed at build time. Final exe is `ZapretByKite.exe`
> (old `ZapretGUI.exe` removed). `service.bat` logic is reimplemented in `core.py`.

## Layout

```
launcher-src/
  app.py        — customtkinter UI (KiteZapretApp)
  core.py       — zapret backend + TgProxy (asyncio SOCKS5) + GitHub core update
  icons.py      — 4x-supersampled Pillow icons + kite branding + .ico
  tray.py       — pystray system-tray icon (green/gray) + context menu
  app.ico / app.png — generated kite app icon
  build.ps1     — PyInstaller build script
  requirements.txt / README.md
  build/ dist/ _pyinstaller_temp/   — build artifacts (inside launcher-src)
```

All source, resources and build artifacts live **inside `launcher-src\`**.
The final `ZapretByKite.exe` is copied to the zapret root (next to `general.bat`).

## Sections

- **Главная**: Подключено/Отключено + big button; strategy picker (all
  `general*.bat`, pretty names); **Автоподбор стратегии**; **Перезапустить**;
  **Локальный TG-прокси** toggle + **Подключить Telegram в 1 клик**.
- **Фильтры и сеть**: Game Filter; IPSet `none`/`loaded`/`any`;
  **Очистить DNS-кэш**; **Проверить обновления hosts**.
- **Списки**: `list-general-user.txt`, `list-exclude-user.txt`, `ipset-all.txt`,
  `ipset-exclude-user.txt`; **Добавить домен** + **Сохранить**; created if missing.
- **Диагностика**: `winws.exe`, `WinDivert`, `zapret`; **Глобальная очистка служб**;
  collapsible real-time logs.
- **Настройки**:
  - **Тема-пресет**: `Apple Minimal`, `OLED Black` (#000000 / #111111),
    `Midnight Blue`, `Graphite Slate`.
  - **Тема**: Светлая/Тёмная/Системная.
  - **Акцентный цвет** (6): Синий, Изумрудный, Фиолетовый, Коралловый, Янтарный, Бирюзовый.
  - **Скругление**: Острый 6px / Средний 12px / Мягкий 18px.
  - **TG-прокси**: port (default 1080), **Запускать TG-прокси автоматически вместе с Zapret**.
  - **Обновление ядра Zapret**: current `v1.10.3`, **Проверить обновления** →
    GitHub latest release, download+extract, **preserves `*-user.txt` +
    `gui-config.json`**, **major v2.x / `winws2.exe` warning + confirm**.
  - **Автозапуск с Windows**, **Сворачивать в трей при закрытии**,
    **Автоподключение при запуске лаунчера**.
  - saved to `gui-config.json`.
- **System tray**: kite icon, green/gray, **Включить/Выключить · Открыть · Выход**.

## Contrast

`accent_text_color()` returns **`#0B0F17`** (dark) for light/bright accents
(emerald/amber/teal/coral) and white for blue/violet; applied to accent button
text + icons in both themes.

## Local TG-прокси (v2.0)

`core.TgProxy`: asyncio **SOCKS5** (`RFC 1928`) on `127.0.0.1`, no-auth,
CONNECT (TCP) + UDP ASSOCIATE, no external deps, own event-loop thread.
**Подключить Telegram в 1 клик** → `os.startfile("tg://socks?server=127.0.0.1&port=1080")`.
Default port `1080`, configurable. Separate routing from the zapret `winws.exe`.

## No console windows

Every child process (`winws.exe`, `sc.exe`, `ipconfig`, `netsh`, `net.exe`,
`taskkill`, `tasklist`, `reg`, `notepad`, `explorer`, …) uses
`subprocess.CREATE_NO_WINDOW` + `STARTUPINFO(SW_HIDE)`, output piped + logged.

## Core update

`core.check_core_update()` → `https://api.github.com/repos/Flowseal/zapret-discord-youtube/releases/latest`.
`core.apply_core_update()` downloads `.zip`, extracts over root, **preserves**
`*-user.txt`, `gui-config.json`, `launcher-src`, exe, `.backup`. Major v2.x /
`winws2.exe` requires explicit confirmation.

## Faithful reproduction of zapret logic (from service.bat / general*.bat)

(winws arg parser, `%BIN%`/`%LISTS%`/`%GameFilter*%`, `^`, `sni`/`host`/`altorder`,
`!`, `\"`, natural sort; `load_game_filter`/`save_game_filter_settings`;
`ipset_switch`; `load_user_lists`; `tcp_enable`; `sc create zapret ... start=auto`;
`sc delete`; `WinDivert`/`WinDivert14`; `hosts_update`; `ipset_update`; …)
service.bat itself is **not** called and is removed.

## Build

Python 3.12 + `customtkinter`, `Pillow`, `pystray`, `PyInstaller`
(`pip install -r requirements.txt`).

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\launcher-src\build.ps1
```

```powershell
py -3.12 -m PyInstaller --onefile --noconsole --uac-admin --name ZapretByKite `
  --icon app.ico --add-data "app.ico;." --collect-all customtkinter `
  --collect-all pystray --collect-all darkdetect launcher-src\app.py
```

`--uac-admin` → `requireAdministrator`. Output `ZapretByKite.exe` in zapret root;
removes old `ZapretGUI.exe` and `service.bat`. Window 740×520.

## Settings (gui-config.json)

```json
{
  "theme": "system", "preset": "Apple Minimal", "accent": "blue",
  "corner_radius": "Средний", "last_strategy": "",
  "minimize_to_tray": true, "autostart_windows": false, "auto_connect": false,
  "tg_proxy_enabled": false, "tg_proxy_port": 1080, "tg_proxy_autostart": false
}
```
