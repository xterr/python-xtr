"""Counting the codes submitted for an account's pending sign-in, and refusing the rest."""

from __future__ import annotations

import base64
import hmac
import json
import math
from hashlib import sha256
from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock
from xtr_event_dispatcher import EventSubscriberInterface
from xtr_rate_limiter import RateLimitExceededEvent
from xtr_security_core.exception import TooManyLoginAttemptsAuthenticationError
from xtr_security_http.event.check_passport_event import CheckPassportEvent
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_clock import ClockInterface
    from xtr_event_dispatcher import SubscribedEvents
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_rate_limiter import LimiterInterface, RateLimiterFactoryInterface

__all__ = ["PRIORITY", "TwoFactorThrottlingListener"]

#: The priority a code is counted at on the passport check: just below the
#: login throttling (2080), and above everything else the check runs — the
#: user's load at 2048 among it — so a code over the limit is refused before
#: anything spends on it, let alone checks it.
PRIORITY: Final = 2072

#: The base64 alphabet's wire-unsafe pair, replaced with characters a key can carry.
_KEY_ALPHABET: Final = str.maketrans("/+", "._")

#: How many bytes a secret the counting keys are derived with must have at least.
_SECRET_BYTES: Final = 32


@final
class TwoFactorThrottlingListener(EventSubscriberInterface):
    """Counts the codes submitted for an account's pending sign-in, and refuses the rest.

    A code is a few digits: guessed often enough, any code is right. So every
    code submitted on the firewall is counted on the passport check, before
    it is checked, under the account the pending sign-in is for, in its
    realm and security context; one over the limit is refused with the
    core's too-many-attempts error — the one a throttled password is refused
    with — carrying the minutes to wait, and announced as an exceeded rate
    limit on the dispatcher given.

    A sign-in a code finished forgets the account's count. The first
    factor's success never does, nor does a sign-in still owing a code, nor
    one that proved no code at all — a remembered login, a trusted browser,
    a login that started no step: were any of those to forget it, whoever
    holds the password or the cookie would buy a fresh set of guesses with
    every sign-in.

    The counting key is a keyed digest of the security context, the realm and
    the account, derived with a secret the application supplies — 32 bytes at
    least, a key of an HMAC's own length — so a store shared across servers
    keeps no readable account, and the whole digest is the key, so two
    accounts never share a count. Without the secret, or with a shorter one,
    the listener refuses to be built, naming the setting.

    The context rather than the firewall: firewalls sharing one finish one
    another's pending sign-ins, so a count per firewall would hand whoever
    holds a password a fresh set of guesses on each of them. The firewalls
    sharing a context count under one limit, realm and secret — the bundle
    refuses them otherwise — and one naming none keeps a context of its own,
    named after it.

    A code checked outside a sign-in — one confirming an enrolment, which
    spends a guess as surely — is counted in the same count, through
    :meth:`consume`.

    A plain class: the wiring registers one per firewall, on that firewall's
    own dispatcher, where its passports are checked and its logins announced.
    """

    __slots__ = (
        "_clock",
        "_context_key",
        "_event_dispatcher",
        "_limiter_name",
        "_rate_limiter_factory",
        "_realm",
        "_secret",
    )

    def __init__(  # noqa: PLR0913 -- the limit, its secret, and what the keys and the refusal name
        self,
        rate_limiter_factory: RateLimiterFactoryInterface,
        secret: str | None,
        *,
        firewall_name: str,
        context_key: str,
        realm: str,
        limiter_name: str | None = None,
        event_dispatcher: EventDispatcherInterface | None = None,
        clock: ClockInterface | None = None,
    ) -> None:
        """Record the limit the codes count under, the secret of its keys, the context and realm.

        Args:
            rate_limiter_factory: Hands out the limiter an account's codes
                count under.
            secret: The secret the counting keys are derived with.
            firewall_name: The firewall the codes are submitted on.
            context_key: The security context the firewall keeps its token
                in — its ``context_key``, or its own name when it names
                none — which every firewall sharing it counts the codes of.
            realm: The realm the firewall keeps its users' second factors
                under.
            limiter_name: The configured limit's name, for the readers of a
                refused code's announcement; ``None`` when the limit is not a
                named configuration.
            event_dispatcher: Where a refused code is announced as an exceeded
                rate limit, when one is given: the firewall's own.
            clock: The reader of the current instant a refused code's wait is
                measured against; the system clock when left out.

        Raises:
            InvalidConfigurationError: When ``secret`` is missing, empty, or
                shorter than 32 bytes — a key derived with no secret names the
                account it counts, and one derived with a short secret is a
                guess away from doing so.
        """
        if not secret:
            raise InvalidConfigurationError(
                f'The two-factor throttling of the firewall "{firewall_name}" derives its '
                'counting keys with a secret the application must supply; set "throttling.secret" '
                "on the firewall's TwoFactorAuthenticatorConfig.",
            )
        if len(secret.encode()) < _SECRET_BYTES:
            raise InvalidConfigurationError(
                f'The two-factor throttling of the firewall "{firewall_name}" derives its '
                f'counting keys with "throttling.secret", which holds {len(secret.encode())} '
                f"bytes; use a random secret of at least {_SECRET_BYTES} bytes.",
            )
        self._rate_limiter_factory = rate_limiter_factory
        self._secret = secret
        self._context_key = context_key
        self._realm = realm
        self._limiter_name = limiter_name
        self._event_dispatcher = event_dispatcher
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Count a code on the passport check, at :data:`PRIORITY`; forget on a finished login."""
        return {
            CheckPassportEvent: ("check_passport", PRIORITY),
            LoginSuccessEvent: "on_successful_login",
        }

    async def check_passport(self, event: CheckPassportEvent) -> None:
        """Count the code the passport carries, and refuse it over the limit.

        A passport carrying no code — the first factor's — is not counted.

        Raises:
            TooManyLoginAttemptsAuthenticationError: When the code is over the
                limit, carrying the minutes the caller must wait.
        """
        credentials = event.get_passport().get_badge(TwoFactorCodeCredentials)
        if credentials is None:
            return
        waited = await self.consume(credentials.get_two_factor_token().get_user_identifier())
        if waited:
            raise TooManyLoginAttemptsAuthenticationError(math.ceil(waited / 60))

    async def consume(self, user_identifier: str) -> int:
        """Count one code submitted for ``user_identifier``; say how long to wait past the limit.

        A code over the limit is announced as an exceeded rate limit on the
        dispatcher given.

        Returns:
            ``0`` when the code is counted and may be checked; otherwise how
            many seconds must pass before another may be.
        """
        key = self._key_of(user_identifier)
        limit = await self._limiter_of(key).consume()
        if limit.is_accepted():
            return 0
        if self._event_dispatcher is not None:
            _ = await self._event_dispatcher.dispatch(
                RateLimitExceededEvent(limit, limiter_name=self._limiter_name, key=key),
            )
        return max(1, math.ceil(limit.retry_after.timestamp() - self._clock.now().timestamp()))

    async def on_successful_login(self, event: LoginSuccessEvent) -> None:
        """Forget the account's count once a proven code finished its sign-in."""
        credentials = event.get_passport().get_badge(TwoFactorCodeCredentials)
        if credentials is None or not credentials.is_resolved():
            return
        token = event.get_authenticated_token()
        if isinstance(token, TwoFactorTokenInterface):
            return
        pending = credentials.get_two_factor_token()
        await self._limiter_of(self._key_of(pending.get_user_identifier())).reset()

    def _limiter_of(self, key: str) -> LimiterInterface:
        """Return the limiter the codes counted under ``key`` count under."""
        return self._rate_limiter_factory.create(key)

    def _key_of(self, user_identifier: str) -> str:
        """Return the key the codes of ``user_identifier`` count under: the whole HMAC.

        A keyed digest of the security context, the realm and the account, so
        the store a count lives in learns nothing about what it counts, the
        firewalls sharing a context share a count, and two contexts or realms
        never do; whole, so two accounts never do either.
        """
        counted = json.dumps([self._context_key, self._realm, user_identifier])
        digest = hmac.new(self._secret.encode(), counted.encode(), sha256).digest()
        return base64.b64encode(digest).decode("ascii").rstrip("=").translate(_KEY_ALPHABET)
