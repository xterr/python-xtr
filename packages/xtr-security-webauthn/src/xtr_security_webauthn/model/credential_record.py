"""The stored credential record a deployment gets when it asks for nothing more."""

from __future__ import annotations

from .abstract_credential_record import AbstractCredentialRecord

__all__ = ["CredentialRecord"]


class CredentialRecord(AbstractCredentialRecord):
    """A registered passkey, with exactly what the package needs.

    The default class a registration creates its record as. It adds nothing: a
    deployment that needs more — a column of its own — extends
    :class:`~xtr_security_webauthn.model.abstract_credential_record.AbstractCredentialRecord`
    or this class.
    """
