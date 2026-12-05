# build.ps1 - Kite Zapret v1.0.0
# Compile Kite Zapret into a single standalone ZapretByKite.exe.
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

New-Item -ItemType Directory -Force -Path $WORK | Out-Null
New-Item -ItemType Directory -Force -Path $DIST | Out-Null
New-Item -ItemType Directory -Force -Path $BUILDTMP | Out-Null

# 1) regenerate kite app icon + Windows folder icons FIRST
& $PY @PYV (Join-Path $SRC "gen_icons.py")

# 2) absolute paths (Resolve-Path) for every PyInstaller location flag
$ICO_ABS  = (Resolve-Path $ICO).Path
$PNG_ABS  = (Resolve-Path $PNG).Path
$ENTRY_ABS = (Resolve-Path $ENTRY).Path
$WORK_ABS = (Resolve-Path $WORK).Path
$DIST_ABS = (Resolve-Path $DIST).Path
$TMP_ABS  = (Resolve-Path $BUILDTMP).Path

$args = @(
    "-m", "PyInstaller",
    "--onefile",
    "--noconsole",
    "--uac-admin",
    "--name", "ZapretByKite",
    "--icon", $ICO_ABS,
    "--add-data", ($ICO_ABS + ";."),
    "--add-data", ($PNG_ABS + ";."),
    "--collect-all", "customtkinter",
    "--collect-all", "pystray",
    "--collect-all", "darkdetect",
    "--collect-all", "websockets",
    "--collect-all", "resvg_py",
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

$exe = Join-Path $DIST_ABS "ZapretByKite.exe"
if (-not (Test-Path $exe)) {
    throw "Build failed: $exe not found"
}

# copy final exe to project root
$target = Join-Path $ROOT "ZapretByKite.exe"
Copy-Item -Force $exe $target

# remove old ZapretGUI.exe
$old = Join-Path $ROOT "ZapretGUI.exe"
if (Test-Path $old) { try { taskkill /IM ZapretGUI.exe /F 2>$null | Out-Null } catch {}; try { Remove-Item -Force $old -ErrorAction SilentlyContinue } catch {} }

# Kite Zapret v1.0.0: service.bat is not required; remove it.
$svc = Join-Path $ROOT "service.bat"
if (Test-Path $svc) { Remove-Item -Force $svc -ErrorAction SilentlyContinue }

Write-Host "Copied -> $target"
