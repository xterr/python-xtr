"""Managing factors in a test: a signed-in user's request, its guard, the stores it reads.

Nothing here is a double but the firewall map, which answers the one firewall a
test serves the request on: the stores are the in-process ones, the session is
the memory one a stateful firewall would park, the forgery tokens are minted by
the family's manager over that session, and the trust resolver is the step's
decoration of the core one, on a clock the test moves.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Final, cast, final

from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_kernel.bridge import Response, ResponseFactory
from xtr_http_message import ServerRequest
from xtr_rate_limiter import InMemoryStorage, LimiterConfig, RateLimiterFactory
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authentication.token.remember_me_token import RememberMeToken
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_csrf import CsrfTokenManager, CsrfTokenManagerInterface, SessionTokenStorage
from xtr_security_http._security_state import security_state_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.models import NOW
from tests.support.sign_in import a_user
from tests.support.submissions import JSON
from tests.support.wiring import KeyedServiceLocator, OneServiceLocator, an_empty_locator
from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)
from xtr_security_two_factor.controller._enrollment_guard import EnrollmentGuard
from xtr_security_two_factor.controller._enrollment_settings import EnrollmentSettings
from xtr_security_two_factor.enrollment import TwoFactorChangeGuard
from xtr_security_two_factor.enrollment._enrolled_factors import EnrolledFactors
from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
    TwoFactorThrottlingListener,
)
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.authentication import FactorChangeGuardInterface
    from xtr_security_http.firewall_map_interface import FirewallMapInterface
    from xtr_translation_contracts import TranslatorInterface

__all__ = ["PAGE", "TOKEN_ID", "Enrolling", "a_response"]

#: Where a form posted to an enrolment route is sent back to in these tests.
PAGE: Final = "/account/factors"

#: The id the enrolment forms' forgery token is minted under.
TOKEN_ID: Final = "two_factor_enrollment"


@final
@dataclass(frozen=True, slots=True)
class _Matched:
    """The firewall a request was matched to, as far as the routes read it."""

    name: str


@final
class _FirewallServing:
    """Matches every request to the one firewall a test serves it on, or to none."""

    def __init__(self, name: str | None) -> None:
        self._name = name

    async def match(self, request: ServerRequestInterface) -> _Matched | None:
        del request
        return None if self._name is None else _Matched(self._name)


def a_response() -> Response:
    """Return the response an endpoint is handed to answer with."""
    return ResponseFactory().create_response()


@final
@dataclass(slots=True)
class Enrolling:
    """A signed-in user's request on a firewall running the step, and what it is checked against.

    Attributes:
        clock: The clock every proof and every outcome is measured on.
        totp_credentials: Where the user's authenticator apps are kept.
        email_credentials: Where the user's addresses are kept.
        backup_codes: Where the user's backup codes are kept.
        event_dispatcher: Where a change of the user's factors is announced.
        token_storage: The request's storage, holding the sign-in.
        session: The request's session.
        firewall: The firewall serving the request, or ``None`` for one
            running no step.
    throttling: The listener counting the firewall's codes, or ``None``.
        second_factor_methods: The methods a proof of the second factor is
            recorded under: what the bundle derives for the shipped
            providers, ``mfa`` among them.
    """

    clock: MockClock = field(default_factory=lambda: MockClock(NOW))
    totp_credentials: TotpCredentialRepository = field(default_factory=TotpCredentialRepository)
    email_credentials: EmailCredentialRepository = field(
        default_factory=EmailCredentialRepository,
    )
    backup_codes: BackupCodeRepository = field(default_factory=BackupCodeRepository)
    event_dispatcher: EventDispatcher = field(default_factory=EventDispatcher)
    token_storage: TokenStorage = field(default_factory=TokenStorage)
    session: Session = field(default_factory=lambda: Session(MemorySessionStorage()))
    firewall: TwoFactorFirewall | None = field(
        default_factory=lambda: TwoFactorFirewall("main", "default"),
    )
    throttling: TwoFactorThrottlingListener | None = None
    second_factor_methods: tuple[str, ...] = ("mfa", "otp")

    def signed_in(
        self,
        proofs: Mapping[str, int] | None = None,
        *,
        trusted: bool = False,
        remembered: bool = False,
    ) -> TokenInterface:
        """Sign ada in, proven by ``proofs`` (a password now, unless told); return the token."""
        user = a_user()
        token: TokenInterface = (
            RememberMeToken(user, "main")
            if remembered
            else UsernamePasswordToken(user, "main", user.get_roles())
        )
        now = int(self.clock.now().timestamp())
        token.set_authentication_proofs(proofs if proofs is not None else {"pwd": now})
        if trusted:
            token.set_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE, "main")
        self.token_storage.set_token(token)
        return token

    def manager(self) -> CsrfTokenManager:
        """Return the forgery-token manager over the request's session."""
        return CsrfTokenManager(SessionTokenStorage(self.session))

    def counting_codes(self, limit: int) -> None:
        """Have the firewall count the codes checked, ``limit`` an hour per account."""
        self.firewall = TwoFactorFirewall("main", "default", throttling="counted")
        self.throttling = TwoFactorThrottlingListener(
            RateLimiterFactory(
                "count",
                LimiterConfig("fixed_window", limit=limit, interval="1 hour"),
                InMemoryStorage(self.clock),
                clock=self.clock,
            ),
            "a-throttling-secret-of-32-bytes-at-least",
            firewall_name="main",
            context_key="main",
            realm="default",
            clock=self.clock,
        )

    def factors(self) -> EnrolledFactors:
        """Return the reader of what the user enrolled, over these stores."""
        return EnrolledFactors(
            self.event_dispatcher,
            totp_credential_repository=self.totp_credentials,
            email_credential_repository=self.email_credentials,
            backup_code_repository=self.backup_codes,
        )

    def trust_resolver(self) -> TwoFactorAuthenticationTrustResolver:
        """Return the step's trust resolver, a sign-in recent only while its second factor is."""
        return TwoFactorAuthenticationTrustResolver(
            AuthenticationTrustResolver(clock=self.clock),
            recency_requires_second_factor=True,
        )

    def change_guard(self) -> TwoFactorChangeGuard:
        """Return the guard weighing whether a sign-in may change the factors, over these stores."""
        return TwoFactorChangeGuard(
            self.trust_resolver(),
            OneServiceLocator(self.factors()).as_locator(),
            second_factor_methods=self.second_factor_methods,
        )

    def guard(
        self,
        *,
        csrf: bool = True,
        translator: TranslatorInterface | None = None,
        factor_change_guard: FactorChangeGuardInterface | None = None,
    ) -> EnrollmentGuard:
        """Return the guard checking the request on the firewall served.

        It asks ``factor_change_guard`` whether a sign-in may change the
        factors — the step's own guard over these stores unless told another.
        """
        firewall = self.firewall
        throttling = self.throttling
        return EnrollmentGuard(
            self.token_storage,
            cast(
                "FirewallMapInterface",
                cast("object", _FirewallServing(None if firewall is None else firewall.name)),
            ),
            KeyedServiceLocator({} if firewall is None else {firewall.name: firewall}).as_locator(),
            KeyedServiceLocator(
                {}
                if throttling is None or firewall is None or firewall.throttling is None
                else {firewall.throttling: throttling},
            ).as_locator(),
            OneServiceLocator[CsrfTokenManagerInterface](self.manager()).as_locator()
            if csrf
            else an_empty_locator(CsrfTokenManagerInterface),
            self.trust_resolver(),
            OneServiceLocator(self.factors()).as_locator(),
            self.change_guard() if factor_change_guard is None else factor_change_guard,
            settings=EnrollmentSettings(
                page=PAGE,
                csrf_token_id=TOKEN_ID,
                csrf_parameter="_csrf_token",
                csrf_header="X-CSRF-Token",
                second_factor_methods=frozenset(self.second_factor_methods),
                result_lifetime=60,
                secret_display_lifetime=600,
            ),
            clock=self.clock,
            translator=translator,
        )

    async def request(
        self,
        path: str = "/account/two-factor/totp",
        *,
        media_type: str = JSON,
        fields: Mapping[str, object] | None = None,
        with_token: bool = False,
    ) -> ServerRequestInterface:
        """Return a request to ``path`` in the session, its token in its fields when told."""
        posted = dict(fields or {})
        if with_token:
            posted["_csrf_token"] = (await self.manager().get_token(TOKEN_ID)).get_value()
        bag: dict[str, object] = {}
        security_state_of(bag).attributes[SecurityRequestAttributes.SESSION] = self.session
        return (
            ServerRequest("POST", f"https://testserver{path}", {"Content-Type": media_type})
            .with_parsed_body(posted)
            .with_attribute(SecurityRequestAttributes.STATE_BAG, bag)
        )
