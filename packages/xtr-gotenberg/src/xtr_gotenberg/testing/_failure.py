"""The one way every check reports a failed expectation: what was recorded, against what was not."""

from __future__ import annotations

from difflib import unified_diff
from typing import TYPE_CHECKING, NoReturn

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

__all__ = ["expected_lines", "fail"]


def fail(expectation: str, recorded: Sequence[str], expected: Sequence[str]) -> NoReturn:
    """Raise an :class:`AssertionError` saying ``expectation`` did not hold, and how.

    Every recorded line is shown, not only those around the difference: a request is short,
    and the line a reader is looking for is often the one beside the difference.

    Args:
        expectation: What did not hold, worded to follow "Failed asserting that".
        recorded: What was sent, a line per part, header or route.
        expected: The same lines as the check wanted them.

    Raises:
        AssertionError: Always.
    """
    context = max(len(recorded), len(expected))
    diff = unified_diff(
        recorded, expected, fromfile="recorded", tofile="expected", n=context, lineterm=""
    )
    raise AssertionError("\n".join([f"Failed asserting that {expectation}.", *diff]))


def expected_lines(lines: Iterable[tuple[str, bool]], wanted: str) -> list[str]:
    """Return the recorded lines as a check wanted them, ``wanted`` among them.

    Args:
        lines: Each recorded line, and whether it is one ``wanted`` stands for.
        wanted: The line the check expected.

    Returns:
        The lines, ``wanted`` in place of the first one it stands for and the others it
        stands for left out — or ``wanted`` last, when it stands for none.
    """
    expected: list[str] = []
    placed = False
    for line, matching in lines:
        if not matching:
            expected.append(line)
        elif not placed:
            expected.append(wanted)
            placed = True

    return expected if placed else [*expected, wanted]
