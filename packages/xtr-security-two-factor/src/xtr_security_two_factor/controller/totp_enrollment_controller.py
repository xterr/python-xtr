"""The endpoints a signed-in user enrols, confirms and removes an authenticator app at."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, final, override

from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_two_factor._endpoint_paths import (
    ROUTE_NAMES,
    TOTP_BEGIN_PATH,
    TOTP_CONFIRM_PATH,
    TOTP_REMOVE_PATH,
)
from xtr_security_two_factor.authenticator._submitted_parameters import submitted_value
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent
from xtr_security_two_factor.event.two_factor_removed_event import TwoFactorRemovedEvent
from xtr_security_two_factor.totp.totp_authenticator_two_factor_provider import (
    TotpAuthenticatorTwoFactorProvider,
)

from ._admitted import Admitted
from ._answers import not_found
from ._messages import INVALID_CODE, NOT_ENROLLED, TOO_MANY_CODES

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

    from ._enrollment_guard import EnrollmentGuard

__all__ = ["TotpEnrollmentController"]

_PROVIDER = TotpAuthenticatorTwoFactorProvider.ALIAS
"""The factor these endpoints enrol."""


@final
class TotpEnrollmentController:
    """Begins, confirms and removes a signed-in user's authenticator app.

    Each action is checked first as every enrolment action is (see
    :mod:`xtr_security_two_factor.controller._enrollment_guard`): a finished,
    recent sign-in with its second factor, on a firewall running the step,
    in a request that was not forged.

    - ``begin_action`` draws a new secret and keeps the enrolment begun. A
      client speaking JSON is answered ``201`` with the URI and the secret,
      never to be kept; a form is sent back to the enrolment page, which reads
      them back from the enrolment begun — the secret never enters the session.
    - ``confirm_action`` takes the first code the app shows, from the
      ``code`` field, counted under the account's limit as a code of the
      step is. Right, the app replaces the one confirmed before, and the
      sign-in is recorded as having proven a second factor now — so it can
      go on to issue backup codes. Wrong, ``422``; past the limit, ``429``.
    - ``remove_action`` forgets the app; the last factor removed takes the
      backup codes with it. ``409`` when no app is enrolled.

    A change is announced with a
    :class:`~xtr_security_two_factor.event.TwoFactorEnrolledEvent` or a
    :class:`~xtr_security_two_factor.event.TwoFactorRemovedEvent` once stored,
    then on the family's :class:`~xtr_security_http.event.FactorChangedEvent`.

    It answers ``404`` when the enrolment routes or the authenticator app
    are off; the enrolment service is reached through a locator, so this is
    built either way.
    """

    __slots__ = ("_enabled", "_event_dispatcher", "_guard", "_totp_enrollments")

    def __init__(
        self,
        guard: EnrollmentGuard,
        totp_enrollments: ServiceLocator[TotpEnrollment],
        event_dispatcher: EventDispatcherInterface,
        *,
        enabled: bool,
    ) -> None:
        """Enrol through the service a locator holds, or answer ``404`` unless ``enabled``.

        Args:
            guard: Checks each request, and answers for each action.
            totp_enrollments: Holds the enrolment service, registered only
                while the app is offered.
            event_dispatcher: Where a change is announced.
            enabled: Whether the enrolment routes serve and the app is
                offered.
        """
        self._guard = guard
        self._totp_enrollments = totp_enrollments
        self._event_dispatcher = event_dispatcher
        self._enabled = enabled

    @override
    def __repr__(self) -> str:
        """Name the type and whether the app is enrolled here, which is configuration."""
        return f"{type(self).__name__}(enabled={self._enabled!r})"

    async def begin_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Begin an enrolment, and answer with what to show, or the page showing it.

        Raises:
            AccessDeniedError: When the sign-in is not finished, or a form's is
                not recent.
        """
        action = ROUTE_NAMES[TOTP_BEGIN_PATH]
        admitted = await self._admitted(request, response, action)
        if not isinstance(admitted, Admitted):
            return admitted
        enrollment = await self._totp_enrollments.get(None)
        state = await enrollment.begin(admitted.user, realm=admitted.firewall.realm)
        return await self._guard.done(
            admitted,
            response,
            action=action,
            outcome="begun",
            status=HTTPStatus.CREATED,
            document={"provisioning_uri": state.provisioning_uri, "secret": state.secret},
        )

    async def confirm_action(
        self,
        request: ServerRequestInterface,
        response: Response,
    ) -> Response:
        """Confirm the enrolment begun with the code the request carries.

        Raises:
            AccessDeniedError: When the sign-in is not finished, or a form's is
                not recent.
        """
        action = ROUTE_NAMES[TOTP_CONFIRM_PATH]
        admitted = await self._admitted(request, response, action)
        if not isinstance(admitted, Admitted):
            return admitted
        waited = await self._guard.throttled(admitted)
        if waited:
            return await self._guard.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.TOO_MANY_REQUESTS,
                error="too_many_attempts",
                message=TOO_MANY_CODES,
                retry_after=waited,
            )
        code = await submitted_value(request, "code", post_only=True)
        enrollment = await self._totp_enrollments.get(None)
        if code is None or not await enrollment.confirm(
            admitted.user,
            code,
            realm=admitted.firewall.realm,
        ):
            return await self._guard.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.UNPROCESSABLE_ENTITY,
                error="invalid_code",
                message=INVALID_CODE,
            )
        self._guard.prove_second_factor(admitted)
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
            outcome="confirmed",
            status=HTTPStatus.OK,
        )

    async def remove_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Forget the user's app, and the backup codes when no factor is left.

        Raises:
            AccessDeniedError: When the sign-in is not finished, or a form's is
                not recent.
        """
        action = ROUTE_NAMES[TOTP_REMOVE_PATH]
        admitted = await self._admitted(request, response, action)
        if not isinstance(admitted, Admitted):
            return admitted
        realm, user_identifier = admitted.firewall.realm, admitted.user.get_user_identifier()
        enrollment = await self._totp_enrollments.get(None)
        if not await enrollment.remove(admitted.user, realm=realm):
            return await self._guard.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.CONFLICT,
                error="not_enrolled",
                message=NOT_ENROLLED,
            )
        factors = await self._guard.enrolled_factors()
        _ = await factors.drop_backup_codes_unless_a_factor_is_left(realm, user_identifier)
        _ = await self._event_dispatcher.dispatch(
            TwoFactorRemovedEvent(admitted.user, realm, _PROVIDER),
        )
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(admitted.user, realm, _PROVIDER, "removed"),
        )
        return await self._guard.done(
            admitted,
            response,
            action=action,
            outcome="removed",
            status=HTTPStatus.OK,
        )

    async def _admitted(
        self,
        request: ServerRequestInterface,
        response: Response,
        action: str,
    ) -> Admitted | Response:
        """Return what the request may act for, or the answer refusing it."""
        if not self._enabled:
            return not_found(response)
        return await self._guard.admit(request, response, action=action)
