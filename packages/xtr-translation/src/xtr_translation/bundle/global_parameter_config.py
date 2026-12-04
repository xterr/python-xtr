"""A parameter every translation can use, without each call passing it."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import final

__all__ = ["GlobalParameterConfig"]


@final
@dataclass(frozen=True, slots=True)
class GlobalParameterConfig:
    """A global parameter: a fixed value, or a message translated in each locale.

    Exactly one of ``value`` and ``message`` is set; the bundle's configuration refuses
    anything else.

    Attributes:
        value: The value itself.
        message: A message id, translated into the locale each translation uses.
        parameters: The parameters of ``message``.
        domain: The domain of ``message``; ``messages`` when ``None``.
    """

    value: object = None
    message: str | None = None
    parameters: dict[str, object] = field(default_factory=dict[str, object])
    domain: str | None = None
