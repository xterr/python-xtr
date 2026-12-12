"""A user's second factors for the served tests: an authenticator app enrolled, an address held.

The app is enrolled through the second step's own enrolment service, five
minutes before now, so the code the app shows now belongs to a later time step
than the one its confirmation used; the code is computed the way the app
computes it, apart from the step under test. The secret is encrypted under
:data:`KEY`, which the fixtures configure as the step's encryption key.
"""

from __future__ import annotations

import base64
import datetime
from typing import Final

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.twofactor.totp import TOTP
from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_security_core import InMemoryUser
from xtr_security_two_factor import TotpEnrollment
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.model import EmailCredential
from xtr_security_two_factor.repository import in_memory
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator

__all__ = ["ADDRESS", "KEY", "code_now", "holding_an_address", "holding_an_app"]

KEY: Final = base64.urlsafe_b64encode(bytes(range(32))).rstrip(b"=").decode("ascii")
"""The key an app's secret is encrypted under: the base64url of 32 bytes."""

ADDRESS: Final = "ada@example.com"
"""The address ada confirmed."""

_PERIOD: Final = 30


async def holding_an_app(
    user_identifier: str = "ada", *, realm: str = "default"
) -> tuple[in_memory.TotpCredentialRepository, bytes]:
    """Return the apps' store holding the user's confirmed app, and the app's secret."""
    clock = MockClock(datetime.datetime.now(datetime.UTC) - datetime.timedelta(minutes=5))
    apps = in_memory.TotpCredentialRepository()
    enrollment = TotpEnrollment(
        apps,
        AesGcmSecretEncrypter([KEY]),
        TotpAuthenticator(clock=clock),
        # Seeding a store, not serving: what the enrolment announces reaches no one.
        EventDispatcher(),
        issuer="Passkeys",
        clock=clock,
    )
    user = InMemoryUser(user_identifier)
    state = await enrollment.begin(user, realm=realm)
    secret = base64.b32decode(state.secret + "=" * (-len(state.secret) % 8))
    assert await enrollment.confirm(user, _code_at(clock.now(), secret), realm=realm)
    return apps, secret


async def holding_an_address(
    user_identifier: str = "ada", *, realm: str = "default"
) -> in_memory.EmailCredentialRepository:
    """Return the addresses' store holding the user's confirmed :data:`ADDRESS`."""
    addresses = in_memory.EmailCredentialRepository()
    confirmed_at = datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=1)
    held = EmailCredential(
        "address", realm, user_identifier, recipient=ADDRESS, created_at=confirmed_at
    )
    await addresses.save(held.confirm(confirmed_at))
    return addresses


def code_now(secret: bytes) -> str:
    """Return the code an app enrolled with ``secret`` shows now."""
    return _code_at(datetime.datetime.now(datetime.UTC), secret)


def _code_at(instant: datetime.datetime, secret: bytes) -> str:
    totp = TOTP(secret, 6, hashes.SHA1(), _PERIOD)  # noqa: S303 -- RFC 6238's default hash, as every app computes it
    return totp.generate(int(instant.timestamp())).decode("ascii")
