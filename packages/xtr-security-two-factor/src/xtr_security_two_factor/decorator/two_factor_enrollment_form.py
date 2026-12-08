"""The marker that injects what an enrolment page is rendered from."""

from __future__ import annotations

from collections.abc import MutableMapping
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, cast, final

from fastapi import (  # noqa: TC002 -- the framework reads these annotations at runtime
    Request,
    Response,
)
from fastapi.params import Depends as DependsParam

# The framework reads the dependency's signature at runtime to fill it from the
# container, so the injection marker and the types it fills stay importable here.
from xtr_dependency_injection import (
    Injected,  # noqa: TC002 -- the framework and the container read this annotation at runtime
)
from xtr_http_kernel.routing import paths_by_endpoint
from xtr_http_message_contracts import (
    ServerRequestInterface,  # noqa: TC002 -- the framework and the container read this annotation at runtime
)
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor._endpoint_paths import (
    BACKUP_CODES_PATH,
    EMAIL_BEGIN_PATH,
    EMAIL_CONFIRM_PATH,
    EMAIL_ENROLLMENT_RESEND_PATH,
    EMAIL_REMOVE_PATH,
    ENROLLMENT_STATUS_PATH,
    ROUTE_NAMES,
    TOTP_BEGIN_PATH,
    TOTP_CONFIRM_PATH,
    TOTP_REMOVE_PATH,
)
from xtr_security_two_factor.controller._enrollment_page import (
    EnrollmentPage,  # noqa: TC001 -- the framework and the container read this annotation at runtime
)
from xtr_security_two_factor.routing import (
    backup_codes_generate,
    email_begin,
    email_confirm,
    email_enrollment_resend,
    email_remove,
    enrollment_status,
    totp_begin,
    totp_confirm,
    totp_remove,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from starlette.routing import BaseRoute

    from .two_factor_enrollment_context import TwoFactorEnrollmentContext

__all__ = ["TwoFactorEnrollmentForm"]

_ENDPOINTS: Final[Mapping[str, object]] = MappingProxyType(
    {
        ROUTE_NAMES[ENROLLMENT_STATUS_PATH]: enrollment_status,
        ROUTE_NAMES[TOTP_BEGIN_PATH]: totp_begin,
        ROUTE_NAMES[TOTP_CONFIRM_PATH]: totp_confirm,
        ROUTE_NAMES[TOTP_REMOVE_PATH]: totp_remove,
        ROUTE_NAMES[BACKUP_CODES_PATH]: backup_codes_generate,
        ROUTE_NAMES[EMAIL_BEGIN_PATH]: email_begin,
        ROUTE_NAMES[EMAIL_CONFIRM_PATH]: email_confirm,
        ROUTE_NAMES[EMAIL_ENROLLMENT_RESEND_PATH]: email_enrollment_resend,
        ROUTE_NAMES[EMAIL_REMOVE_PATH]: email_remove,
    },
)
"""The endpoint each enrolment route calls, by the route's default name: a route is
found by its endpoint, so one a routes file moved or renamed is still found."""


@final
class TwoFactorEnrollmentForm(DependsParam):
    """Injects what an enrolment page is rendered from.

    Used as ``Annotated[TwoFactorEnrollmentContext, TwoFactorEnrollmentForm()]``
    on the route rendering the application's enrolment page — at
    ``enrollment.page``, where a form posted to an enrolment route is sent
    back to. The
    :class:`~xtr_security_two_factor.decorator.two_factor_enrollment_context.TwoFactorEnrollmentContext`
    tells the user's factors, where each action posts — keyed by the route's
    default name, at the path its routes file mounts it on — and the outcome of
    the last action, once. A page shown a secret — an authenticator app's, or
    backup codes just issued — is answered with ``Cache-Control: no-store``,
    so neither the browser nor a shared cache keeps it. The marker is pure
    metadata otherwise.

    A request whose sign-in is not finished is refused with an
    :class:`~xtr_security_core.exception.AccessDeniedError`, which the firewall
    answers as any denial. The dependency never appears in the generated
    schema.
    """

    def __init__(self) -> None:
        """Inject what the enrolment page shows the request's signed-in user."""
        super().__init__(dependency=self._resolve, use_cache=True)

    async def _resolve(
        self,
        request: Request,
        response: Response,
        served: Injected[ServerRequestInterface],
        page: Injected[EnrollmentPage],
    ) -> TwoFactorEnrollmentContext:
        """Return what the enrolment page shows the request's signed-in user.

        The firewall parks the request's session on its state bag — the one
        the kernel keeps on the connection's scope — so it is read through the
        served message carrying that bag.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        state = request.scope.get("state")
        bag: MutableMapping[str, object] = (
            cast("MutableMapping[str, object]", state) if isinstance(state, MutableMapping) else {}
        )
        routes = cast("Sequence[BaseRoute]", getattr(request.scope.get("app"), "routes", ()))
        mounted = paths_by_endpoint(routes)
        context = await page.context_of(
            served.with_attribute(SecurityRequestAttributes.STATE_BAG, bag),
            {name: mounted.get(endpoint) for name, endpoint in _ENDPOINTS.items()},
        )
        if context.backup_codes or context.totp_secret is not None:
            response.headers["cache-control"] = "no-store"
        return context
