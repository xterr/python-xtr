"""A condition the application registered, and a decoration of it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, final, override

from xtr_dependency_injection import AutowireDecorated, as_decorator, as_service

from xtr_security_two_factor import TwoFactorConditionInterface

if TYPE_CHECKING:
    from xtr_security_two_factor import AuthenticationContextInterface

__all__ = ["CountedCondition", "CountingCondition"]


@as_service
class CountedCondition(TwoFactorConditionInterface):
    """Lets every sign-in through, counting how often it was asked."""

    def __init__(self) -> None:
        self.asked: int = 0

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        del context
        self.asked += 1
        return True


@final
@as_decorator(CountedCondition)
class CountingCondition(CountedCondition):
    """Decorates the counted condition, asking it in turn."""

    def __init__(self, inner: Annotated[CountedCondition, AutowireDecorated()]) -> None:
        super().__init__()
        self.inner = inner

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        return await self.inner.should_perform_two_factor_authentication(context)
