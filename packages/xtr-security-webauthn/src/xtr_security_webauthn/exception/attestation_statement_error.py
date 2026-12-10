"""An attestation statement that does not verify."""

from __future__ import annotations

from typing import final

from .authenticator_response_verification_error import AuthenticatorResponseVerificationError

__all__ = ["AttestationStatementError"]


@final
class AttestationStatementError(AuthenticatorResponseVerificationError):
    """A registration's attestation statement failed to verify in its format.

    The statement is the authenticator's proof of what it is; one whose
    signature or certificate does not check out proves nothing, and the
    registration it came with is refused.
    """
