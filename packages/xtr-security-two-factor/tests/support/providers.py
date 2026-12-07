"""A provider of the second step whose users, code and preparation a test decides."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_core.authentication.authentication_method import AuthenticationMethod

from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)

if TYPE_CHECKING:
    from collections.abc import Collection

    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["CODE", "FakeProvider"]

#: The code a fake provider accepts unless a test names another.
CODE = "123456"


@final
class FakeProvider(TwoFactorProviderInterface):
    """Proves a second factor with one code, for the users a test enrolled in it.

    It records what the step did with it — whom it prepared, which codes it
    checked and for whom — so a test asserts what the step did, not how it
    called a mock.
    """

    def __init__(
        self,
        code: str = CODE,
        *,
        enrolled: Collection[str] = ("ada",),
        preparation: bool = False,
        method: str = AuthenticationMethod.ONE_TIME_PASSWORD,
    ) -> None:
        """Accept ``code`` from the users ``enrolled``, recording each proof as ``method``."""
        self._code = code
        self._enrolled = frozenset(enrolled)
        self._preparation = preparation
        self._method = method
        self.prepared: list[str] = []
        self.checked: list[tuple[str, str]] = []

    @override
    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        """Tell whether the user the first factor authenticated is enrolled."""
        return context.get_user().get_user_identifier() in self._enrolled

    @override
    def needs_preparation(self) -> bool:
        """Tell whether the test made this provider send something first."""
        return self._preparation

    @override
    async def prepare_authentication(self, user: UserInterface) -> None:
        """Record that ``user`` was prepared."""
        self.prepared.append(user.get_user_identifier())

    @override
    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
    ) -> bool:
        """Record the check, and accept the code for an enrolled user."""
        identifier = user.get_user_identifier()
        self.checked.append((identifier, authentication_code))
        return identifier in self._enrolled and authentication_code == self._code

    @override
    def get_authentication_method(self) -> str:
        """Return the method a proof of this provider is recorded under."""
        return self._method
