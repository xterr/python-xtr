"""The stored user entity every class of one starts from."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from xtr_security_webauthn._masked import masked
from xtr_security_webauthn._placeholders import refuse_placeholder_user_handle
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["AbstractUserEntity"]


# Deliberately not a subclass of UserEntityInterface, although it satisfies it:
# an application maps its own class on this base together with a declarative
# base of its own, and a contract built by the typing machinery cannot share a
# class with a mapped base built by a different one — the two metaclasses
# collide and the application's class cannot be defined at all. Every reader
# here takes the contract, so nothing is lost by not declaring it.
class AbstractUserEntity:
    """Holds the user a passkey signs in, and nothing about how it is stored.

    The base an application extends when its entities need columns of their
    own; :class:`~xtr_security_webauthn.model.user_entity.UserEntity` is the
    one shipped, and a deployment that needs no more uses it.

    The placeholder handle a lookup of nobody asks for is refused here, so no
    generator — an application's own included — can make an entity that such a
    lookup would find.

    Not slotted: a mapped class keeps its state where the mapping looks for it.
    """

    def __init__(
        self,
        user_handle: bytes,
        realm: str,
        user_identifier: str,
        *,
        display_name: str,
        created_at: datetime,
    ) -> None:
        """Keep the user ``user_identifier`` of ``realm`` under ``user_handle``.

        Args:
            user_handle: The opaque handle the user's passkeys carry.
            realm: The realm the user signs in to.
            user_identifier: The identifier the firewall's user provider loads
                the user by.
            display_name: The name the user is shown as.
            created_at: When the entity was made.

        Raises:
            InvalidDataError: When ``user_handle`` is the placeholder handle.
        """
        refuse_placeholder_user_handle(user_handle)
        self._user_handle: bytes = user_handle
        self._realm: str = realm
        self._user_identifier: str = user_identifier
        self._display_name: str = display_name
        self._created_at: datetime = created_at

    def get_user_handle(self) -> bytes:
        """Return the opaque handle the user's passkeys carry."""
        return self._user_handle

    def get_realm(self) -> str:
        """Return the realm the user signs in to."""
        return self._realm

    def get_user_identifier(self) -> str:
        """Return the identifier the firewall's user provider loads the user by."""
        return self._user_identifier

    def get_display_name(self) -> str:
        """Return the name the user was shown as when the entity was made."""
        return self._display_name

    def get_created_at(self) -> datetime:
        """Return when the user registered a first passkey."""
        return self._created_at

    def to_public_key_credential_user_entity(self) -> PublicKeyCredentialUserEntity:
        """Return the user as options name them to the browser."""
        return PublicKeyCredentialUserEntity(
            id=self._user_handle, name=self._user_identifier, display_name=self._display_name
        )

    @override
    def __repr__(self) -> str:
        """Name the type, the realm and the handle, masked: never the user."""
        shown = masked(self._user_handle)
        return f"{type(self).__name__}(realm={self._realm!r}, user_handle={shown!r})"
