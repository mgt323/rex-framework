"""Unit tests for CPRI state parsing from ACTUALSTATUS lines."""

import pytest

from rex.cpri.states import CPRI_STATE_CODES, parse_cpri_state_from_lines, parse_cpri_state_line


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("State A", "A"),
        ("State B", "B"),
        ("State C", "C"),
        ("State D", "D"),
        ("State EF", "EF"),
        ("State G", "G"),
        ("state ef", "EF"),
        ("  State G  ", "G"),
        ("LINK_UP", None),
        ("State X", None),
    ],
)
def test_parse_cpri_state_line(line: str, expected: str | None) -> None:
    """Recognize valid State lines and reject unknown codes."""
    assert parse_cpri_state_line(line) == expected


def test_parse_cpri_state_from_lines_first_match() -> None:
    """Return the first valid state when multiple lines are present."""
    lines = ["LINK_UP", "State D", "State A"]
    assert parse_cpri_state_from_lines(lines) == "D"


def test_cpri_state_codes_complete() -> None:
    """Documented CPRI states match the parser alphabet."""
    assert set(CPRI_STATE_CODES) == {"A", "B", "C", "D", "EF", "G"}
