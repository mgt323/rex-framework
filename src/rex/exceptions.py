"""Framework exceptions."""


class RexError(Exception):
    """Base error for REX framework."""


class RexTimeout(RexError):
    """Command or connection timed out."""


class RexNotReady(RexError):
    """Expected Ready terminator not received."""


class RexConnectionError(RexError):
    """Socket or API connection failed."""


class LinkNotAvailableError(RexError):
    """Link or channel id is not defined in the active catalog."""


class LinkDisabledError(RexError):
    """Link or channel exists but is disabled."""


class PortInUseError(RexError):
    """Port is locked by another test session."""


class RexConfigError(RexError):
    """Invalid or inconsistent configuration."""
