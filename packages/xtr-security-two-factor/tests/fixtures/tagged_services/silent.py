"""A provider nobody enrolled in, for the cases that only need one to exist."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from xtr_security_two_factor import TwoFactorProviderInterface

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor import AuthenticationContextInterface

__all__ = ["SilentProvider"]


class SilentProvider(TwoFactorProviderInterface):
    """Has no user's factor, and accepts no code."""

    @override
    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        del context
        return False

    @override
    def needs_preparation(self) -> bool:
        return False

    @override
    async def prepare_authentication(self, user: UserInterface, realm: str) -> None:
        del user, realm

    @override
    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str,
    ) -> bool:
        del user, authentication_code, realm
        return False

    @override
    def get_authentication_method(self) -> str:
        return "sms"
