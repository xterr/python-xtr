"""Where credential records and user entities are kept.

One contract per model —
:class:`~xtr_security_webauthn.repository.credential_record_repository_interface.CredentialRecordRepositoryInterface`
and
:class:`~xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface.PublicKeyCredentialUserEntityRepositoryInterface`
— and two shipped stores of each: :mod:`xtr_security_webauthn.repository.in_memory`,
for tests and single-process demonstrations, and
:mod:`xtr_security_webauthn.repository.orm`, in a database through the ORM
integration (the package's ``orm`` extra). Every write a sign-in or a
registration depends on is one conditional statement, never a read, a check
and a save, so two requests racing decide once.
"""

from __future__ import annotations

from .credential_record_repository_interface import CredentialRecordRepositoryInterface
from .public_key_credential_user_entity_repository_interface import (
    PublicKeyCredentialUserEntityRepositoryInterface,
)

__all__ = [
    "CredentialRecordRepositoryInterface",
    "PublicKeyCredentialUserEntityRepositoryInterface",
]
