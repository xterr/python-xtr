"""What a way of proving the second factor answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["TwoFactorProviderInterface"]


@runtime_checkable
class TwoFactorProviderInterface(Protocol):
    """One way a user proves the second factor: an authenticator app, a code by email.

    Once the first factor succeeded, a provider is asked whether the user it
    authenticated has this factor at all. A provider that has something to
    send before it can check a code — an email, a challenge — needs
    preparing, once per pending sign-in, before its form is shown; one that
    sends nothing is counted prepared from the start. Then it checks the code
    the user submitted, and names the method its proof is recorded under.

    Asynchronous: a provider reads what the user enrolled from a store, and
    preparing one sends something.
    """

    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        """Tell whether the user ``context`` names must prove this factor.

        Answered from what the user enrolled: a user without this factor is
        never asked for it.
        """
        ...

    def needs_preparation(self) -> bool:
        """Tell whether something must be sent to the user before a code can be checked."""
        ...

    async def prepare_authentication(self, user: UserInterface) -> None:
        """Send ``user`` whatever they need to answer: a code by email, a challenge."""
        ...

    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
    ) -> bool:
        """Tell whether ``authentication_code`` proves this factor for ``user``."""
        ...

    def get_authentication_method(self) -> str:
        """Return the method a proof of this factor is recorded under on the token.

        One of the names
        :class:`~xtr_security_core.authentication.authentication_method.AuthenticationMethod`
        lists — ``otp`` for a one-time code — so the token's proofs, and the
        ``amr`` of an ID token, say how the user signed in.
        """
        ...
