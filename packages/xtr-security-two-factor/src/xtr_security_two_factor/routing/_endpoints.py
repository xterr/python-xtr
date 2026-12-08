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

from xtr_security_two_factor._endpoint_paths import EMAIL_RESEND_PATH, ROUTE_NAMES
from xtr_security_two_factor.controller.email_code_resend_controller import (  # noqa: TC001 -- the container reads these endpoint annotations at runtime
    EmailCodeResendController,
)

from ._state_bag import with_state_bag

if TYPE_CHECKING:
    from fastapi import APIRouter

__all__ = ["email_resend", "two_factor_routes"]


async def email_resend(
    controller: Injected[EmailCodeResendController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Send a pending sign-in's emailed code again."""
    return await controller.index_action(with_state_bag(request, connection), response)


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
