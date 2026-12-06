"""
tg_engine.py — embedded Flowseal/tg-ws-proxy v1.12.0 engine adapter.

Runs the bundled `tg_ws_proxy` package in a background thread with its own
asyncio event loop on 127.0.0.1:<port> (default 1080). No console windows.
Releases sockets cleanly on stop / app exit. No external proxy servers
are required; Telegram DC traffic is relayed locally over WebSocket
(MTProto-over-WSS) by the bundled `tg_ws_proxy` package.

The proxy speaks **MTProto proxy** (not SOCKS5): Telegram connects with
`tg://proxy?server=127.0.0.1&port=<port>&secret=dd<secret>` — see
`TgWsProxyEngine.telegram_link()`.
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import threading
import time
from typing import Callable, Optional

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

try:
    from tg_ws_proxy import tg_ws_proxy as _tgws
    from tg_ws_proxy.config import proxy_config, parse_dc_ip_list, coerce_domain_list
    _TGWS_OK = True
except Exception:  # pragma: no cover
    _tgws = None
    proxy_config = None
    _TGWS_OK = False

TG_WS_PROXY_VERSION = "1.12.0"
DEFAULT_PORT = 1080
DEFAULT_HOST = "127.0.0.1"

# readiness polling (seconds)
_READY_TIMEOUT = 8.0
_READY_POLL = 0.02


class TgWsProxyEngine:
    """Wrapper that runs tg-ws-proxy v1.12.0 `_run()` in a background asyncio thread."""

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                 log: Optional[Callable[[str], None]] = None):
        self.host = host
        self.port = int(port)
        self._log = log or (lambda m: None)
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event: Optional[asyncio.Event] = None
        self._running = False
        self._secret = os.urandom(16).hex()
        self._ready = threading.Event()

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def version(self) -> str:
        return TG_WS_PROXY_VERSION

    @property
    def secret(self) -> str:
        """32-hex-char MTProto proxy secret (random per engine instance)."""
        return self._secret

    def log(self, msg: str) -> None:
        try:
            self._log(msg)
        except Exception:
            pass

    def _link_host(self) -> str:
        host = (self.host or "").strip()
        if host in ("", "0.0.0.0", "::", "[::]"):
            return "127.0.0.1"
        return host

    def telegram_link(self, host: Optional[str] = None) -> str:
        """tg://proxy MTProto link for Telegram (secret=dd<secret>)."""
        server = host or self._link_host()
        return f"tg://proxy?server={server}&port={self.port}&secret=dd{self._secret}"

    def start(self, port: Optional[int] = None) -> bool:
        if self._running:
            return True
        if not _TGWS_OK or _tgws is None or proxy_config is None:
            self.log("tg-ws-proxy v1.12.0 module unavailable")
            return False
        if port is not None:
            self.port = int(port)
        self._ready.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        # wait until OUR listening socket exists (or startup failed)
        self._ready.wait(timeout=_READY_TIMEOUT)
        return self._running

    def _configure(self) -> None:
        assert proxy_config is not None
        proxy_config.host = self.host
        proxy_config.port = self.port
        proxy_config.secret = self._secret
        try:
            proxy_config.dc_redirects = parse_dc_ip_list(["2:149.154.167.220", "4:149.154.167.220"])
        except Exception:
            proxy_config.dc_redirects = {2: "149.154.167.220", 4: "149.154.167.220"}
        try:
            proxy_config.cfproxy_user_domains = coerce_domain_list(None)
            proxy_config.cfproxy_worker_domains = coerce_domain_list(None)
        except Exception:
            pass
        proxy_config.fallback_cfproxy = True
        proxy_config.cfproxy_h2_media = True
        proxy_config.disable_secure = False
        proxy_config.fake_tls_domain = ""
        proxy_config.proxy_protocol = False
        proxy_config.force_test_dc = False

    def _run_loop(self) -> None:
        loop = asyncio.new_event_loop()
        self._loop = loop
        asyncio.set_event_loop(loop)
        # quiet logging into our callback
        logging.getLogger("tg-mtproto-proxy").setLevel(logging.WARNING)
        logging.getLogger("asyncio").setLevel(logging.WARNING)
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)

        self._configure()
        self._stop_event = asyncio.Event()

        async def _main():
            assert _tgws is not None
            task: asyncio.Task = asyncio.ensure_future(_tgws._run(stop_event=self._stop_event))
            try:
                # Wait until OUR server socket is listening, or startup fails.
                deadline = time.monotonic() + _READY_TIMEOUT
                while time.monotonic() < deadline:
                    if getattr(_tgws, "_server_instance", None) is not None:
                        break
                    if task.done():
                        break
                    await asyncio.sleep(_READY_POLL)

                if task.done():
                    exc = task.exception()  # re-raise startup error for logging
                    if exc is not None:
                        raise exc

                self._running = getattr(_tgws, "_server_instance", None) is not None
                if self._running:
                    self.log(f"tg-ws-proxy v{TG_WS_PROXY_VERSION} listening on {self.host}:{self.port}")
                else:
                    self.log("tg-ws-proxy failed to start listening")
                self._ready.set()

                await task
            except asyncio.CancelledError:
                if not task.done():
                    task.cancel()
                raise
            except Exception as e:
                self.log(f"tg-ws-proxy error: {e}")
            finally:
                self._running = False
                self._ready.set()

        try:
            loop.run_until_complete(_main())
        except Exception as e:
            self.log(f"tg-ws-proxy loop error: {e}")
        finally:
            try:
                pending = asyncio.all_tasks(loop)
                for t in pending:
                    t.cancel()
                if pending:
                    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            except Exception:
                pass
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            except Exception:
                pass
            try:
                loop.close()
            except Exception:
                pass
            self._running = False
            self._ready.set()

    def stop(self) -> None:
        loop = self._loop
        ev = self._stop_event
        thread = self._thread
        if loop is not None and ev is not None and loop.is_running():
            try:
                loop.call_soon_threadsafe(ev.set)
            except Exception:
                pass
        # release sockets cleanly: wait for the loop thread to finish shutdown
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=5.0)
        self._running = False
        self._loop = None
        self._stop_event = None
        self._thread = None
        self.log("tg-ws-proxy stopped")


def make_engine(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                log: Optional[Callable[[str], None]] = None) -> TgWsProxyEngine:
    return TgWsProxyEngine(host=host, port=port, log=log)
