"""What one step of a ceremony answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CeremonyStepInterface"]


@runtime_checkable
class CeremonyStepInterface(Protocol):
    """One step of a WebAuthn ceremony: it checks one thing, and refuses or records.

    The steps of a ceremony run in the order WebAuthn lists them; the first to
    refuse ends the ceremony.
    """

    def process(self, context: CeremonyContext) -> None:
        """Check what this step checks in ``context``, recording any finding on it.

        Raises:
            AuthenticatorResponseVerificationError: When the step refuses the
                ceremony; the message names the step, for the log.
        """
        ...
