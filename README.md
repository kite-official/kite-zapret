# Kite Zapret · v1.0.0

**[Русский](#ru) · [English](#en)**

**Kite Zapret** — локальный графический менеджер сетевых профилей WinDivert, диагностики задержек
(ping/HTTPS) и управления параметрами TCP/UDP-пакетов для Windows. Сетевой административный инструмент
для тестирования и настройки маршрутизации пакетов.

A modern, lightweight **local** Windows GUI for **WinDivert** network profiles, latency diagnostics
(ping/HTTPS), and TCP/UDP packet-parameter management. A network-administration utility for packet
routing testing and configuration.

- **App version:** `v1.0.0`
- **Bundled engine:** `winws.exe` `v1.10.3`, WinDivert (local)
- **Final artifact:** `ZapretByKite.exe` (single self-contained `.exe`, UAC admin)
- **Portable:** `KiteZapret-v1.0.0-win64.zip` + `SHA256SUMS.txt`

---

<a name="ru"></a>
## Русский

### Что это
**Kite Zapret** — *локальный* графический менеджер сетевых профилей WinDivert, диагностики задержек
(ping/HTTPS) и управления параметрами TCP/UDP-пакетов для Windows. Тонкая оболочка над `winws.exe` +
WinDivert. Приложение **не содержит собственного серверного кода** и **не подключается ни к каким
удалённым серверам Kite Zapret**: настройки применяются локально на вашей машине.

### Принцип работы
1. Выбирается **профиль** (любой `general*.bat` в корне).
2. Параметры пакетов передаются `winws.exe` (`--wf-*`, `--filter-*`, `--dpi-desync-*` и т.д.);
   служба WinDivert применяет локальные правила обработки пакетов. `%BIN%`, `%LISTS%`, списки и
   `sc.exe`/`WinDivert`/`tcp timestamps`/`hosts`/`ipset` учитываются локально, без вызова внешних скриптов.
3. Пользовательские списки и `gui-config.json` хранятся **на вашем диске**.
4. **Без телеметрии, аналитики, отслеживания, рекламы.** Сеть используется только для диагностики
   доступности (HTTPS/пинг), опциональной проверки обновлений и опциональных загрузок списков.
5. **Без удалённых серверов Kite Zapret.** Никаких внешних прокси-серверов.

### Возможности v1.0.0
- **Главная:** крупная кнопка включения/выключения, статус, активный профиль,
  **диагностика задержки** (ping/HTTPS, мс), выбор профиля, перезапуск,
  **автоподбор профиля** (в фоне проверяет доступность, выбирает быстрый рабочий вариант).
- **Сетевые профили:** управление параметрами пакетов, режимы фильтрации, порты TCP/UDP, перехват.
- **Списки доменов/адресов:** быстрый редактор (моноширинный шрифт), автоочистка ссылок, дедупликация,
  сортировка, пресеты, список исключений (идут напрямую). UTF-8 без BOM.
- **Диагностика:** `winws.exe`, `WinDivert`, служба, очистка служб, логи в реальном времени,
  **проверка доступности** (реальный HTTPS с обходом кэша, статус по сервису).
- **Локальный SOCKS5-прокси** `127.0.0.1:1080`, asyncio, без внешних зависимостей и без внешних серверов.
- **Системный трей**, запуск вместе с Windows, тёмная тема (OLED `#000000`), акцент `#0A84FF`,
  векторные SVG-иконки, без эмодзи.
- **Настройки:** `gui-config.json`, версия `v1.0.0`, проверка обновлений на GitHub.

### Сборка
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\launcher-src\build.ps1
```
Python 3.12 + `pip install -r launcher-src\requirements.txt`. PyInstaller `--onefile --noconsole --uac-admin`,
абсолютные пути, `--specpath`, генерация `app.ico`.

### Проверка контрольных сумм
Релиз содержит `ZapretByKite.exe`, `KiteZapret-v1.0.0-win64.zip` (exe + `bin/` + `lists/` + `general*.bat`),
`SHA256SUMS.txt`.
```powershell
Get-FileHash .\ZapretByKite.exe -Algorithm SHA256
```
```bash
sha256sum -c SHA256SUMS.txt
```
Исходный код открыт; сборка прозрачно выполняется в GitHub Actions. **Без телеметрии, без удалённых серверов.**

### Лицензия
**MIT** (см. `LICENSE`). Движок `winws.exe` — `winws.exe`. Изменения — `CHANGELOG.md`.

---

<a name="en"></a>
## English

### What it is
**Kite Zapret** is a *local* **WinDivert** network-profile manager, latency diagnostics (ping/HTTPS),
and TCP/UDP packet-parameter configuration GUI for Windows. A thin shell over `winws.exe` + WinDivert.
It ships **no proprietary server component** and **connects to no Kite Zapret remote servers**.

### How it works
1. Choose a **profile** (any `general*.bat` in the root).
2. Packet parameters are passed to `winws.exe` (`--wf-*`, `--filter-*`, `--dpi-desync-*`, …); WinDivert
   applies local packet-processing rules. `%BIN%`, `%LISTS%`, lists, `sc.exe`, `WinDivert`,
   `tcp timestamps`, `hosts`, `ipset` are handled locally, without invoking external scripts.
3. User lists + `gui-config.json` live **on your disk**.
4. **No telemetry, no analytics, no tracking, no ads.** Network only for diagnostics, optional update
   check, optional list downloads. **No Kite Zapret remote servers. No external proxy servers.**

### Features v1.0.0
- **Home:** enable/disable, status, active profile, **latency diagnostics** (ping/HTTPS, ms),
  profile picker, restart, **auto-pick profile** (background reachability scan → fastest working).
- **Network profiles:** packet-parameter management, filter modes, TCP/UDP ports, capture.
- **Domain/address lists:** fast monospace editor, URL auto-cleaning, dedupe, sort, presets,
  exclusions (always direct). UTF-8 no BOM.
- **Diagnostics:** `winws.exe`, `WinDivert`, service, cleanup, real-time logs, **availability check**.
- **Local SOCKS5 proxy** `127.0.0.1:1080`, asyncio, no external deps, no external servers.
- **System tray**, start-with-Windows, OLED `#000000`, accent `#0A84FF`, vector SVG icons, no emoji.
- **Settings:** `gui-config.json`, version `v1.0.0`, GitHub update check.

### Build
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\launcher-src\build.ps1
```
Python 3.12 + `pip install -r launcher-src\requirements.txt`. PyInstaller `--onefile --noconsole
--uac-admin`, absolute paths, `--specpath`, `app.ico` regeneration.

### Verify checksums
`ZapretByKite.exe`, `KiteZapret-v1.0.0-win64.zip`, `SHA256SUMS.txt`.
```powershell
Get-FileHash .\ZapretByKite.exe -Algorithm SHA256
```
```bash
sha256sum -c SHA256SUMS.txt
```

### License
**MIT** (see `LICENSE`). `winws.exe` engine by `winws.exe`. `CHANGELOG.md`.
