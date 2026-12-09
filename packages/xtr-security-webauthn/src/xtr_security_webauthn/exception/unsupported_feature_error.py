"""Something WebAuthn allows that this package does not accept."""

from __future__ import annotations

from typing import final

from .webauthn_error import WebauthnError

__all__ = ["UnsupportedFeatureError"]


@final
class UnsupportedFeatureError(WebauthnError):
    """A registration using a format, a type or a key the package does not take.

    An attestation format outside the ones the package verifies, an
    attestation type it has no name for, a scheme it does not implement: each
    refuses the registration rather than storing what nothing here can vouch
    for. The client is answered as for any other failed registration.
    """
