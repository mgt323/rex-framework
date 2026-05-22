"""Unit tests for LinkCatalog and RuntimeLinkCatalog."""

from pathlib import Path

import pytest

from rex.config import load_config
from rex.exceptions import LinkDisabledError, LinkNotAvailableError
from rex.transport.links import LinkCatalog, RuntimeLinkCatalog


def test_rex1_cpri_has_ten_links() -> None:
    """REX1 CPRI profile defines ten enabled optical links."""
    config = load_config(Path(__file__).parents[1] / "configs" / "rex1_cpri.json")
    catalog = LinkCatalog(config)
    assert len(catalog.enabled_ids()) == 10


def test_rex2_cpri_has_eight_links() -> None:
    """REX2 CPRI profile defines eight enabled optical links."""
    config = load_config(Path(__file__).parents[1] / "configs" / "rex2_cpri.json")
    catalog = LinkCatalog(config)
    assert len(catalog.enabled_ids()) == 8


def test_disabled_link_not_enabled() -> None:
    """Disabled entries are excluded from enabled_ids()."""
    config = load_config(Path(__file__).parents[1] / "configs" / "rex1_cpri.json")
    config.links[0].enabled = False
    catalog = LinkCatalog(config)
    assert "SFP0" not in catalog.enabled_ids()


def test_runtime_catalog_assigns_ports() -> None:
    """RuntimeLinkCatalog uses ports set after dynamic reservation."""
    config = load_config(Path(__file__).parents[1] / "configs" / "rex1_ecpri_multiuser.json")
    catalog = RuntimeLinkCatalog(config)
    catalog.set_port("QSFP0/CH1", 1120)
    assert catalog.get_port("QSFP0/CH1") == 1120


def test_missing_link_raises() -> None:
    """Unknown link id raises LinkNotAvailableError."""
    config = load_config(Path(__file__).parents[1] / "configs" / "rex1_cpri.json")
    catalog = LinkCatalog(config)
    with pytest.raises(LinkNotAvailableError):
        catalog.get_port("NONEXISTENT")
