"""Pytest plugin: --rex-config, link marker skip, optical_link parametrization."""

from __future__ import annotations

import pytest

from rex.config import default_config_path, load_config
from rex.protocol.registry import register_defaults
from rex.transport.links import LinkCatalog


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register REX-specific CLI options."""
    group = parser.getgroup("rex", "REX framework")
    group.addoption(
        "--rex-config",
        action="store",
        default=None,
        help="Path to REX JSON config profile",
    )
    group.addoption("--rex-host", action="store", default=None, help="Override REX host")
    group.addoption(
        "--rex-model",
        action="store",
        choices=["rex1", "rex2"],
        default=None,
        help="Override rex_model in config",
    )
    group.addoption(
        "--rex-skip-offline",
        action="store_true",
        default=False,
        help="Skip tests marked requires_rex when device unavailable",
    )


def pytest_configure(config: pytest.Config) -> None:
    """
    Load REX config once per session and attach catalog to pytest config.

    Uses default ``configs/rex1_cpri.json`` when ``--rex-config`` is omitted.
    """
    register_defaults()
    config_path = config.getoption("--rex-config")
    if not config_path:
        default = default_config_path()
        if default.exists():
            config_path = str(default)
    overrides: dict = {}
    if config.getoption("--rex-host"):
        overrides["host"] = config.getoption("--rex-host")
    if config.getoption("--rex-model"):
        overrides["rex_model"] = config.getoption("--rex-model")

    if config_path:
        rex_config = load_config(config_path, overrides)
        config._rex_config = rex_config  # type: ignore[attr-defined]
        config._rex_link_catalog = LinkCatalog(rex_config)  # type: ignore[attr-defined]
        config._rex_config_path = config_path  # type: ignore[attr-defined]
    else:
        config._rex_config = None  # type: ignore[attr-defined]
        config._rex_link_catalog = None  # type: ignore[attr-defined]


def _skip_requires_rex(item: pytest.Item) -> str | None:
    """Return skip reason when a hardware test should not run, else ``None``."""
    if item.get_closest_marker("requires_rex") is None:
        return None
    if item.config.getoption("--rex-skip-offline"):
        return "requires_rex skipped (--rex-skip-offline)"
    rex_config = getattr(item.config, "_rex_config", None)
    if rex_config is None:
        return None
    if item.config.getoption("--rex-host"):
        return None
    host = rex_config.host.strip().lower()
    if host in ("127.0.0.1", "localhost", "::1"):
        return (
            "requires_rex skipped (offline host; set --rex-host to the REX device IP)"
        )
    return None


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    """Skip hardware tests offline and link-marker tests when link is disabled."""
    skip_reason = _skip_requires_rex(item)
    if skip_reason:
        pytest.skip(skip_reason)

    marker = item.get_closest_marker("link")
    if marker is None or not marker.args:
        return
    catalog = item.config._rex_link_catalog  # type: ignore[attr-defined]
    if catalog is None:
        return
    link_id = str(marker.args[0])
    if not catalog.is_enabled(link_id):
        pytest.skip(f"Link {link_id} not available in {catalog.profile_name}")


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    """Parametrize ``optical_link`` fixture from enabled catalog ids."""
    if "optical_link" not in metafunc.fixturenames:
        return
    catalog = metafunc.config._rex_link_catalog  # type: ignore[attr-defined]
    if catalog is None:
        return
    ids = catalog.enabled_ids()
    if ids:
        metafunc.parametrize("optical_link", ids, ids=lambda x: str(x))
