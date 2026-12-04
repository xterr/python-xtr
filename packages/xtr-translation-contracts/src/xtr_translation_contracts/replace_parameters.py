"""Write a message's parameters into its text, every name at once."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["replace_parameters"]


def replace_parameters(message: str, parameters: Mapping[str, object]) -> str:
    """Return ``message`` with every parameter name replaced by its value, written as text.

    The message is scanned once, left to right: at each position the longest matching name
    wins, and what a value put into the message is never scanned again — so values are free
    to contain other names, or the names of other values, without being rewritten. An empty
    name matches nothing and is ignored.

    Args:
        message: The text holding the names.
        parameters: Values keyed by the name that stands for them in the message. A value
            that is not a string is written with :class:`str`.

    Returns:
        The message with every name replaced.
    """
    names = sorted((name for name in parameters if name), key=len, reverse=True)
    if not names:
        return message
    pattern = re.compile("|".join(re.escape(name) for name in names))
    return pattern.sub(lambda match: str(parameters[match.group(0)]), message)
