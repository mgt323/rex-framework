"""Channel reservation and release for eCPRI dynamic_pool."""

from __future__ import annotations

from dataclasses import dataclass, field

from rex.config import RexConfig
from rex.ecpri.rex_api_client import RexApiClient


@dataclass
class ReservationResult:
    """
    Mapping of channel ids to TCP ports after multiuser reservation.

    Populated by ``ConnectionStrategy.setup`` for eCPRI tests.
    """

    port_map: dict[str, int] = field(default_factory=dict)
    host: str = ""

    def get_port(self, channel_id: str) -> int:
        """
        Return reserved port for ``channel_id``.

        Raises:
            KeyError: Id was not reserved in this session.
        """
        if channel_id not in self.port_map:
            raise KeyError(f"No reservation for channel id '{channel_id}'")
        return self.port_map[channel_id]


def reserve_channels(config: RexConfig, client: RexApiClient) -> ReservationResult:
    """
    Reserve ports for enabled channels via vendor ``reserve_channels`` API.

    Connects the API client on each assigned port.

    Args:
        config: eCPRI profile with channels and port_pool.
        client: API client with loaded vendor module.

    Returns:
        Reservation result with channel id to port map.
    """
    enabled = [c for c in config.channels if c.enabled]
    if not enabled and config.links:
        enabled = [c for c in config.links if c.enabled]

    channel_ids = [e.id for e in enabled]
    channel_nums = [
        e.channel if hasattr(e, "channel") and e.channel is not None else 0 for e in enabled
    ]
    pool = config.port_pool
    pool_min = pool.min if pool else 1120
    pool_max = pool.max if pool else 1125

    reserve_fn = getattr(client.vendor, "reserve_channels", None)
    if reserve_fn is None:
        raise RuntimeError(
            "Vendor REX API missing reserve_channels(); use rex_api_stub offline"
        )

    port_map = reserve_fn(
        config.host,
        channel_ids,
        channel_nums,
        pool_min,
        pool_max,
    )
    for cid, port in port_map.items():
        client.connect(config.host, port)

    return ReservationResult(port_map=port_map, host=config.host)


def release_all(client: RexApiClient) -> None:
    """
    Release all reserved channels and close API connections.

    Calls vendor ``release_all`` when present, then ``disconnect_all``.
    """
    release_fn = getattr(client.vendor, "release_all", None)
    if release_fn:
        release_fn()
    client.disconnect_all()
