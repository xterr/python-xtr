"""Reading what an enrolment page is rendered from, for the request rendering it.

The page itself is the application's: this reads, for the signed-in user of the
request, what the
:class:`~xtr_security_two_factor.decorator.TwoFactorEnrollmentContext` carries —
through the same checks the actions make, so the page and the actions never
disagree on whether the sign-in may change the factors.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.parked_session import parked_session_of

from xtr_security_two_factor.decorator.two_factor_enrollment_context import (
    TwoFactorEnrollmentContext,
)
from xtr_security_two_factor.enrollment._enrollment_results import take_result

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_clock import ClockInterface
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

    from ._enrollment_guard import EnrollmentGuard

__all__ = ["EnrollmentPage"]


@final
class EnrollmentPage:
    """Reads what an enrolment page shows the signed-in user of a request.

    Built per request, as the controllers are.
    """

    __slots__ = ("_clock", "_enabled", "_guard", "_totp_enrollments")

    def __init__(
        self,
        guard: EnrollmentGuard,
        totp_enrollments: ServiceLocator[TotpEnrollment],
        clock: ClockInterface,
        *,
        enabled: bool,
    ) -> None:
        """Read through ``guard``, the app begun through the service a locator holds.

        Args:
            guard: Checks the request as the actions do.
            totp_enrollments: Holds the enrolment service of authenticator
                apps, registered only while an app is offered.
            clock: The reader of the instant an outcome kept ends at.
            enabled: Whether the enrolment routes serve: off, the page is
                shown no factor.
        """
        self._guard = guard
        self._totp_enrollments = totp_enrollments
        self._clock = clock
        self._enabled = enabled

    @override
    def __repr__(self) -> str:
        """Name the type and whether the routes serve, which is configuration."""
        return f"{type(self).__name__}(enabled={self._enabled!r})"

    async def context_of(
        self,
        request: ServerRequestInterface,
        paths: Mapping[str, str | None],
    ) -> TwoFactorEnrollmentContext:
        """Return what the page shows the signed-in user of ``request``.

        Args:
            request: The request rendering the page, carrying the state bag
                the firewall parked its session on.
            paths: Where each route is mounted, by its name.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        settings = self._guard.settings
        empty = TwoFactorEnrollmentContext(
            paths=paths,
            csrf_token_id=settings.csrf_token_id,
            csrf_parameter_name=settings.csrf_parameter,
            csrf_header_name=settings.csrf_header,
        )
        if not self._enabled:
            return empty
        signed_in = await self._guard.signed_in(request)
        if signed_in is None:
            return empty
        user, token, firewall = signed_in
        realm, user_identifier = firewall.realm, user.get_user_identifier()
        factors = await self._guard.enrolled_factors()
        status = await factors.status(realm, user_identifier)
        standing = await self._guard.standing(token, user, firewall)
        session = parked_session_of(request)
        result = (
            None
            if session is None
            else await take_result(session, int(self._clock.now().timestamp()))
        )
        shown = None
        recent = standing is FactorChangeStanding.RECENT
        if recent and status.totp_pending and None in self._totp_enrollments:
            enrollment = await self._totp_enrollments.get(None)
            shown = await enrollment.pending_state(
                user,
                realm=realm,
                max_age=settings.secret_display_lifetime,
            )
        return TwoFactorEnrollmentContext(
            status=status,
            paths=paths,
            csrf_token_id=settings.csrf_token_id,
            csrf_parameter_name=settings.csrf_parameter,
            csrf_header_name=settings.csrf_header,
            recent=recent,
            second_factor_required=standing is FactorChangeStanding.SECOND_FACTOR_REQUIRED,
            action=None if result is None else result.action,
            outcome=None if result is None else result.outcome,
            error=None if result is None else result.error,
            retry_after=0 if result is None else result.retry_after,
            backup_codes=() if result is None else result.backup_codes,
            totp_provisioning_uri=None if shown is None else shown.provisioning_uri,
            totp_secret=None if shown is None else shown.secret,
        )
