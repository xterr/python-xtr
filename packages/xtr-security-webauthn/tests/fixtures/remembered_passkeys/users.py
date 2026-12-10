"""The fixture's users, each carrying a security stamp a changed factor moves on."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import as_service
from xtr_security_core.exception import UserNotFoundError
from xtr_security_core.user.user_provider_interface import UserProviderInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["StampedUser", "StampedUsers", "Stamps"]


@final
@dataclass(frozen=True, slots=True)
class StampedUser:
    """A user, and the stamp a remember-me cookie is signed over."""

    identifier: str
    security_stamp: str

    def get_roles(self) -> Sequence[str]:
        """Return the one role every user of the fixture holds."""
        return ("ROLE_USER",)

    def get_user_identifier(self) -> str:
        """Return what the user signs in with."""
        return self.identifier


@final
@as_service
class Stamps:
    """Each user's security stamp, moved on by every change of their factors."""

    def __init__(self) -> None:
        """Hold every user at the first stamp."""
        self._moves: dict[str, int] = {}

    def of(self, identifier: str) -> str:
        """Return the stamp of ``identifier``."""
        return str(self._moves.get(identifier, 0))

    def move_on(self, identifier: str) -> None:
        """Change the stamp of ``identifier``."""
        self._moves[identifier] = self._moves.get(identifier, 0) + 1


@final
@as_service
class StampedUsers(UserProviderInterface):
    """Loads ada, the fixture's one user, carrying her current stamp."""

    __slots__ = ("_stamps",)

    def __init__(self, stamps: Stamps) -> None:
        """Read the stamps from ``stamps``."""
        self._stamps = stamps

    @override
    async def load_user_by_identifier(self, identifier: str) -> UserInterface:
        """Return ada as she stands now.

        Raises:
            UserNotFoundError: For anyone else.
        """
        if identifier != "ada":
            raise UserNotFoundError(f"No user {identifier!r}.")
        return StampedUser(identifier, self._stamps.of(identifier))

    @override
    async def refresh_user(self, user: UserInterface) -> UserInterface:
        """Return ``user`` as she stands now."""
        return await self.load_user_by_identifier(user.get_user_identifier())

    @override
    def supports_class(self, user_class: type) -> bool:
        """Support the stamped users this provider loads."""
        return issubclass(user_class, StampedUser)
