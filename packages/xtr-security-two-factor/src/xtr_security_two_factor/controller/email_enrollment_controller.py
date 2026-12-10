"""The endpoints a signed-in user enrols, confirms and removes an email address at."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, final, override

from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_two_factor._endpoint_paths import (
    EMAIL_BEGIN_PATH,
    EMAIL_CONFIRM_PATH,
    EMAIL_ENROLLMENT_RESEND_PATH,
    EMAIL_REMOVE_PATH,
    ROUTE_NAMES,
)
from xtr_security_two_factor.authenticator._submitted_parameters import submitted_value
from xtr_security_two_factor.email.email_two_factor_provider import EmailTwoFactorProvider
from xtr_security_two_factor.enrollment._enrollment_results import forget_send_failure
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent
from xtr_security_two_factor.event.two_factor_removed_event import TwoFactorRemovedEvent
from xtr_security_two_factor.exception.invalid_recipient_error import InvalidRecipientError

from ._admitted import Admitted
from ._answers import not_found
from ._messages import (
    INVALID_ADDRESS,
    INVALID_CODE,
    NOT_ENROLLED,
    NOTHING_BEGUN,
    SEND_FAILED,
    TOO_MANY_CODES,
    TOO_SOON,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_two_factor.email.email_enrollment import EmailEnrollment
    from xtr_security_two_factor.email.email_resend_result import EmailResendResult

    from ._enrollment_guard import EnrollmentGuard

__all__ = ["EmailEnrollmentController"]

_PROVIDER = EmailTwoFactorProvider.ALIAS
"""The factor these endpoints enrol."""


@final
class EmailEnrollmentController:
    """Begins, confirms and removes a signed-in user's email address, and sends its code again.

    Each action is checked first as every enrolment action is (see
    :mod:`xtr_security_two_factor.controller._enrollment_guard`).

    - ``begin_action`` takes the address from the ``email`` field, keeps it
      begun, and sends it a code: ``202`` when it went out, ``429`` with
      ``retry_after`` when it is too soon or a limit was reached, ``503``
      when the mailer could not send it, ``422`` when the address is none.
    - ``confirm_action`` takes the code from the ``code`` field, counted
      under the account's limit as a code of the step is: right, the address
      replaces the one confirmed before, and the sign-in is recorded as having
      proven a second factor now. Wrong, ``422``; nothing begun, ``409``;
      past the limit, ``429``.
    - ``resend_action`` sends the address begun a fresh code, answered as
      ``begin_action`` is.
    - ``remove_action`` forgets the addresses and every code sent to them;
      the last factor removed takes the backup codes with it. ``409`` when
      no address is held.

    A change is announced with a
    :class:`~xtr_security_two_factor.event.TwoFactorEnrolledEvent` or a
    :class:`~xtr_security_two_factor.event.TwoFactorRemovedEvent` once stored,
    then on the family's :class:`~xtr_security_http.event.FactorChangedEvent`,
    each naming the address it replaced or removed — the one told of it.

    It answers ``404`` when the enrolment routes or codes by email are off;
    the enrolment service is reached through a locator, so this is built
    either way.
    """

    __slots__ = ("_email_enrollments", "_enabled", "_event_dispatcher", "_guard")

    def __init__(
        self,
        guard: EnrollmentGuard,
        email_enrollments: ServiceLocator[EmailEnrollment],
        event_dispatcher: EventDispatcherInterface,
        *,
        enabled: bool,
    ) -> None:
        """Enrol through the service a locator holds, or answer ``404`` unless ``enabled``.

        Args:
            guard: Checks each request, and answers for each action.
            email_enrollments: Holds the enrolment service, registered only
                while codes are sent by email.
            event_dispatcher: Where a change is announced.
            enabled: Whether the enrolment routes serve and codes are sent by
                email.
        """
        self._guard = guard
        self._email_enrollments = email_enrollments
        self._event_dispatcher = event_dispatcher
        self._enabled = enabled

    @override
    def __repr__(self) -> str:
        """Name the type and whether addresses are enrolled here, which is configuration."""
        return f"{type(self).__name__}(enabled={self._enabled!r})"

    async def begin_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Begin enrolling the address the request carries, and send it a code.

        Raises:
            AccessDeniedError: When the sign-in is not finished, or a form's is
                not recent.
        """
        action = ROUTE_NAMES[EMAIL_BEGIN_PATH]
        admitted = await self._admitted(request, response, action)
        if not isinstance(admitted, Admitted):
            return admitted
        recipient = await submitted_value(request, "email", post_only=True)
        enrollment = await self._email_enrollments.get(None)
        try:
            result = await enrollment.begin(
                admitted.user,
                recipient or "",
                realm=admitted.firewall.realm,
            )
        except InvalidRecipientError:
            return await self._guard.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.UNPROCESSABLE_ENTITY,
                error="invalid_address",
                message=INVALID_ADDRESS,
            )
        return await self._sent(admitted, response, action, result)

    async def resend_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Send the address begun a fresh code.

        Raises:
            AccessDeniedError: When the sign-in is not finished, or a form's is
                not recent.
        """
        action = ROUTE_NAMES[EMAIL_ENROLLMENT_RESEND_PATH]
        admitted = await self._admitted(request, response, action)
        if not isinstance(admitted, Admitted):
            return admitted
        enrollment = await self._email_enrollments.get(None)
        result = await enrollment.resend(admitted.user, realm=admitted.firewall.realm)
        return await self._sent(admitted, response, action, result)

    async def confirm_action(
        self,
        request: ServerRequestInterface,
        response: Response,
    ) -> Response:
        """Confirm the address begun with the code the request carries.

        Raises:
            AccessDeniedError: When the sign-in is not finished, or a form's is
                not recent.
        """
        action = ROUTE_NAMES[EMAIL_CONFIRM_PATH]
        admitted = await self._admitted(request, response, action)
        if not isinstance(admitted, Admitted):
            return admitted
        realm, user_identifier = admitted.firewall.realm, admitted.user.get_user_identifier()
        factors = await self._guard.enrolled_factors()
        if (await factors.status(realm, user_identifier)).email_pending_recipient is None:
            return await self._guard.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.CONFLICT,
                error="nothing_begun",
                message=NOTHING_BEGUN,
            )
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
        replaced = await factors.confirmed_recipient(realm, user_identifier)
        code = await submitted_value(request, "code", post_only=True)
        enrollment = await self._email_enrollments.get(None)
        if code is None or not await enrollment.confirm(admitted.user, code, realm=realm):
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
            TwoFactorEnrolledEvent(admitted.user, realm, _PROVIDER, replaced_recipient=replaced),
        )
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(
                admitted.user,
                realm,
                _PROVIDER,
                "enrolled",
                notice_recipient=replaced,
            ),
        )
        return await self._guard.done(
            admitted,
            response,
            action=action,
            outcome="confirmed",
            status=HTTPStatus.OK,
        )

    async def remove_action(self, request: ServerRequestInterface, response: Response) -> Response:
        """Forget the user's addresses, and the backup codes when no factor is left.

        Raises:
            AccessDeniedError: When the sign-in is not finished, or a form's is
                not recent.
        """
        action = ROUTE_NAMES[EMAIL_REMOVE_PATH]
        admitted = await self._admitted(request, response, action)
        if not isinstance(admitted, Admitted):
            return admitted
        realm, user_identifier = admitted.firewall.realm, admitted.user.get_user_identifier()
        factors = await self._guard.enrolled_factors()
        removed = await factors.confirmed_recipient(realm, user_identifier)
        enrollment = await self._email_enrollments.get(None)
        if not await enrollment.remove(admitted.user, realm=realm):
            return await self._guard.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.CONFLICT,
                error="not_enrolled",
                message=NOT_ENROLLED,
            )
        _ = await factors.drop_backup_codes_unless_a_factor_is_left(realm, user_identifier)
        _ = await self._event_dispatcher.dispatch(
            TwoFactorRemovedEvent(admitted.user, realm, _PROVIDER, removed_recipient=removed),
        )
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(
                admitted.user,
                realm,
                _PROVIDER,
                "removed",
                notice_recipient=removed,
            ),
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

    async def _sent(
        self,
        admitted: Admitted,
        response: Response,
        action: str,
        result: EmailResendResult,
    ) -> Response:
        """Answer what came of a code sent to the address begun."""
        if result.sent:
            if admitted.session is not None:
                # A failure a form was told before is over, whoever asked now.
                await forget_send_failure(admitted.session)
            return await self._guard.done(
                admitted,
                response,
                action=action,
                outcome="sent",
                status=HTTPStatus.ACCEPTED,
            )
        if result.send_failed:
            return await self._guard.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.SERVICE_UNAVAILABLE,
                error="send_failed",
                message=SEND_FAILED,
            )
        if result.retry_after > 0:
            return await self._guard.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.TOO_MANY_REQUESTS,
                error="too_soon",
                message=TOO_SOON,
                retry_after=result.retry_after,
            )
        return await self._guard.refused(
            admitted,
            response,
            action=action,
            status=HTTPStatus.CONFLICT,
            error="nothing_begun",
            message=NOTHING_BEGUN,
        )
