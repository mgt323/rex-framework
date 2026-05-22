"""File-based port locks to avoid session collision on shared REX hosts."""

from __future__ import annotations

import os
import time
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from rex.exceptions import PortInUseError


class PortLock:
    """
    Exclusive file lock per ``host:port`` under ``~/.rex-framework/locks/``.

    Prevents parallel test runners from connecting to the same port and
    stealing each other's REX API or CPRI sessions.
    """

    def __init__(self, enabled: bool = True, lock_dir: Path | None = None) -> None:
        """
        Args:
            enabled: If False, ``acquire`` is a no-op.
            lock_dir: Override lock directory (default: user home).
        """
        self._enabled = enabled
        base = lock_dir or Path.home() / ".rex-framework" / "locks"
        self._lock_dir = base

    @contextmanager
    def acquire(
        self, host: str, port: int, timeout_s: float = 0.0
    ) -> Generator[None, Any, None]:
        """
        Acquire an exclusive lock for ``host:port``.

        Args:
            host: REX device host.
            port: TCP port.
            timeout_s: Seconds to wait for lock; 0 fails immediately.

        Yields:
            None while the lock is held.

        Raises:
            PortInUseError: Lock already held and timeout exceeded.
        """
        if not self._enabled:
            yield
            return

        self._lock_dir.mkdir(parents=True, exist_ok=True)
        safe_host = host.replace(":", "_").replace("/", "_")
        lock_path = self._lock_dir / f"{safe_host}_{port}.lock"
        fd = None
        start = time.monotonic()
        while True:
            try:
                fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()}\n".encode())
                break
            except FileExistsError:
                if timeout_s <= 0 or (time.monotonic() - start) >= timeout_s:
                    raise PortInUseError(
                        f"Port {host}:{port} is locked by another session ({lock_path})"
                    ) from None
                time.sleep(0.1)
        try:
            yield
        finally:
            if fd is not None:
                os.close(fd)
            try:
                lock_path.unlink(missing_ok=True)
            except OSError:
                pass
