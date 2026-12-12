"""A user that gives the passkey picker a username of its own, as an application's user may."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["UsernamedUser"]


@final
@dataclass(frozen=True, slots=True)
class UsernamedUser:
    """A user carrying the username it wants the passkey picker to show.

    Attributes:
        identifier: What the user signs in with.
        username: The username line it wants shown; blank to show the identifier.
    """

    identifier: str
    username: str

    def get_roles(self) -> Sequence[str]:
        """Return no role: the tests weigh names, not grants."""
        return ()

    def get_user_identifier(self) -> str:
        """Return what the user signs in with."""
        return self.identifier

    def get_webauthn_name(self) -> str:
        """Return the username line it wants shown."""
        return self.username
