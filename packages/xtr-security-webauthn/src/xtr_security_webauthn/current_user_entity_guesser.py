"""The entity a signed-in user registers a passkey under: theirs, or a new one."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity
from xtr_security_webauthn.user_entity_guesser_interface import UserEntityGuesserInterface
from xtr_security_webauthn.webauthn_display_name_interface import WebauthnDisplayNameInterface
from xtr_security_webauthn.webauthn_name_interface import WebauthnNameInterface

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )
    from xtr_security_webauthn.user_entity_generator_interface import (
        UserEntityGeneratorInterface,
    )

__all__ = ["CurrentUserEntityGuesser"]


@final
class CurrentUserEntityGuesser(UserEntityGuesserInterface):
    """Finds the signed-in user's entity in the realm, or makes one, and names the user.

    A user registering a first passkey has no entity yet: one is made, with a
    new handle, and left unsaved — the registration stores it once its
    response passes, so an abandoned registration leaves nothing behind. The
    browser is told, as the user's name — the username line the passkey picker
    shows — the one a user implementing
    :class:`~xtr_security_webauthn.webauthn_name_interface.WebauthnNameInterface`
    gives, or else their identifier, what they sign in with; and, as their
    display name, the name a user implementing
    :class:`~xtr_security_webauthn.webauthn_display_name_interface.WebauthnDisplayNameInterface`
    gives, or the identifier again: the one name every user has.
    """

    __slots__ = ("_user_entity_generator", "_user_entity_repository")

    def __init__(
        self,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        user_entity_generator: UserEntityGeneratorInterface,
    ) -> None:
        """Find entities in ``user_entity_repository``, and make new ones with the generator.

        Args:
            user_entity_repository: Where the users' entities are kept.
            user_entity_generator: What makes the entity of a user holding none.
        """
        self._user_entity_repository = user_entity_repository
        self._user_entity_generator = user_entity_generator

    @override
    async def find_user_entity(self, realm: str, user: UserInterface) -> UserEntityInterface:
        """Return the entity of ``user`` in ``realm``: the one stored, or a new one, unsaved."""
        identifier = user.get_user_identifier()
        stored = await self._user_entity_repository.find_one_by_user_identifier(realm, identifier)
        if stored is not None:
            return stored
        return self._user_entity_generator.generate(realm, identifier, _display_name_of(user))

    @override
    def public_key_credential_user_entity(
        self, user_entity: UserEntityInterface, user: UserInterface
    ) -> PublicKeyCredentialUserEntity:
        """Return ``user`` as the browser is told of them, under ``user_entity``'s handle."""
        return PublicKeyCredentialUserEntity(
            id=user_entity.get_user_handle(),
            name=_name_of(user),
            display_name=_display_name_of(user),
        )


def _name_of(user: UserInterface) -> str:
    """Return the username ``user`` gives itself, trimmed, or its identifier when it gives none."""
    if isinstance(user, WebauthnNameInterface):
        named = user.get_webauthn_name().strip()
        if named:
            return named
    return user.get_user_identifier()


def _display_name_of(user: UserInterface) -> str:
    """Return the name ``user`` gives itself, trimmed, or its identifier when it gives none."""
    if isinstance(user, WebauthnDisplayNameInterface):
        named = user.get_webauthn_display_name().strip()
        if named:
            return named
    return user.get_user_identifier()
