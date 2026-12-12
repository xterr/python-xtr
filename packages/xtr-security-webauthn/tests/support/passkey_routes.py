"""Managing passkeys in a test: a signed-in user's request, its guard, the services behind it.

Nothing here is a double but the firewall map, which answers the one firewall a
test serves the request on, and the family's guard, which answers the standing a
test sets: the stores are the in-process ones, the session the memory one a
stateful firewall would park, and the ceremony the real one, answered by a
virtual authenticator.
"""

from __future__ import annotations

import datetime
import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final

from xtr_clock import MockClock
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_kernel.bridge import Response, ResponseFactory
from xtr_http_message import ServerRequest
from xtr_lock import InMemoryStore, LockFactory
from xtr_rate_limiter import InMemoryStorage, LimiterConfig, RateLimiterFactory
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authentication.token.remember_me_token import RememberMeToken
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)
from xtr_security_http.event.factor_changed_event import FactorChangedEvent
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util import base64url

from tests.support.announcements import Announcements
from tests.support.locators import KeyedServiceLocator, OneServiceLocator
from tests.support.sessions import a_state_bag
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn._options_limiter import OptionsLimiter
from xtr_security_webauthn._webauthn_firewall import WebauthnFirewall
from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)
from xtr_security_webauthn.authenticator_attestation_response_validator import (
    AuthenticatorAttestationResponseValidator,
)
from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
    CeremonyStepManagerFactory,
)
from xtr_security_webauthn.controller._passkey_guard import PasskeyGuard
from xtr_security_webauthn.controller.passkey_controller import PasskeyController
from xtr_security_webauthn.controller.passkey_registration_controller import (
    PasskeyRegistrationController,
)
from xtr_security_webauthn.current_user_entity_guesser import CurrentUserEntityGuesser
from xtr_security_webauthn.enrollment.passkey_inventory import PasskeyInventory
from xtr_security_webauthn.enrollment.passkey_registration import PasskeyRegistration
from xtr_security_webauthn.event.credential_record_registered_event import (
    CredentialRecordRegisteredEvent,
)
from xtr_security_webauthn.event.credential_record_removed_event import (
    CredentialRecordRemovedEvent,
)
from xtr_security_webauthn.options.public_key_credential_creation_options_factory import (
    PublicKeyCredentialCreationOptionsFactory,
)
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage
from xtr_security_webauthn.password_alternative_sign_in_checker import (
    PasswordAlternativeSignInChecker,
)
from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_http.firewall_map_interface import FirewallMapInterface

__all__ = ["NOW", "PasskeyRoutes", "StandingGuard", "answered"]

NOW: Final = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)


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


@final
class StandingGuard:
    """The family's guard, answering the standing a test sets and recording what it was asked."""

    def __init__(self, standing: FactorChangeStanding = FactorChangeStanding.RECENT) -> None:
        self.answer = standing
        self.asked: list[tuple[str, str, str]] = []

    async def standing(
        self, token: TokenInterface, user: UserInterface, firewall_name: str, realm: str
    ) -> FactorChangeStanding:
        del token
        self.asked.append((user.get_user_identifier(), firewall_name, realm))
        return self.answer


async def answered(response: Response) -> tuple[int, dict[str, object]]:
    """Return a JSON answer's status and document."""
    body = await response.get_body().get_contents()
    document: object = json.loads(body) if body else {}
    assert isinstance(document, dict)
    return response.get_status_code(), document  # pyright: ignore[reportUnknownVariableType] -- a JSON object read back


