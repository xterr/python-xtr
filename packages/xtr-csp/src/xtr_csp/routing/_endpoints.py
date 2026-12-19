"""The endpoint violation reports are posted to, and the resource registering it."""

from __future__ import annotations

from typing import TYPE_CHECKING

# Read at runtime: the framework and the container read the endpoint's annotations
# when the route is mounted, so none of them can hide under TYPE_CHECKING.
from xtr_dependency_injection import Injected  # noqa: TC002 -- read at runtime, as above
from xtr_http_kernel.bridge import Response  # noqa: TC002 -- read at runtime, as above
from xtr_http_kernel.routing.decorator import as_route_resource
from xtr_http_message_contracts import (  # noqa: TC002 -- read at runtime, as above
    ServerRequestInterface,
)

from xtr_csp.controller.content_security_policy_controller import (  # noqa: TC001 -- read at runtime, as above
    ContentSecurityPolicyController,
)

if TYPE_CHECKING:
    from fastapi import APIRouter

__all__ = ["csp_report_routes"]


@as_route_resource("csp_report")
def csp_report_routes(router: APIRouter) -> None:
    """Fill the router with the one endpoint every violation report is posted to.

    The path is constant: it is written into the policy a page is sent —
    ``report-uri``, or the URL a ``report-to`` group names — so a page cached
    before a deploy keeps posting to it. Include the resource with no prefix.
    """

    @router.post("/_csp/report", name="csp_report")
    async def csp_report(
        controller: Injected[ContentSecurityPolicyController],
        request: Injected[ServerRequestInterface],
        response: Injected[Response],
    ) -> Response:
        """Read the violation reports a browser posted, and answer it."""
        return await controller.index_action(request, response)
