"""The endpoints of the passkey routes, and the resource registering them.

Each endpoint is a module-level function, and each stays the one object: a page
finds the route it links to by the endpoint it calls — an identity no move or
rename in a routes file changes — so the table, the page and the mount all read
the very functions below.

Each endpoint asks the container for the controller answering it, for the
request being served as an HTTP message, and for the response to answer with,
and hands all three on. It asks for the framework's own request besides: only
that carries the state bag the firewall parked the session and the sign-in on,
which the message the container builds lacks, so the bag is put on the message
before the controller reads it. Each controller is built per request: it reads
the request's token through the firewall's own per-request services.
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
from xtr_security_http.util import with_state_bag

from xtr_security_webauthn._endpoint_paths import (
    LIST_PATH,
    REGISTRATION_OPTIONS_PATH,
    REGISTRATION_RESULT_PATH,
    REMOVE_PATH,
    RENAME_PATH,
    ROUTE_NAMES,
)
from xtr_security_webauthn.controller.passkey_controller import (  # noqa: TC001 -- the container reads these endpoint annotations at runtime
    PasskeyController,
)
from xtr_security_webauthn.controller.passkey_registration_controller import (  # noqa: TC001 -- the container reads these endpoint annotations at runtime
    PasskeyRegistrationController,
)

if TYPE_CHECKING:
    from fastapi import APIRouter

__all__ = [
    "passkey_list",
    "passkey_remove",
    "passkey_rename",
    "registration_options",
    "registration_result",
    "webauthn_enrollment_routes",
]


async def passkey_list(
    controller: Injected[PasskeyController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """List the signed-in user's passkeys."""
    return await controller.list_action(with_state_bag(request, connection), response)


async def registration_options(
    controller: Injected[PasskeyRegistrationController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Answer the options registering a passkey."""
    return await controller.options_action(with_state_bag(request, connection), response)


async def registration_result(
    controller: Injected[PasskeyRegistrationController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Check and store the passkey the browser made."""
    return await controller.result_action(with_state_bag(request, connection), response)


async def passkey_rename(
    controller: Injected[PasskeyController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Give a passkey a name."""
    return await controller.rename_action(with_state_bag(request, connection), response)


async def passkey_remove(
    controller: Injected[PasskeyController],
    request: Injected[ServerRequestInterface],
    response: Injected[Response],
    connection: Request,
) -> Response:
    """Remove a passkey."""
    return await controller.remove_action(with_state_bag(request, connection), response)


@as_route_resource("webauthn_enrollment")
def webauthn_enrollment_routes(router: APIRouter) -> None:
    """Fill the router with the routes a signed-in user manages their passkeys through.

    They sit behind a rule of their own — a finished sign-in. The list
    answers ``GET`` at a path of its own, so the application's page can be
    served at ``/account/passkeys`` beside it; every action answers ``POST``
    alone, one route per method keeping the API's description valid.
    """
    router.add_api_route(LIST_PATH, passkey_list, methods=["GET"], name=ROUTE_NAMES[LIST_PATH])
    for path, endpoint in (
        (REGISTRATION_OPTIONS_PATH, registration_options),
        (REGISTRATION_RESULT_PATH, registration_result),
        (RENAME_PATH, passkey_rename),
        (REMOVE_PATH, passkey_remove),
    ):
        router.add_api_route(path, endpoint, methods=["POST"], name=ROUTE_NAMES[path])
