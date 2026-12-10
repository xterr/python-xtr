"""What a check of the page embedding a cross-origin ceremony answers to."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["TopOriginValidatorInterface"]


@runtime_checkable
class TopOriginValidatorInterface(Protocol):
    """Decides which top-level pages may embed a ceremony in a frame of another origin.

    A ceremony run in a cross-origin frame names the top-level page in the
    client data; with no validator configured, every such ceremony is refused.
    """

    def validate(self, top_origin: str) -> None:
        """Accept ``top_origin``, or refuse it.

        Raises:
            AuthenticatorResponseVerificationError: When it is refused.
        """
        ...
