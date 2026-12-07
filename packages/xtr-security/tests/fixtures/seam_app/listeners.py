"""The application's own firewall step the seam fixture lists, at ``-200``.

It stands where a sign-in prompt step stands in a real application — after the
token is known, ahead of a second step at ``-220`` — and leaves its name on
the request's state, so the fake second step, running after it, can say so.
"""

from __future__ import annotations

from typing import Final, final, override

from xtr_dependency_injection import as_alias, as_service
from xtr_http_kernel import RequestEvent
from xtr_http_message_contracts import ServerRequestInterface
from xtr_security_http import FirewallListenerInterface
from xtr_security_http.firewall import AbstractListener

from tests.fixtures.seam_app.factories import STEP_RAN

__all__ = ["APPLICATION_STEP", "ApplicationStepListener"]

APPLICATION_STEP: Final = "seam_app#application_step"
"""The qualifier the step runs under, which the ``api`` firewall's ``listeners`` names."""


@final
@as_service
@as_alias(FirewallListenerInterface, qualifier=APPLICATION_STEP)
class ApplicationStepListener(AbstractListener):
    """Leaves its name on every request's state, and lets the request go on."""

    __slots__ = ()

    @override
    async def supports(self, request: ServerRequestInterface) -> bool | None:
        return None

    @override
    async def authenticate(self, request_event: RequestEvent) -> None:
        request_event.state[STEP_RAN] = APPLICATION_STEP

    @staticmethod
    @override
    def get_priority() -> int:
        return -200
