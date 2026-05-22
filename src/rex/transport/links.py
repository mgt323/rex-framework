"""Link and channel catalogs — static from config or runtime after reservation."""

from __future__ import annotations

from rex.config import ChannelEntry, LinkEntry, RexConfig
from rex.exceptions import LinkDisabledError, LinkNotAvailableError


class LinkCatalog:
    """
    Static catalog mapping link or channel ids to ports and channel numbers.

    Built from JSON config; used for CPRI and static eCPRI profiles.
    """

    def __init__(self, config: RexConfig) -> None:
        """
        Args:
            config: Loaded REX profile containing links or channels.
        """
        self._config = config
        self._entries: dict[str, LinkEntry | ChannelEntry] = {}
        for entry in config.all_entries():
            self._entries[entry.id] = entry

    @property
    def profile_name(self) -> str:
        """Profile name from underlying config."""
        return self._config.profile_name

    def has(self, link_id: str) -> bool:
        """Return whether ``link_id`` is defined in the catalog."""
        return link_id in self._entries

    def is_enabled(self, link_id: str) -> bool:
        """Return whether the entry exists and has ``enabled=True``."""
        if link_id not in self._entries:
            return False
        return self._entries[link_id].enabled

    def enabled_ids(self) -> list[str]:
        """Return ids of all enabled links or channels."""
        return [eid for eid, e in self._entries.items() if e.enabled]

    def get_port(self, link_id: str) -> int:
        """
        Return TCP port for the given id.

        Raises:
            LinkNotAvailableError: Unknown id or port not yet assigned.
            LinkDisabledError: Entry is disabled.
        """
        entry = self._require_enabled(link_id)
        if entry.port is None:
            raise LinkNotAvailableError(
                f"Port for '{link_id}' not assigned (use runtime catalog after reservation)"
            )
        return entry.port

    def get_channel(self, link_id: str) -> int:
        """
        Return numeric REX API channel index for the given id.

        Raises:
            LinkNotAvailableError: Unknown id or missing channel field.
            LinkDisabledError: Entry is disabled.
        """
        entry = self._require_enabled(link_id)
        if isinstance(entry, ChannelEntry):
            return entry.channel
        if entry.channel is not None:
            return entry.channel
        raise LinkNotAvailableError(f"No channel number for '{link_id}'")

    def _require_enabled(self, link_id: str) -> LinkEntry | ChannelEntry:
        """Return entry or raise if missing or disabled."""
        if link_id not in self._entries:
            raise LinkNotAvailableError(
                f"Link/channel '{link_id}' not in catalog ({self.profile_name})"
            )
        entry = self._entries[link_id]
        if not entry.enabled:
            raise LinkDisabledError(f"Link/channel '{link_id}' is disabled")
        return entry


class RuntimeLinkCatalog(LinkCatalog):
    """
    Catalog updated after ``dynamic_pool`` reservation assigns ports at runtime.

    Static ports from JSON are overridden by values in ``_runtime_ports``.
    """

    def __init__(self, config: RexConfig) -> None:
        super().__init__(config)
        self._runtime_ports: dict[str, int] = {}

    def set_port(self, link_id: str, port: int) -> None:
        """Assign or override the port for ``link_id`` after reservation."""
        if link_id not in self._entries:
            raise LinkNotAvailableError(f"Cannot assign port to unknown id '{link_id}'")
        self._runtime_ports[link_id] = port

    def get_port(self, link_id: str) -> int:
        """Return runtime port if set, otherwise fall back to static config."""
        if link_id in self._runtime_ports:
            return self._runtime_ports[link_id]
        return super().get_port(link_id)

    def update_from_map(self, port_map: dict[str, int]) -> None:
        """Bulk-assign ports from a reservation result."""
        for link_id, port in port_map.items():
            self.set_port(link_id, port)
