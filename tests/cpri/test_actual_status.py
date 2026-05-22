"""CPRI ACTUALSTATUS tests (mocked socket for offline CI)."""

from __future__ import annotations

import socket
from pathlib import Path
from threading import Thread

import pytest

from rex.config import load_config
from rex.cpri.session import CpriSession
from rex.cpri.states import CPRI_STATE_CODES, parse_cpri_state_from_lines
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


@pytest.mark.cpri
@pytest.mark.requires_rex
@pytest.mark.link("SFP0")
def test_actual_status_cpri_state_on_hardware(rex_session: CpriSession) -> None:
    """
    On a reachable REX, ACTUALSTATUS returns a CPRI state line (State A–G / EF).

    Skipped offline (default host 127.0.0.1) or with ``--rex-skip-offline``.
    Run against lab hardware::

        pytest -m "cpri and requires_rex" --rex-host <REX_IP> --rex-config configs/rex1_cpri.json
    """
    if rex_session.config.standard != "cpri":
        pytest.skip("CPRI config profile required")
    result = rex_session.actual_status("SFP0")
    assert result.raw_body.strip(), "ACTUALSTATUS returned empty body"
    state = parse_cpri_state_from_lines(result.lines)
    assert state is not None, (
        f"Expected a State line ({', '.join(CPRI_STATE_CODES)}) in response:\n"
        f"{result.raw_body}"
    )
    assert state in CPRI_STATE_CODES
