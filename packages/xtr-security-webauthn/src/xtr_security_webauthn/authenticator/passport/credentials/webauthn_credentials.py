"""The passkey a sign-in posted, the options it answers and the record it names."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.authenticator.passport.credentials.credentials_interface import (
    CredentialsInterface,
)

from xtr_security_webauthn._masked import masked

if TYPE_CHECKING:
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.options_storage.options_item import OptionsItem
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential

__all__ = ["WebauthnCredentials"]


@final
class WebauthnCredentials(CredentialsInterface):
    """What a passkey sign-in proves: the assertion posted, against the record it names.

    The authenticator finds the options the assertion answers, the stored
    record of the passkey and the user it signs in, and checks the signature
    once; the ceremony that resolves these credentials checks every step of
    the assertion against them, the signature again among them.
    """

    __slots__ = ("_credential", "_item", "_record", "_resolved", "_user_entity")

    def __init__(
        self,
        credential: PublicKeyCredential,
        item: OptionsItem,
        record: CredentialRecordInterface,
        user_entity: UserEntityInterface,
    ) -> None:
        """Carry the assertion posted, the options it answers, and what it names.

        Args:
            credential: The credential the browser posted.
            item: The options the sign-in was started with, taken.
            record: The stored record of the passkey the credential names.
            user_entity: The user the passkey signs in.
        """
        self._credential = credential
        self._item = item
        self._record = record
        self._user_entity = user_entity
        self._resolved = False

    @override
    def __repr__(self) -> str:
        """Name the type and the credential, masked."""
        return f"{type(self).__name__}(credential_id={masked(self._record.get_credential_id())!r})"

    def get_credential(self) -> PublicKeyCredential:
        """Return the credential the browser posted."""
        return self._credential

    def get_options_item(self) -> OptionsItem:
        """Return the options the sign-in was started with."""
        return self._item

    def get_record(self) -> CredentialRecordInterface:
        """Return the stored record of the passkey."""
        return self._record

    def get_user_entity(self) -> UserEntityInterface:
        """Return the user the passkey signs in."""
        return self._user_entity

    def mark_resolved(self) -> None:
        """Record that every step of the ceremony passed."""
        self._resolved = True

    @override
    def is_resolved(self) -> bool:
        """Tell whether every step of the ceremony passed."""
        return self._resolved
