<div align="center">

# Slipuzz Zapret

**Современная графическая оболочка (GUI) для zapret (`winws.exe` + WinDivert) на Windows
с автоподбором стратегий, живой диагностикой пинга и встроенным прокси для Telegram (tg-ws-proxy).**

[![Release](https://img.shields.io/github/v/release/slipuzz/slipuzz-zapret?label=release&color=0066FF)](https://github.com/slipuzz/slipuzz-zapret/releases/latest)
[![Version](https://img.shields.io/badge/version-v1.1.0-0066FF)](https://github.com/slipuzz/slipuzz-zapret/releases/tag/v1.1.0)
[![License: MIT](https://img.shields.io/badge/license-MIT-0066FF)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-0066FF)](https://github.com/slipuzz/slipuzz-zapret)
[![Build](https://img.shields.io/github/actions/workflow/status/slipuzz/slipuzz-zapret/release-windows.yml?label=build)](https://github.com/slipuzz/slipuzz-zapret/actions)

[Скачать последний релиз](https://github.com/slipuzz/slipuzz-zapret/releases/latest) ·
[Безопасность и прозрачность](#безопасность-и-прозрачность) ·
[CHANGELOG](CHANGELOG.md)

</div>

---

## Зачем нужен Slipuzz Zapret

**Slipuzz Zapret** — локальный графический менеджер сетевых профилей на базе открытого движка
[`zapret`](https://github.com/bol-van/zapret) (`winws.exe` + WinDivert). Аккуратный, быстрый интерфейс
поверх `winws.exe`, без лишнего, без телеметрии и без обращений к внешним серверам приложения.

- **Автоподбор лучшей стратегии.** В один клик программа в фоне перебирает профили `general*.bat`,
  проверяет доступность, измеряет задержку и выбирает самый быстрый рабочий вариант.
- **Живая диагностика пинга.** Постоянно отображает задержку до YouTube, Cloudflare и Discord (мс),
  статус `winws.exe` / `WinDivert` / службы, проверка доступности сервисов, логи в реальном времени.
- **Локальный прокси `127.0.0.1:1080` для Telegram.** Встроенный движок
  [`Flowseal/tg-ws-proxy`](https://github.com/Flowseal/tg-ws-proxy) v1.12.0 (`launcher-src/tg_engine.py`
  + комплектный пакет `launcher-src/tg_ws_proxy/`), MTProto-over-WSS с запасным Cloudflare-прокси,
  собственный `asyncio`-цикл в фоновом потоке, без консольных окон. Подключение в 1 клик
  (`tg://proxy?server=127.0.0.1&port=1080&secret=dd…`, случайный секрет на запуск). Не требует своего
  внешнего прокси-сервера; настройки на вкладке «Главная» и в «Настройки → Локальный TG-прокси».
- **Удобный редактор списков доменов.** Моноширинный редактор, автоочистка ссылок (`http(s)://`, `www.`,
  `/путь`), удаление дубликатов, сортировка, готовые пресеты, списки исключений; сохранение в UTF-8 без BOM.
- **Кастомизация.** Темы (в т.ч. Pure OLED Black `#000000`, Carbon Dark), акцентные цвета,
  скругление карточек, настройки в `gui-config.json`.
- **Системный трей.** Значок с состоянием, быстрое меню (включить/выключить, сменить профиль,
  открыть, выход), сворачивание в трей, запуск вместе с Windows.

<!-- screenshots: add docs/screenshots/main.png and docs/screenshots/settings.png -->

## Быстрый старт

1. Скачайте **`SlipuzzZapret-v1.1.0-win64.zip`** из раздела
   [Releases](https://github.com/slipuzz/slipuzz-zapret/releases) этого репозитория.
2. Распакуйте архив в папку **без кириллицы** в пути (например `C:\SlipuzzZapret`).
3. Запустите **`ZapretBySlipuzz.exe` от имени администратора** (нужны права для WinDivert и служб).
4. Выберите профиль или нажмите «Автоподбор лучшей стратегии», затем «ВКЛЮЧИТЬ».

> [!NOTE]
> Официальный релиз публикуется **только** в репозитории
> [`slipuzz/slipuzz-zapret`](https://github.com/slipuzz/slipuzz-zapret).
> Скачивайте `ZapretBySlipuzz.exe` / `SlipuzzZapret-v1.1.0-win64.zip` оттуда.

Требования: Windows 10/11 (x64), права администратора. Движок `winws.exe` и WinDivert включены в состав.

## Безопасность и прозрачность

- **Открытый исходный код** в `launcher-src/`, без обфускации и без телеметрии. Приложение не подключается
  к удалённым серверам Slipuzz Zapret и не передаёт никакие данные.
- **Публичная прозрачная сборка** `.exe` через **GitHub Actions**
  (вкладка [actions](https://github.com/slipuzz/slipuzz-zapret/actions) этого репозитория,
  `release-windows.yml`); `.exe` собирается из этого исходного кода.
- **Оригинальные бинарники** `winws.exe` (zapret `v1.10.3`) и WinDivert из официального репозитория
  [`bol-van/zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle).
- **Проверка хэшей.** Релиз содержит `SHA256SUMS.txt`. Сверьте:
  ```powershell
  Get-FileHash .\ZapretBySlipuzz.exe -Algorithm SHA256
  ```
  ```bash
  sha256sum -c SHA256SUMS.txt
  ```
- Никакие секреты/токены не сохраняются в репозитории.

> [!WARNING]
> Антивирусы могут **ложно срабатывать** на драйвер **WinDivert64.sys** (`RiskTool.WinDivert` / `Not-A-Virus`)
> и на `winws.exe`. Это легитимный компонент фильтрации пакетов; при необходимости добавьте папку в исключения.
> Сверяйте контрольные суммы из `SHA256SUMS.txt`.

## Самостоятельная сборка из кода

Требуется **Python 3.12**.

```powershell
python -m pip install -r launcher-src\requirements.txt
.\launcher-src\build.ps1
```

Либо `powershell -NoProfile -ExecutionPolicy Bypass -File .\launcher-src\build.ps1`.
PyInstaller `--onefile --noconsole --uac-admin`, все пути абсолютные; результат `ZapretBySlipuzz.exe`.
В сборку включаются `launcher-src/tg_engine.py` и комплектный пакет `launcher-src/tg_ws_proxy`
(встроенный движок Telegram-прокси Flowseal/tg-ws-proxy v1.12.0) с зависимостями
`websockets`, `cryptography`, `httpx`, `h2`, `certifi`.
Подробнее в `launcher-src/README.md`.

### Проверка синтаксиса

```powershell
py -3.12 -m py_compile launcher-src\app.py launcher-src\core.py launcher-src\tg_engine.py `
  launcher-src\tray.py launcher-src\icons.py launcher-src\ui\icons.py
# + комплектный пакет tg_ws_proxy (Flowseal/tg-ws-proxy v1.12.0):
py -3.12 -m py_compile (Get-ChildItem launcher-src\tg_ws_proxy -Filter *.py).FullName
```

## Благодарности и лицензия

Спасибо авторам и сообществу:

- [`bol-van/zapret`](https://github.com/bol-van/zapret) — движок `winws.exe`, WinDivert;
- [`bol-van/zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle) — готовая сборка для Windows;
- [`Flowseal/zapret-discord-youtube`](https://github.com/Flowseal/zapret-discord-youtube) —
  эталонная сборка и набор стратегий `general*.bat`;
- [`Flowseal/tg-ws-proxy`](https://github.com/Flowseal/tg-ws-proxy) v1.12.0 —
  встроенный движок Telegram-прокси (MTProto-over-WSS), `launcher-src/tg_engine.py` + `launcher-src/tg_ws_proxy/`.

Сам **Slipuzz Zapret** распространяется по лицензии **MIT** — см. [LICENSE](LICENSE).
Движок `zapret`/`winws.exe` и WinDivert имеют собственные лицензии; см. их репозитории.
