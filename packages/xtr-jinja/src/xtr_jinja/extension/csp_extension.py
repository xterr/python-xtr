"""The ``csp_nonce`` function and the inline code tags, over the request's security policy."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_csp import PolicyContext
from xtr_dependency_injection import current_unit_of_work

from xtr_jinja.exception import JinjaRuntimeError, LogicError

from .abstract_extension import AbstractExtension
from .csp_tag import CSP_ATTRIBUTE, CspTag

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    import jinja2.ext

__all__ = ["CspExtension"]


@final
class CspExtension(AbstractExtension):
    """Lets inline code a template writes through the request's content security policy.

    ``<script nonce="{{ csp_nonce('script') }}">`` carries the request's nonce, and signs
    ``script-src`` with it; ``csp_nonce('style')`` signs ``style-src``. The tags
    ``{% csp_script %}`` and ``{% csp_style %}`` allow the element they enclose by its hash
    instead.

    The nonce and the hashes are the policy context's of the unit of work the template renders
    in — the request being handled — read the moment the template asks, so one environment serves
    every request with its own nonce.
    """

    __slots__ = ()

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {"csp_nonce": self.csp_nonce}

    @override
    def get_tags(self) -> Sequence[type[jinja2.ext.Extension]]:
        return (CspTag,)

    @override
    def get_environment_attributes(self) -> Mapping[str, object]:
        return {CSP_ATTRIBUTE: self.current_policy_context}

    async def csp_nonce(self, usage: str) -> str:
        """Return the request's nonce, letting it sign scripts or styles.

        Args:
            usage: ``"script"`` or ``"style"``, the directive the nonce signs.

        Raises:
            LogicError: When ``usage`` is neither.
            JinjaRuntimeError: If no unit of work is open where the template is rendered.
        """
        match usage:
            case "script" | "style":
                return (await self.current_policy_context()).nonce(usage)
            case _:
                raise LogicError(
                    f'The "csp_nonce" function signs "script" or "style", not {usage!r}.'
                )

    async def current_policy_context(self) -> PolicyContext:
        """Return the policy context of the unit of work the template renders in.

        Raises:
            JinjaRuntimeError: If none is open.
        """
        unit = current_unit_of_work()
        if unit is None:
            raise JinjaRuntimeError(
                "The content security policy a template adds to is the one of the current unit "
                "of work, and none is open: render the template while handling a request."
            )
        return await unit.get(PolicyContext)
