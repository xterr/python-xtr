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

    Every call names the realm the firewall keeps its users' second factors
    under, so two firewalls whose users' identifiers overlap never share an
    enrolment: one provider serves every firewall, and reads the user's factor
    in the realm it is handed.
    """

    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        """Tell whether the user ``context`` names must prove this factor.

        Answered from what the user enrolled: a user without this factor is
        never asked for it. The realm is the context's.
        """
        ...

    def needs_preparation(self) -> bool:
        """Tell whether something must be sent to the user before a code can be checked."""
        ...

    async def prepare_authentication(self, user: UserInterface, realm: str) -> None:
        """Send ``user`` whatever they need to answer: a code by email, a challenge.

        Args:
            user: The user the pending sign-in is for.
            realm: The realm the user's second factors are kept under.
        """
        ...

    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str,
    ) -> bool:
        """Tell whether ``authentication_code`` proves this factor for ``user``.

        Args:
            user: The user the pending sign-in is for.
            authentication_code: The code as it was submitted.
            realm: The realm the user's second factors are kept under.

        Raises:
            AuthenticationError: When the code cannot be weighed at all, or
                was accepted before — anything a provider raises while a
                passport is checked must be one, or the login ends as a server
                error.
        """
        ...

    def get_authentication_method(self) -> str:
        """Return the method a proof of this factor is recorded under on the token.

        One of the names
        :class:`~xtr_security_core.authentication.authentication_method.AuthenticationMethod`
        lists — ``otp`` for a one-time code — so the token's proofs, and the
        ``amr`` of an ID token, say how the user signed in.
        """
        ...
