"""The code a second step's submission carries, for the pending sign-in it proves."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_core.exception import InvalidArgumentError
from xtr_security_http.authenticator.passport.credentials.credentials_interface import (
    CredentialsInterface,
)

if TYPE_CHECKING:
    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )

__all__ = ["TwoFactorCodeCredentials"]


@final
class TwoFactorCodeCredentials(CredentialsInterface):
    """A code submitted for the provider a pending sign-in asks for now.

    Carried on the second step's passport for the listeners that check codes:
    the one checking it with the current provider, and any that accepts a code
    of its own kind for every provider — a backup code. It carries the pending
    token it was submitted for, which says which provider is asked for and is
    what the sign-in completes. The first listener the code proves marks it
    resolved, which drops the code: a one-time code is a secret until it is
    spent, and nothing reads it after the check. Reading it afterwards is
    refused. A code of its own kind is resolved in place of the provider: the
    provider never checked it, so nothing it sends first was ever needed.
    """

    __slots__ = ("_code", "_in_place_of_the_provider", "_resolved", "_two_factor_token")

    def __init__(self, two_factor_token: TwoFactorTokenInterface, code: str) -> None:
        """Record the pending token and the code submitted for it.

        Args:
            two_factor_token: The pending sign-in the code was submitted for.
            code: The code as it was submitted, the empty string when none was.
        """
        self._two_factor_token = two_factor_token
        self._code = code
        self._resolved = False
        self._in_place_of_the_provider = False

    def get_two_factor_token(self) -> TwoFactorTokenInterface:
        """Return the pending sign-in the code was submitted for."""
        return self._two_factor_token

    def get_code(self) -> str:
        """Return the code as it was submitted, before it is checked.

        Raises:
            InvalidArgumentError: When the code was already checked, and dropped.
        """
        if self._resolved:
            raise InvalidArgumentError(
                "The two-factor code is erased: a listener already checked it.",
            )
        return self._code

    def mark_resolved(self, *, in_place_of_the_provider: bool = False) -> None:
        """Mark the code proven, and drop it.

        Args:
            in_place_of_the_provider: Whether the code proved the step in place
                of the provider asked for now — a backup code — rather than
                through it.
        """
        self._resolved = True
        self._in_place_of_the_provider = in_place_of_the_provider
        self._code = ""

    @override
    def is_resolved(self) -> bool:
        """Tell whether the code proved the provider it was submitted for."""
        return self._resolved

    def is_resolved_in_place_of_the_provider(self) -> bool:
        """Tell whether a code of its own kind proved the step, the provider never asked."""
        return self._in_place_of_the_provider
