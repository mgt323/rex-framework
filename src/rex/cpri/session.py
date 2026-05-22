"""CPRI session — direct ASCII socket per optical link."""

from __future__ import annotations

from dataclasses import dataclass

from rex.config import RexConfig
from rex.cpri import commands
from rex.transport.links import LinkCatalog
from rex.transport.socket_client import AsciiSocketClient, CommandResponse


@dataclass
class ActualStatusResult:
    """Result of the ACTUALSTATUS CPRI command."""

    raw_body: str
    lines: list[str]
    link_id: str
    port: int


class CpriSession:
    """
    Execute ASCII commands on CPRI optical links via ``AsciiSocketClient``.

    Does not use the REX Python API module.
    """

    def __init__(self, config: RexConfig, catalog: LinkCatalog) -> None:
        """
        Args:
            config: CPRI profile with host and timeouts.
            catalog: Static link id to port mapping.
        """
        self._config = config
        self._catalog = catalog
        self._client = AsciiSocketClient(config)

    @property
    def config(self) -> RexConfig:
        """Active configuration."""
        return self._config

    @property
    def catalog(self) -> LinkCatalog:
        """Link catalog for this session."""
        return self._catalog

    def execute(self, link_id: str, command: str) -> CommandResponse:
        """
        Send an ASCII command on the port mapped to ``link_id``.

        Args:
            link_id: Optical link id from config (e.g. ``SFP0``).
            command: Command string without line ending.
        """
        port = self._catalog.get_port(link_id)
        return self._client.send_command(self._config.host, port, command)

    def actual_status(self, link_id: str) -> ActualStatusResult:
        """
        Query link status via ACTUALSTATUS.

        Args:
            link_id: Optical link id from config.
        """
        resp = self.execute(link_id, commands.ACTUALSTATUS)
        return ActualStatusResult(
            raw_body=resp.raw_body,
            lines=resp.lines,
            link_id=link_id,
            port=resp.port,
        )
