"""What an authenticator app's secret is bound to: the enrolment it was drawn for."""

from __future__ import annotations

from typing import Final

__all__ = ["secret_binding"]

_LABEL: Final = b"xtr-security-two-factor totp enrolment\x00"
"""What an enrolment's identifier is prefixed with: it binds this secret, and nothing else."""


def secret_binding(credential_identifier: str) -> bytes:
    """Return what the secret of the enrolment ``credential_identifier`` is bound to.

    The secret is encrypted with it as associated data, so the text a store
    keeps reads back for that enrolment alone: copied into another one — whose
    user would then be asked for the codes of an app someone else holds — it
    is refused like text that was altered. The enrolment's identifier is what
    binds it, for it is drawn with the secret and never changes, while the
    realm and the user an enrolment belongs to may be rewritten by a migration
    that keeps the same app.

    It binds the secret to its enrolment, not the enrolment to its user: a
    whole record moved — its identifier with it — reads back wherever it is
    put, so the store's write access is guarded like the keys.
    """
    return _LABEL + credential_identifier.encode()
