"""eCPRI API tests using vendor stub (offline)."""

from pathlib import Path

import pytest

from rex.config import load_config
from rex.ecpri.connection import create_connection_strategy
from rex.ecpri.rex_api_client import RexApiClient
from rex.ecpri.session import EcpriSession
from rex.transport.links import LinkCatalog


@pytest.mark.ecpri
@pytest.mark.ecpri_multiuser
def test_dynamic_pool_reservation_stub() -> None:
    """dynamic_pool reserves ports and returns channel statistics via stub API."""
    config = load_config(Path(__file__).parents[2] / "configs" / "rex1_ecpri_multiuser.json")
    client = RexApiClient(config)
    strategy = create_connection_strategy(config)
    try:
        reservation = strategy.setup(config, client)
        assert reservation is not None
        assert "QSFP0/CH1" in reservation.port_map
        catalog = strategy.build_catalog(config, reservation)
        session = EcpriSession(config, catalog, client)
        ch = session.resolve_channel("QSFP0/CH1")
        stats = session.api.get_channel_statistics(channels=[ch])
        assert ch in stats
    finally:
        strategy.teardown(config, client)


@pytest.mark.ecpri
@pytest.mark.ecpri_single_user
def test_single_user_device_status_stub() -> None:
    """single_user_1111 connects on control port and reads device status."""
    config = load_config(Path(__file__).parents[2] / "configs" / "rex1_ecpri_single.json")
    client = RexApiClient(config)
    strategy = create_connection_strategy(config)
    try:
        strategy.setup(config, client)
        catalog = strategy.build_catalog(config, None)
        session = EcpriSession(config, catalog, client)
        status = session.api.get_device_status()
        assert "build" in status
    finally:
        strategy.teardown(config, client)


@pytest.mark.ecpri
@pytest.mark.rex2
def test_static_rex2_ecpri_ports() -> None:
    """REX2 eCPRI static profile maps SFP0 to port 1120 with eight channels."""
    config = load_config(Path(__file__).parents[2] / "configs" / "rex2_ecpri.json")
    catalog = LinkCatalog(config)
    assert catalog.get_port("SFP0") == 1120
    assert len(catalog.enabled_ids()) == 8
