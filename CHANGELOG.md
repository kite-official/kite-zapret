# Changelog

All notable changes to **Slipuzz Zapret** are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versioning is [SemVer](https://semver.org/).

## [v1.1.0] — 2026-12-06

### Added
- Full Windows autostart via Task Scheduler (`schtasks /create /tn SlipuzzZapretAutostart /sc onlogon /rl highest /f`); no runtime UAC; `schtasks /delete`. `--minimized` starts hidden in tray.
- «Запускать Slipuzz Zapret вместе с Windows (свёрнутым в трей)» + «Автоматически активировать выбранный профиль при запуске программы».
- Durable user-data store %APPDATA%\SlipuzzZapret + auto-backup; safe migration when a new exe runs from any folder with empty defaults; synced lists/*-user.txt + gui-config.json.
- «Экспорт профиля и списков (.zip)» / «Импорт профиля и списков (.zip)».
- Self-update «Скачать и обновить автоматически» from slipuzz/slipuzz-zapret, preserving gui-config.json + lists/*-user.txt + profiles, restart on new version.
- Watchdog: restart winws.exe ~2s after unexpected exit + log.
- Routing modes «Только выбранные домены» / «Весь трафик, кроме исключений»; DNS cache flush ipconfig /flushdns on profile change.

## [v1.0.0] — 2026-12-06

First public release.

Slipuzz Zapret is a local **WinDivert network-profile manager**, latency diagnostics (ping/HTTPS), and
TCP/UDP packet-parameter configuration GUI for Windows (`winws.exe` + WinDivert). No remote servers,
no telemetry.

### Added
- **Slipuzz Zapret v1.0.0** modern lightweight Windows desktop launcher, PyInstaller single
  `ZapretBySlipuzz.exe`, `--onefile --noconsole --uac-admin`, `CREATE_NO_WINDOW`.
- **Pure OLED Black** interface, accent `#0A84FF`, no text emoji, custom crisp **vector SVG icons**.
- **Главная:** enable/disable, status, active profile, **latency diagnostics** (ping/HTTPS, ms),
  profile picker, restart, **auto-pick profile**.
- **Network profiles:** packet-parameter management (`--wf-*`, `--filter-*`, `--dpi-desync-*`),
  filter modes, TCP/UDP ports, capture; faithful local reproduction of `winws.exe` argument
  generation, `%BIN%`, `%LISTS%`, `sc.exe`, `WinDivert`, `tcp timestamps`, `hosts`, `ipset`;
  external scripts not required.
- **Domain/address lists:** monospace editor, live count, multi-line paste, URL auto-cleaning,
  dedupe, sort, 1-click presets, exclusions (direct); UTF-8 no BOM `\n`.
- **Диагностика:** `winws.exe`, `WinDivert`, service, **global service cleanup**, real-time logs,
  **availability check** (real cache-bypassing HTTPS, per-service).
- **Local SOCKS5 proxy** `127.0.0.1:1080`, asyncio, **no external deps / no external servers**.
- **System tray**, start-with-Windows (local service, `sc.exe start=auto`), minimize-to-tray.
- **Settings:** `gui-config.json`, version `v1.0.0`, GitHub update check.
- **Public transparent release:** `README.md` (RU+EN), **MIT `LICENSE`**, `SHA256SUMS.txt`,
  portable `SlipuzzZapret-v1.0.0-win64.zip`, GitHub Actions `release-windows.yml`
  (`GITHUB_TOKEN`, no secrets).

### Build / CI fix
- **PyInstaller path bug** `Unable to find '...\_pyinstaller_temp\launcher-src\app.ico'`:
  PyInstaller resolves relative paths from `--specpath`. Now passing **absolute paths** for
  `--icon`, `--add-data`, `--workpath`, `--distpath`, `--specpath`, `app.py`; `app.ico` generated
  first. Same in `build.ps1` and `.github/workflows/release-windows.yml`.
- Portable `SlipuzzZapret-v1.0.0-win64.zip`; `SHA256SUMS.txt`.
- Release `draft=false`, `prerelease=false`, `make_latest=true`.

[v1.0.0]: https://github.com/slipuzz/slipuzz-zapret/releases/tag/v1.0.0
