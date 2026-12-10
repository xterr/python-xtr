"""The entity of a user registering a first passkey, its handle 32 random bytes."""

from __future__ import annotations

import secrets
from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock

from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.user_entity_generator_interface import UserEntityGeneratorInterface

if TYPE_CHECKING:
    from xtr_clock import ClockInterface

    from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["UserEntityGenerator"]

_HANDLE_LENGTH: Final = 32
"""How many random bytes a handle has: as WebAuthn recommends, and no guess finds another's."""


@final
class UserEntityGenerator(UserEntityGeneratorInterface):
    """Makes a user's entity with a handle of 32 random bytes, and nothing personal in it.

    An authenticator may show the handle, and a password manager syncs it
    with the passkey, so it says nothing about the user: random bytes from
    the operating system's source, made once per user and kept.
    """

    __slots__ = ("_clock", "_user_entity_class")

    def __init__(
        self,
        user_entity_class: type[AbstractUserEntity] = UserEntity,
        clock: ClockInterface | None = None,
    ) -> None:
        """Make entities of ``user_entity_class``, dated by ``clock``.

        Args:
            user_entity_class: The class an entity is made as.
            clock: The reader of the current instant. Defaults to the system
                clock.
        """
        self._user_entity_class: type[AbstractUserEntity] = user_entity_class
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    def generate(self, realm: str, user_identifier: str, display_name: str) -> UserEntityInterface:
        """Return a new entity of ``user_identifier`` in ``realm``, its handle random."""
        return self._user_entity_class(
            secrets.token_bytes(_HANDLE_LENGTH),
            realm,
            user_identifier,
            display_name=display_name,
            created_at=self._clock.now(),
        )
