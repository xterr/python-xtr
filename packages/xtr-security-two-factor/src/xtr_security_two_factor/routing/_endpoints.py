"""The endpoints of the step's own routes, and the resources registering them.

Each endpoint is a module-level function, and each stays the one object: a page
finds the route it links to by the endpoint it calls — an identity no move or
rename in a routes file changes — so the table, the page and the mount all read
the very functions below.

Each endpoint asks the container for the controller answering it, for the
request being served as an HTTP message, and for the response to answer with,
and hands all three on — the request carrying the state bag the firewall
parked what it learned on, read off the framework's own request. Each
controller is built per request: it reads the request's session and token
through the firewall's own per-request services. A route whose feature the
deployment turned off answers 404, as a server that never had it would.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

# Every imported name below annotates an endpoint parameter or its return, and
# both the web framework and the container read those annotations when the
# application starts, so none of them can hide under TYPE_CHECKING.
from fastapi import (
    Request,  # noqa: TC002 -- the framework reads these endpoint annotations at runtime
)
from xtr_dependency_injection import (
    Injected,  # noqa: TC002 -- the container reads these endpoint annotations at runtime
)
from xtr_http_kernel.bridge import (
    Response,  # noqa: TC002 -- the container reads these endpoint annotations at runtime
)
from xtr_http_kernel.routing.decorator import as_route_resource
from xtr_http_message_contracts import (  # noqa: TC002 -- the container reads these endpoint annotations at runtime
    ServerRequestInterface,
)

from xtr_security_two_factor._endpoint_paths import (
    BACKUP_CODES_PATH,
    EMAIL_BEGIN_PATH,
    EMAIL_CONFIRM_PATH,
    EMAIL_ENROLLMENT_RESEND_PATH,
    EMAIL_REMOVE_PATH,
    EMAIL_RESEND_PATH,
    ENROLLMENT_STATUS_PATH,
    ROUTE_NAMES,
    TOTP_BEGIN_PATH,
    TOTP_CONFIRM_PATH,
    TOTP_REMOVE_PATH,
)
from xtr_security_two_factor.controller.backup_code_enrollment_controller import (  # noqa: TC001 -- the container reads these endpoint annotations at runtime
    BackupCodeEnrollmentController,
)
from xtr_security_two_factor.controller.email_code_resend_controller import (  # noqa: TC001 -- the container reads these endpoint annotations at runtime
    EmailCodeResendController,
)
from xtr_security_two_factor.controller.email_enrollment_controller import (  # noqa: TC001 -- the container reads these endpoint annotations at runtime
    EmailEnrollmentController,
)
from xtr_security_two_factor.controller.enrollment_status_controller import (  # noqa: TC001 -- the container reads these endpoint annotations at runtime
    EnrollmentStatusController,
)
from xtr_security_two_factor.controller.totp_enrollment_controller import (  # noqa: TC001 -- the container reads these endpoint annotations at runtime
    TotpEnrollmentController,
)

from ._state_bag import with_state_bag

if TYPE_CHECKING:
    from fastapi import APIRouter

__all__ = [
    "backup_codes_generate",
    "email_begin",
    "email_confirm",
    "email_enrollment_resend",
    "email_remove",
    "email_resend",
    "enrollment_status",
    "totp_begin",
    "totp_confirm",
    "totp_remove",
    "two_factor_enrollment_routes",
    "two_factor_routes",
]


async def email_resend(
    controller: Injected[EmailCodeResendController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Send a pending sign-in's emailed code again.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.index_action(with_state_bag(request, connection), response)


async def enrollment_status(
    controller: Injected[EnrollmentStatusController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Tell which second factors the signed-in user holds and began.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.index_action(with_state_bag(request, connection), response)


async def totp_begin(
    controller: Injected[TotpEnrollmentController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Begin enrolling an authenticator app.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.begin_action(with_state_bag(request, connection), response)


async def totp_confirm(
    controller: Injected[TotpEnrollmentController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Confirm the authenticator app begun with its first code.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.confirm_action(with_state_bag(request, connection), response)


async def totp_remove(
    controller: Injected[TotpEnrollmentController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Remove the authenticator app.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.remove_action(with_state_bag(request, connection), response)


async def backup_codes_generate(
    controller: Injected[BackupCodeEnrollmentController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Issue a fresh set of backup codes.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.generate_action(with_state_bag(request, connection), response)


async def email_begin(
    controller: Injected[EmailEnrollmentController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Begin enrolling an email address, and send it a code.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.begin_action(with_state_bag(request, connection), response)


async def email_confirm(
    controller: Injected[EmailEnrollmentController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Confirm the address begun with the code sent there.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.confirm_action(with_state_bag(request, connection), response)


async def email_enrollment_resend(
    controller: Injected[EmailEnrollmentController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Send the address begun its code again.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.resend_action(with_state_bag(request, connection), response)


async def email_remove(
    controller: Injected[EmailEnrollmentController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Remove the email address.

    The framework's own request is asked for besides the message: only it
    carries the state bag the firewall parked the session and the sign-in
    on, which the message the container builds lacks, so the bag is put on
    the message before the controller reads it.
    """
    return await controller.remove_action(with_state_bag(request, connection), response)


@as_route_resource("two_factor")
def two_factor_routes(router: APIRouter) -> None:
    """Fill the router with the routes a pending sign-in reaches, under the code form's rule.

    Each answers ``POST`` alone: a form cannot send another method, and one
    route per method keeps the API's description valid.
    """
    router.add_api_route(
        EMAIL_RESEND_PATH,
        email_resend,
        methods=["POST"],
        name=ROUTE_NAMES[EMAIL_RESEND_PATH],
    )


@as_route_resource("two_factor_enrollment")
def two_factor_enrollment_routes(router: APIRouter) -> None:
    """Fill the router with the routes a signed-in user manages their factors through.

    They sit behind a rule of their own — a finished sign-in — apart from the
    code form's. The status answers ``GET`` at a path of its own, so the
    application's enrolment page can be served at ``/account/two-factor``
    beside it; every action answers ``POST`` alone, as a form sends it.
    """
    router.add_api_route(
        ENROLLMENT_STATUS_PATH,
        enrollment_status,
        methods=["GET"],
        name=ROUTE_NAMES[ENROLLMENT_STATUS_PATH],
    )
    for path, endpoint in (
        (TOTP_BEGIN_PATH, totp_begin),
        (TOTP_CONFIRM_PATH, totp_confirm),
        (TOTP_REMOVE_PATH, totp_remove),
        (BACKUP_CODES_PATH, backup_codes_generate),
        (EMAIL_BEGIN_PATH, email_begin),
        (EMAIL_CONFIRM_PATH, email_confirm),
        (EMAIL_ENROLLMENT_RESEND_PATH, email_enrollment_resend),
        (EMAIL_REMOVE_PATH, email_remove),
    ):
        router.add_api_route(path, endpoint, methods=["POST"], name=ROUTE_NAMES[path])
