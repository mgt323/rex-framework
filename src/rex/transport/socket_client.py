"""ASCII/TCP client for CPRI direct device connection."""

from __future__ import annotations

import socket
from dataclasses import dataclass

from rex.config import RexConfig
from rex.exceptions import RexConnectionError, RexNotReady, RexTimeout
from rex.lab.port_lock import PortLock


@dataclass
class CommandResponse:
    """Parsed CPRI command response (body excludes the Ready line)."""

    raw_body: str
    lines: list[str]
    port: int
    command: str


class AsciiSocketClient:
    """
    Send ASCII commands over TCP and read until the Ready terminator.

    Used only for CPRI; acquires an optional port lock per host:port.
    """

    def __init__(self, config: RexConfig) -> None:
        """
        Args:
            config: Profile with timeouts, line ending, and ready token.
        """
        self._config = config
        self._lock = PortLock(enabled=config.exclusive_ports)

    def send_command(self, host: str, port: int, command: str) -> CommandResponse:
        """
        Connect, send one command, and read the response until ``ready_token``.

        Args:
            host: REX device IP or hostname.
            port: Optical link TCP port.
            command: ASCII command string (without line ending).

        Returns:
            Response body and metadata.

        Raises:
            RexConnectionError: TCP connect failed.
            RexTimeout: Ready not received within command timeout.
            RexNotReady: Connection closed before Ready.
            PortInUseError: Port lock held by another session.
        """
        line_ending = self._config.line_ending
        ready = self._config.ready_token.strip()
        payload = (command + line_ending).encode("ascii")
        timeout = self._config.timeouts.command_s
        connect_timeout = self._config.timeouts.connect_s

        with self._lock.acquire(host, port):
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(connect_timeout)
            try:
                sock.connect((host, port))
            except OSError as e:
                raise RexConnectionError(f"Cannot connect to {host}:{port}: {e}") from e

            try:
                sock.settimeout(timeout)
                sock.sendall(payload)
                buffer = b""
                while True:
                    try:
                        chunk = sock.recv(4096)
                    except socket.timeout as e:
                        raise RexTimeout(
                            f"Timeout waiting for '{ready}' on {host}:{port}"
                        ) from e
                    if not chunk:
                        break
                    buffer += chunk
                    text = buffer.decode("ascii", errors="replace")
                    lines = text.splitlines()
                    if lines and lines[-1].strip() == ready:
                        body_lines = lines[:-1]
                        return CommandResponse(
                            raw_body="\n".join(body_lines),
                            lines=body_lines,
                            port=port,
                            command=command,
                        )
                raise RexNotReady(f"No '{ready}' received from {host}:{port}")
            finally:
                sock.close()
