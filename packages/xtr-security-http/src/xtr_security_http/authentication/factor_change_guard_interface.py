"""What weighs whether a finished sign-in may change what protects a user's account."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

    from .factor_change_standing import FactorChangeStanding

__all__ = ["FactorChangeGuardInterface"]


@runtime_checkable
class FactorChangeGuardInterface(Protocol):
    """Weighs whether a finished sign-in may add, replace or remove one of the user's factors.

    Every package letting a user change what protects their account — a
    second factor, a passkey — asks the one guard the application registers,
    so a sign-in that may not change one may change none. The package that
    knows most about a user's factors registers it from its bundle's
    ``load_extension``; a package needing one registers its fallback from
    its ``process`` only when none is registered by then.
    """

    async def standing(
        self,
        token: TokenInterface,
        user: UserInterface,
        firewall_name: str,
        realm: str,
    ) -> FactorChangeStanding:
        """Tell whether the finished sign-in ``token`` may change the factors now.

        Asked of a finished sign-in only — neither pending nor remembered —
        which the caller checks first.

        Args:
            token: The sign-in asking for the change.
            user: The user it signed in, as the firewall reloaded it.
            firewall_name: The firewall serving the request. An application's
                own guard may weigh it to apply a policy of its own per
                firewall; the shipped guards decide by the realm alone.
            realm: The realm the change is made in. A guard weighs the user's
                factors there, whichever firewall serves the request: a
                firewall skipping a step another one runs on the same realm
                must not change what that step protects.
        """
        ...
