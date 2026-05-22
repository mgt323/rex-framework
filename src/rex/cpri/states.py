"""CPRI state machine codes from ACTUALSTATUS responses."""

from __future__ import annotations

import re

#: Valid CPRI state machine states (``EF`` is a single state, not E+F).
CPRI_STATE_CODES: tuple[str, ...] = ("A", "B", "C", "D", "EF", "G")

_STATE_RE = re.compile(
    r"^\s*State\s+(EF|[ABCDG])\s*(?:\b|$)",
    re.IGNORECASE,
)


def parse_cpri_state_line(line: str) -> str | None:
    """
    Parse one response line for ``State <code>``.

    Returns:
        Uppercase state code (``EF`` preserved) or ``None`` if no match.
    """
    match = _STATE_RE.match(line.strip())
    if not match:
        return None
    code = match.group(1).upper()
    return "EF" if code == "EF" else code


def parse_cpri_state_from_lines(lines: list[str]) -> str | None:
    """Return the first CPRI state found in ACTUALSTATUS body lines."""
    for line in lines:
        state = parse_cpri_state_line(line)
        if state is not None:
            return state
    return None
