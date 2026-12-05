# Kite Zapret — launcher-src

Application sources. See top-level `README.md`.

## Layout
- `app.py`, `core.py`, `icons.py`, `tray.py`, `ui/icons.py`
- `build.ps1`, `gen_icons.py`, `requirements.txt`

## Build
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```
PyInstaller `--onefile --noconsole --uac-admin`, **absolute paths**, `app.ico` generated first.

## Faithful local profile logic
`winws.exe` argument generation, `%BIN%`/`%LISTS%`, `--wf-*`/`--filter-*`/`--dpi-desync-*`, `^`, `!`,
`sni`/`host`/`altorder`, filter modes, `sc.exe`, `WinDivert`, `tcp timestamps`, `hosts`, `ipset`,
natural sort — reimplemented in Python. External scripts not required. Local only; no telemetry.
