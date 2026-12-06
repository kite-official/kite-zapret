# build.ps1 - Slipuzz Zapret
# Compile Slipuzz Zapret into a single standalone ZapretBySlipuzz.exe.
# Bundles launcher-src\tg_engine.py + launcher-src\tg_ws_proxy (Flowseal/tg-ws-proxy v1.12.0)
# and their runtime deps (websockets / cryptography / httpx / h2 / certifi).
# Python 3.12 + PyInstaller (--onefile --noconsole --uac-admin).
# All artifacts stay inside launcher-src\ ; final exe copied to project root.
#
# NOTE: PyInstaller resolves relative paths from --specpath. We pass
# ABSOLUTE paths for --icon / --add-data / --workpath / --distpath /
# --specpath (via Resolve-Path) so nothing is looked up under
# <specpath>\launcher-src\... ; app.ico is generated first.

$ErrorActionPreference = "Stop"

$SRC = (Resolve-Path $PSScriptRoot).Path
$ROOT = (Resolve-Path (Split-Path -Parent $SRC)).Path
$PY = "py"
$PYV = @("-3.12")

$WORK    = (Join-Path $SRC "build")
$DIST    = (Join-Path $SRC "dist")
$BUILDTMP = (Join-Path $SRC "_pyinstaller_temp")
$ICO     = (Join-Path $SRC "app.ico")
$PNG     = (Join-Path $SRC "app.png")
$ENTRY   = (Join-Path $SRC "app.py")
$ASSETS  = (Join-Path $SRC "assets")

New-Item -ItemType Directory -Force -Path $WORK | Out-Null
New-Item -ItemType Directory -Force -Path $DIST | Out-Null
New-Item -ItemType Directory -Force -Path $BUILDTMP | Out-Null

# 1) regenerate slipuzz app icon + Windows folder icons FIRST
& $PY @PYV (Join-Path $SRC "gen_icons.py")

# 2) absolute paths (Resolve-Path) for every PyInstaller location flag
$ICO_ABS  = (Resolve-Path $ICO).Path
$PNG_ABS  = (Resolve-Path $PNG).Path
$ENTRY_ABS = (Resolve-Path $ENTRY).Path
$ASSETS_ABS = if (Test-Path $ASSETS) { (Resolve-Path $ASSETS).Path } else { $null }
$WORK_ABS = (Resolve-Path $WORK).Path
$DIST_ABS = (Resolve-Path $DIST).Path
$TMP_ABS  = (Resolve-Path $BUILDTMP).Path

$args = @(
    "-m", "PyInstaller",
    "--onefile",
    "--noconsole",
    "--uac-admin",
    "--name", "ZapretBySlipuzz",
    "--icon", $ICO_ABS,
    "--add-data", ($ICO_ABS + ";."),
    "--add-data", ($PNG_ABS + ";."),
    # Liquid Glass: bundle launcher-src\assets (wallpaper_default.* + custom assets)
    "--add-data", ($(if ($ASSETS_ABS) { $ASSETS_ABS } else { (Join-Path $SRC 'assets') }) + ";assets"),
    "--collect-all", "customtkinter",
    "--collect-all", "pystray",
    "--collect-all", "darkdetect",
    "--collect-all", "websockets",
    "--collect-all", "resvg_py",
    # embedded Flowseal/tg-ws-proxy v1.12.0 engine (tg_engine.py + bundled tg_ws_proxy package)
    "--hidden-import", "tg_engine",
    "--hidden-import", "tg_ws_proxy",
    "--hidden-import", "tg_ws_proxy.tg_ws_proxy",
    "--collect-all", "tg_ws_proxy",
    "--collect-all", "certifi",
    "--collect-all", "cryptography",
    "--collect-all", "httpx",
    "--collect-all", "httpcore",
    "--hidden-import", "h2",
    "--hidden-import", "pystray._win32",
    "--hidden-import", "PIL",
    "--hidden-import", "PIL._tkinter_finder",
    "--hidden-import", "ui.icons",
    "--workpath", $WORK_ABS,
    "--distpath", $DIST_ABS,
    "--specpath", $TMP_ABS,
    "--noconfirm",
    $ENTRY_ABS
)

Write-Host "Running PyInstaller..."
& $PY @PYV @args

$exe = Join-Path $DIST_ABS "ZapretBySlipuzz.exe"
if (-not (Test-Path $exe)) {
    throw "Build failed: $exe not found"
}

# copy final exe to project root
$target = Join-Path $ROOT "ZapretBySlipuzz.exe"
# stop any running instance so the target is not locked, then replace it
try { taskkill /IM ZapretBySlipuzz.exe /F 2>$null | Out-Null } catch {}
try { if (Test-Path $target) { Remove-Item -Force $target -ErrorAction SilentlyContinue } } catch {}
Copy-Item -Force $exe $target

# remove old ZapretGUI.exe
$old = Join-Path $ROOT "ZapretGUI.exe"
if (Test-Path $old) { try { taskkill /IM ZapretGUI.exe /F 2>$null | Out-Null } catch {}; try { Remove-Item -Force $old -ErrorAction SilentlyContinue } catch {} }

# legacy pre-rebrand exe artifacts are gitignored; nothing to clean here.

# Slipuzz Zapret v1.0.0: service.bat is not required; remove it.
$svc = Join-Path $ROOT "service.bat"
if (Test-Path $svc) { Remove-Item -Force $svc -ErrorAction SilentlyContinue }

Write-Host "Copied -> $target"
