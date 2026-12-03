"""The shorthand for a message to translate later, short enough to wrap every literal in."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .translatable_message import TranslatableMessage

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["t"]


def t(
    message: str,
    parameters: Mapping[str, object] | None = None,
    domain: str | None = None,
) -> TranslatableMessage:
    """Return ``message`` as a :class:`TranslatableMessage`.

    The extraction commands look for calls to this name, so a message written through it is
    found in the code without being run.

    Args:
        message: The message, or the id a catalogue stores it under.
        parameters: Values written into the message in place of their names.
        domain: The group of messages to look in, or ``None`` for the default.
    """
    return TranslatableMessage(message, parameters, domain)
