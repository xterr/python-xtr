"""The ``csrf_token`` function: a forgery token minted for the current unit of work."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import current_unit_of_work
from xtr_security_csrf import CsrfTokenManagerInterface

from xtr_jinja.exception import JinjaRuntimeError

from .abstract_extension import AbstractExtension

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

__all__ = ["CsrfExtension"]


@final
class CsrfExtension(AbstractExtension):
    """``{{ csrf_token('delete-post') }}``: the token a form proves it came from the site with.

    The token is minted by the token manager of the unit of work the template is rendered in —
    the request being handled, whose session keeps it — the moment the template asks.
    """

    __slots__ = ()

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {"csrf_token": self.get_csrf_token}

    async def get_csrf_token(self, token_id: str) -> str:
        """Return the value of the token for ``token_id``, minted when none is stored yet.

        Raises:
            JinjaRuntimeError: If no unit of work is open where the template is rendered.
        """
        unit = current_unit_of_work()
        if unit is None:
            raise JinjaRuntimeError(
                'The "csrf_token" function mints the token of the current unit of work, and '
                "none is open: render the template while handling a request."
            )
        manager = await unit.get(CsrfTokenManagerInterface)
        return (await manager.get_token(token_id)).get_value()
