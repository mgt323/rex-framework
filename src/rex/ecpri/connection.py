"""eCPRI connection strategies: static, dynamic_pool, single_user_1111."""

from __future__ import annotations

from abc import ABC, abstractmethod

from rex.config import RexConfig
from rex.ecpri.reservation import ReservationResult, release_all, reserve_channels
from rex.ecpri.rex_api_client import RexApiClient
from rex.transport.links import LinkCatalog, RuntimeLinkCatalog


class ConnectionStrategy(ABC):
    """Setup/teardown and catalog build for an eCPRI connection mode."""

    @abstractmethod
    def setup(self, config: RexConfig, client: RexApiClient) -> ReservationResult | None:
        """Establish connections and optionally reserve ports."""

    @abstractmethod
    def teardown(self, config: RexConfig, client: RexApiClient) -> None:
        """Release ports and close connections."""

    @abstractmethod
    def build_catalog(
        self, config: RexConfig, reservation: ReservationResult | None
    ) -> LinkCatalog:
        """Build link catalog for tests (static or runtime ports)."""


class StaticConnectionStrategy(ConnectionStrategy):
    """
    REX2 eCPRI: fixed channel-to-port mapping from JSON.

    No dynamic port pool; connects to each configured port at setup.
    """

    def setup(self, config: RexConfig, client: RexApiClient) -> ReservationResult | None:
        """Connect to each enabled channel's fixed port."""
        result = ReservationResult(host=config.host)
        for entry in config.all_entries():
            if not entry.enabled or entry.port is None:
                continue
            client.connect(config.host, entry.port)
            result.port_map[entry.id] = entry.port
        return result

    def teardown(self, config: RexConfig, client: RexApiClient) -> None:
        """Disconnect all channels."""
        release_all(client)

    def build_catalog(
        self, config: RexConfig, reservation: ReservationResult | None
    ) -> LinkCatalog:
        """Return static catalog from config."""
        return LinkCatalog(config)


class DynamicPoolStrategy(ConnectionStrategy):
    """
    REX1 eCPRI multiuser: reserve nearest free port from pool 1120-1125.

    Ports are assigned at setup and released on teardown.
    """

    def setup(self, config: RexConfig, client: RexApiClient) -> ReservationResult:
        """Reserve channels and connect on assigned ports."""
        return reserve_channels(config, client)

    def teardown(self, config: RexConfig, client: RexApiClient) -> None:
        """Release pool ports and disconnect."""
        release_all(client)

    def build_catalog(
        self, config: RexConfig, reservation: ReservationResult | None
    ) -> LinkCatalog:
        """Build runtime catalog from reservation port map."""
        catalog = RuntimeLinkCatalog(config)
        if reservation:
            catalog.update_from_map(reservation.port_map)
        return catalog


class SingleUserConnectionStrategy(ConnectionStrategy):
    """
    REX1 eCPRI single user: one control port (default 1111) for all channels.

    No multiuser section in config; no per-channel port reservation.
    """

    def setup(self, config: RexConfig, client: RexApiClient) -> ReservationResult | None:
        """Connect on control port only."""
        port = config.control_port
        client.connect(config.host, port)
        return ReservationResult(port_map={"__control__": port}, host=config.host)

    def teardown(self, config: RexConfig, client: RexApiClient) -> None:
        """Close control connection."""
        release_all(client)

    def build_catalog(
        self, config: RexConfig, reservation: ReservationResult | None
    ) -> LinkCatalog:
        """Return static channel list; traffic uses control port."""
        return LinkCatalog(config)


def create_connection_strategy(config: RexConfig) -> ConnectionStrategy:
    """
    Factory for eCPRI connection strategy from ``config.connection_strategy``.

    Raises:
        ValueError: Unknown strategy name.
    """
    match config.connection_strategy:
        case "static":
            return StaticConnectionStrategy()
        case "dynamic_pool":
            return DynamicPoolStrategy()
        case "single_user_1111":
            return SingleUserConnectionStrategy()
        case _:
            raise ValueError(f"Unknown connection_strategy: {config.connection_strategy}")
