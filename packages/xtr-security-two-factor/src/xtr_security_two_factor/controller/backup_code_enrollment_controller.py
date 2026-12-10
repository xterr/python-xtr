"""The endpoint a signed-in user is issued a fresh set of backup codes at."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, Final, final, override

from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_two_factor._endpoint_paths import BACKUP_CODES_PATH, ROUTE_NAMES
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent

from ._admitted import Admitted
from ._answers import not_found

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_two_factor.backup_code.backup_code_manager_interface import (
        BackupCodeManagerInterface,
    )

    from ._enrollment_guard import EnrollmentGuard

__all__ = ["BackupCodeEnrollmentController"]

_PROVIDER: Final = "backup_codes"
"""The factor this endpoint issues, as the events name it."""


@final
class BackupCodeEnrollmentController:
    """Issues a signed-in user a fresh set of backup codes, replacing every code they had.

    Checked first as every enrolment action is (see
    :mod:`xtr_security_two_factor.controller._enrollment_guard`). The codes
    are shown this once — only their hashes are kept: a client speaking JSON
    is answered ``201`` with them, a form is sent back to the enrolment
    page, which shows them from the session for ``enrollment.result_lifetime``
    seconds at most, and once. The issue is announced with a
    :class:`~xtr_security_two_factor.event.TwoFactorEnrolledEvent` naming
    ``backup_codes``, and on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent` as enrolled.

    It answers ``404`` when the enrolment routes or the backup codes are off.
    """

    __slots__ = ("_backup_code_managers", "_enabled", "_event_dispatcher", "_guard")

    def __init__(
        self,
        guard: EnrollmentGuard,
        backup_code_managers: ServiceLocator[BackupCodeManagerInterface],
        event_dispatcher: EventDispatcherInterface,
        *,
        enabled: bool,
    ) -> None:
        """Issue codes through the manager a locator holds, or answer ``404`` unless ``enabled``.

        Args:
            guard: Checks each request, and answers for each action.
            backup_code_managers: Holds the manager of the codes, registered
                only while backup codes are offered.
            event_dispatcher: Where the issue is announced.
            enabled: Whether the enrolment routes serve and backup codes are
                offered.
        """
        self._guard = guard
        self._backup_code_managers = backup_code_managers
        self._event_dispatcher = event_dispatcher
        self._enabled = enabled

    @override
    def __repr__(self) -> str:
        """Name the type and whether codes are issued here, which is configuration."""
        return f"{type(self).__name__}(enabled={self._enabled!r})"

    async def generate_action(
        self,
        request: ServerRequestInterface,
        response: Response,
    ) -> Response:
        """Issue a fresh set of codes, and answer with them, or the page showing them once.

        Raises:
            AccessDeniedError: When the sign-in is not finished, or a form's is
                not recent.
        """
        if not self._enabled:
            return not_found(response)
        action = ROUTE_NAMES[BACKUP_CODES_PATH]
        admitted = await self._guard.admit(request, response, action=action)
        if not isinstance(admitted, Admitted):
            return admitted
        manager = await self._backup_code_managers.get(None)
        codes = await manager.generate(admitted.user, realm=admitted.firewall.realm)
        _ = await self._event_dispatcher.dispatch(
            TwoFactorEnrolledEvent(admitted.user, admitted.firewall.realm, _PROVIDER),
        )
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(admitted.user, admitted.firewall.realm, _PROVIDER, "enrolled"),
        )
        return await self._guard.done(
            admitted,
            response,
            action=action,
            outcome="generated",
            status=HTTPStatus.CREATED,
            document={"codes": list(codes)},
            backup_codes=codes,
        )
