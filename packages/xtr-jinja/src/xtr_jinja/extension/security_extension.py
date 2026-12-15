"""The ``is_granted`` function: an authorization decision for the current unit of work."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import current_unit_of_work
from xtr_security_core import AuthorizationCheckerInterface

from xtr_jinja.exception import JinjaRuntimeError

from .abstract_extension import AbstractExtension

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

__all__ = ["SecurityExtension"]


@final
class SecurityExtension(AbstractExtension):
    """``{% if is_granted('ROLE_ADMIN') %}``: whether the current user may do something.

    The decision is the authorization checker's of the unit of work the template is rendered
    in — the request being handled — read the moment the template asks, so one environment
    serves every request with the right user's answer. The user itself is ``app.user``.
    """

    __slots__ = ()

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {"is_granted": self.is_granted}

    async def is_granted(self, attribute: object, subject: object = None) -> bool:
        """Tell whether the current user may have ``attribute`` over ``subject``.

        Raises:
            JinjaRuntimeError: If no unit of work is open where the template is rendered.
        """
        unit = current_unit_of_work()
        if unit is None:
            raise JinjaRuntimeError(
                'The "is_granted" function decides for the current unit of work, and none is '
                "open: render the template while handling a request, a message or a command."
            )
        checker = await unit.get(AuthorizationCheckerInterface)
        return await checker.is_granted(attribute, subject)
