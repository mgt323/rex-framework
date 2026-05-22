"""Stub REX API for offline development and unit tests."""

from __future__ import annotations

from typing import Any

_pool_ports: set[int] = set()
_reserved: dict[str, int] = {}


def connect(host: str, port: int) -> Any:
    """
    Open a stub connection (no real device).

    Args:
        host: Device host (ignored in stub).
        port: TCP port for this session.
    """
    return _StubConnection(host, port)


def close(port: int | None = None) -> None:
    """
    Release a port back to the stub pool.

    Args:
        port: Port to free; if None, no-op.
    """
    if port is not None:
        _pool_ports.discard(port)


def reserve_channels(
    host: str,
    channel_ids: list[str],
    channels: list[int],
    pool_min: int,
    pool_max: int,
) -> dict[str, int]:
    """
    Simulate dynamic port assignment from the multiuser pool.

    Args:
        host: Device host (unused in stub).
        channel_ids: Channel id strings from config.
        channels: Numeric channel indices.
        pool_min: First port in pool (inclusive).
        pool_max: Last port in pool (inclusive).

    Returns:
        Map of channel id to assigned port.

    Raises:
        RuntimeError: No free port in pool.
    """
    global _reserved
    result: dict[str, int] = {}
    port = pool_min
    for cid, _ch in zip(channel_ids, channels, strict=True):
        while port in _pool_ports and port <= pool_max:
            port += 1
        if port > pool_max:
            raise RuntimeError("No free ports in pool")
        _pool_ports.add(port)
        _reserved[cid] = port
        result[cid] = port
        port += 1
    return result


def release_all() -> None:
    """Clear all stub reservations and free ports in the pool."""
    global _reserved
    for port in _reserved.values():
        _pool_ports.discard(port)
    _reserved.clear()


def get_device_status() -> dict:
    """Return stub device status."""
    return {"build": "stub", "links": 10}


def get_channel_statistics(channels: list[int], resetStatuses: bool = False) -> dict:
    """Return stub statistics per channel."""
    return {ch: {"status": "ok", "reset": resetStatuses} for ch in channels}


def get_optical_port_status(port_num: int) -> dict:
    """Return stub optical port status."""
    return {"port": port_num, "status": "ok"}


class _StubConnection:
    """Stub TCP session handle."""

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port

    def close(self) -> None:
        """Release this connection's port in the stub pool."""
        close(self.port)
