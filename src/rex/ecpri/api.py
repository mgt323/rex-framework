"""Thin wrappers over REX API functions (api-reference PDF)."""

from __future__ import annotations

from typing import Any

from rex.ecpri.rex_api_client import RexApiClient


class RexApi:
    """
    Typed facade over vendor REX API functions.

    Methods mirror the device API reference (e.g. get_device_status).
    """

    def __init__(self, client: RexApiClient) -> None:
        """
        Args:
            client: Connected API client with loaded vendor module.
        """
        self._client = client

    def _call(self, name: str, *args: Any, **kwargs: Any) -> Any:
        """Invoke a function on the vendor module by name."""
        fn = getattr(self._client.vendor, name, None)
        if fn is None:
            raise AttributeError(f"REX API has no function '{name}'")
        return fn(*args, **kwargs)

    def get_device_status(self) -> dict:
        """Return device build info and supported link count."""
        return self._call("get_device_status")

    def get_channel_statistics(
        self, channels: list[int], resetStatuses: bool = False
    ) -> dict:
        """
        Return statistics for the given channel numbers.

        Args:
            channels: List of channel indices (0-based per REX convention).
            resetStatuses: If True, reset counters after read.
        """
        return self._call("get_channel_statistics", channels, resetStatuses=resetStatuses)

    def get_optical_port_status(self, port_num: int) -> dict:
        """Return QSFP/SFP port status for ``port_num``."""
        return self._call("get_optical_port_status", port_num)

    def read_register(self, channel: int, space: int, reg: int) -> int:
        """Read an 8-byte register value by space and offset."""
        return self._call("read_register", channel, space, reg)
