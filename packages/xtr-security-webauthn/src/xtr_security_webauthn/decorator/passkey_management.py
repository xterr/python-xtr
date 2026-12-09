"""The marker that injects what a passkey page is rendered from."""

from __future__ import annotations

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
from xtr_security_http.util import with_state_bag

from xtr_security_webauthn._endpoint_paths import (
    LIST_PATH,
    REGISTRATION_OPTIONS_PATH,
    REGISTRATION_RESULT_PATH,
    REMOVE_PATH,
    RENAME_PATH,
    ROUTE_NAMES,
)
from xtr_security_webauthn.controller._passkey_page import (
    PasskeyPage,  # noqa: TC001 -- the framework and the container read this annotation at runtime
)
from xtr_security_webauthn.routing import (
    passkey_list,
    passkey_remove,
    passkey_rename,
    registration_options,
    registration_result,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from starlette.routing import BaseRoute

    from .passkey_management_context import PasskeyManagementContext

__all__ = ["PasskeyManagement"]

_ENDPOINTS: Final[Mapping[str, object]] = MappingProxyType(
    {
        ROUTE_NAMES[LIST_PATH]: passkey_list,
        ROUTE_NAMES[REGISTRATION_OPTIONS_PATH]: registration_options,
        ROUTE_NAMES[REGISTRATION_RESULT_PATH]: registration_result,
        ROUTE_NAMES[RENAME_PATH]: passkey_rename,
        ROUTE_NAMES[REMOVE_PATH]: passkey_remove,
    },
)
"""The endpoint each passkey route calls, by the route's default name: a route is
found by its endpoint, so one a routes file moved or renamed is still found."""


@final
class PasskeyManagement(DependsParam):
    """Injects what a passkey page is rendered from.

    Used as ``Annotated[PasskeyManagementContext, PasskeyManagement()]`` on the
    route rendering the application's passkey page — at ``/account/passkeys``,
    beside the routes. The
    :class:`~xtr_security_webauthn.decorator.passkey_management_context.PasskeyManagementContext`
    carries the user's passkeys, what to signal the browser, and where each
    route is mounted, keyed by the route's default name. The page is answered
    with ``Cache-Control: no-store``: it lists one user's passkeys.

    A request whose sign-in is not finished is refused with an
    :class:`~xtr_security_core.exception.AccessDeniedError`, which the firewall
    answers as any denial. The dependency never appears in the generated
    schema.
    """

    def __init__(self) -> None:
        """Inject what the passkey page shows the request's signed-in user."""
        super().__init__(dependency=self._resolve, use_cache=True)

    async def _resolve(
        self,
        request: Request,
        response: Response,
        served: Injected[ServerRequestInterface],
        page: Injected[PasskeyPage],
    ) -> PasskeyManagementContext:
        """Return what the passkey page shows the request's signed-in user.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        routes = cast("Sequence[BaseRoute]", getattr(request.scope.get("app"), "routes", ()))
        mounted = paths_by_endpoint(routes)
        context = await page.context_of(
            with_state_bag(served, request),
            {name: mounted.get(endpoint) for name, endpoint in _ENDPOINTS.items()},
        )
        response.headers["cache-control"] = "no-store"
        return context
