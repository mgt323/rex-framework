"""Shared pytest fixtures for REX framework."""

from __future__ import annotations

from pathlib import Path
from typing import Union

import pytest

from rex.config import RexConfig, load_config
from rex.cpri.session import CpriSession
from rex.ecpri.connection import create_connection_strategy
from rex.ecpri.reservation import ReservationResult
from rex.ecpri.rex_api_client import RexApiClient
from rex.ecpri.session import EcpriSession
from rex.transport.links import LinkCatalog

SessionType = Union[CpriSession, EcpriSession]


@pytest.fixture(scope="session")
def rex_config(pytestconfig: pytest.Config) -> RexConfig:
    """
    Load REX profile from ``--rex-config`` or default ``rex1_cpri.json``.

    Honors ``--rex-host`` and ``--rex-model`` overrides.
    """
    path = pytestconfig.getoption("--rex-config")
    if not path:
        path = str(Path(__file__).resolve().parents[1] / "configs" / "rex1_cpri.json")
    overrides = {}
    if pytestconfig.getoption("--rex-host"):
        overrides["host"] = pytestconfig.getoption("--rex-host")
    if pytestconfig.getoption("--rex-model"):
        overrides["rex_model"] = pytestconfig.getoption("--rex-model")
    return load_config(path, overrides)


@pytest.fixture(scope="session")
def link_catalog(rex_config: RexConfig) -> LinkCatalog:
    """Static link catalog from config (before eCPRI reservation)."""
    return LinkCatalog(rex_config)


@pytest.fixture(scope="session")
def rex_api_client(rex_config: RexConfig) -> RexApiClient:
    """REX API client for eCPRI (stub or vendor module)."""
    return RexApiClient(rex_config)


@pytest.fixture(scope="session")
def ecpri_reservation(
    rex_config: RexConfig, rex_api_client: RexApiClient
) -> ReservationResult | None:
    """
    Session-scoped eCPRI setup/teardown (reserve ports, release on exit).

    Yields ``None`` for CPRI profiles.
    """
    if rex_config.standard != "ecpri":
        yield None
        return
    strategy = create_connection_strategy(rex_config)
    result = strategy.setup(rex_config, rex_api_client)
    yield result
    strategy.teardown(rex_config, rex_api_client)


@pytest.fixture(scope="session")
def runtime_catalog(
    rex_config: RexConfig,
    link_catalog: LinkCatalog,
    ecpri_reservation: ReservationResult | None,
) -> LinkCatalog:
    """Catalog with runtime ports for eCPRI dynamic_pool, else static."""
    if rex_config.standard != "ecpri":
        return link_catalog
    strategy = create_connection_strategy(rex_config)
    return strategy.build_catalog(rex_config, ecpri_reservation)


@pytest.fixture
def rex_session(
    rex_config: RexConfig,
    runtime_catalog: LinkCatalog,
    rex_api_client: RexApiClient,
) -> SessionType:
    """
    Per-test session: ``CpriSession`` or ``EcpriSession`` by standard.

    Same fixture name for shared tests across CPRI and eCPRI.
    """
    if rex_config.standard == "cpri":
        return CpriSession(rex_config, runtime_catalog)
    return EcpriSession(rex_config, runtime_catalog, rex_api_client)


@pytest.fixture
def optical_link(request: pytest.FixtureRequest) -> str:
    """
    One enabled link/channel id per parametrized test case.

    Parametrization is applied in ``pytest_generate_tests`` (plugin).
    """
    return request.param  # type: ignore[attr-defined,no-any-return]
