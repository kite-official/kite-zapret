# Slipuzz Zapret — launcher-src

Application sources. See top-level `README.md`.

## Layout
- `app.py`, `core.py`, `icons.py`, `tray.py`, `ui/icons.py`
- `tg_engine.py` — embedded Flowseal/tg-ws-proxy v1.12.0 engine adapter (`TgWsProxyEngine`, `make_engine`),
  runs the bundled `tg_ws_proxy/` package on 127.0.0.1 (default port 1080), MTProto proxy,
  `tg://proxy?...secret=dd...`; wired into the app TG-proxy UI and into the PyInstaller build.
- `tg_ws_proxy/` — bundled Flowseal/tg-ws-proxy v1.12.0 package.
- `build.ps1`, `gen_icons.py`, `requirements.txt`

## Build
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```
PyInstaller `--onefile --noconsole --uac-admin`, **absolute paths**, `app.ico` generated first.
Bundles `tg_engine.py` + `tg_ws_proxy/` (Flowseal/tg-ws-proxy v1.12.0) and `websockets`/`cryptography`/`httpx`/`h2`/`certifi`.

Syntax check: `py -3.12 -m py_compile app.py core.py tg_engine.py tray.py icons.py ui\icons.py`
plus `py -3.12 -m py_compile (Get-ChildItem tg_ws_proxy -Filter *.py).FullName`.

## Faithful local profile logic
`winws.exe` argument generation, `%BIN%`/`%LISTS%`, `--wf-*`/`--filter-*`/`--dpi-desync-*`, `^`, `!`,
`sni`/`host`/`altorder`, filter modes, `sc.exe`, `WinDivert`, `tcp timestamps`, `hosts`, `ipset`,
natural sort — reimplemented in Python. External scripts not required. Local only; no telemetry.
