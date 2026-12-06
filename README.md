<div align="center">

# Kite Zapret

**Современная графическая оболочка (GUI) для zapret (`winws.exe` + WinDivert) на Windows
с автоподбором стратегий, живой диагностикой пинга и локальным SOCKS5-прокси для Telegram.**

[![Release](https://img.shields.io/github/v/release/kite-official/kite-zapret?label=release&color=0066FF)](https://github.com/kite-official/kite-zapret/releases/latest)
[![Version](https://img.shields.io/badge/version-v1.1.0-0066FF)](https://github.com/kite-official/kite-zapret/releases/tag/v1.1.0)
[![License: MIT](https://img.shields.io/badge/license-MIT-0066FF)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-0066FF)](https://github.com/kite-official/kite-zapret)
[![Build](https://img.shields.io/github/actions/workflow/status/kite-official/kite-zapret/release-windows.yml?label=build)](https://github.com/kite-official/kite-zapret/actions)

[Скачать последний релиз](https://github.com/kite-official/kite-zapret/releases/latest) ·
[Безопасность и прозрачность](#безопасность-и-прозрачность) ·
[CHANGELOG](CHANGELOG.md)

</div>

---

## Зачем нужен Kite Zapret

**Kite Zapret** — локальный графический менеджер сетевых профилей на базе открытого движка
[`zapret`](https://github.com/bol-van/zapret) (`winws.exe` + WinDivert). Аккуратный, быстрый интерфейс
поверх `winws.exe`, без лишнего, без телеметрии и без обращений к внешним серверам приложения.

- **Автоподбор лучшей стратегии.** В один клик программа в фоне перебирает профили `general*.bat`,
  проверяет доступность, измеряет задержку и выбирает самый быстрый рабочий вариант.
- **Живая диагностика пинга.** Постоянно отображает задержку до YouTube, Cloudflare и Discord (мс),
  статус `winws.exe` / `WinDivert` / службы, проверка доступности сервисов, логи в реальном времени.
- **Локальный SOCKS5-прокси `127.0.0.1:1080` для Telegram.** Асинхронный прокси на `asyncio` без внешних
  зависимостей, подключение в 1 клик (`tg://socks?server=127.0.0.1&port=1080`); для Telegram предусмотрены
  WebSocket-шлюзы и TCP-фрагментация. Без внешних прокси-серверов.
- **Удобный редактор списков доменов.** Моноширинный редактор, автоочистка ссылок (`http(s)://`, `www.`,
  `/путь`), удаление дубликатов, сортировка, готовые пресеты, списки исключений; сохранение в UTF-8 без BOM.
- **Кастомизация.** Темы (в т.ч. Pure OLED Black `#000000`, Carbon Dark), акцентные цвета,
  скругление карточек, настройки в `gui-config.json`.
- **Системный трей.** Значок с состоянием, быстрое меню (включить/выключить, сменить профиль,
  открыть, выход), сворачивание в трей, запуск вместе с Windows.

<!-- screenshots: add docs/screenshots/main.png and docs/screenshots/settings.png -->

## Быстрый старт

1. Скачайте **`KiteZapret-v1.1.0-win64.zip`** из раздела
   [Releases](https://github.com/kite-official/kite-zapret/releases) этого репозитория.
2. Распакуйте архив в папку **без кириллицы** в пути (например `C:\KiteZapret`).
3. Запустите **`ZapretByKite.exe` от имени администратора** (нужны права для WinDivert и служб).
4. Выберите профиль или нажмите «Автоподбор лучшей стратегии», затем «ВКЛЮЧИТЬ».

> [!NOTE]
> Официальный релиз публикуется **только** в репозитории
> [`kite-official/kite-zapret`](https://github.com/kite-official/kite-zapret).
> Скачивайте `ZapretByKite.exe` / `KiteZapret-v1.1.0-win64.zip` оттуда.

Требования: Windows 10/11 (x64), права администратора. Движок `winws.exe` и WinDivert включены в состав.

## Безопасность и прозрачность

- **Открытый исходный код** в `launcher-src/`, без обфускации и без телеметрии. Приложение не подключается
  к удалённым серверам Kite Zapret и не передаёт никакие данные.
- **Публичная прозрачная сборка** `.exe` через **GitHub Actions**
  (вкладка [actions](https://github.com/kite-official/kite-zapret/actions) этого репозитория,
  `release-windows.yml`); `.exe` собирается из этого исходного кода.
- **Оригинальные бинарники** `winws.exe` (zapret `v1.10.3`) и WinDivert из официального репозитория
  [`bol-van/zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle).
- **Проверка хэшей.** Релиз содержит `SHA256SUMS.txt`. Сверьте:
  ```powershell
  Get-FileHash .\ZapretByKite.exe -Algorithm SHA256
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
PyInstaller `--onefile --noconsole --uac-admin`, все пути абсолютные; результат `ZapretByKite.exe`.
Подробнее в `launcher-src/README.md`.

## Благодарности и лицензия

Спасибо авторам и сообществу:

- [`bol-van/zapret`](https://github.com/bol-van/zapret) — движок `winws.exe`, WinDivert;
- [`bol-van/zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle) — готовая сборка для Windows;
- [`Flowseal/zapret-discord-youtube`](https://github.com/Flowseal/zapret-discord-youtube) —
  эталонная сборка и набор стратегий `general*.bat`.

Сам **Kite Zapret** распространяется по лицензии **MIT** — см. [LICENSE](LICENSE).
Движок `zapret`/`winws.exe` и WinDivert имеют собственные лицензии; см. их репозитории.
