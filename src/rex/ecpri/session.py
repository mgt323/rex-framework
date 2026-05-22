"""eCPRI session — REX API access per channel."""

from __future__ import annotations

from rex.config import RexConfig
from rex.ecpri.api import RexApi
from rex.ecpri.channel_resolver import resolve_channel
from rex.ecpri.rex_api_client import RexApiClient
from rex.transport.links import LinkCatalog


class EcpriSession:
    """
    eCPRI test session using ``RexApi`` wrappers.

    Does not expose CPRI-style ``execute()``; use ``api`` for device calls.
    """

    def __init__(
        self,
        config: RexConfig,
        catalog: LinkCatalog,
        client: RexApiClient,
    ) -> None:
        """
        Args:
            config: eCPRI profile and connection strategy.
            catalog: Static or runtime link/channel catalog.
            client: API client (connected during fixture setup).
        """
        self._config = config
        self._catalog = catalog
        self._client = client
        self.api = RexApi(client)

    @property
    def config(self) -> RexConfig:
        """Active configuration."""
        return self._config

    @property
    def catalog(self) -> LinkCatalog:
        """Channel/link catalog for this session."""
        return self._catalog

    def resolve_channel(self, link_or_channel_id: str) -> int:
        """
        Resolve a config id to a numeric REX API channel index.

        Args:
            link_or_channel_id: Id from JSON (e.g. ``QSFP0/CH1``).
        """
        return resolve_channel(self._catalog, link_or_channel_id)

    def get_port(self, link_or_channel_id: str) -> int:
        """
        Return TCP port for API traffic on this channel.

        For ``single_user_1111``, always returns ``control_port``.
        """
        if self._config.connection_strategy == "single_user_1111":
            return self._config.control_port
        return self._catalog.get_port(link_or_channel_id)
