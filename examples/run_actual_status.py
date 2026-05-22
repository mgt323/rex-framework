#!/usr/bin/env python3
"""
Example: run CPRI ACTUALSTATUS on one optical link.

Requires a reachable REX device on the host/ports from the config profile.

Usage:
    python examples/run_actual_status.py [config.json] [link_id]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rex.config import load_config
from rex.cpri.session import CpriSession
from rex.transport.links import LinkCatalog


def main() -> None:
    """Load config, open CPRI session, print ACTUALSTATUS response."""
    root = Path(__file__).resolve().parents[1]
    config_path = root / "configs" / "rex1_cpri.json"
    if len(sys.argv) > 1:
        config_path = Path(sys.argv[1])
    link_id = sys.argv[2] if len(sys.argv) > 2 else "SFP0"

    config = load_config(config_path)
    catalog = LinkCatalog(config)
    session = CpriSession(config, catalog)
    result = session.actual_status(link_id)
    print(f"Link {link_id} port {result.port}:")
    print(result.raw_body)


if __name__ == "__main__":
    main()
