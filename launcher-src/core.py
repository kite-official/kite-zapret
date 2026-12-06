"""
core.py — backend logic for the Slipuzz Zapret launcher.

Faithful re-implementation (in Python) of the logic from the original
zapret Windows build (v1.10.3):

  * service.bat :service_install argument parser  -> parse_winws_args()
  * service.bat :load_game_filter                -> load_game_filter()
  * service.bat :game_switch                     -> set_game_filter()
  * service.bat :ipset_switch_status / :ipset_switch
  * service.bat :tcp_enable                      -> tcp_enable()
  * service.bat :load_user_lists                 -> load_user_lists()
  * service.bat :service_install / :service_remove (sc.exe)
  * service.bat :hosts_update                    -> check_hosts_update()
  * general*.bat standalone launch               -> start()/stop()

All child processes (winws.exe, sc.exe, ipconfig, netsh, taskkill, ...)
are started with CREATE_NO_WINDOW so no black console windows appear.
"""

from __future__ import annotations

import ctypes
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path
from typing import Callable, Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LOCAL_VERSION = "1.10.3"

# winws.exe arguments that are followed by a separate value
ARGS_WITH_VALUE = {"sni", "host", "altorder"}

# placeholder batch uses while shuffling '!' (delayed expansion)
EXCL_MARK = "EXCL_MARK"

SERVICE_NAME = "zapret"
WINDIVERT_SERVICE = "WinDivert"
WINDIVERT14_SERVICE = "WinDivert14"

# Conflicting services reported by service.bat diagnostics
CONFLICTING_SERVICES = ["GoodbyeDPI", "discordfix_zapret", "winws1", "winws2"]

# ipset "none" sentinel used by original zapret
IPSET_NONE_MARK = "203.0.113.113/32"

# original zapret game-filter defaults
GAME_FILTER_OFF_TCP = "12"
GAME_FILTER_OFF_UDP = "12"
GAME_FILTER_RANGE = "1024-65535"

HOSTS_URL = (
    "https://raw.githubusercontent.com/Flowseal/zapret-discord-youtube/"
    "refs/heads/main/.service/hosts"
)
IPSET_URL = (
    "https://raw.githubusercontent.com/Flowseal/zapret-discord-youtube/"
    "refs/heads/main/.service/ipset-service.txt"
)
UPDATE_VERSION_URL = (
    "https://raw.githubusercontent.com/Flowseal/zapret-discord-youtube/"
    "main/.service/version.txt"
)

# subset of test targets used by `service.bat` / `utils\test zapret.ps1`
TEST_HTTPS_URLS = [
    "https://www.google.com",
    "https://www.youtube.com",
    "https://discord.com",
    "https://www.cloudflare.com",
    "https://www.gstatic.com",
    "https://gateway.discord.gg",
]

# winws.exe process name
WINWS_EXE_NAME = "winws.exe"

# ---------------------------------------------------------------------------
# Windows process helpers (CREATE_NO_WINDOW)
# ---------------------------------------------------------------------------

IS_WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
CREATE_NEW_PROCESS_GROUP = 0x00000200 if IS_WINDOWS else 0


def _startupinfo_hidden() -> "subprocess.STARTUPINFO | None":
    """STARTUPINFO that hides any console window (Windows only)."""
    if not IS_WINDOWS:
        return None
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE  # type: ignore[attr-defined]
    return si


def run_hidden(
    argv: list[str],
    *,
    timeout: Optional[float] = None,
    capture_output: bool = True,
    check: bool = False,
    cwd: Optional[str] = None,
    input_text: Optional[str] = None,
) -> subprocess.CompletedProcess:
    """Run a child process fully hidden (no console window)."""
    creationflags = CREATE_NO_WINDOW
    return subprocess.run(
        argv,
        stdout=subprocess.PIPE if capture_output else None,
        stderr=subprocess.STDOUT if capture_output else None,
        stdin=subprocess.DEVNULL if input_text is None else None,
        input=input_text,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=check,
        cwd=cwd,
        creationflags=creationflags,
        startupinfo=_startupinfo_hidden(),
    )


def popen_hidden(argv: list[str], *, cwd: Optional[str] = None, pipe_output: bool = True) -> subprocess.Popen:
    """Start a background child process fully hidden (no console window)."""
    return subprocess.Popen(
        argv,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE if pipe_output else subprocess.DEVNULL,
        stderr=subprocess.STDOUT if pipe_output else subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP,
        startupinfo=_startupinfo_hidden(),
    )


def commandline_to_argv(cmdline: str) -> list[str]:
    """Split a Windows command-line string into argv (CommandLineToArgvW)."""
    if not cmdline.strip():
        return []
    if IS_WINDOWS:
        shell32 = ctypes.windll.shell32
        shell32.CommandLineToArgvW.restype = ctypes.POINTER(ctypes.c_wchar_p)
        shell32.CommandLineToArgvW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
        argc = ctypes.c_int(0)
        argv_ptr = shell32.CommandLineToArgvW(cmdline, ctypes.byref(argc))
        if not argv_ptr:
            return _split_cmdline_fallback(cmdline)
        try:
            return [argv_ptr[i] for i in range(argc.value)]
        finally:
            ctypes.windll.kernel32.LocalFree(argv_ptr)
    return _split_cmdline_fallback(cmdline)


def _split_cmdline_fallback(cmdline: str) -> list[str]:
    """Best-effort splitter used when CommandLineToArgvW is unavailable."""
    out: list[str] = []
    cur: list[str] = []
    in_quotes = False
    i = 0
    n = len(cmdline)
    while i < n:
        ch = cmdline[i]
        if ch == "\\" and i + 1 < n and cmdline[i + 1] == '"':
            cur.append('"')
            i += 2
            continue
        if ch == '"':
            in_quotes = not in_quotes
            i += 1
            continue
        if ch in " \t" and not in_quotes:
            if cur:
                out.append("".join(cur))
                cur = []
            i += 1
            continue
        cur.append(ch)
        i += 1
    if cur:
        out.append("".join(cur))
    return out


def is_admin() -> bool:
    """True if the current process has administrator rights."""
    if not IS_WINDOWS:
        return os.geteuid() == 0 if hasattr(os, "geteuid") else True
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Zapret root discovery
# ---------------------------------------------------------------------------

def _looks_like_zapret_root(path: Path) -> bool:
    return (path / "bin" / WINWS_EXE_NAME).is_file()


def find_zapret_root(start: Optional[Path] = None) -> Path:
    """Locate the zapret root (folder with bin\\winws.exe + lists)."""
    candidates: list[Path] = []
    if start is not None:
        candidates.append(start)
    # frozen exe location (PyInstaller): sys.executable is the .exe itself
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent)
    try:
        candidates.append(Path(__file__).resolve().parent)
    except Exception:
        pass
    candidates.append(Path.cwd())

    for base in list(candidates):
        try:
            base = base.resolve()
        except Exception:
            continue
        # walk up a few levels
        cur = base
        for _ in range(5):
            if _looks_like_zapret_root(cur):
                return cur
            if cur.parent == cur:
                break
            cur = cur.parent

    # fall back to best guess
    if candidates:
        return candidates[0].resolve()
    return Path.cwd().resolve()


# ---------------------------------------------------------------------------
# Natural sort (matches service.bat's `[Regex]::Replace(name, '(\d+)', padLeft 8)`)
# ---------------------------------------------------------------------------

def natural_key(s: str):
    """Match service.bat: pad each number run to 8 digits, then string-compare."""
    return re.sub(r"(\d+)", lambda m: m.group(1).zfill(8), s.lower())


# ---------------------------------------------------------------------------
# Game filter (service.bat :game_switch_status / :save_game_filter_settings)
# ---------------------------------------------------------------------------

class GameFilter:
    mode: str = "disabled"          # disabled | all | tcp | udp
    tcp_range: str = GAME_FILTER_RANGE
    udp_range: str = GAME_FILTER_RANGE

    @property
    def tcp(self) -> str:
        if self.mode in ("all", "tcp"):
            return self.tcp_range
        return GAME_FILTER_OFF_TCP

    @property
    def udp(self) -> str:
        if self.mode in ("all", "udp"):
            return self.udp_range
        return GAME_FILTER_OFF_UDP

    @property
    def both(self) -> str:
        if self.mode == "all":
            return self.tcp_range
        return GAME_FILTER_OFF_TCP

    @property
    def enabled(self) -> bool:
        return self.mode != "disabled"

    @property
    def status(self) -> str:
        if self.mode == "all":
            return "enabled (TCP and UDP)"
        if self.mode == "tcp":
            return "enabled (TCP)"
        if self.mode == "udp":
            return "enabled (UDP)"
        return "disabled"


def load_game_filter(utils_dir: Path) -> GameFilter:
    """Port of service.bat :game_switch_status."""
    gf = GameFilter()
    flag = utils_dir / "game_filter.enabled"
    if not flag.is_file():
        return gf
    try:
        content = flag.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return gf

    tcp_candidate = ""
    udp_candidate = ""
    mode = "disabled"
    for raw in content.splitlines():
        if "=" not in raw:
            # bare 'all' / 'udp' / 'tcp' switches (service.bat supports these)
            key = raw.strip()
            if key.lower() == "all":
                mode = "all"
            elif key.lower() == "udp":
                mode = "udp"
            elif key.lower() == "tcp":
                mode = "tcp"
            continue
        key, _, value = raw.partition("=")
        key = key.strip().lower()
        value = value.strip()
        if key == "mode":
            mode = value.lower()
        elif key == "all":
            mode = "all"
        elif key == "udp":
            if value == "":
                mode = "udp"
            else:
                udp_candidate = value
        elif key == "tcp":
            if value == "":
                mode = "tcp"
            else:
                tcp_candidate = value

    if _validate_game_filter_range(tcp_candidate):
        gf.tcp_range = _strip_spaces(tcp_candidate)
    if _validate_game_filter_range(udp_candidate):
        gf.udp_range = _strip_spaces(udp_candidate)

    if mode == "all":
        gf.mode = "all"
    elif mode == "tcp":
        gf.mode = "tcp"
    elif mode == "udp":
        gf.mode = "udp"
    else:
        gf.mode = "disabled"
    return gf


