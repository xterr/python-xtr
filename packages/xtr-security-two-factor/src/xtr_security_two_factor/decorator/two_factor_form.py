"""The marker that injects what the code form of a pending sign-in is rendered from."""

from __future__ import annotations

from collections.abc import MutableMapping
from dataclasses import replace
from typing import TYPE_CHECKING, cast, final

from fastapi import Request  # noqa: TC002 -- the framework reads this annotation at runtime
from fastapi.params import Depends as DependsParam

# The framework reads the dependency's signature at runtime to fill it from the
# container, so the injection marker and the request's type stay importable here.
from xtr_dependency_injection import (
    Injected,  # noqa: TC002 -- the framework and the container read this annotation at runtime
)
from xtr_http_message_contracts import (
    ServerRequestInterface,  # noqa: TC002 -- the framework and the container read this annotation at runtime
)
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.authentication.authentication_utils import AuthenticationUtils
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor._parked_sign_in import parked_sign_in

if TYPE_CHECKING:
    from .two_factor_form_context import TwoFactorFormContext

__all__ = ["TwoFactorForm", "two_factor_form_context_of"]


@final
class TwoFactorForm(DependsParam):
    """Injects what the code form of a pending sign-in is rendered from.

    Used as ``Annotated[TwoFactorFormContext, TwoFactorForm()]`` on the route
    rendering the form at the firewall's ``auth_form_path``: the
    :class:`~xtr_security_two_factor.decorator.two_factor_form_context.TwoFactorFormContext`
    names the provider a code is asked for, the others the user may prove
    instead, the error the last code failed with, and the form's fields and
    paths. The marker is pure metadata; the reading happens in
    :func:`two_factor_form_context_of`, the thin dependency delegates to.

    A request carrying no pending sign-in is refused with an
    :class:`~xtr_security_core.exception.AccessDeniedError`, which the firewall
    answers as any denial. The dependency never appears in the generated
    schema.
    """

    def __init__(self) -> None:
        """Inject the code form of the pending sign-in the request carries."""
        super().__init__(dependency=self._resolve, use_cache=True)

    async def _resolve(
        self,
        request: Request,
        served: Injected[ServerRequestInterface],
    ) -> TwoFactorFormContext:
        """Return the code form of the pending sign-in the request carries.

        The firewall parks what it learned on the request's state bag — the
        one the kernel keeps on the connection's scope — so the form is read
        through the served message carrying that bag.

        Raises:
            AccessDeniedError: When the request carries no pending sign-in.
        """
        state = request.scope.get("state")
        bag: MutableMapping[str, object] = (
            cast("MutableMapping[str, object]", state) if isinstance(state, MutableMapping) else {}
        )
        return await two_factor_form_context_of(
            served.with_attribute(SecurityRequestAttributes.STATE_BAG, bag),
        )


async def two_factor_form_context_of(request: ServerRequestInterface) -> TwoFactorFormContext:
    """Return the code form of the pending sign-in ``request`` carries, with its last error.

    The pending sign-in is the one the firewall's second step parked on the
    request's state bag as it let the request through. The error the last
    code failed with is read the way a login page reads its own — off the
    request first, then off the session, where a code that failed and
    redirected back to the form left it — and forgotten as it is read: a form
    shows an error once, not on every reload.

    Raises:
        AccessDeniedError: When the request carries no pending sign-in — no
            state bag at all, or none a second step parked a sign-in on.
    """
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    parked = (
        parked_sign_in(cast("MutableMapping[str, object]", bag))
        if isinstance(bag, MutableMapping)
        else None
    )
    if parked is None:
        raise AccessDeniedError("The request carries no pending two-factor sign-in.")
    error = await AuthenticationUtils(request).get_last_authentication_error()
    return replace(parked.form, error=error)