@final
class PasskeyRoutes:
    """A signed-in user's request on a firewall running passkeys, and the services behind it."""

    def __init__(
        self,
        *,
        firewall: str | None = "main",
        password: str | None = None,
        limit: int = 60,
    ) -> None:
        clock = MockClock(NOW)
        self.clock = clock
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.records = in_memory.CredentialRecordRepository()
        self.session = Session(MemorySessionStorage())
        self.token_storage = TokenStorage()
        self.storage = SessionOptionsStorage(clock)
        self.announcements = Announcements(
            CredentialRecordRegisteredEvent, CredentialRecordRemovedEvent, FactorChangedEvent
        )
        self.change_guard = StandingGuard()
        self.firewall = firewall
        self.user = InMemoryUser("ada", password)
        self.authenticator = VirtualAuthenticator()
        self.limiter = OptionsLimiter(
            RateLimiterFactory(
                "main#webauthn_options",
                LimiterConfig("fixed_window", limit=limit, interval="1 minute"),
                InMemoryStorage(clock),
                clock=clock,
            ),
            "a-throttling-secret-long-enough-0123456789",
            firewall_name="main",
            clock=clock,
        )

    def sign_in(
        self, *, remembered: bool = False, credential_id: bytes | None = None
    ) -> TokenInterface:
        """Sign ada in on the ``main`` firewall, by a passkey when ``credential_id`` is given."""
        token: TokenInterface = (
            RememberMeToken(self.user, "main")
            if remembered
            else PostAuthenticationToken(self.user, "main", self.user.get_roles())
        )
        if credential_id is not None:
            token.set_attribute(WebauthnTokenAttributes.CREDENTIAL_ID, base64url(credential_id))
        self.token_storage.set_token(token)
        return token

    def guard(self) -> PasskeyGuard:
        """Return the guard over the request's storage, serving the firewall set."""
        firewalls = KeyedServiceLocator(
            {"main": WebauthnFirewall("main", "default", "default", "default", "main")}
        )
        return PasskeyGuard(
            self.token_storage,
            cast("FirewallMapInterface", cast("object", _FirewallServing(self.firewall))),
            firewalls.as_locator(),
            AuthenticationTrustResolver(clock=self.clock),
            self.change_guard,
        )

    def registration(self) -> PasskeyRegistration:
        """Return the registration over these stores, on the test relying party.

        The ceremony's own events go to a dispatcher no one reads; the change
        stored is announced where the controllers announce theirs.
        """
        dispatcher = Announcements().dispatcher
        return PasskeyRegistration(
            PublicKeyCredentialCreationOptionsFactory(
                PublicKeyCredentialRpEntity(id="testserver", name="Test"), dispatcher
            ),
            self.storage,
            self._guesser(),
            self.entities,
            self.records,
            AuthenticatorAttestationResponseValidator(
                CeremonyStepManagerFactory(), dispatcher, clock=self.clock
            ),
            self.announcements.dispatcher,
            clock=self.clock,
        )

    def inventory(self) -> PasskeyInventory:
        """Return the inventory over these stores, its removals locked in this process."""
        return PasskeyInventory(
            self.entities,
            self.records,
            self._guesser(),
            PasswordAlternativeSignInChecker(),
            LockFactory(InMemoryStore()),
            self.announcements.dispatcher,
            rp_id="testserver",
        )

    def registration_controller(self) -> PasskeyRegistrationController:
        """Return the registration controller over these services."""
        return PasskeyRegistrationController(
            self.guard(),
            OneServiceLocator(self.registration()).as_locator(),
            OneServiceLocator(self.inventory()).as_locator(),
            KeyedServiceLocator({"main": self.limiter}).as_locator(),
            self.announcements.dispatcher,
        )

    def passkey_controller(self) -> PasskeyController:
        """Return the passkey controller over these services."""
        return PasskeyController(
            self.guard(),
            OneServiceLocator(self.inventory()).as_locator(),
            self.announcements.dispatcher,
        )

    def request(
        self,
        body: object = None,
        *,
        method: str = "POST",
        media_type: str = "application/json",
        raw: bytes | None = None,
    ) -> ServerRequestInterface:
        """Return a request of the session, posting ``body`` as JSON unless ``raw`` is given."""
        content = raw if raw is not None else json.dumps(body if body is not None else {}).encode()
        request = ServerRequest(
            method,
            "https://testserver/account/passkeys",
            {"Content-Type": media_type},
            content,
            server_params={"client": ("203.0.113.7", 4711)},
        )
        return request.with_attribute(
            SecurityRequestAttributes.STATE_BAG, a_state_bag(self.session)
        )

    @staticmethod
    def response() -> Response:
        """Return the response an endpoint is handed to answer with."""
        return ResponseFactory().create_response()

    def _guesser(self) -> CurrentUserEntityGuesser:
        return CurrentUserEntityGuesser(self.entities, UserEntityGenerator(clock=self.clock))
