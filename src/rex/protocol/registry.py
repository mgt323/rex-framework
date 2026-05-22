"""Named command registries per REX model and standard."""

from __future__ import annotations

from typing import Callable

RegistryFactory = Callable[[], object]

_REGISTRY: dict[str, RegistryFactory] = {}


def register(name: str, factory: RegistryFactory) -> None:
    """
    Register a named registry factory.

    Args:
        name: Registry id matching ``command_registry`` in JSON.
        factory: Callable returning registry metadata or handlers.
    """
    _REGISTRY[name] = factory


def get_registry(name: str) -> object:
    """
    Instantiate a registry by name.

    Raises:
        KeyError: Unknown registry name.
    """
    if name not in _REGISTRY:
        raise KeyError(f"Unknown command_registry: {name}")
    return _REGISTRY[name]()


def register_defaults() -> None:
    """Register built-in CPRI and eCPRI registry placeholders."""
    register("cpri_rex1", lambda: {"standard": "cpri", "model": "rex1"})
    register("cpri_rex2", lambda: {"standard": "cpri", "model": "rex2"})
    register("ecpri_rex1", lambda: {"standard": "ecpri", "model": "rex1"})
    register("ecpri_rex2", lambda: {"standard": "ecpri", "model": "rex2"})
