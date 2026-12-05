# build.ps1 - Kite Zapret v1.0.0
# Compile Kite Zapret into a single standalone ZapretByKite.exe.
# Python 3.12 + PyInstaller (--onefile --noconsole --uac-admin).
# All artifacts stay inside launcher-src\ ; final exe copied to zapret root.
# Removes the old ZapretGUI.exe.

$ErrorActionPreference = "Stop"

$SRC = $PSScriptRoot
$ROOT = Split-Path -Parent $SRC
$PY = "py"
$PYV = @("-3.12")

$WORK = Join-Path $SRC "build"
$DIST = Join-Path $SRC "dist"
$BUILDTMP = Join-Path $SRC "_pyinstaller_temp"

New-Item -ItemType Directory -Force -Path $WORK | Out-Null
New-Item -ItemType Directory -Force -Path $DIST | Out-Null

# regenerate kite app icon + Windows folder icons
& $PY @PYV (Join-Path $SRC "gen_icons.py")

$args = @(
    "-m", "PyInstaller",
    "--onefile",
    "--noconsole",
    "--uac-admin",
    "--name", "ZapretByKite",
    "--icon", (Join-Path $SRC "app.ico"),
    "--add-data", ((Join-Path $SRC "app.ico") + ";."),
    "--add-data", ((Join-Path $SRC "app.png") + ";."),
    "--collect-all", "customtkinter",
    "--collect-all", "pystray",
    "--collect-all", "darkdetect",
    "--collect-all", "websockets",
    "--collect-all", "resvg_py",
    "--hidden-import", "pystray._win32",
    "--hidden-import", "PIL",
    "--hidden-import", "PIL._tkinter_finder",
    "--hidden-import", "ui.icons",
    "--workpath", $WORK,
    "--distpath", $DIST,
    "--specpath", $BUILDTMP,
    "--noconfirm",
    (Join-Path $SRC "app.py")
)

Write-Host "Running PyInstaller..."
& $PY @PYV @args

$exe = Join-Path $DIST "ZapretByKite.exe"
if (-not (Test-Path $exe)) {
    throw "Build failed: $exe not found"
}

# copy final exe to zapret root (next to general.bat)
$target = Join-Path $ROOT "ZapretByKite.exe"
Copy-Item -Force $exe $target

# remove old ZapretGUI.exe
$old = Join-Path $ROOT "ZapretGUI.exe"
if (Test-Path $old) { try { taskkill /IM ZapretGUI.exe /F 2>$null | Out-Null } catch {}; try { Remove-Item -Force $old -ErrorAction SilentlyContinue } catch {} }

# Kite Zapret v1.0.0: service.bat is not required by the Python app; remove it.
$svc = Join-Path $ROOT "service.bat"
if (Test-Path $svc) { Remove-Item -Force $svc -ErrorAction SilentlyContinue }

Write-Host "Copied -> $target"
