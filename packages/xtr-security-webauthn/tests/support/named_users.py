"""A user that names itself to the passkey, as an application's own user class may."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["NamedUser"]


@final
@dataclass(frozen=True, slots=True)
class NamedUser:
    """A user carrying the name it wants the browser to show beside its passkeys.

    Attributes:
        identifier: What the user signs in with.
        display_name: What it wants shown; empty to show the identifier.
    """

    identifier: str
    display_name: str

    def get_roles(self) -> Sequence[str]:
        """Return no role: the tests weigh names, not grants."""
        return ()

    def get_user_identifier(self) -> str:
        """Return what the user signs in with."""
        return self.identifier

    def get_webauthn_display_name(self) -> str:
        """Return what the user wants shown beside its passkeys."""
        return self.display_name
