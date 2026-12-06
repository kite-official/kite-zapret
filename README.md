<!-- ═══════════════════════════════════════════════════════════════════════
     Slipuzz Zapret
     Фирменный стиль с профилем slipuzz: эстетика Vanilla (Nekopara),
     холодные бело-голубые + тёмные тона. Без битых ссылок.
     ═══════════════════════════════════════════════════════════════════════ -->

<div align="center">

<img src="assets/banner.svg" alt="Slipuzz Zapret — локальный менеджер сетевых профилей для Windows на WinDivert" width="100%" />

<br />

**Локальный менеджер сетевых профилей для Windows на движке [`zapret`](https://github.com/bol-van/zapret) (`winws.exe` + WinDivert).**
Автоподбор стратегий, живая диагностика пинга, встроенный Telegram-прокси — без телеметрии и внешних серверов.

<br />

<a href="https://github.com/slipuzz/slipuzz-zapret/releases/latest"><img src="https://img.shields.io/github/v/release/slipuzz/slipuzz-zapret?style=for-the-badge&label=release&labelColor=0d1117&color=88c0d0" alt="Последний релиз" /></a>
<img src="https://img.shields.io/badge/version-v1.1.0-0d1117?style=for-the-badge&labelColor=1f3a5f&color=a3d5ff" alt="Версия v1.1.0" />
<img src="https://img.shields.io/badge/platform-Windows-0d1117?style=for-the-badge&labelColor=0d1117&color=88c0d0" alt="Платформа Windows" />
<img src="https://img.shields.io/badge/Python-3.12-0d1117?style=for-the-badge&labelColor=0d1117&color=a3d5ff&logo=python&logoColor=ffffff" alt="Python 3.12" />
<a href="https://t.me/slipuzz"><img src="https://img.shields.io/badge/Telegram-@slipuzz-0d1117?style=for-the-badge&labelColor=1f3a5f&color=88c0d0&logo=telegram&logoColor=a3d5ff" alt="Telegram @slipuzz" /></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0d1117?style=for-the-badge&labelColor=0d1117&color=88c0d0" alt="Лицензия MIT" /></a>

<br /><br />

<a href="https://github.com/slipuzz/slipuzz-zapret/releases/latest">⬇️ Скачать последний релиз</a> ·
<a href="https://github.com/slipuzz/slipuzz-zapret">🏠 Репозиторий</a> ·
<a href="CHANGELOG.md">📝 CHANGELOG</a> ·
<a href="https://t.me/slipuzz">💬 Telegram</a>

</div>

---

## 🐾 Что это

**Slipuzz Zapret** — аккуратная, быстрая графическая оболочка (GUI) над открытым движком
[`zapret`](https://github.com/bol-van/zapret) (`winws.exe` + **WinDivert**) для **Windows 10/11 (x64)**.

Это **локальный** инструмент: приложение **не** подключается к удалённым серверам Slipuzz Zapret,
**не** передаёт ваши данные и **не** использует телеметрию. Всё работает на вашем ПК.

Внутри профили `general*.bat`, движок `winws.exe` и WinDivert (`bin/WinDivert.dll`, `bin/WinDivert64.sys`),
наборы списков в `lists/`. Дополнительные внешние скрипты не требуются — логика `winws.exe`
(`--wf-*`, `--filter-*`, `--dpi-desync-*`, `sni`, `host`, `altorder`, `sc.exe`, WinDivert, tcp timestamps, ipset, hosts)
перенесена в Python (`launcher-src/core.py`).

---

## ✨ Ключевые возможности

> Основано на реальном коде репозитория: `launcher-src/app.py`, `launcher-src/core.py`, `launcher-src/tg_engine.py`.

- **Оболочка для `zapret` / `winws.exe`.**
  Генерация аргументов `winws.exe` из профилей `general*.bat`, разбор `.bat`, `%BIN%`/`%LISTS%`, `^`, `!`,
  `sc.exe`, WinDivert, один клик «ВКЛЮЧИТЬ» / «ВЫКЛЮЧИТЬ» / перезапуск, статус `winws.exe` / `WinDivert` / службы.
- **Автоподбор лучшей стратегии.**
  Кнопка «Автоподбор лучшей стратегии» в фоне перебирает все `general*.bat`, проверяет доступность по HTTPS,
  измеряет задержку и выбирает **самый быстрый рабочий** профиль (сортировка: больше доступных целей → меньше мс).
- **Живая диагностика пинга.**
  Постоянно показывает задержку (мс) до **YouTube**, **Cloudflare** и **Discord**, статус сервисов,
  диагностику, логи в реальном времени. Проверки идут в фоновом потоке, интерфейс не зависает.
- **Встроенный `tg-ws-proxy`.**
  Локальный **MTProto**-прокси для Telegram на `127.0.0.1:1080`, движок
  [`Flowseal/tg-ws-proxy`](https://github.com/Flowseal/tg-ws-proxy) **v1.12.0**
  (`launcher-src/tg_engine.py` + `launcher-src/tg_ws_proxy/`, **MTProto-over-WSS**, запасной Cloudflare-прокси),
  собственный `asyncio`-цикл в фоне, без консольных окон, без внешнего прокси-сервера.
  Подключение в 1 клик: `tg://proxy?server=127.0.0.1&port=1080&secret=dd…` (случайный секрет на запуск),
  настройки на вкладке «Главная» и «Настройки → Локальный TG-прокси».
- **Удобный редактор списков доменов.**
  Моноширинный редактор, автоочистка ссылок (`http(s)://`, `www.`, `/путь`), удаление дубликатов,
  сортировка, готовые пресеты, списки исключений, сохранение в **UTF-8 без BOM**.
- **Современный дизайн для Windows.**
  `customtkinter`, **Fluent UI** / Apple-minimalism, **Liquid Glass**, прозрачные поверхности, карточки,
  светлая/тёмная/системная тема, **6 акцентов**, скругление карточек, настройки в `gui-config.json`.
- **Системный трей.**
  Значок с состоянием, быстрое меню (включить/выключить, сменить профиль, открыть, выход),
  сворачивание в трей, **запуск вместе с Windows**, автозапуск последнего профиля, установка службы.
- **Локально и прозрачно.**
  Без обфускации, без телеметрии, без секретов/токенов в репозитории; `gui-config.json`, бэкапы и логи — локально.

---

## 🖼️ Скриншот интерфейса

<div align="center">

<!-- Главный экран программы. Если нужно, замените docs/screenshots/main.jpg своим снимком. -->
<img src="docs/screenshots/main.jpg" alt="Главный экран Slipuzz Zapret" width="100%" />

</div>

<!-- Место под дополнительное превью:
     добавьте assets/preview.png или SVG-превью и вставьте сюда
     <img src="assets/preview.png" alt="Превью интерфейса Slipuzz Zapret" width="100%" /> -->

---

## 📦 Установка и запуск

### Требования

- **Windows 10 / 11 (x64)**;
- **права администратора** (нужны для **WinDivert** и служб Windows `sc.exe`);
- папка без кириллицы в пути (например `C:\SlipuzzZapret`);
- для запуска из исходников — **Python 3.12**.

### 1. Готовый релиз (рекомендуется)

1. Откройте **[последний релиз](https://github.com/slipuzz/slipuzz-zapret/releases/latest)** официального репозитория
   [`slipuzz/slipuzz-zapret`](https://github.com/slipuzz/slipuzz-zapret).
2. Скачайте **`.zip`** (портативная сборка) или **`.exe`** из раздела **Assets**.
3. Распакуйте архив в папку **без кириллицы** (например `C:\SlipuzzZapret`).
4. Запустите **`.exe` от имени администратора** (правый клик → «Запуск от имени администратора»).
5. Выберите профиль из `general*.bat` или нажмите **«Автоподбор лучшей стратегии»**, затем **«ВКЛЮЧИТЬ»**.

Движок `winws.exe` и WinDivert входят в состав. Официальный релиз публикуется **только** в этом репозитории.
Релиз содержит `SHA256SUMS.txt` для проверки целостности (см. ниже).

### 2. Из исходников

```powershell
# PowerShell — лучше сразу «Запуск от имени администратора»
git clone https://github.com/slipuzz/slipuzz-zapret.git
cd slipuzz-zapret

python -m pip install -r launcher-src\requirements.txt
python main.py
```

- Точка входа: **`main.py`** (тонкий shim, вызывает `app.main()` из `launcher-src\app.py`).
  Можно и напрямую: `python launcher-src\app.py`.
- Зависимости: **`launcher-src\requirements.txt`**
  (`customtkinter`, `darkdetect`, `Pillow`, `pystray`, `PyInstaller`, `websockets`, `certifi`, `cryptography`, `httpx`, `h2`).
- `bin/winws.exe`, `bin/WinDivert.dll`, `bin/WinDivert64.sys` уже в репозитории; `lists/` и `general*.bat` на месте.

### 3. Первый запуск

1. Запустите **от имени администратора**.
2. Выберите профиль `general*.bat`.
3. При желании нажмите **«Автоподбор лучшей стратегии»**.
4. Нажмите **«ВКЛЮЧИТЬ»**. Смотрите **пинг** (YouTube / Cloudflare / Discord) и логи.
5. При необходимости включите **локальный TG-прокси** и подключите Telegram по `tg://proxy…`.

---

## 🛠️ Самостоятельная сборка

Требуется **Python 3.12**. Сборка **PyInstaller `--onefile --noconsole --uac-admin`**, абсолютные пути,
результат — **`ZapretBySlipuzz.exe`**.

```powershell
python -m pip install -r launcher-src\requirements.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\launcher-src\build.ps1
```

Либо `.\launcher-src\build.ps1`. Подробнее — [`launcher-src/README.md`](launcher-src/README.md).
Публичная прозрачная сборка `.exe` также выполняется через **GitHub Actions**
([`.github/workflows/release-windows.yml`](.github/workflows/release-windows.yml)).

### Проверка синтаксиса

```powershell
py -3.12 -m py_compile launcher-src\app.py launcher-src\core.py launcher-src\tg_engine.py `
  launcher-src\tray.py launcher-src\icons.py launcher-src\ui\icons.py
py -3.12 -m py_compile (Get-ChildItem launcher-src\tg_ws_proxy -Filter *.py).FullName
```

---

## 🔒 Безопасность и прозрачность

- **Открытый исходный код** в `launcher-src/`, без обфускации, без телеметрии.
- Приложение **не** подключается к серверам Slipuzz Zapret и **не** передаёт ваши данные.
- **Оригинальные бинарники**: `winws.exe` (zapret) и WinDivert из официального
  [`bol-van/zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle).
- **Проверка хэшей.** Релиз содержит `SHA256SUMS.txt`:

  ```powershell
  Get-FileHash .\ZapretBySlipuzz.exe -Algorithm SHA256
  ```

  ```bash
  sha256sum -c SHA256SUMS.txt
  ```

- Никакие секреты/токены не сохраняются в репозитории.

> [!WARNING]
> Антивирусы могут **ложно срабатывать** на драйвер **WinDivert64.sys**
> (`RiskTool.WinDivert` / `Not-A-Virus`) и на `winws.exe`. Это легитимный компонент фильтрации пакетов.
> При необходимости добавьте папку программы в исключения антивируса, **сверяйте SHA256** из `SHA256SUMS.txt`
> и скачивайте только из официального репозитория.

---

## ❓ FAQ

**Нужны ли права администратора?**
Да. **WinDivert** и управление службами Windows (`sc.exe`) требуют админ-прав. Запускайте `.exe`
(или `python main.py`) **от имени администратора**. Код проверяет `IsUserAnAdmin()`, сборка идёт с `--uac-admin`.

**Антивирус ругается / ложное срабатывание.**
Нормально для **WinDivert64.sys** и `winws.exe`: драйвер фильтрации пакетов. Добавьте папку в исключения,
проверьте **SHA256** из `SHA256SUMS.txt`, качайте только из [`slipuzz/slipuzz-zapret`](https://github.com/slipuzz/slipuzz-zapret).

**Не запускается `winws.exe` / нет эффекта.**
Путь без кириллицы; права администратора; в `bin/` есть `winws.exe`, `WinDivert.dll`, `WinDivert64.sys`;
`lists/` и `general*.bat` на месте; посмотрите **логи** и **диагностику**; попробуйте «Автоподбор лучшей стратегии».

**Не работает Telegram-прокси.**
Включите «Локальный TG-прокси», порт `1080`, подключитесь по `tg://proxy?server=127.0.0.1&port=1080&secret=dd…`.
Это **MTProto**, не SOCKS5; внешний прокси не нужен.

**Где официальные релизы?**
Только в [`slipuzz/slipuzz-zapret`](https://github.com/slipuzz/slipuzz-zapret/releases/latest).

**Как сообщить о проблеме / связаться?**
[Telegram @slipuzz](https://t.me/slipuzz).

---

## 🙏 Благодарности и лицензия

- [`bol-van/zapret`](https://github.com/bol-van/zapret) — движок `winws.exe`, WinDivert;
- [`bol-van/zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle) — готовая сборка для Windows;
- [`Flowseal/zapret-discord-youtube`](https://github.com/Flowseal/zapret-discord-youtube) — эталонная сборка и стратегии `general*.bat`;
- [`Flowseal/tg-ws-proxy`](https://github.com/Flowseal/tg-ws-proxy) **v1.12.0** — встроенный Telegram-прокси (MTProto-over-WSS);
- [`customtkinter`](https://github.com/TomSchimansky/CustomTkinter), `pystray`, `darkdetect`, `Pillow`, `PyInstaller`.

Сам **Slipuzz Zapret** распространяется по лицензии **MIT** — см. [LICENSE](LICENSE).
Движок `zapret`/`winws.exe`, WinDivert и `tg-ws-proxy` имеют собственные лицензии; см. их репозитории.

---

<div align="center">

### 💬 Автор · Telegram

<a href="https://github.com/slipuzz"><img src="https://img.shields.io/badge/GitHub-slipuzz-0d1117?style=for-the-badge&labelColor=1f3a5f&color=88c0d0&logo=github&logoColor=a3d5ff" alt="GitHub slipuzz" /></a>
<a href="https://t.me/slipuzz"><img src="https://img.shields.io/badge/Telegram-@slipuzz-0d1117?style=for-the-badge&labelColor=1f3a5f&color=88c0d0&logo=telegram&logoColor=a3d5ff" alt="Telegram @slipuzz" /></a>

<br /><br />

**[github.com/slipuzz](https://github.com/slipuzz)** · **[t.me/slipuzz](https://t.me/slipuzz)**

<br /><sub>🐾 Slipuzz Zapret · эстетика Vanilla (Nekopara)</sub>

</div>
