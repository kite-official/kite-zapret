<div align="center">

<img src="assets/banner.svg" alt="Slipuzz Zapret - GUI для zapret и WinDivert на Windows" width="100%" />

<br />

**GUI для [zapret](https://github.com/bol-van/zapret) (`winws.exe` + WinDivert) на Windows.**
Я сделал это, чтобы не ковырять `.bat`, `sc.exe` и списки руками: выбрал профиль, нажал «ВКЛЮЧИТЬ», программа сама подняла `winws.exe`.

<br />

<a href="https://github.com/slipuzz/slipuzz-zapret/releases/latest"><img src="https://img.shields.io/github/v/release/slipuzz/slipuzz-zapret?style=for-the-badge&label=RELEASE&labelColor=0d1117&color=88c0d0" alt="RELEASE" /></a>
<img src="https://img.shields.io/badge/WINDOWS-0d1117?style=for-the-badge&labelColor=0d1117&color=a3d5ff" alt="WINDOWS" />
<img src="https://img.shields.io/badge/PYTHON-3.12-0d1117?style=for-the-badge&labelColor=1f3a5f&color=88c0d0&logo=python&logoColor=ffffff" alt="PYTHON 3.12" />
<a href="https://t.me/slipuzz"><img src="https://img.shields.io/badge/TELEGRAM-@slipuzz-0d1117?style=for-the-badge&labelColor=1f3a5f&color=a3d5ff&logo=telegram&logoColor=ffffff" alt="TELEGRAM @slipuzz" /></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/LICENSE-MIT-0d1117?style=for-the-badge&labelColor=0d1117&color=88c0d0" alt="LICENSE MIT" /></a>

<br /><br />

<a href="https://github.com/slipuzz/slipuzz-zapret/releases/latest">Скачать релиз</a> ·
<a href="https://github.com/slipuzz/slipuzz-zapret">Репозиторий</a> ·
<a href="CHANGELOG.md">CHANGELOG</a> ·
<a href="https://t.me/slipuzz">Telegram</a>

</div>

---

## Что это

`zapret` это движок для обхода DPI. Сам по себе он консольный: `winws.exe`, `sc.exe`, WinDivert, профили `general*.bat`, списки доменов в `lists/`. Руками всё настраивать неудобно.

Slipuzz Zapret это просто GUI поверх `winws.exe`. Локально, без телеметрии. Ничего не отправляет. На вашем ПК лежат `bin/winws.exe`, `bin/WinDivert.dll`, `bin/WinDivert64.sys`, `lists/`, `general*.bat`. Дополнительные скрипты не нужны.

Сделал для себя, выкладываю. Windows 10/11 x64, нужны права администратора.

## Что внутри

- GUI на `customtkinter`. Fluent UI, Liquid Glass, светлая/тёмная/системная тема, акценты, `gui-config.json`.
- Один клик «ВКЛЮЧИТЬ» / «ВЫКЛЮЧИТЬ», перезапуск, выбор профиля `general*.bat`, статус `winws.exe`, WinDivert, служб.
- **Автоподбор стратегии.** Кнопка «Автоподбор лучшей стратегии». Программа по очереди поднимает `winws.exe` на каждом `general*.bat`, проверяет доступность по HTTPS, меряет задержку и берёт самый быстрый рабочий профиль. Сортировка: больше доступных целей, потом меньше мс.
- **Пинг.** Постоянно видно задержку до YouTube, Cloudflare, Discord, в мс, в фоне.
- **Встроенный `tg-ws-proxy`.** Локальный MTProto-прокси для Telegram на `127.0.0.1:1080`, движок [`Flowseal/tg-ws-proxy`](https://github.com/Flowseal/tg-ws-proxy) v1.12.0 (`tg_engine.py` + `tg_ws_proxy/`, MTProto-over-WSS, запасной Cloudflare-прокси), без консольных окон, без внешнего прокси-сервера. Подключение в 1 клик `tg://proxy?server=127.0.0.1&port=1080&secret=dd...`, секрет случайный на запуск.
- Редактор списков доменов: автоочистка ссылок, удаление дубликатов, сортировка, пресеты, исключения, UTF-8 без BOM.
- Системный трей, запуск вместе с Windows, автозапуск последнего профиля, установка службы `sc.exe`.
- Открытый код в `launcher-src/`, без обфускации, без телеметрии, без секретов в репозитории.

<div align="center">

<!-- Главный экран. Можно заменить docs/screenshots/main.jpg на assets/preview.png -->
<img src="docs/screenshots/main.jpg" alt="Главный экран Slipuzz Zapret" width="100%" />

</div>

## Установка

**Готовый релиз.** Качаем `.zip` или `.exe` из [последнего релиза](https://github.com/slipuzz/slipuzz-zapret/releases/latest) официального репозитория [`slipuzz/slipuzz-zapret`](https://github.com/slipuzz/slipuzz-zapret). Распаковываем в папку без кириллицы, например `C:\SlipuzzZapret`. Запускаем `.exe` от имени администратора. Выбираем профиль или «Автоподбор лучшей стратегии», потом «ВКЛЮЧИТЬ». `winws.exe` и WinDivert внутри. В релизе есть `SHA256SUMS.txt`.

**Из исходников.** Нужен Python 3.12. PowerShell лучше от админа.

```powershell
git clone https://github.com/slipuzz/slipuzz-zapret.git
cd slipuzz-zapret
python -m pip install -r launcher-src\requirements.txt
python main.py
```

`main.py` в корне вызывает `app.main()` из `launcher-src\app.py`. Можно и напрямую `python launcher-src\app.py`. Зависимости в `launcher-src\requirements.txt`. `bin/`, `lists/`, `general*.bat` уже в репозитории.

**Сборка.** Python 3.12, PyInstaller `--onefile --noconsole --uac-admin`, результат `ZapretBySlipuzz.exe`.

```powershell
python -m pip install -r launcher-src\requirements.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\launcher-src\build.ps1
```

Подробнее в [`launcher-src/README.md`](launcher-src/README.md). Публичная сборка через [`release-windows.yml`](.github/workflows/release-windows.yml).

## Безопасность

- Локально, без обфускации, без телеметрии, без секретов в репозитории.
- `winws.exe` и WinDivert оригинальные, из [`bol-van/zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle).
- Проверка хэшей `SHA256SUMS.txt`:

```powershell
Get-FileHash .\ZapretBySlipuzz.exe -Algorithm SHA256
```

```bash
sha256sum -c SHA256SUMS.txt
```

- Нужны права администратора: WinDivert и службы Windows. `--uac-admin`.
- Антивирус может ложно ругаться на `WinDivert64.sys` (`RiskTool.WinDivert`, `Not-A-Virus`) и `winws.exe`. Это фильтр пакетов. Добавьте папку в исключения, сверьте SHA256, качайте только из официального репозитория.

## FAQ

**Нужны права администратора?**
Да. WinDivert и `sc.exe`. Запускайте `.exe` или `python main.py` от имени администратора.

**Антивирус ругается.**
Часто на `WinDivert64.sys` и `winws.exe`. Добавьте папку в исключения, проверьте `SHA256SUMS.txt`, качайте из [`slipuzz/slipuzz-zapret`](https://github.com/slipuzz/slipuzz-zapret).

**Не работает `winws.exe`.**
Путь без кириллицы, права админа, `bin/` с `winws.exe`, `WinDivert.dll`, `WinDivert64.sys`, `lists/` и `general*.bat`. Смотрите логи и диагностику, попробуйте автоподбор.

**Не работает Telegram-прокси.**
Включите локальный TG-прокси, порт `1080`, `tg://proxy?server=127.0.0.1&port=1080&secret=dd...`. Это MTProto, не SOCKS5. Внешний прокси не нужен.

**Где релизы?**
[`slipuzz/slipuzz-zapret`](https://github.com/slipuzz/slipuzz-zapret/releases/latest).

## Спасибо

[`bol-van/zapret`](https://github.com/bol-van/zapret), [`bol-van/zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle), [`Flowseal/zapret-discord-youtube`](https://github.com/Flowseal/zapret-discord-youtube), [`Flowseal/tg-ws-proxy`](https://github.com/Flowseal/tg-ws-proxy) v1.12.0, [`customtkinter`](https://github.com/TomSchimansky/CustomTkinter).

Slipuzz Zapret под **MIT**, см. [LICENSE](LICENSE). У `zapret`/`winws.exe`, WinDivert и `tg-ws-proxy` свои лицензии.

---

<div align="center">

Автор [github.com/slipuzz](https://github.com/slipuzz) · [t.me/slipuzz](https://t.me/slipuzz)

</div>
