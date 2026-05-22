"""Load vendor REX API module and manage TCP connections."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from typing import Any

from rex.config import RexConfig
from rex.exceptions import RexConfigError, RexConnectionError
from rex.lab.port_lock import PortLock


class RexApiClient:
    """
    Wrapper around the vendor REX API module from the device installation.

    Loads from ``rex_api_module_path`` or ``REX_API_MODULE_PATH``.
    Falls back to ``rex.ecpri.rex_api_stub`` when no path is configured.
    """

    def __init__(self, config: RexConfig) -> None:
        """
        Args:
            config: eCPRI profile with optional API module path and port locking.
        """
        self._config = config
        self._lock = PortLock(enabled=config.exclusive_ports)
        self._connections: dict[int, Any] = {}
        self._vendor = self._load_vendor()
        self._device: Any = None

    @property
    def vendor(self) -> Any:
        """Loaded vendor or stub module exposing REX API functions."""
        return self._vendor

    @property
    def device(self) -> Any:
        """Last connected device handle, if any."""
        return self._device

    def _load_vendor(self) -> Any:
        """Import vendor API from path or use built-in stub."""
        path = self._config.rex_api_module_path or os.environ.get("REX_API_MODULE_PATH")
        if not path:
            from rex.ecpri import rex_api_stub

            return rex_api_stub
        p = Path(path)
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))
        elif p.is_file() and str(p.parent) not in sys.path:
            sys.path.insert(0, str(p.parent))
        for name in ("rex_api", "REX", "rex_device"):
            try:
                return importlib.import_module(name)
            except ImportError:
                continue
        raise RexConfigError(
            f"Could not import REX API from {path}. "
            "Set rex_api_module_path to vendor install directory."
        )

    def connect(self, host: str, port: int) -> Any:
        """
        Open API connection on ``host:port`` with optional port lock.

        Returns:
            Vendor device object or stub connection.
        """
        with self._lock.acquire(host, port):
            connect_fn = getattr(self._vendor, "connect", None)
            if connect_fn is None:
                self._device = _StubDevice(host, port)
            else:
                try:
                    self._device = connect_fn(host, port)
                except Exception as e:
                    raise RexConnectionError(
                        f"REX API connect {host}:{port} failed: {e}"
                    ) from e
            self._connections[port] = self._device
            return self._device

    def disconnect(self, port: int) -> None:
        """Close connection for ``port`` and remove from tracking."""
        device = self._connections.pop(port, None)
        if device is None:
            return
        close_fn = getattr(device, "close", None) or getattr(self._vendor, "close", None)
        if close_fn:
            try:
                close_fn(port)
            except TypeError:
                close_fn()

    def disconnect_all(self) -> None:
        """Close all open API connections."""
        for port in list(self._connections):
            self.disconnect(port)


class _StubDevice:
    """Minimal device handle when vendor module has no connect()."""

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port

    def close(self) -> None:
        """No-op close for stub."""


def require_vendor_path(config: RexConfig) -> None:
    """
    Placeholder for strict vendor checks.

    Stub is allowed when no API path is configured (offline tests).
    """
