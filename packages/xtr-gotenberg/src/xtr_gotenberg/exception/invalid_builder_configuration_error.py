"""A builder was given a value Gotenberg cannot take."""

from __future__ import annotations

from typing import final

from .gotenberg_runtime_error import GotenbergRuntimeError

__all__ = ["InvalidBuilderConfigurationError"]


@final
class InvalidBuilderConfigurationError(GotenbergRuntimeError):
    """A builder was given a value Gotenberg cannot take.

    A length without a known unit, a quality outside its range, a configured default of the
    wrong kind: the builder refuses it before anything is sent, so the request Gotenberg
    would have refused never leaves the application.
    """
