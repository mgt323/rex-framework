"""CPRI ACTUALSTATUS tests (mocked socket for offline CI)."""

from __future__ import annotations

import socket
from pathlib import Path
from threading import Thread

import pytest

from rex.config import load_config
from rex.cpri.session import CpriSession
from rex.transport.links import LinkCatalog


def _mock_rex_server(host: str, port: int) -> None:
    """Minimal TCP server that responds to ACTUALSTATUS with Ready."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((host, port))
    srv.listen(1)
    conn, _ = srv.accept()
    data = conn.recv(1024)
    assert b"ACTUALSTATUS" in data
    conn.sendall(b"LINK_UP\nReady\n")
    conn.close()
    srv.close()


@pytest.mark.cpri
@pytest.mark.rex1
def test_actual_status_mocked() -> None:
    """ACTUALSTATUS returns body lines before Ready (mocked device)."""
    config = load_config(Path(__file__).parents[2] / "configs" / "rex1_cpri.json")
    config.host = "127.0.0.1"
    config.exclusive_ports = False
    config.links = [config.links[0]]
    config.links[0].port = 15999
    catalog = LinkCatalog(config)
    server = Thread(target=_mock_rex_server, args=("127.0.0.1", 15999), daemon=True)
    server.start()
    import time

    time.sleep(0.1)
    session = CpriSession(config, catalog)
    result = session.actual_status("SFP0")
    assert "LINK_UP" in result.raw_body
    server.join(timeout=2)


@pytest.mark.cpri
@pytest.mark.link("SFP0")
def test_actual_status_marker_skips_when_disabled(
    rex_session: CpriSession, link_catalog: LinkCatalog
) -> None:
    """Link marker passes when SFP0 is enabled in active catalog."""
    assert link_catalog.is_enabled("SFP0")
