# Kite Zapret · v1.0.0

**[Русский](#ru) · [English](#en)**

A modern, lightweight **local** Windows launcher (GUI) for **open-source DPI-bypass**.
Kite Zapret is a thin desktop shell over **[`bol-van/zapret`](https://github.com/bol-van/zapret)**
(`winws.exe`, v1.10.3 in `bin\`), in the same spirit as `Flowseal/zapret-discord-youtube`.
Pure OLED-black interface, no text emoji, custom vector SVG icons, system tray.

- **App version:** `v1.0.0`
- **Bundled core:** `zapret` / `winws.exe` `v1.10.3`
- **Final artifact:** `ZapretByKite.exe` (single self-contained `.exe`, UAC admin)

---

<a name="ru"></a>
## Русский

### Что это
**Kite Zapret** — это *локальный* менеджер пакетов/DPI-обхода с красивым графическим интерфейсом.
Это **тонкая оболочка** над open-source движком **`bol-van/zapret`** (`winws.exe`, WinDivert).
Само приложение **не содержит своего серверного кода** и **не подключается ни к каким удалённым
серверам Kite Zapret**: весь фильтр применяется локально через `winws.exe` + WinDivert на вашей машине.

### Принцип работы
1. Вы выбираете **стратегию** (любой `general*.bat` в корне; `general.bat`, `general (ALT)`, …).
2. Kite Zapret **на 100% повторяет логику `service.bat`** (`winws.exe`-аргументы, `%BIN%`, `%LISTS%`,
   `--wf-*`, `--filter-*`, `--dpi-desync-*`, `^`-продолжения, `!`, `sni/host/altorder`, `GameFilter*`,
   `IPSet`, `tcp timestamps`, `sc.exe` `zapret`, `WinDivert`, `hosts`, `ipset`) — в Python, **без вызова `service.bat`**.
3. `winws.exe` + `WinDivert` перехватывают выбранный трафик и применяют DPI-обход **локально**.
4. Пользовательские списки (`lists\*-user.txt`) и `gui-config.json` хранятся **на вашем диске**.
5. Никакой телеметрии, аналитики, отслеживания, рекламы. Сеть используется только для:
   проверки доступности HTTPS, опциональной проверки обновлений на GitHub, опционального обновления
   `hosts`/IPSet-списков и **встроенного локального SOCKS5-прокси для Telegram** (`127.0.0.1`, без внешних серверов).

### Возможности v1.0.0
- **Главная:** крупная кнопка **ВКЛЮЧИТЬ/ВЫКЛЮЧИТЬ**, статус **Защита активна / Отключено**,
  активный профиль, **живой тест задержки** (пинг YouTube / Cloudflare / Discord, мс),
  **«Автоподбор лучшей стратегии»** (в фоне перебирает профили, проверяет HTTPS, выбирает самый быстрый рабочий).
- **Сброс QUIC (UDP 443)** для мгновенной загрузки YouTube и превью.
- **Встроенный локальный TG-прокси** (SOCKS5 `127.0.0.1:1080`, asyncio, **без внешних зависимостей**;
  MTProto-over-WSS мост к `kwsN.web.telegram.org` + **TCP-фрагментация**; **IPv6 Telegram → IPv4 WSS**;
  «Подключить Telegram в 1 клик» `tg://socks?...`; **без внешних прокси-серверов**).
- **Списки доменов:** быстрый редактор (моноширинный шрифт), автоочистка ссылок (`https://`, `www.`, `/путь`),
  дедупликация, сортировка, пресеты 1-клик (**YouTube с превью `i.ytimg.com`/`yt3.ggpht.com`**, **Discord**, **Telegram**),
  **исключения** (`.ru`, `.рф`, `.su`, `.by`, банки, Госуслуги, Яндекс, VK — напрямую). UTF-8 без BOM.
- **Диагностика:** `winws.exe`, `WinDivert`, `zapret`, **Глобальная очистка служб**, логи в реальном времени,
  **«Проверить доступность»** (реальный HTTPS с обходом кэша, статус по сервису).
- **Системный трей** (значок-воздушный змей, зелёный/серый), меню
  **Включить / Выключить / Сменить профиль / Открыть / Выход**; **«Запускать вместе с Windows»**
  (служба `zapret`, `sc.exe start=auto`); сворачивание в трей.
- **Настройки:** темы **Pure OLED Black `#000000`** / **Carbon Dark** / Apple Minimal, акцент **`#0A84FF`**,
  скругление, версия **v1.0.0**, **«Проверить обновления на GitHub»**, `gui-config.json`.
- **Никаких текстовых эмодзи**; единые чёткие **векторные SVG-иконки** (`ui/icons.py`, `resvg`, 4x supersampling).

### Сборка
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\launcher-src\build.ps1
```
→ `dist`/`launcher-src\dist\ZapretByKite.exe`, копируется в корень. Требуется Python 3.12 + зависимости
(`pip install -r launcher-src\requirements.txt`).

### Проверка контрольных сумм (доверие/прозрачность)
Релиз содержит **`SHA256SUMS.txt`**. Сверьте `ZapretByKite.exe`:
```powershell
Get-FileHash .\ZapretByKite.exe -Algorithm SHA256
# сравните со строкой из SHA256SUMS.txt
```
```bash
sha256sum -c SHA256SUMS.txt
```
Исходный код открыт; сборка выполняется **прозрачно в GitHub Actions**
(`.github/workflows/release-windows.yml`, `GITHUB_TOKEN`, без секретов) — можно проверить, что `.exe`
собран из этого репозитория. Приложение **не обращается к удалённым серверам Kite Zapret**, **без телеметрии**.

### Лицензия
**MIT** (см. `LICENSE`). Движок `zapret`/`winws.exe` — `bol-van/zapret`. Изменения — `CHANGELOG.md`.

---

<a name="en"></a>
## English

### What it is
**Kite Zapret** is a *local* DPI-bypass package manager with a modern GUI for Windows.
It is a **thin shell** over open-source **`bol-van/zapret`** (`winws.exe`, WinDivert; v1.10.3 in `bin\`),
in the spirit of `Flowseal/zapret-discord-youtube`. Kite Zapret ships **no proprietary server component** and
**connects to no Kite Zapret remote servers**: filtering happens **locally** via `winws.exe` + WinDivert.

### How it works
1. Pick a **strategy** (any `general*.bat` in the root; `general.bat`, `general (ALT)`, …).
2. Kite Zapret **faithfully reproduces `service.bat`** (`winws.exe` args, `%BIN%`, `%LISTS%`, `--wf-*`,
   `--filter-*`, `--dpi-desync-*`, `^`, `!`, `sni/host/altorder`, `GameFilter*`, `IPSet`, `tcp timestamps`,
   `sc.exe` `zapret`, `WinDivert`, `hosts`, `ipset`) — in Python, **without invoking `service.bat`**.
3. `winws.exe` + `WinDivert` intercept selected traffic and apply DPI-bypass **locally**.
4. User lists (`lists\*-user.txt`) and `gui-config.json` live **on your disk**.
5. **No telemetry, no analytics, no tracking, no ads.** Network is used only for: HTTPS reachability tests,
   optional GitHub update check, optional `hosts`/IPSet updates, and a **built-in local SOCKS5 proxy for
   Telegram** (`127.0.0.1`, no external servers).

### Features v1.0.0
- **Home:** big **ENABLE/DISABLE**, **Protection active / Disabled**, active profile, **live latency**
  (YouTube/Cloudflare/Discord ms), **“Auto-pick best strategy”** (background scan + fastest working).
- **QUIC reset (UDP 443)** for instant YouTube + thumbnails.
- **Built-in local TG proxy** (SOCKS5 `127.0.0.1:1080`, asyncio, **no external deps**; MTProto-over-WSS to
  `kwsN.web.telegram.org` + **TCP fragmentation**; **IPv6 Telegram → IPv4 WSS**; one-click `tg://socks?...`;
  **no external proxy servers**).
- **Domain lists:** fast monospace editor, URL auto-cleaning (`https://`, `www.`, `/path`), dedupe, sort,
  1-click presets (**YouTube + thumbnails `i.ytimg.com`/`yt3.ggpht.com`**, **Discord**, **Telegram**),
  **exclusions** (`.ru`, `.рф`, `.su`, `.by`, banks, Gosuslugi, Yandex, VK — always direct). UTF-8 no BOM.
- **Diagnostics:** `winws.exe`, `WinDivert`, `zapret`, **global service cleanup**, real-time logs,
  **“Check availability”** (real HTTPS, cache-bypassing, per-service status).
- **System tray** (kite icon, green/gray): **Enable / Disable / Change profile / Open / Exit**;
  **“Start with Windows”** (`zapret` service, `sc.exe start=auto`); minimize-to-tray.
- **Settings:** **Pure OLED Black `#000000`** / **Carbon Dark** / Apple Minimal, accent **`#0A84FF`**,
  corner radius, version **v1.0.0**, **“Check for updates on GitHub”**, `gui-config.json`.
- **No text emoji**; unified crisp **vector SVG icons** (`ui/icons.py`, `resvg`, 4x supersampling).

### Build
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\launcher-src\build.ps1
```
Requires Python 3.12 + `pip install -r launcher-src\requirements.txt`.

### Verify checksums (trust / transparency)
Releases ship **`SHA256SUMS.txt`**:
```powershell
Get-FileHash .\ZapretByKite.exe -Algorithm SHA256
```
```bash
sha256sum -c SHA256SUMS.txt
```
Source is open; builds run **transparently in GitHub Actions** (`.github/workflows/release-windows.yml`,
`GITHUB_TOKEN`, no secrets). The app **contacts no Kite Zapret remote servers**, **no telemetry**.

### License
**MIT** (see `LICENSE`). `zapret`/`winws.exe` engine by `bol-van/zapret`. Changes in `CHANGELOG.md`.
