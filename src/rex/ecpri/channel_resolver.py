"""Map channel ids to numeric channel indices (REX API convention)."""

from __future__ import annotations

from rex.transport.links import LinkCatalog


def resolve_channel(catalog: LinkCatalog, link_or_channel_id: str) -> int:
    """
    Resolve a config id string to the numeric channel index.

    Args:
        catalog: Active link or channel catalog.
        link_or_channel_id: Entry id from JSON profile.

    Returns:
        Channel number for REX API calls.
    """
    return catalog.get_channel(link_or_channel_id)


def channel_id_from_number(channel: int, label: str | None = None) -> str:
    """
    Build a display id when only the channel number is known.

    Args:
        channel: Numeric channel index.
        label: Optional explicit id; default ``ch{N}``.
    """
    if label:
        return label
    return f"ch{channel}"
