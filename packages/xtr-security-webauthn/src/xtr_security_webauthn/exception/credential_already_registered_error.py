"""A credential id some user registered already."""

from __future__ import annotations

from typing import final

from .webauthn_error import WebauthnError

__all__ = ["CredentialAlreadyRegisteredError"]


@final
class CredentialAlreadyRegisteredError(WebauthnError):
    """A registration whose credential id is held by a credential record already.

    WebAuthn asks the server to refuse a credential id it already knows,
    whoever registered it: two records under one id would let one account sign
    in as the other. A store raises it from the unique key on the id, so two
    registrations racing with one id store one record.
    """
