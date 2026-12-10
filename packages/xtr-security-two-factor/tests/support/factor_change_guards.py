"""A guard of a change of factors answering one standing, and a bundle registering one.

The bundle stands for an application registering its own guard from its own
bundle's ``load_extension``: it registers a factory returning the family's
``FactorChangeGuardInterface`` — a definition under the interface itself, which
outranks the alias the second step's bundle points there — so the guard it
builds decides every change of factors, the step's own routes included.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import Bundle, NoConfig, as_bundle, required_bundle
from xtr_security_http.authentication import FactorChangeGuardInterface, FactorChangeStanding

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["FixedFactorChangeGuard", "SecondFactorDemandingBundle"]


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


def _second_factor_demanding_guard() -> FactorChangeGuardInterface:
    """Build a guard asking every sign-in for a second factor."""
    return FixedFactorChangeGuard(FactorChangeStanding.SECOND_FACTOR_REQUIRED)


@final
@required_bundle("xtr_security_two_factor.bundle:TwoFactorBundle")
@as_bundle("second_factor_demanding")
class SecondFactorDemandingBundle(Bundle[NoConfig]):
    """Registers, as an application's own bundle would, a guard asking for a second factor."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        _ = services.set(_second_factor_demanding_guard)
