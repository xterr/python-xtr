"""The marker that injects what a code page offers the emailed code again from."""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import TYPE_CHECKING, cast, final

from fastapi import Request  # noqa: TC002 -- the framework reads this annotation at runtime
from fastapi.params import Depends as DependsParam

# The framework reads the dependency's signature at runtime to fill it from the
# container, so the injection marker and the types it fills stay importable here.
from xtr_clock import (
    ClockInterface,  # noqa: TC002 -- the framework and the container read this annotation at runtime
)
from xtr_dependency_injection import (  # noqa: TC002 -- the framework and the container read this annotation at runtime
    Injected,
    ServiceLocator,
)
from xtr_http_kernel.routing import paths_by_endpoint
from xtr_http_message_contracts import (
    ServerRequestInterface,  # noqa: TC002 -- the framework and the container read this annotation at runtime
)
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor._parked_sign_in import parked_sign_in
from xtr_security_two_factor.email._send_notices import SendNotice, take_send_notice
from xtr_security_two_factor.email.email_code_resender import (
    EmailCodeResender,  # noqa: TC001 -- the framework and the container read this annotation at runtime
)
from xtr_security_two_factor.email.email_two_factor_provider import EmailTwoFactorProvider
from xtr_security_two_factor.routing import email_resend

from .email_resend_context import EmailResendContext

if TYPE_CHECKING:
    from collections.abc import Sequence

    from starlette.routing import BaseRoute

__all__ = ["EmailResendForm", "email_resend_context_of"]


@final
class EmailResendForm(DependsParam):
    """Injects what a code page offers the emailed code again from.

    Used as ``Annotated[EmailResendContext, EmailResendForm()]`` on the route
    rendering the code form, beside the form's own
    :class:`~xtr_security_two_factor.decorator.two_factor_form.TwoFactorForm`:
    the :class:`~xtr_security_two_factor.decorator.email_resend_context.EmailResendContext`
    names where the button posts — the route found by the endpoint it calls,
    wherever the application's routes file put it — how long until it works,
    and what became of the last email. The marker is pure metadata; the
    reading happens in :func:`email_resend_context_of`.

    A request carrying no pending sign-in is refused with an
    :class:`~xtr_security_core.exception.AccessDeniedError`, which the firewall
    answers as any denial. The dependency never appears in the generated
    schema.
    """

    def __init__(self) -> None:
        """Inject what the pending sign-in the request carries is offered."""
        super().__init__(dependency=self._resolve, use_cache=True)

    async def _resolve(
        self,
        request: Request,
        served: Injected[ServerRequestInterface],
        email_code_resenders: Injected[ServiceLocator[EmailCodeResender]],
        clock: Injected[ClockInterface],
    ) -> EmailResendContext:
        """Return what the pending sign-in the request carries is offered.

        The firewall parks what it learned on the request's state bag — the
        one the kernel keeps on the connection's scope — so it is read through
        the served message carrying that bag. The sender of the codes is
        registered only while codes are sent by email; without it, nothing is
        offered.

        Raises:
            AccessDeniedError: When the request carries no pending sign-in.
        """
        state = request.scope.get("state")
        bag: MutableMapping[str, object] = (
            cast("MutableMapping[str, object]", state) if isinstance(state, MutableMapping) else {}
        )
        routes = cast("Sequence[BaseRoute]", getattr(request.scope.get("app"), "routes", ()))
        return await email_resend_context_of(
            served.with_attribute(SecurityRequestAttributes.STATE_BAG, bag),
            await email_code_resenders.get(None) if None in email_code_resenders else None,
            resend_path=paths_by_endpoint(routes).get(email_resend),
            clock=clock,
        )


async def email_resend_context_of(
    request: ServerRequestInterface,
    email_code_resender: EmailCodeResender | None,
    *,
    resend_path: str | None,
    clock: ClockInterface,
) -> EmailResendContext:
    """Return what the pending sign-in ``request`` carries is offered to get its code again.

    What became of the last email is read the way the code form reads its
    last error — off the session, where the step left it — and forgotten as
    it is read: a page tells it once, not on every reload.

    Args:
        request: The request rendering the code form, carrying the state bag
            the firewall parked the pending sign-in on.
        email_code_resender: The sender of the codes, or ``None`` when the
            deployment sends none by email.
        resend_path: Where the route asking for a code again is mounted, or
            ``None`` when no routes file includes it.
        clock: The reader of the instant a wait is counted from.

    Raises:
        AccessDeniedError: When the request carries no pending sign-in.
    """
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    parked = (
        parked_sign_in(cast("MutableMapping[str, object]", bag))
        if isinstance(bag, MutableMapping)
        else None
    )
    if parked is None:
        raise AccessDeniedError("The request carries no pending two-factor sign-in.")
    form = parked.form
    user = parked.token.get_user()
    session = parked_session_of(request)
    notice = await take_send_notice(session) if session is not None else SendNotice()
    if (
        email_code_resender is None
        or user is None
        or EmailTwoFactorProvider.ALIAS not in parked.token.get_two_factor_providers()
    ):
        return EmailResendContext(
            path=None,
            csrf_token_id=form.csrf_token_id,
            csrf_parameter_name=form.csrf_parameter_name,
        )
    waited = max(0, notice.retry_until - int(clock.now().timestamp()))
    return EmailResendContext(
        path=resend_path,
        available_in=max(waited, await email_code_resender.available_in(user, parked.realm)),
        resent=notice.resent,
        send_failed=notice.send_failed,
        recipient=await email_code_resender.masked_recipient(user, parked.realm),
        csrf_token_id=form.csrf_token_id,
        csrf_parameter_name=form.csrf_parameter_name,
    )
