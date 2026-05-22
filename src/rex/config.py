"""Load and validate REX configuration from JSON profiles."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from rex.exceptions import RexConfigError


class TimeoutsConfig(BaseModel):
    """Socket and command timeouts in seconds."""

    connect_s: float = 5.0
    command_s: float = 30.0


class PortPoolConfig(BaseModel):
    """eCPRI multiuser port pool range (inclusive)."""

    min: int = 1120
    max: int = 1125


class LinkEntry(BaseModel):
    """CPRI optical link or generic entry with optional channel number."""

    id: str
    port: int | None = None
    channel: int | None = None
    enabled: bool = True


class ChannelEntry(BaseModel):
    """eCPRI channel definition with numeric index and optional fixed port."""

    id: str
    channel: int
    port: int | None = None
    enabled: bool = True


class RexConfig(BaseModel):
    """
    Root configuration for a REX test profile.

    Loaded from JSON; supports CPRI (static links) and eCPRI (connection strategies).
    """

    rex_model: Literal["rex1", "rex2"] = "rex1"
    standard: Literal["cpri", "ecpri"] = "cpri"
    host: str = "127.0.0.1"
    command_registry: str | None = None
    connection_strategy: Literal["static", "dynamic_pool", "single_user_1111"] | None = None
    ecpri_mode: Literal["multiuser", "single_user"] | None = None
    control_port: int = 1111
    port_pool: PortPoolConfig | None = None
    rex_api_module_path: str | None = None
    links: list[LinkEntry] = Field(default_factory=list)
    channels: list[ChannelEntry] = Field(default_factory=list)
    timeouts: TimeoutsConfig = Field(default_factory=TimeoutsConfig)
    line_ending: str = "\n"
    ready_token: str = "Ready"
    exclusive_ports: bool = True

    @field_validator("links", "channels", mode="before")
    @classmethod
    def _default_lists(cls, v: Any) -> list:
        """Treat missing or null JSON arrays as empty lists."""
        return v or []

    @model_validator(mode="after")
    def _validate_standard(self) -> RexConfig:
        """Enforce CPRI vs eCPRI required fields and unique link/channel ids."""
        if self.standard == "cpri":
            if not self.links:
                raise RexConfigError("CPRI config requires non-empty 'links' array")
            if self.connection_strategy is not None:
                raise RexConfigError("CPRI config must not set connection_strategy")
        elif self.standard == "ecpri":
            if not self.connection_strategy:
                raise RexConfigError("eCPRI config requires connection_strategy")
            if not self.channels and not self.links:
                raise RexConfigError("eCPRI config requires 'channels' or 'links'")
            if self.connection_strategy == "dynamic_pool" and not self.port_pool:
                self.port_pool = PortPoolConfig()
        ids = [e.id for e in self.all_entries()]
        if len(ids) != len(set(ids)):
            raise RexConfigError("Duplicate link/channel ids in config")
        return self

    def all_entries(self) -> list[LinkEntry | ChannelEntry]:
        """Return link or channel entries for the active standard."""
        if self.standard == "cpri":
            return list(self.links)
        return list(self.channels) if self.channels else [
            ChannelEntry(id=e.id, channel=e.channel or 0, port=e.port, enabled=e.enabled)
            for e in self.links
        ]

    @property
    def profile_name(self) -> str:
        """Short profile identifier, e.g. ``rex1_cpri``."""
        return f"{self.rex_model}_{self.standard}"


def load_config(path: str | Path, overrides: dict[str, Any] | None = None) -> RexConfig:
    """
    Load a JSON config file and apply optional overrides.

    Also reads ``REX_HOST``, ``REX_MODEL``, and ``REX_API_MODULE_PATH`` from the environment.
    """
    p = Path(path)
    if not p.exists():
        raise RexConfigError(f"Config file not found: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if overrides:
        data.update({k: v for k, v in overrides.items() if v is not None})
    env_host = os.environ.get("REX_HOST")
    if env_host:
        data["host"] = env_host
    env_model = os.environ.get("REX_MODEL")
    if env_model:
        data["rex_model"] = env_model
    api_path = os.environ.get("REX_API_MODULE_PATH")
    if api_path:
        data["rex_api_module_path"] = api_path
    return RexConfig.model_validate(data)


def default_config_path(project_root: Path | None = None) -> Path:
    """Return the default CPRI config path under ``configs/rex1_cpri.json``."""
    root = project_root or Path(__file__).resolve().parents[2]
    return root / "configs" / "rex1_cpri.json"