def _strip_spaces(s: str) -> str:
    return s.replace(" ", "")


def _validate_game_filter_range(value: str) -> bool:
    """Port of service.bat :validate_game_filter_range / :gf_validate_item."""
    v = (value or "").replace(" ", "")
    if not v:
        return False
    for item in v.split(","):
        if not item:
            return False
        if re.fullmatch(r"[1-9][0-9]*", item):
            start = int(item)
            end = start
        elif re.fullmatch(r"[1-9][0-9]*-[1-9][0-9]*", item):
            a, _, b = item.partition("-")
            start, end = int(a), int(b)
        else:
            return False
        # service.bat rejects numbers with >=6 digits before range check
        if start > 65535 or end > 65535:
            return False
        if start > end:
            return False
    return True


def save_game_filter(utils_dir: Path, gf: GameFilter) -> None:
    """Port of service.bat :save_game_filter_settings."""
    utils_dir.mkdir(parents=True, exist_ok=True)
    flag = utils_dir / "game_filter.enabled"
    # service.bat :save_game_filter_settings writes mode=... (not removing the file)
    mode = gf.mode if gf.enabled else "disabled"
    flag.write_text(
        f"mode={mode}\ntcp={gf.tcp_range}\nudp={gf.udp_range}\n",
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# User lists (service.bat :load_user_lists)
# ---------------------------------------------------------------------------

def load_user_lists(lists_dir: Path) -> None:
    lists_dir.mkdir(parents=True, exist_ok=True)
    ipset_excl = lists_dir / "ipset-exclude-user.txt"
    if not ipset_excl.exists():
        ipset_excl.write_text(IPSET_NONE_MARK + "\n", encoding="utf-8")
    gen = lists_dir / "list-general-user.txt"
    if not gen.exists():
        gen.write_text("# Never leave this file empty\ndomain.example.abc\n", encoding="utf-8")
    excl = lists_dir / "list-exclude-user.txt"
    if not excl.exists():
        excl.write_text("domain.example.abc\n", encoding="utf-8")
    ipset_all = lists_dir / "ipset-all.txt"
    if not ipset_all.exists():
        ipset_all.write_text("", encoding="utf-8")


# ---------------------------------------------------------------------------
# TCP timestamps (service.bat :tcp_enable)
# ---------------------------------------------------------------------------

def tcp_enable(log: Optional[Callable[[str], None]] = None) -> None:
    """netsh interface tcp set global timestamps=enabled (only if not already)."""
    if not IS_WINDOWS:
        return
    try:
        probe = run_hidden(["netsh", "interface", "tcp", "show", "global"], timeout=15)
        out = (probe.stdout or "").lower()
        # check the timestamps line for "enabled"
        timestamps_enabled = any(
            "timestamps" in ln.lower() and "enabled" in ln.lower()
            for ln in (probe.stdout or "").splitlines()
        )
        if timestamps_enabled:
            return
        res = run_hidden(["netsh", "interface", "tcp", "set", "global", "timestamps=enabled"], timeout=15)
        if log:
            log("TCP timestamps enabled" if res.returncode == 0 else "Failed to enable TCP timestamps")
    except Exception as e:  # pragma: no cover
        if log:
            log(f"tcp_enable error: {e}")


# ---------------------------------------------------------------------------
# winws.exe argument parser — faithful port of service.bat :service_install
# ---------------------------------------------------------------------------

def read_text_any(path: Path) -> str:
    """Read a .bat file trying UTF-8 first, then the system codepage."""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp1251", "cp866", "mbcs" if IS_WINDOWS else "latin-1", "latin-1"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="replace")


_PERCENT_RE = re.compile(r"%([^%\s]+)%")


def _expand_percent(line: str, env: dict[str, str]) -> str:
    """Expand %VAR% using env (case-insensitive), like batch percent expansion."""
    def repl(m: re.Match) -> str:
        name = m.group(1)
        return env.get(name.lower(), m.group(0))
    return _PERCENT_RE.sub(repl, line)


def _tokenize_batch(line: str) -> list[str]:
    """Batch `for %%i in (...)` tokenization: split on space, tab, comma, semicolon, '='."""
    # service.bat routes literal `!` through EXCL_MARK then `call set ... ^!` -> `!`
    line = line.replace("^!", "!").replace("^^!", "!")
    return [t for t in re.split(r"[ \t,;=]+", line) if t != ""]


def parse_winws_args(
    bat_path: Path,
    *,
    root: Path,
    bin_dir: Path,
    lists_dir: Path,
    game_filter: GameFilter,
) -> list[str]:
    """
    Faithful port of service.bat's argument extraction.

    Reads `bat_path`, finds the `winws.exe` invocation (including `^`
    continuations), reconstructs arguments exactly like service.bat, and
    returns a ready-to-use argv list for winws.exe (WITHOUT winws.exe itself).

    `mergeargs` state machine (from service.bat):
        2 = just saw a `--param`
        3 = expecting a value for a `sni`/`host`/`altorder` param
        1 = inside a comma list / after `=`
        0 = default
    """
    raw = read_text_any(bat_path)

    root_str = str(root) + os.sep
    bin_str = str(bin_dir) + os.sep
    lists_str = str(lists_dir) + os.sep
    bat_dir = str(bat_path.parent) + os.sep

    env = {
        "bin": bin_str,
        "lists": lists_str,
        "gamefiltertcp": game_filter.tcp,
        "gamefilterudp": game_filter.udp,
        "gamefilter": game_filter.both,
        "~dp0": bat_dir,
        "~n0": bat_path.stem,
        "~f0": str(bat_path),
        "~dpn0": bat_dir + bat_path.stem,
    }

    args = ""                 # accumulating string (like service.bat %args%)
    capture = False
    mergeargs = 0
    first_arg_line = True

    for line in raw.splitlines():
        # `for /f tokens=*` skips blank lines and `eol=;` comment lines
        if line.strip() == "":
            continue
        if line.startswith(";"):
            continue

        # remember original detection on raw line
        if WINWS_EXE_NAME.lower() in line.lower() or WINWS_EXE_NAME in line:
            capture = True
        # service.bat: findstr /i winws.exe
        if re.search(re.escape(WINWS_EXE_NAME), line, re.IGNORECASE):
            capture = True

        if not capture:
            continue

        # service.bat replaces '!' with EXCL_MARK and restores later;
        # Python has no delayed-expansion problem, but we mimic faithfully.
        # line = line.replace("!", EXCL_MARK)

        if first_arg_line:
            # `set "line=!line:*winws.exe"=!"` — strip everything through winws.exe"
            m = re.search(re.escape(WINWS_EXE_NAME) + r'"', line, re.IGNORECASE)
            if m:
                line = line[m.end():]
            first_arg_line = False

        # expand %BIN% %LISTS% %GameFilter*% %~dp0 %~n0 ...
        line = _expand_percent(line, env)

        tokens = _tokenize_batch(line)
        temp_args = ""

        for tok in tokens:
            arg = tok

            # service.bat skips bare `^` / `^^` continuations
            if arg == "^" or arg == "^^":
                continue

            if arg.startswith("--") and mergeargs != 0:
                mergeargs = 0

            if arg.startswith('"'):
                # strip surrounding quotes
                if len(arg) >= 2 and arg.endswith('"'):
                    arg = arg[1:-1]
                else:
                    arg = arg[1:]
                if ":" in arg:
                    arg = '"' + arg + '"'
                elif arg.startswith("@"):
                    arg = '"@' + bat_dir + arg[1:] + '"'
                else:
                    arg = '"' + bat_dir + arg + '"'

            if mergeargs == 1:
                temp_args = temp_args + "," + arg
            elif mergeargs == 3:
                temp_args = temp_args + "=" + arg
                mergeargs = 1
            else:
                temp_args = temp_args + " " + arg

            if arg.startswith("--"):
                mergeargs = 2
            elif mergeargs >= 1:
                if mergeargs == 2:
                    mergeargs = 1
                if arg.lower() in ARGS_WITH_VALUE:
                    mergeargs = 3

        if temp_args != "":
            args = args + " " + temp_args

    # restore EXCL_MARK -> '!'  (we never inserted it, but harmless)
    args = args.replace(EXCL_MARK, "!")
    # service.bat emits a leading space; argv split handles it
    argv = commandline_to_argv(args)
    return argv


def winws_command_for(bat_path: Path, *, root: Path, bin_dir: Path, lists_dir: Path,
                      game_filter: GameFilter, quic_reset: bool = True) -> list[str]:
    """Full argv for winws.exe (executable first)."""
    args = parse_winws_args(bat_path, root=root, bin_dir=bin_dir, lists_dir=lists_dir,
                            game_filter=game_filter)
    argv = [str(bin_dir / WINWS_EXE_NAME), *args]
    # QUIC reset toggle: ensure UDP 443 filtering rule is present
    if quic_reset and not _has_udp443_filter(argv):
        argv = _inject_quic_reset(argv, bin_dir, lists_dir)
    return argv


# ---------------------------------------------------------------------------
# Service control (sc.exe) — service.bat :service_install / :service_remove
# ---------------------------------------------------------------------------

def _sc(argv: list[str], timeout: float = 20.0) -> subprocess.CompletedProcess:
    return run_hidden(["sc.exe", *argv], timeout=timeout)


def service_state(name: str) -> Optional[str]:
    """Return service STATE string (RUNNING/STOPPED/...) or None if not installed."""
    try:
        res = _sc(["query", name], timeout=15)
    except Exception:
        return None
    if res.returncode != 0:
        return None
    text = res.stdout or ""
    # sc.exe localizes the label (e.g. STATE / СОСТОЯНИЕ) but emits English
    # state keywords; match them directly.
    m = re.search(
        r"\b(RUNNING|STOPPED|START_PENDING|STOP_PENDING|PAUSED|"
        r"PAUSE_PENDING|CONTINUE_PENDING|SHUTDOWN_PENDING)\b",
        text, re.IGNORECASE,
    )
    if m:
        return m.group(1).upper()
    return None


def service_exists(name: str) -> bool:
    try:
        res = _sc(["query", name], timeout=15)
    except Exception:
        return False
    return res.returncode == 0


def winws_running() -> bool:
    """tasklist /FI IMAGENAME eq winws.exe (no console)."""
    if not IS_WINDOWS:
        try:
            r = subprocess.run(["pgrep", "-x", "winws"], capture_output=True)
            return r.returncode == 0
        except Exception:
            return False
    try:
        res = run_hidden(["tasklist", "/FI", f"IMAGENAME eq {WINWS_EXE_NAME}", "/NH"], timeout=15)
        return WINWS_EXE_NAME.lower() in (res.stdout or "").lower()
    except Exception:
        return False


def kill_winws() -> None:
    """taskkill /IM winws.exe /F (no console)."""
    if IS_WINDOWS:
        try:
            run_hidden(["taskkill", "/IM", WINWS_EXE_NAME, "/F"], timeout=15)
        except Exception:
            pass


def _quote_arg_for_cmdline(a: str) -> str:
    if a == "":
        return '""'
    if any(c in a for c in ' \t"'):
        return '"' + a.replace('"', '\\"') + '"'
    return a


def install_service(strategy_bat: Path, *, root: Path, bin_dir: Path, lists_dir: Path,
                    game_filter: GameFilter, log: Optional[Callable[[str], None]] = None) -> bool:
    """Port of service.bat :service_install — create the `zapret` Windows service."""
    if not IS_WINDOWS:
        return False
    winws = bin_dir / WINWS_EXE_NAME
    args = parse_winws_args(strategy_bat, root=root, bin_dir=bin_dir, lists_dir=lists_dir,
                            game_filter=game_filter)
    binpath = '"' + str(winws) + '"' + "".join(" " + _quote_arg_for_cmdline(a) for a in args)

    tcp_enable(log)

    try:
        _sc(["stop", SERVICE_NAME], timeout=15)
    except Exception:
        pass
    try:
        _sc(["delete", SERVICE_NAME], timeout=15)
    except Exception:
        pass

    res = _sc(["create", SERVICE_NAME, "binPath=", binpath, "DisplayName=", SERVICE_NAME,
               "start=", "auto"], timeout=20)
    if log:
        log(f"sc create {SERVICE_NAME} -> rc={res.returncode}")
    _sc(["description", SERVICE_NAME, "Zapret DPI bypass software"], timeout=15)
    started = _sc(["start", SERVICE_NAME], timeout=20)
    if log:
        log(f"sc start {SERVICE_NAME} -> rc={started.returncode}")

    # reg add HKLM\...\zapret /v zapret-discord-youtube /t REG_SZ /d <name> /f
    try:
        run_hidden([
            "reg", "add", r"HKLM\System\CurrentControlSet\Services\zapret",
            "/v", "zapret-discord-youtube", "/t", "REG_SZ", "/d", strategy_bat.stem, "/f",
        ], timeout=15)
    except Exception:
        pass

    return res.returncode == 0


def _stop_delete_service(name: str, log: Optional[Callable[[str], None]] = None) -> None:
    try:
        if service_exists(name):
            # original service.bat uses `net stop`
            run_hidden(["net.exe", "stop", name], timeout=15)
            if service_exists(name):
                _sc(["delete", name], timeout=15)
                if log:
                    log(f"service {name}: removed")
        else:
            if log:
                log(f"service {name}: not installed")
    except Exception as e:
        if log:
            log(f"service {name}: {e}")


def remove_services(log: Optional[Callable[[str], None]] = None) -> None:
    """Port of service.bat :service_remove + global cleanup."""
    if not IS_WINDOWS:
        return
    # zapret
    _stop_delete_service(SERVICE_NAME, log)
    # kill standalone winws
    kill_winws()
    # WinDivert
    if service_exists(WINDIVERT_SERVICE):
        run_hidden(["net.exe", "stop", WINDIVERT_SERVICE], timeout=15)
        if service_exists(WINDIVERT_SERVICE):
            _sc(["delete", WINDIVERT_SERVICE], timeout=15)
        if log:
            log("service WinDivert: removed")
    # WinDivert14
    try:
        run_hidden(["net.exe", "stop", WINDIVERT14_SERVICE], timeout=15)
        _sc(["delete", WINDIVERT14_SERVICE], timeout=15)
    except Exception:
        pass


def global_cleanup(log: Optional[Callable[[str], None]] = None) -> None:
    """«Глобальная очистка служб»: stop+delete zapret & WinDivert, kill winws."""
    remove_services(log)


# ---------------------------------------------------------------------------
# IPSet filter (service.bat :ipset_switch_status / :ipset_switch)
# ---------------------------------------------------------------------------

def _read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []


def ipset_status(lists_dir: Path) -> str:
    """Return 'any' | 'none' | 'loaded'."""
    list_file = lists_dir / "ipset-all.txt"
    lines = _read_lines(list_file)
    # `type file | find /c /v ""` counts lines; empty file -> 0
    count = len(lines)
    if count == 0:
        return "any"
    # findstr /C:"203.0.113.113/32"
    try:
        text = list_file.read_text(encoding="utf-8", errors="replace")
    except Exception:
        text = ""
    if IPSET_NONE_MARK in text:
        return "none"
    return "loaded"


def set_ipset_mode(lists_dir: Path, mode: str) -> None:
    """Cycle to `mode` in {none, any, loaded} like service.bat :ipset_switch."""
    lists_dir.mkdir(parents=True, exist_ok=True)
    list_file = lists_dir / "ipset-all.txt"
    backup = lists_dir / "ipset-all.txt.backup"
    current = ipset_status(lists_dir)

    if mode == "none":
        # loaded -> none : backup current list, write sentinel
        if current == "loaded":
            try:
                shutil.copyfile(list_file, backup)
            except Exception:
                pass
        list_file.write_text(IPSET_NONE_MARK + "\n", encoding="utf-8")

    elif mode == "any":
        # none -> any : empty file
        list_file.write_text("", encoding="utf-8")

    elif mode == "loaded":
        # restore backup (copy, keep backup for future restores)
        if backup.exists():
            try:
                shutil.copyfile(str(backup), str(list_file))
            except Exception:
                pass
        # else nothing to restore

    # also allow forcing loaded->loaded no-op etc.


def update_ipset_list(lists_dir: Path, url: str = IPSET_URL, timeout: float = 15.0) -> bool:
    """Port of service.bat :ipset_update (curl/Invoke-WebRequest -> urllib)."""
    list_file = lists_dir / "ipset-all.txt"
    try:
        req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return False
            data = resp.read()
        lists_dir.mkdir(parents=True, exist_ok=True)
        list_file.write_bytes(data)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# DNS / hosts
# ---------------------------------------------------------------------------

def flush_dns(log: Optional[Callable[[str], None]] = None) -> bool:
    """ipconfig /flushdns (no console window)."""
    if not IS_WINDOWS:
        return True
    try:
        res = run_hidden(["ipconfig", "/flushdns"], timeout=15)
        if log:
            log((res.stdout or "").strip() or "DNS cache cleared")
        return res.returncode == 0
    except Exception as e:
        if log:
            log(f"flush_dns error: {e}")
        return False


def _system_hosts_path() -> Path:
    sysroot = os.environ.get("SystemRoot", r"C:\Windows")
    return Path(sysroot) / "System32" / "drivers" / "etc" / "hosts"


def check_hosts_update(timeout: float = 12.0) -> dict:
    """
    Port of service.bat :hosts_update.

    Downloads reference hosts, checks first/last non-empty lines are present
    in the system hosts file. Returns dict(status=..., needs_update=bool, ...)
    """
    result = {
        "ok": False,
        "needs_update": False,
        "message": "",
        "first_line": "",
        "last_line": "",
        "hosts_file": str(_system_hosts_path()),
        "temp_file": "",
        "url": HOSTS_URL,
    }
    tmp = None
    try:
        # cache buster like `%RANDOM%%RANDOM%%RANDOM%`
        buster = f"?t={os.urandom(6).hex()}"
        req = urllib.request.Request(HOSTS_URL + buster, headers={"Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        temp_dir = os.environ.get("TEMP") or os.environ.get("TMP") or "."
        tmp = Path(temp_dir) / "zapret_hosts.txt"
        tmp.write_bytes(data)
        result["temp_file"] = str(tmp)
    except Exception as e:
        result["message"] = f"Не удалось скачать hosts из репозитория: {e}"
        result["url"] = HOSTS_URL
        return result

    # first/last non-empty lines
    lines = [ln for ln in data.decode("utf-8", errors="replace").splitlines() if ln.strip() != ""]
    first = lines[0] if lines else ""
    last = lines[-1] if lines else ""
    result["first_line"] = first
    result["last_line"] = last

    hosts_text = ""
    hf = _system_hosts_path()
    try:
        hosts_text = hf.read_text(encoding="utf-8", errors="replace")
    except Exception:
        pass

    needs = False
    if first and first not in hosts_text:
        needs = True
    if last and last not in hosts_text:
        needs = True
    result["ok"] = True
    result["needs_update"] = needs
    result["message"] = ("Hosts file needs to be updated" if needs else "Hosts file is up to date")
    return result


def open_hosts_editor(temp_file: str, hosts_file: str) -> None:
    """`start notepad tmp` + `explorer /select,hosts` (no console)."""
    if not IS_WINDOWS:
        return
    try:
        popen_hidden(["notepad", temp_file], pipe_output=False)
    except Exception:
        try:
            os.startfile(temp_file)  # type: ignore[attr-defined]
        except Exception:
            pass
    try:
        popen_hidden(["explorer", f"/select,{hosts_file}"], pipe_output=False)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Diagnostics (service.bat :service_status / :service_diagnostics subset)
# ---------------------------------------------------------------------------

def diagnostics(root: Path) -> dict:
    info = {
        "winws_running": winws_running(),
        "windivert_state": service_state(WINDIVERT_SERVICE),
        "zapret_state": service_state(SERVICE_NAME),
        "windivert_installed": service_exists(WINDIVERT_SERVICE),
        "zapret_installed": service_exists(SERVICE_NAME),
        "windivert64_sys": (root / "bin" / "WinDivert64.sys").is_file(),
        "bfe_running": (service_state("BFE") == "RUNNING"),
        "conflicts": [],
        "admin": is_admin(),
    }
    for svc in CONFLICTING_SERVICES:
        if service_exists(svc):
            info["conflicts"].append(svc)
    return info


# ---------------------------------------------------------------------------
# The main controller object used by the GUI
# ---------------------------------------------------------------------------

class ZapretCore:
    def __init__(self, root: Optional[Path] = None, log: Optional[Callable[[str], None]] = None):
        self.root = find_zapret_root(root)
        self.bin = self.root / "bin"
        self.lists = self.root / "lists"
        self.utils = self.root / "utils"
        self.winws = self.bin / WINWS_EXE_NAME
        self._log_cb = log or (lambda msg: None)
        self._proc: Optional[subprocess.Popen] = None
        self._reader: Optional[threading.Thread] = None
        self.current_strategy: Optional[str] = None
        self.quic_reset: bool = True
        self.lock = threading.RLock()

    # -- logging ----------------------------------------------------------
    def log(self, msg: str) -> None:
        try:
            self._log_cb(msg)
        except Exception:
            pass

    # -- strategies -------------------------------------------------------
    def list_strategies(self) -> list[Path]:
        """All general*.bat in zapret root, natural-sorted."""
        try:
            files = [p for p in self.root.glob("general*.bat") if p.is_file()]
        except Exception:
            files = []
        return sorted(files, key=lambda p: natural_key(p.name))

    def strategy_display_name(self, p: Path) -> str:
        """Pretty name without .bat."""
        return p.stem

    def ensure_user_lists(self) -> None:
        load_user_lists(self.lists)

    def game_filter(self) -> GameFilter:
        return load_game_filter(self.utils)

    def set_game_filter_enabled(self, enabled: bool) -> None:
        gf = self.game_filter()
        gf.mode = "all" if enabled else "disabled"
        save_game_filter(self.utils, gf)

    def set_game_filter_mode(self, mode: str) -> None:
        gf = self.game_filter()
        gf.mode = mode
        save_game_filter(self.utils, gf)

    def ipset_mode(self) -> str:
        return ipset_status(self.lists)

    def set_ipset_mode(self, mode: str) -> None:
        set_ipset_mode(self.lists, mode)

    # -- lifecycle --------------------------------------------------------
    def is_running(self) -> bool:
        with self.lock:
            proc_alive = self._proc is not None and self._proc.poll() is None
        return proc_alive or winws_running()

    def _start_reader(self, proc: subprocess.Popen) -> None:
        def _read():
            try:
                assert proc.stdout is not None
                for line in proc.stdout:
                    line = line.rstrip("\r\n")
                    if line:
                        self.log(line)
            except Exception:
                pass
        t = threading.Thread(target=_read, daemon=True)
        t.start()
        self._reader = t

    def start(self, strategy_bat: Path) -> bool:
        """Start winws.exe hidden for the given strategy (standalone mode)."""
        with self.lock:
            self.stop()
            self.ensure_user_lists()
            tcp_enable(self.log)
            gf = self.game_filter()
            argv = winws_command_for(
                strategy_bat, root=self.root, bin_dir=self.bin,
                lists_dir=self.lists, game_filter=gf, quic_reset=self.quic_reset,
            )
            if not Path(argv[0]).is_file():
                self.log(f"winws.exe not found: {argv[0]}")
                return False
            self.log("start: " + " ".join(argv))
            try:
                proc = popen_hidden(argv, cwd=str(self.bin), pipe_output=True)
            except Exception as e:
                self.log(f"failed to start winws.exe: {e}")
                return False
            self._proc = proc
            self.current_strategy = strategy_bat.stem
            self._start_reader(proc)
            return True

    def stop(self) -> None:
        with self.lock:
            proc = self._proc
            self._proc = None
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except Exception:
                        proc.kill()
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
            self.current_strategy = None
        kill_winws()

    def restart(self, strategy_bat: Path) -> bool:
        self.stop()
        return self.start(strategy_bat)

    # -- service mode -----------------------------------------------------
    def install_service(self, strategy_bat: Path) -> bool:
        gf = self.game_filter()
        return install_service(strategy_bat, root=self.root, bin_dir=self.bin,
                               lists_dir=self.lists, game_filter=gf, log=self.log)

    def remove_services(self) -> None:
        remove_services(self.log)

    def global_cleanup(self) -> None:
        with self.lock:
            self._proc = None
        global_cleanup(self.log)

    def diagnostics(self) -> dict:
        return diagnostics(self.root)

    # -- filters ----------------------------------------------------------
    def flush_dns(self) -> bool:
        return flush_dns(self.log)

    def check_hosts_update(self) -> dict:
        return check_hosts_update()

    def tcp_enable(self) -> None:
        tcp_enable(self.log)


import time  # noqa


# ===========================================================================
# Slipuzz Zapret v2.0 — built-in local SOCKS5 proxy for Telegram (asyncio, no deps)
# ===========================================================================

import asyncio
import json
import socket
import struct
import zipfile

DEFAULT_TG_PROXY_PORT = 1080


class TgProxy:
    """Lightweight local SOCKS5 proxy (RFC 1928) on 127.0.0.1.

    - no-authentication
    - CONNECT (TCP) relay
    - UDP ASSOCIATE (basic SOCKS5 UDP relay)
    Runs its own asyncio event loop in a daemon thread. No external deps.
    """

    def __init__(self, host="127.0.0.1", port=DEFAULT_TG_PROXY_PORT, log=None):
        self.host = host
        self.port = int(port)
        self._log = log or (lambda m: None)
        self._loop = None
        self._thread = None
        self._server = None
        self._running = False

    @property
    def is_running(self):
        return self._running

    def log(self, msg):
        try:
            self._log(msg)
        except Exception:
            pass

    def start(self, port=None):
        if self._running:
            return True
        if port is not None:
            self.port = int(port)
        try:
            self._loop = asyncio.new_event_loop()
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
            self._thread.start()
            deadline = time.monotonic() + 5.0
            while not self._running and self._thread.is_alive():
                if time.monotonic() > deadline:
                    break
                time.sleep(0.02)
            if not self._running:
                if self._thread.is_alive():
                    self.stop()
                return False
            return True
        except Exception as e:
            self.log(f"TG proxy start error: {e}")
            return False

    def _run_loop(self):
        loop = self._loop
        asyncio.set_event_loop(loop)

        async def _start():
            self._server = await asyncio.start_server(self._handle_client, self.host, self.port)

        try:
            loop.run_until_complete(_start())
        except Exception as e:
            self.log(f"TG proxy bind error on {self.host}:{self.port}: {e}")
            try:
                loop.close()
            except Exception:
                pass
            return
        self._running = True
        self.log(f"TG proxy SOCKS5 listening on {self.host}:{self.port}")
        loop.run_forever()

    def stop(self):
        if not self._running and self._loop is None:
            return
        loop = self._loop
        if loop is not None and self._running:
            try:
                asyncio.run_coroutine_threadsafe(self._shutdown(), loop).result(timeout=5)
            except Exception:
                pass
            try:
                loop.call_soon_threadsafe(loop.stop)
            except Exception:
                pass
        self._running = False
        self._loop = None
        self._server = None
        self.log("TG proxy stopped")

    async def _shutdown(self):
        if self._server is not None:
            self._server.close()
            try:
                await self._server.wait_closed()
            except Exception:
                pass

    async def _handle_client(self, reader, writer):
        up_w = None
        try:
            hdr = await reader.readexactly(2)
            ver, nmethods = hdr[0], hdr[1]
            if ver != 5:
                writer.close()
                return
            await reader.readexactly(nmethods)
            writer.write(b"\x05\x00")  # no authentication
            await writer.drain()

            req = await reader.readexactly(4)
            _ver, cmd, _rsv, atyp = req[0], req[1], req[2], req[3]
            host, port = await self._read_addr(reader, atyp)

            if cmd == 1:  # CONNECT
                is_tg = _is_telegram_ip(host)
                self.log(f"TG proxy CONNECT {host}:{port}" + (" [Telegram DC]" if is_tg else ""))
                writer.write(b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00")  # SOCKS5 success
                await writer.drain()

                # ---- Primary mode: MTProto-over-WSS bridge (tg-ws-proxy) ----
                # Telegram IPv6 DCs are routed through the IPv4 WSS bridge;
                # we never open a direct IPv6 socket (avoids WinError 1231
                # when the provider has no IPv6).
                if is_tg:
                    bridged = await self._wss_bridge(reader, writer, host, port)
                    if bridged:
                        return
                    self.log(f"TG proxy: WSS unavailable for {host}, falling back to TCP fragmentation")

                # ---- Fallback / normal mode ----
                if is_tg and _is_telegram_ipv6(host):
                    # don't attempt a direct IPv6 socket for Telegram
                    self.log(f"TG proxy: not opening direct IPv6 socket to {host}; WSS bridge required")
                    return
                try:
                    up_r, up_w = await asyncio.open_connection(host, port)
                except Exception as e:
                    self.log(f"TG proxy connect {host}:{port} failed: {e}")
                    return

                _set_nodelay(writer)
                _set_nodelay(up_w)
                if is_tg:
                    await self._relay_tcp_fragmented(reader, writer, up_r, up_w)
                else:
                    await self._relay_tcp(reader, writer, up_r, up_w)
                try:
                    up_w.close()
                except Exception:
                    pass
                up_w = None
                return

            if cmd == 3:  # UDP ASSOCIATE
                await self._udp_associate(reader, writer)
                return

            writer.write(b"\x05\x07\x00\x01\x00\x00\x00\x00\x00\x00")
            await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionResetError, BrokenPipeError):
            pass
        except Exception as e:
            self.log(f"TG proxy client error: {e}")
        finally:
            try:
                if up_w is not None:
                    up_w.close()
            except Exception:
                pass
            try:
                writer.close()
            except Exception:
                pass

    async def _read_addr(self, reader, atyp):
        if atyp == 1:
            raw = await reader.readexactly(4)
            host = socket.inet_ntoa(raw)
        elif atyp == 3:
            ln = (await reader.readexactly(1))[0]
            name = await reader.readexactly(ln)
            host = name.decode("idna") if name.isascii() else name.decode("utf-8", errors="replace")
        elif atyp == 4:
            raw = await reader.readexactly(16)
            host = socket.inet_ntop(socket.AF_INET6, raw)
        else:
            raise ValueError(f"unknown ATYP {atyp}")
        port = struct.unpack("!H", await reader.readexactly(2))[0]
        return host, port

    async def _relay_tcp(self, client_r, client_w, up_r, up_w):
        async def pump(src, dst):
            try:
                while True:
                    data = await src.read(65536)
                    if not data:
                        break
                    dst.write(data)
                    await dst.drain()
            except (ConnectionResetError, BrokenPipeError):
                pass
            except Exception:
                pass
            finally:
                try:
                    if dst.can_write_eof():
                        dst.write_eof()
                except Exception:
                    pass
        await asyncio.gather(pump(client_r, up_w), pump(up_r, client_w))

    async def _wss_bridge(self, client_r, client_w, host, port) -> bool:
        """MTProto-over-WSS bridge to Telegram WebSocket gateways (tg-ws-proxy).

        Establishes TLS + WebSocket (`Sec-WebSocket-Protocol: binary`) to
        kwsN.web.telegram.org/apiws for the target DC, then forwards binary
        MTProto packets in both directions. Returns False if WSS unavailable.

        Telegram IPv6 targets are bridged over IPv4 WSS (family=AF_INET);
        no direct IPv6 socket is opened. Connection kwargs include
        origin=https://web.telegram.org, a browser UA, family=AF_INET,
        open_timeout=8. Falls back through kwsN-1 then per-DC hosts
        (pluto/venus/aurora/vesta/flora.web.telegram.org).
        """
        try:
            import websockets  # type: ignore
        except Exception:
            self.log("TG proxy: 'websockets' not available, cannot use WSS bridge")
            return False

        dc = _detect_dc(host)
        candidates = _kws_candidates(dc)
        _set_nodelay(client_w)

        UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        ORIGIN = "https://web.telegram.org"

        last_err = None
        for kws in candidates:
            uri = f"wss://{kws}/apiws"
            try:
                async with websockets.connect(
                    uri,
                    subprotocols=["binary"],
                    origin=ORIGIN,
                    user_agent_header=UA,
                    family=socket.AF_INET,   # IPv4 only for kws (avoids WinError 1231)
                    open_timeout=8,
                    close_timeout=3,
                    max_size=None,
                    ping_interval=None,
                ) as ws:
                    # [WSS -> kwsN] working mode logged for diagnostics
                    self.log(f"[WSS -> {kws}] {host}:{port} DC{dc} bridged")

                    async def client_to_ws():
                        try:
                            while True:
                                data = await client_r.read(65536)
                                if not data:
                                    break
                                await ws.send(data)
                        except (ConnectionResetError, BrokenPipeError):
                            pass
                        except Exception:
                            pass

                    async def ws_to_client():
                        try:
                            async for msg in ws:
                                if isinstance(msg, str):
                                    msg = msg.encode("utf-8", errors="ignore")
                                if not msg:
                                    continue
                                client_w.write(msg)
                                await client_w.drain()
                        except (ConnectionResetError, BrokenPipeError):
                            pass
                        except Exception:
                            pass

                    t1 = asyncio.ensure_future(client_to_ws())
                    t2 = asyncio.ensure_future(ws_to_client())
                    try:
                        await asyncio.wait({t1, t2}, return_when=asyncio.FIRST_COMPLETED)
                    finally:
                        for t in (t1, t2):
                            t.cancel()
                return True
            except Exception as e:
                last_err = e
                self.log(f"TG proxy: WSS {kws} failed: {e}; trying next")

        self.log(f"TG proxy: WSS bridge exhausted for DC{dc} ({host}); last error: {last_err}")
        return False

    async def _relay_tcp_fragmented(self, client_r, client_w, up_r, up_w) -> None:
        """Fallback DPI bypass: relay normally, but split the FIRST outgoing
        handshake packet into tiny 1-2 byte fragments with TCP_NODELAY +
        micro-pause so DPI cannot match the signature. Then relay normally."""
        _set_nodelay(client_w); _set_nodelay(up_w)

        async def client_to_up():
            try:
                first = True
                while True:
                    data = await client_r.read(65536)
                    if not data:
                        break
                    if first and len(data) > 0:
                        first = False
                        # fragment first packet into 1-2 byte chunks
                        i = 0
                        n = len(data)
                        while i < n:
                            piece = data[i:i + 2]
                            up_w.write(piece)
                            await up_w.drain()
                            await asyncio.sleep(0.001)  # micro-pause
                            i += 2
                    else:
                        up_w.write(data)
                        await up_w.drain()
            except (ConnectionResetError, BrokenPipeError):
                pass
            except Exception:
                pass
            finally:
                try:
                    if up_w.can_write_eof():
                        up_w.write_eof()
                except Exception:
                    pass

        async def up_to_client():
            try:
                while True:
                    data = await up_r.read(65536)
                    if not data:
                        break
                    client_w.write(data)
                    await client_w.drain()
            except (ConnectionResetError, BrokenPipeError):
                pass
            except Exception:
                pass

        await asyncio.gather(client_to_up(), up_to_client())

    async def _udp_associate(self, reader, writer):
        loop = asyncio.get_event_loop()
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.bind((self.host, 0))
        udp.setblocking(False)
        bound = udp.getsockname()
        writer.write(b"\x05\x00\x00\x01" + socket.inet_aton(self.host) + struct.pack("!H", bound[1]))
        await writer.drain()

        client_addr = None
        out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        out.bind((self.host, 0))
        out.setblocking(False)

        async def udp_loop():
            nonlocal client_addr
            while self._running:
                try:
                    data, addr = await loop.sock_recvfrom(udp, 65535)
                except Exception:
                    await asyncio.sleep(0.01)
                    continue
                if len(data) < 4 or data[2] != 0:
                    continue
                client_addr = addr
                atyp = data[3]
                try:
                    if atyp == 1:
                        host = socket.inet_ntoa(data[4:8]); idx = 8
                    elif atyp == 3:
                        ln = data[4]; raw = data[5:5 + ln]; host = raw.decode("idna") if raw.isascii() else raw.decode("utf-8", errors="replace"); idx = 5 + ln
                    elif atyp == 4:
                        host = socket.inet_ntop(socket.AF_INET6, data[4:20]); idx = 20
                    else:
                        continue
                    tport = struct.unpack("!H", data[idx:idx + 2])[0]
                    payload = data[idx + 2:]
                except Exception:
                    continue
                try:
                    await loop.sock_sendto(out, payload, (host, tport))
                    resp = await asyncio.wait_for(loop.sock_recv(out, 65535), timeout=5.0)
                except Exception:
                    continue
                header = b"\x00\x00\x00" + b"\x01" + socket.inet_aton("0.0.0.0") + struct.pack("!H", 0)
                try:
                    await loop.sock_sendto(udp, header + resp, client_addr)
                except Exception:
                    pass

        try:
            task = asyncio.ensure_future(udp_loop())
            await reader.read()
        finally:
            task.cancel()
            udp.close()
            out.close()


# ===========================================================================
# Slipuzz Zapret v2.0 — core update from GitHub (Flowseal/zapret-discord-youtube)
# ===========================================================================

GITHUB_REPO = "Flowseal/zapret-discord-youtube"
GITHUB_API_LATEST = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
CORE_VERSION = LOCAL_VERSION

_PRESERVE_EXACT = {"gui-config.json", "zapretbyslipuzz.exe", "zapretgui.exe"}
_PRESERVE_SUFFIX = "-user.txt"


def _http_get(url, timeout=15.0, headers=None):
    h = {"User-Agent": "SlipuzzZapret/2.0", "Accept": "application/vnd.github+json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _version_tuple(v):
    v = (v or "").strip().lstrip("vV").strip()
    parts = re.split(r"[.\-+]", v)
    out = []
    for p in parts:
        num = re.match(r"\d+", p)
        out.append(int(num.group(0)) if num else 0)
    while len(out) < 3:
        out.append(0)
    return tuple(out[:3])


def compare_versions(current, latest):
    a, b = _version_tuple(current), _version_tuple(latest)
    return (a > b) - (a < b)


def _is_major_upgrade(current, latest):
    return _version_tuple(latest)[0] > _version_tuple(current)[0]


def check_core_update(current_version=None, timeout=15.0):
    current = current_version or CORE_VERSION
    result = {
        "ok": False, "current_version": current, "latest_version": None, "tag": None,
        "update_available": False, "major_upgrade": False, "download_url": None,
        "asset_name": None, "zipball_url": None, "release_url": None, "notes": "", "message": "",
    }
    try:
        data = json.loads(_http_get(GITHUB_API_LATEST, timeout=timeout).decode("utf-8", errors="replace"))
    except Exception as e:
        result["message"] = f"Не удалось проверить обновления: {e}"
        return result

    tag = data.get("tag_name") or data.get("name") or ""
    latest = tag.lstrip("vV").strip()
    result["ok"] = True
    result["tag"] = tag
    result["latest_version"] = latest
    result["release_url"] = data.get("html_url")
    result["notes"] = (data.get("body") or "")[:4000]
    result["zipball_url"] = data.get("zipball_url")

    assets = data.get("assets") or []
    zip_assets = [a for a in assets if str(a.get("name", "")).lower().endswith(".zip")]
    chosen = zip_assets[0] if zip_assets else None
    if chosen:
        result["download_url"] = chosen.get("browser_download_url")
        result["asset_name"] = chosen.get("name")
    elif result["zipball_url"]:
        result["download_url"] = result["zipball_url"]

    result["update_available"] = compare_versions(current, latest) < 0
    result["major_upgrade"] = _is_major_upgrade(current, latest)
    if result["update_available"]:
        result["message"] = f"Доступно обновление ядра: {latest} (текущая {current})"
    else:
        result["message"] = f"Установлена актуальная версия: {current}"
    return result


def _is_preserved(rel):
    name = rel.replace("\\", "/").lower().lstrip("/")
    base = name.rsplit("/", 1)[-1]
    if name in _PRESERVE_EXACT or base in _PRESERVE_EXACT:
        return True
    if base.endswith(_PRESERVE_SUFFIX):
        return True
    if name.startswith("launcher-src/"):
        return True
    if base.endswith(".backup"):
        return True
    return False


def apply_core_update(root, download_url, *, log=None, confirm_major=False,
                      current_version=None, latest_version=None):
    log = log or (lambda m: None)
    root = Path(root)
    result = {"ok": False, "message": "", "extracted": 0, "skipped_preserved": 0, "major": False}

    if not download_url:
        result["message"] = "Нет ссылки на скачивание."
        return result

    if current_version and latest_version and _is_major_upgrade(current_version, latest_version):
        result["major"] = True
        if not confirm_major:
            result["message"] = ("Обнаружено крупное обновление (v%s). Требуется подтверждение."
                                 % latest_version)
            return result

    tmp = Path(os.environ.get("TEMP") or os.environ.get("TMP") or ".") / "slipuzzzapret_update"
    try:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)

        zip_path = tmp / "update.zip"
        log(f"Скачивание {download_url}")
        zip_path.write_bytes(_http_get(download_url, timeout=60))

        extract_dir = tmp / "extract"
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)

        src_root = extract_dir
        entries = [p for p in extract_dir.iterdir()]
        if len(entries) == 1 and entries[0].is_dir():
            src_root = entries[0]

        has_winws2 = any(p.name.lower() == "winws2.exe" for p in src_root.rglob("*"))
        if has_winws2:
            result["major"] = True
            if not confirm_major:
                result["message"] = ("Свежая сборка использует winws2.exe (v2.x). "
                                     "Требуется подтверждение крупного обновления.")
                return result

        for item in src_root.rglob("*"):
            if item.is_dir():
                continue
            rel = item.relative_to(src_root).as_posix()
            dest = root / rel
            if _is_preserved(rel):
                result["skipped_preserved"] += 1
                continue
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dest)
                result["extracted"] += 1
            except Exception as e:
                log(f"Не удалось скопировать {rel}: {e}")

        result["ok"] = True
        result["message"] = f"Обновлено файлов: {result['extracted']}, сохранено пользовательских: {result['skipped_preserved']}"
        log(result["message"])
    except Exception as e:
        result["message"] = f"Ошибка обновления: {e}"
        log(result["message"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return result


# ---------------------------------------------------------------------------
# Slipuzz Zapret v2.0 — domain list cleaning / sorting (used by the lists editor)
# ---------------------------------------------------------------------------

def _clean_domain_token(line: str) -> str:
    s = (line or "").strip()
    if not s or s.startswith("#"):
        return ""
    low = s.lower()
    for prefix in ("http://", "https://", "ftp://", "ws://", "wss://"):
        if low.startswith(prefix):
            s = s[len(prefix):]; low = s.lower()
    if low.startswith("www."):
        s = s[4:]
    for sep in ("/", "?", "#"):
        if sep in s:
            s = s.split(sep)[0]
    s = s.strip().strip(".").strip()
    s = "".join(s.split())
    return s


def clean_sort_domains(text: str) -> str:
    """Normalize a domain list: strip http(s)://, www., paths after '/', spaces,
    remove empty lines + duplicates (case-insensitive), keep `#` comments,
    sort domains alphabetically. `\n` output."""
    comments = []
    domains = []
    seen = set()
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if line not in comments:
                comments.append(line)
            continue
        d = _clean_domain_token(line)
        if not d:
            continue
        key = d.lower()
        if key in seen:
            continue
        seen.add(key)
        domains.append(d)
    domains.sort(key=lambda x: x.lower())
    out = comments + domains
    return "\n".join(out) + ("\n" if out else "")


# ---------------------------------------------------------------------------
# Slipuzz Zapret v2.0 — Telegram DPI-bypass helpers (tg-ws-proxy + TCP fragmentation)
# ---------------------------------------------------------------------------

KWS_HOSTS = [
    "kws1.web.telegram.org",
    "kws2.web.telegram.org",
    "kws3.web.telegram.org",
    "kws4.web.telegram.org",
    "kws5.web.telegram.org",
]

TELEGRAM_DC_PREFIXES = (
    "149.154.",
    "91.108.",
    "95.161.",
    "185.76.151.",
)

_TELEGRAM_DC_MAP = {
    "149.154.175.50": 1, "149.154.175.53": 1, "149.154.175.100": 1, "149.154.175.5": 1, "149.154.175.54": 1,
    "149.154.167.50": 2, "149.154.167.51": 2, "149.154.167.91": 4, "149.154.167.92": 2, "149.154.167.255": 2, "149.154.167.40": 2,
    "149.154.175.118": 3,
    "149.154.167.120": 4,
    "149.154.171.5": 5, "149.154.171.23": 5, "149.154.171.24": 5, "91.108.56.100": 5, "91.108.56.150": 5,
    "91.108.4.100": 5, "91.108.4.200": 5,
}


def _is_telegram_ip(host) -> bool:
    if not host:
        return False
    h = host.strip().lower()
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    if "%" in h:  # strip IPv6 zone/scope id
        h = h.split("%", 1)[0]
    for prefix in TELEGRAM_DC_PREFIXES:
        if h.startswith(prefix):
            return True
    # IPv6 Telegram ranges
    for prefix in TELEGRAM_IPV6_PREFIXES:
        if h.startswith(prefix):
            return True
    return False


def _detect_dc(host) -> int:
    if not host:
        return 1
    host = host.strip().lower()
    if host in _TELEGRAM_DC_MAP:
        return _TELEGRAM_DC_MAP[host]
    if host.startswith("149.154.175."):
        return 1
    if host.startswith("149.154.167."):
        return 2
    if host.startswith("149.154.164."):
        return 2
    if host.startswith("149.154.171."):
        return 5
    if host.startswith("91.108.56."):
        return 5
    if host.startswith("91.108.4."):
        return 5
    if host.startswith("91.108.8."):
        return 1
    if host.startswith("91.108.12."):
        return 2
    if host.startswith("95.161."):
        return 2
    if host.startswith("185.76.151."):
        return 2
    # IPv6 Telegram ranges
    h6 = host.split("%", 1)[0].strip("[]")
    if h6.startswith("2001:67c:4e8:"):
        return 1
    if h6.startswith("2001:b28:f23d:"):
        return 2
    if h6.startswith("2001:b28:f23f:"):
        return 4
    if h6.startswith("2a0a:f280:"):
        return 5
    return 1


def _set_nodelay(writer) -> None:
    try:
        sock = writer.get_extra_info("socket")
        if sock is not None:
            import socket as _socket
            sock.setsockopt(_socket.IPPROTO_TCP, _socket.TCP_NODELAY, 1)
    except Exception:
        pass


TELEGRAM_IPV6_PREFIXES = (
    "2001:67c:4e8:",    # Telegram DC1/3 IPv6
    "2001:b28:f23d:",   # Telegram DC2 IPv6
    "2001:b28:f23f:",   # Telegram DC4 IPv6
    "2a0a:f280:",       # Telegram DC5 IPv6
)

DC_WS_HOSTS = {
    1: ["kws1.web.telegram.org", "kws1-1.web.telegram.org", "pluto.web.telegram.org"],
    2: ["kws2.web.telegram.org", "kws2-1.web.telegram.org", "venus.web.telegram.org"],
    3: ["kws3.web.telegram.org", "kws3-1.web.telegram.org", "aurora.web.telegram.org"],
    4: ["kws4.web.telegram.org", "kws4-1.web.telegram.org", "vesta.web.telegram.org"],
    5: ["kws5.web.telegram.org", "kws5-1.web.telegram.org", "flora.web.telegram.org"],
}


def _is_telegram_ipv6(host) -> bool:
    if not host:
        return False
    h = host.strip().lower()
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    if "%" in h:
        h = h.split("%", 1)[0]
    return ":" in h and any(h.startswith(p) for p in TELEGRAM_IPV6_PREFIXES)


def _kws_candidates(dc: int):
    dc = dc if 1 <= dc <= 5 else 1
    primary = KWS_HOSTS[dc - 1] if dc - 1 < len(KWS_HOSTS) else KWS_HOSTS[0]
    seen = []
    extras = DC_WS_HOSTS.get(dc, [])
    for h in [primary, "kws%d-1.web.telegram.org" % dc] + extras:
        if h not in seen:
            seen.append(h)
    return seen


def _has_udp443_filter(argv) -> bool:
    """True if argv already filters UDP 443."""
    for i, a in enumerate(argv):
        if a in ("--filter-udp", "--filter-udp=443"):
            if a == "--filter-udp=443":
                return True
            if i + 1 < len(argv) and argv[i + 1].split(",")[0] == "443":
                return True
            if i + 1 < len(argv) and argv[i + 1].startswith("443"):
                return True
    for a in argv:
        if a.startswith("--filter-udp=") and "443" in a.split("=", 1)[1].split(","):
            return True
    # also check wf-udp includes 443
    return False


def _inject_quic_reset(argv, bin_dir, lists_dir) -> list:
    """Append a minimal UDP-443 filter group for QUIC reset."""
    bin_dir = str(bin_dir); lists_dir = str(lists_dir)
    group = [
        "--new",
        "--filter-udp", "443",
        "--dpi-desync", "fake",
        "--dpi-desync-repeats", "6",
        "--dpi-desync-fake-quic", bin_dir.rstrip("\\/") + "/quic_initial_www_google_com.bin",
    ]
    return list(argv) + group

# ===========================================================================
# Slipuzz Zapret v1.1.0
# ---------------------------------------------------------------------------
#  - full Windows autostart via Task Scheduler (no runtime UAC prompts)
#  - %APPDATA%\\SlipuzzZapret user-data store + auto-backup + safe migration
#  - export/import profile + lists (.zip)
#  - self-update from slipuzz/slipuzz-zapret, preserving user data
#  - watchdog auto-restart of winws.exe
#  - routing modes + DNS cache flush
# ===========================================================================

AUTOSTART_TASK_NAME = "SlipuzzZapretAutostart"
APPDATA_DIR_NAME = "SlipuzzZapret"
SELF_UPDATE_REPO = "slipuzz/slipuzz-zapret"
SELF_UPDATE_API = f"https://api.github.com/repos/{SELF_UPDATE_REPO}/releases/latest"

# user data file patterns preserved across updates / migration
USER_DATA_GLOBS = ["*-user.txt"]
USER_DATA_FILES = ["gui-config.json"]


def appdata_dir() -> Path:
    """%APPDATA%\\SlipuzzZapret (created)."""
    base = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA") or str(Path.home())
    d = Path(base) / APPDATA_DIR_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def appdata_lists_dir() -> Path:
    d = appdata_dir() / "lists"
    d.mkdir(parents=True, exist_ok=True)
    return d


def appdata_backup_dir() -> Path:
    d = appdata_dir() / "backup"
    d.mkdir(parents=True, exist_ok=True)
    return d


def current_exe_path() -> str:
    """Path to running exe (frozen) or app.py."""
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve())
    return str(Path(sys.argv[0] or __file__).resolve())


# ---------------------------------------------------------------------------
# Task Scheduler autostart (no runtime UAC prompts)
# ---------------------------------------------------------------------------

def _schtasks(argv, timeout=20.0):
    return run_hidden(["schtasks.exe", *argv], timeout=timeout)


def set_autostart_task(enabled: bool, exe_path: Optional[str] = None,
                       task_name: str = AUTOSTART_TASK_NAME,
                       log: Optional[Callable[[str], None]] = None) -> bool:
    """Register/remove a Windows Task Scheduler onlogon task.

    /sc onlogon /rl highest /f ; /tr '"<exe>" --minimized'. Runs elevated,
    no runtime UAC. All child processes hidden.
    """
    if not IS_WINDOWS:
        return False
    exe = exe_path or current_exe_path()
    try:
        if enabled:
            tr = f'"{exe}" --minimized'
            res = _schtasks(["/create", "/tn", task_name, "/tr", tr, "/sc", "onlogon",
                             "/rl", "highest", "/f"], timeout=25)
            ok = res.returncode == 0
            if log:
                log(f"schtasks create {task_name} -> rc={res.returncode}")
            return ok
        else:
            res = _schtasks(["/delete", "/tn", task_name, "/f"], timeout=20)
            if log:
                log(f"schtasks delete {task_name} -> rc={res.returncode}")
            return True  # deletion of a missing task is fine
    except Exception as e:
        if log:
            log(f"schtasks error: {e}")
        return False


def autostart_task_exists(task_name: str = AUTOSTART_TASK_NAME) -> bool:
    if not IS_WINDOWS:
        return False
    try:
        res = _schtasks(["/query", "/tn", task_name], timeout=15)
        return res.returncode == 0
    except Exception:
        return False


# ---------------------------------------------------------------------------
# %APPDATA%\\SlipuzzZapret user-data migration + backup
# ---------------------------------------------------------------------------

def _is_user_data(rel: str) -> bool:
    name = rel.replace("\\", "/").lower().rsplit("/", 1)[-1]
    if name in [f.lower() for f in USER_DATA_FILES]:
        return True
    for pat in USER_DATA_GLOBS:
        if re.fullmatch(pat.replace("*", ".*"), name):
            return True
    return False


def _copy_tree_preserving(src: Path, dst: Path) -> int:
    count = 0
    if not src.exists():
        return 0
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.rglob("*"):
        if item.is_dir():
            continue
        rel = item.relative_to(src)
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(item, out); count += 1
        except Exception:
            pass
    return count


def sync_user_data_to_appdata(root: Path, log: Optional[Callable[[str], None]] = None) -> None:
    """Mirror user data (gui-config.json + lists/*-user.txt + user profiles) to
    %APPDATA%\\SlipuzzZapret and keep a backup copy. Local app files remain for
    winws.exe; appdata is the durable, version-independent store."""
    root = Path(root)
    ad = appdata_dir()
    ad_lists = appdata_lists_dir()

    # config
    cfg_src = root / "gui-config.json"
    cfg_dst = ad / "gui-config.json"
    if cfg_src.is_file():
        try:
            shutil.copy2(cfg_src, cfg_dst)
            shutil.copy2(cfg_src, appdata_backup_dir() / "gui-config.json.bak")
        except Exception:
            pass

    # user lists
    lists_src = root / "lists"
    if lists_src.is_dir():
        for pat in USER_DATA_GLOBS:
            for f in lists_src.glob(pat):
                try:
                    shutil.copy2(f, ad_lists / f.name)
                    shutil.copy2(f, appdata_backup_dir() / f.name)
                except Exception:
                    pass
        # always-merged user lists also mirrored
        for name in ("list-general-user.txt", "list-exclude-user.txt",
                     "ipset-exclude-user.txt", "ipset-all.txt"):
            f = lists_src / name
            if f.is_file():
                try:
                    shutil.copy2(f, ad_lists / name)
                except Exception:
                    pass

    # user profiles (user-created strategies in root or appdata)
    _copy_tree_preserving(ad / "profiles", ad / "profiles")  # keep
    if log:
        log(f"user data synced -> {ad}")


def restore_user_data_from_appdata(root: Path, log: Optional[Callable[[str], None]] = None) -> bool:
    """On startup with a NEW exe / empty local config, pick up user data from
    %APPDATA%\\SlipuzzZapret. Returns True if anything was restored."""
    root = Path(root)
    ad = appdata_dir()
    restored = False

    # config: restore if local missing OR local is empty default
    local_cfg = root / "gui-config.json"
    appdata_cfg = ad / "gui-config.json"
    if appdata_cfg.is_file():
        local_empty = (not local_cfg.is_file()) or local_cfg.stat().st_size == 0
        if local_empty:
            try:
                shutil.copy2(appdata_cfg, local_cfg); restored = True
            except Exception:
                pass
        # also restore into appdata-local working copy

    # user lists
    ad_lists = appdata_lists_dir()
    local_lists = root / "lists"
    local_lists.mkdir(parents=True, exist_ok=True)
    if ad_lists.is_dir():
        for pat in USER_DATA_GLOBS:
            for f in ad_lists.glob(pat):
                dest = local_lists / f.name
                if (not dest.is_file()) or dest.stat().st_size == 0:
                    try:
                        shutil.copy2(f, dest); restored = True
                    except Exception:
                        pass
        for name in ("list-general-user.txt", "list-exclude-user.txt",
                     "ipset-exclude-user.txt", "ipset-all.txt"):
            f = ad_lists / name
            dest = local_lists / name
            if f.is_file() and (not dest.is_file() or dest.stat().st_size == 0):
                try:
                    shutil.copy2(f, dest); restored = True
                except Exception:
                    pass

    if log and restored:
        log(f"restored user data from {ad}")
    return restored


def backup_user_data(root: Path, log: Optional[Callable[[str], None]] = None) -> int:
    """Auto-backup user data into %APPDATA%\\SlipuzzZapret\\backup\\snapshot-<ts>."""
    root = Path(root)
    ts = time.strftime("%Y%m%d-%H%M%S")
    snap = appdata_backup_dir() / f"snapshot-{ts}"
    snap.mkdir(parents=True, exist_ok=True)
    n = 0
    if (root / "gui-config.json").is_file():
        try:
            shutil.copy2(root / "gui-config.json", snap / "gui-config.json"); n += 1
        except Exception:
            pass
    lists = root / "lists"
    if lists.is_dir():
        for pat in USER_DATA_GLOBS:
            for f in lists.glob(pat):
                try:
                    shutil.copy2(f, snap / f.name); n += 1
                except Exception:
                    pass
    return n


# ---------------------------------------------------------------------------
# Export / Import profile + lists (.zip)
# ---------------------------------------------------------------------------

def export_profile_zip(root: Path, out_zip: Path) -> bool:
    """Export gui-config.json + lists/*-user.txt + user profiles into a .zip."""
    import zipfile
    root = Path(root); out_zip = Path(out_zip)
    try:
        out_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            cfg = root / "gui-config.json"
            if cfg.is_file():
                zf.write(cfg, "gui-config.json")
            lists = root / "lists"
            if lists.is_dir():
                for pat in USER_DATA_GLOBS:
                    for f in lists.glob(pat):
                        zf.write(f, "lists/" + f.name)
                for name in ("list-general.txt", "list-exclude.txt", "list-google.txt",
                             "ipset-all.txt", "ipset-exclude.txt", "ipset-exclude-user.txt"):
                    f = lists / name
                    if f.is_file():
                        zf.write(f, "lists/" + name)
            profiles = appdata_dir() / "profiles"
            if profiles.is_dir():
                for f in profiles.glob("*.bat"):
                    zf.write(f, "profiles/" + f.name)
        return True
    except Exception:
        return False


def import_profile_zip(root: Path, zip_path: Path, log: Optional[Callable[[str], None]] = None) -> bool:
    """Import a profile+lists .zip, preserving/adding user data. Restart app to apply."""
    import zipfile
    root = Path(root); zip_path = Path(zip_path)
    try:
        # backup current first
        backup_user_data(root, log)
        with zipfile.ZipFile(zip_path, "r") as zf:
            # reject path traversal
            for name in zf.namelist():
                norm = name.replace("\\", "/").lstrip("/")
                if norm.startswith("..") or "/../" in norm:
                    continue
                if norm == "gui-config.json":
                    target = root / "gui-config.json"
                elif norm.startswith("lists/"):
                    target = root / norm
                elif norm.startswith("profiles/"):
                    target = appdata_dir() / norm
                else:
                    target = root / norm
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(name) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
        sync_user_data_to_appdata(root, log)
        return True
    except Exception as e:
        if log:
            log(f"import failed: {e}")
        return False


# ---------------------------------------------------------------------------
# Self-update from slipuzz/slipuzz-zapret (preserve user data + restart)
# ---------------------------------------------------------------------------

def check_self_update(current_version: Optional[str] = None, timeout=15.0) -> dict:
    """Check slipuzz/slipuzz-zapret latest release."""
    cur = current_version or "1.1.0"
    result = {"ok": False, "current_version": cur, "latest_version": None, "tag": None,
              "update_available": False, "download_url": None, "asset_name": None,
              "zipball_url": None, "release_url": None, "notes": "", "message": ""}
    try:
        data = json.loads(_http_get(SELF_UPDATE_API, timeout=timeout).decode("utf-8", errors="replace"))
    except Exception as e:
        result["message"] = f"Не удалось проверить обновления: {e}"
        return result
    tag = data.get("tag_name") or data.get("name") or ""
    latest = tag.lstrip("vV").strip()
    result["ok"] = True; result["tag"] = tag; result["latest_version"] = latest
    result["release_url"] = data.get("html_url"); result["notes"] = (data.get("body") or "")[:4000]
    result["zipball_url"] = data.get("zipball_url")
    assets = data.get("assets") or []
    zips = [a for a in assets if str(a.get("name", "")).lower().endswith(".zip")]
    # prefer portable app package
    app_zip = [a for a in zips if "win64" in str(a.get("name", "")).lower() or "slipuzzzapret" in str(a.get("name", "")).lower()]
    chosen = (app_zip or zips)
    if chosen:
        result["download_url"] = chosen[0].get("browser_download_url"); result["asset_name"] = chosen[0].get("name")
    elif result["zipball_url"]:
        result["download_url"] = result["zipball_url"]
    result["update_available"] = compare_versions(cur, latest) < 0
    result["message"] = (f"Доступно обновление: {latest} (текущая {cur})" if result["update_available"]
                         else f"Установлена актуальная версия: {cur}")
    return result


def _snapshot_user_data(root: Path) -> Path:
    """Snapshot user data to a temp dir for restoration after update."""
    snap = Path(os.environ.get("TEMP") or ".") / "slipuzzzapret_userdata_snap"
    if snap.exists():
        shutil.rmtree(snap, ignore_errors=True)
    snap.mkdir(parents=True, exist_ok=True)
    root = Path(root)
    if (root / "gui-config.json").is_file():
        shutil.copy2(root / "gui-config.json", snap / "gui-config.json")
    lists = root / "lists"
    if lists.is_dir():
        (snap / "lists").mkdir(exist_ok=True)
        for pat in USER_DATA_GLOBS + ["ipset-all.txt"]:
            for f in lists.glob(pat):
                try:
                    shutil.copy2(f, snap / "lists" / f.name)
                except Exception:
                    pass
    # always snapshot from appdata too
    sync_user_data_to_appdata(root)
    return snap


def _restore_user_data(root: Path, snap: Path) -> None:
    root = Path(root); snap = Path(snap)
    if (snap / "gui-config.json").is_file():
        try:
            shutil.copy2(snap / "gui-config.json", root / "gui-config.json")
        except Exception:
            pass
    slists = snap / "lists"; lists = root / "lists"; lists.mkdir(parents=True, exist_ok=True)
    if slists.is_dir():
        for f in slists.iterdir():
            if f.is_file():
                try:
                    shutil.copy2(f, lists / f.name)
                except Exception:
                    pass
    restore_user_data_from_appdata(root)


def apply_self_update(root: Path, download_url: str, *, log=None,
                      current_version=None, latest_version=None) -> dict:
    """Download new release, preserve gui-config.json + lists/*-user.txt + profiles,
    stage into <root>, and signal restart. Caller restarts on ok."""
    log = log or (lambda m: None)
    root = Path(root)
    result = {"ok": False, "message": "", "restart": False}
    if not download_url:
        result["message"] = "Нет ссылки на скачивание."; return result

    snap = _snapshot_user_data(root)
    tmp = Path(os.environ.get("TEMP") or ".") / "slipuzzzapret_selfupdate"
    try:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)
        zip_path = tmp / "update.zip"
        log(f"Скачивание {download_url}")
        zip_path.write_bytes(_http_get(download_url, timeout=60))

        import zipfile
        extract = tmp / "extract"; extract.mkdir(exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract)
        src_root = extract
        ents = [p for p in extract.iterdir()]
        if len(ents) == 1 and ents[0].is_dir():
            src_root = ents[0]

        # find exe in package
        exe_src = None
        for p in src_root.rglob("*.exe"):
            if p.name.lower() in ("zapretbyslipuzz.exe", "slipuzzzapret.exe"):
                exe_src = p; break
        if exe_src is None:
            exes = [p for p in src_root.rglob("ZapretBySlipuzz.exe")]
            exe_src = exes[0] if exes else None

        # copy app payload but NEVER clobber user data
        protected = {"gui-config.json"}
        for item in src_root.rglob("*"):
            if item.is_dir():
                continue
            rel = item.relative_to(src_root).as_posix()
            base = rel.rsplit("/", 1)[-1].lower()
            if base in protected or base.endswith("-user.txt") or base.endswith(".backup"):
                continue
            if base in ("winws.exe", "windivert.dll", "windivert64.sys"):
                pass
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(item, dest)
            except Exception as e:
                log(f"skip {rel}: {e}")

        # restore user data
        _restore_user_data(root, snap)
        result["ok"] = True; result["restart"] = True
        result["message"] = "Обновление установлено. Перезапуск…"
        log(result["message"])
    except Exception as e:
        result["message"] = f"Ошибка обновления: {e}"; log(result["message"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return result


def restart_program(extra_args: Optional[list] = None) -> None:
    """Relaunch current exe (hidden) and exit current process."""
    exe = current_exe_path()
    args = [exe, *(extra_args or [])]
    try:
        popen_hidden(args, pipe_output=False)
    except Exception:
        try:
            subprocess.Popen(args)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Watchdog
# ---------------------------------------------------------------------------

class WinwsWatchdog:
    """Restart winws.exe ~2s after unexpected exit; log."""
    def __init__(self, core, restart_cb: Callable[[], None], log: Optional[Callable[[str], None]] = None,
                 delay: float = 2.0):
        self.core = core
        self.restart_cb = restart_cb
        self.log = log or (lambda m: None)
        self.delay = delay
        self.enabled = False
        self._was_running = False
        self._restart_pending = False

    def start(self): self.enabled = True
    def stop(self): self.enabled = False; self._restart_pending = False

    def tick(self) -> None:
        if not self.enabled:
            return
        proc = getattr(self.core, "_proc", None)
        standalone = proc is not None
        running = winws_running() or (proc is not None and proc.poll() is None)

        if not standalone:
            self._was_running = running
            return

        if self._was_running and not running and not self._restart_pending:
            self._restart_pending = True
            self.log("winws.exe завершился непредвиденно — перезапуск через 2 с…")

            def _restart():
                time.sleep(self.delay)
                if self.enabled and not winws_running():
                    try:
                        self.restart_cb()
                        self.log("winws.exe перезапущен (watchdog)")
                    except Exception as e:
                        self.log(f"watchdog перезапуск не удался: {e}")
                self._restart_pending = False

            threading.Thread(target=_restart, daemon=True).start()

        self._was_running = running


# ---------------------------------------------------------------------------
# Routing modes + DNS flush
# ---------------------------------------------------------------------------

ROUTING_MODES = {
    "selected_only": "Только выбранные домены",
    "all_except_exclusions": "Весь трафик, кроме исключений",
}


def flush_dns_cache(log: Optional[Callable[[str], None]] = None) -> bool:
    return flush_dns(log)
