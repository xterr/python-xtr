"""What every enrolment action asks of a request before it changes a user's factors.

The access rules come first — the enrolment paths ask for a fully
authenticated sign-in — and each action checks again, in this order:

1. the firewall serving the request runs the second step, its realm the one
   the factors are kept in; a firewall running none answers ``404``;
2. the sign-in is finished — neither pending nor remembered — or the request
   is denied, as the firewall denies any;
3. the request was not forged (:func:`xtr_security_http.util.is_unforged`);
4. the sign-in is recent, and so is its second factor: a user holding a
   factor whose sign-in proved none — the step skipped for an allowed address
   or by a condition, a session older than the factor — may change nothing,
   and is told so rather than sent to sign in again, which would skip the
   step again; one whose recency the trust resolver denies — a browser
   trusted to skip the step among them — signs in again: a client speaking
   JSON is told so, a form is denied the way an ``IS_AUTHENTICATED_RECENTLY``
   rule denies it, so the firewall's entry point asks for the password and
   the second factor again, and comes back to the enrolment page.

What an action did is then answered in JSON, or kept for the enrolment page
and the form sent back to it (:mod:`._answers`, over the family's JSON answers).
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, final, override

from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.util import is_unforged, json_answer, wants_json

from xtr_security_two_factor.enrollment._enrollment_results import (
    EnrollmentResult,
    drop_expired_result,
    keep_result,
)

from ._admitted import Admitted
from ._answers import error_answer, not_found, see_other
from ._messages import FORGED, SECOND_FACTOR_NOT_PROVEN
from ._re_authentication import sign_in_again

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_clock import ClockInterface
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.authentication_trust_resolver_interface import (
        AuthenticationTrustResolverInterface,
    )
    from xtr_security_core.authentication.token.storage.token_storage_interface import (
        TokenStorageInterface,
    )
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_csrf import CsrfTokenManagerInterface
    from xtr_security_http.authentication.factor_change_guard_interface import (
        FactorChangeGuardInterface,
    )
    from xtr_security_http.firewall_map_interface import FirewallMapInterface
    from xtr_translation_contracts import TranslatorInterface

    from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall
    from xtr_security_two_factor.enrollment._enrolled_factors import EnrolledFactors
    from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
        TwoFactorThrottlingListener,
    )

    from ._enrollment_settings import EnrollmentSettings

__all__ = ["EnrollmentGuard"]


@final
class EnrollmentGuard:
    """Checks a request before an enrolment action, and answers for the action after it.

    Built per request, over the request's token and firewall.
    """

    __slots__ = (
        "_clock",
        "_csrf_token_managers",
        "_enrolled_factors",
        "_factor_change_guard",
        "_firewall_map",
        "_firewalls",
        "_settings",
        "_throttlings",
        "_token_storage",
        "_translator",
        "_trust_resolver",
    )

    def __init__(  # noqa: PLR0913, PLR0917 -- the request's parts, the deployment's, and how it answers
        self,
        token_storage: TokenStorageInterface,
        firewall_map: FirewallMapInterface,
        firewalls: ServiceLocator[TwoFactorFirewall],
        throttlings: ServiceLocator[TwoFactorThrottlingListener],
        csrf_token_managers: ServiceLocator[CsrfTokenManagerInterface],
        trust_resolver: AuthenticationTrustResolverInterface,
        enrolled_factors: ServiceLocator[EnrolledFactors],
        factor_change_guard: FactorChangeGuardInterface,
        *,
        settings: EnrollmentSettings,
        clock: ClockInterface,
        translator: TranslatorInterface | None = None,
    ) -> None:
        """Check requests through these, and answer as ``settings`` say.

        Args:
            token_storage: The request's storage, holding the sign-in.
            firewall_map: Finds the firewall serving the request.
            firewalls: Holds each firewall running the step, by its name.
            throttlings: Holds each firewall's count of the codes checked, by
                the qualifier its step names.
            csrf_token_managers: Holds the family's token manager, when one is
                registered.
            trust_resolver: Tells a finished sign-in, and a recent one.
            enrolled_factors: Holds the reader of what a user enrolled.
            factor_change_guard: The family's guard, weighing whether a
                finished sign-in may change the factors: the one every package
                managing factors asks, so one rule governs them all — the
                step's own unless the application registers another.
            settings: What the deployment configured the routes with.
            clock: The reader of the current instant.
            translator: Translates the message of a refusal, or ``None`` to
                send it as written.
        """
        self._token_storage = token_storage
        self._firewall_map = firewall_map
        self._firewalls = firewalls
        self._throttlings = throttlings
        self._csrf_token_managers = csrf_token_managers
        self._trust_resolver = trust_resolver
        self._enrolled_factors = enrolled_factors
        self._factor_change_guard = factor_change_guard
        self._settings = settings
        self._clock = clock
        self._translator = translator

    @override
    def __repr__(self) -> str:
        """Name the type and the page forms are sent back to."""
        return f"{type(self).__name__}(page={self._settings.page!r})"

    @property
    def translator(self) -> TranslatorInterface | None:
        """Return what a refusal's message is translated with, if anything."""
        return self._translator

    @property
    def settings(self) -> EnrollmentSettings:
        """Return what the deployment configured the routes with."""
        return self._settings

    async def enrolled_factors(self) -> EnrolledFactors:
        """Return the reader of what a user enrolled."""
        return await self._enrolled_factors.get(None)

    async def signed_in(
        self,
        request: ServerRequestInterface,
    ) -> tuple[UserInterface, TokenInterface, TwoFactorFirewall] | None:
        """Return the finished sign-in ``request`` carries, on a firewall running the step.

        An outcome the session keeps past its end is dropped first: every
        action, and every read of the status or the page, starts here.

        Returns:
            The user, the token and the firewall, or ``None`` when the
            firewall serving the request runs no step.

        Raises:
            AccessDeniedError: When the sign-in is not finished — pending,
                remembered, or none at all.
        """
        context = await self._firewall_map.match(request)
        if context is None or context.name not in self._firewalls:
            return None
        session = parked_session_of(request)
        if session is not None:
            await drop_expired_result(session, int(self._clock.now().timestamp()))
        firewall = await self._firewalls.get(context.name)
        token = self._token_storage.get_token()
        user = None if token is None else token.get_user()
        if token is None or user is None or not self._trust_resolver.is_full_fledged(token):
            raise AccessDeniedError("Managing second factors needs a finished sign-in.")
        return user, token, firewall

    async def admit(
        self,
        request: ServerRequestInterface,
        response: Response,
        *,
        action: str,
    ) -> Admitted | Response:
        """Return what ``request`` may act for, or the answer refusing it.

        Args:
            request: The request asking for the action.
            response: The response to answer with.
            action: The name of the route asking, a refusal is kept under.

        Raises:
            AccessDeniedError: When the sign-in is not finished; or, for a
                form, when it is not recent: the denial a recency rule makes,
                which the firewall's entry point answers by asking for a
                fresh sign-in, the enrolment page kept to come back to.
        """
        signed_in = await self.signed_in(request)
        if signed_in is None:
            return not_found(response)
        user, token, firewall = signed_in
        admitted = Admitted(user, token, firewall, wants_json(request), parked_session_of(request))
        csrf_token_manager = (
            await self._csrf_token_managers.get(None) if None in self._csrf_token_managers else None
        )
        if not await is_unforged(
            request,
            csrf_token_manager,
            token_id=self._settings.csrf_token_id,
            parameter=self._settings.csrf_parameter,
            header=self._settings.csrf_header,
        ):
            if admitted.as_json:
                return await error_answer(
                    response,
                    HTTPStatus.FORBIDDEN,
                    "invalid_csrf_token",
                    FORGED,
                    self._translator,
                )
            return response.with_status(HTTPStatus.FORBIDDEN)
        standing = await self.standing(token, user, firewall)
        if standing is FactorChangeStanding.SECOND_FACTOR_REQUIRED:
            return await self.refused(
                admitted,
                response,
                action=action,
                status=HTTPStatus.FORBIDDEN,
                error=FactorChangeStanding.SECOND_FACTOR_REQUIRED.value,
                message=SECOND_FACTOR_NOT_PROVEN,
            )
        if standing is FactorChangeStanding.REAUTHENTICATION_REQUIRED:
            return await sign_in_again(
                admitted,
                response,
                page=self._settings.page,
                translator=self._translator,
            )
        return admitted

    async def standing(
        self,
        token: TokenInterface,
        user: UserInterface,
        firewall: TwoFactorFirewall,
    ) -> FactorChangeStanding:
        """Tell whether the finished sign-in ``token`` may change the factors now.

        Asked of the family's guard, the one every package managing factors
        asks, in the realm the firewall keeps its users' factors under.

        Returns:
            ``RECENT`` when it may; ``SECOND_FACTOR_REQUIRED`` when it proved
            no second factor while the user holds one — a browser trusted to
            skip the step left to the trust resolver, which asks it to sign in
            again, and the step then runs; ``REAUTHENTICATION_REQUIRED`` when
            the trust resolver finds it not recent.
        """
        return await self._factor_change_guard.standing(token, user, firewall.name, firewall.realm)

    async def throttled(self, admitted: Admitted) -> int:
        """Count a code checked for the admitted user; return how long to wait past the limit."""
        qualifier = admitted.firewall.throttling
        if qualifier is None or qualifier not in self._throttlings:
            return 0
        throttling = await self._throttlings.get(qualifier)
        return await throttling.consume(admitted.user.get_user_identifier())

    def prove_second_factor(self, admitted: Admitted) -> None:
        """Record on the admitted sign-in the second factor a code it just confirmed proves.

        Only a sign-in that carries no proof of a second factor gains one — a
        user enrolling their first factor — so the same session may go on to
        issue backup codes. It is dated at the sign-in's latest proof, never
        now: confirming an enrolment proves the factor enrolled, not the user
        signing in again, and must not stretch how long the sign-in stays
        recent.
        """
        token = admitted.token
        proofs = dict(token.get_authentication_proofs())
        if not proofs or any(method in proofs for method in self._settings.second_factor_methods):
            return
        proofs[AuthenticationMethod.ONE_TIME_PASSWORD] = max(proofs.values())
        token.set_authentication_proofs(proofs)
        self._token_storage.set_token(token)

    async def done(  # noqa: PLR0913 -- the request, its answer, and what the action did
        self,
        admitted: Admitted,
        response: Response,
        *,
        action: str,
        outcome: str,
        status: int,
        document: Mapping[str, object] | None = None,
        backup_codes: tuple[str, ...] = (),
    ) -> Response:
        """Answer what the action did: in JSON, or kept for the page and the form sent back."""
        if admitted.as_json:
            return await json_answer(
                response,
                status,
                document if document is not None else {"status": outcome},
            )
        if admitted.session is not None:
            await keep_result(
                admitted.session,
                EnrollmentResult(action, outcome=outcome, backup_codes=backup_codes),
                expires_at=int(self._clock.now().timestamp()) + self._settings.result_lifetime
                if backup_codes
                else None,
            )
        return see_other(response, self._settings.page)

    async def refused(  # noqa: PLR0913 -- the request, its answer, and why the action refused
        self,
        admitted: Admitted,
        response: Response,
        *,
        action: str,
        status: int,
        error: str,
        message: str,
        retry_after: int | None = None,
    ) -> Response:
        """Answer why the action refused: in JSON, or kept for the page and the form sent back."""
        if admitted.as_json:
            return await error_answer(
                response,
                status,
                error,
                message,
                self._translator,
                retry_after=retry_after,
            )
        if admitted.session is not None:
            await keep_result(
                admitted.session,
                EnrollmentResult(action, error=error, retry_after=retry_after or 0),
            )
        return see_other(response, self._settings.page)
