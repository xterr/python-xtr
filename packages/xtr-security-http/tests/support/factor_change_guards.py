"""A guard answering one standing, for the tests of what asks a guard."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.authentication.factor_change_guard_interface import (
    FactorChangeGuardInterface,
)

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding

__all__ = ["FixedFactorChangeGuard"]


@final
class FixedFactorChangeGuard(FactorChangeGuardInterface):
    """Answers ``answer`` to every question, and records each one."""

    def __init__(self, answer: FactorChangeStanding) -> None:
        self.answer = answer
        self.asked: list[tuple[TokenInterface, UserInterface, str, str]] = []

    @override
    async def standing(
        self,
        token: TokenInterface,
        user: UserInterface,
        firewall_name: str,
        realm: str,
    ) -> FactorChangeStanding:
        self.asked.append((token, user, firewall_name, realm))
        return self.answer
