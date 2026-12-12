"""Beginning an authenticator-app enrolment, and confirming it with a first code."""

from __future__ import annotations

import base64
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final, final
from urllib.parse import parse_qs, unquote, urlsplit

import pytest
from xtr_clock import MockClock
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.app_models import AppTotpCredential
from tests.support.encryption import KEY, opened
from tests.support.sign_in import a_user
from tests.support.totp import code_at
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.exception import SecretDecryptionError
from xtr_security_two_factor.model.totp_credential import TotpCredential
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential

pytestmark = pytest.mark.anyio

#: Where the clock of these tests stands.
_NOW: Final = datetime(2026, 12, 8, 9, 30, tzinfo=UTC)


def _enrollment(
    repository: TotpCredentialRepository,
    clock: MockClock | None = None,
    *,
    issuer: str | None = None,
    server_name: str | None = None,
    algorithm: str = "sha1",
    digits: int = 6,
    period: int = 30,
    credential_class: type[AbstractTotpCredential] = TotpCredential,
    announcements: Announcements | None = None,
) -> TotpEnrollment:
    frozen = clock if clock is not None else MockClock(_NOW)
    return TotpEnrollment(
        repository,
        AesGcmSecretEncrypter([KEY]),
        TotpAuthenticator(clock=frozen),
        (announcements or Announcements()).dispatcher,
        issuer=issuer,
        server_name=server_name,
        algorithm=algorithm,
        digits=digits,
        period=period,
        credential_class=credential_class,
        clock=frozen,
    )


def _secret_of(base32: str) -> bytes:
    return base64.b32decode(base32 + "=" * (-len(base32) % 8))


async def test_beginning_stores_an_unconfirmed_enrolment_of_the_user() -> None:
    repository = TotpCredentialRepository()

    _ = await _enrollment(repository).begin(a_user())

    credential = await repository.find_pending("default", "ada")
    assert credential is not None
    assert not credential.is_confirmed()
    assert credential.get_created_at() == _NOW
    assert await repository.find("default", "ada") is None


async def test_beginning_hands_back_a_secret_of_160_bits_once() -> None:
    state = await _enrollment(TotpCredentialRepository()).begin(a_user())

    assert len(_secret_of(state.secret)) == 20
    assert "=" not in state.secret


async def test_the_secret_is_stored_encrypted_never_in_the_clear() -> None:
    repository = TotpCredentialRepository()

    state = await _enrollment(repository).begin(a_user())

    credential = await repository.find_pending("default", "ada")
    assert credential is not None
    assert state.secret not in credential.get_secret()
    assert opened(credential) == _secret_of(state.secret)


async def test_the_secret_is_bound_to_the_enrolment_it_was_drawn_for() -> None:
    repository = TotpCredentialRepository()

    _ = await _enrollment(repository).begin(a_user())

    credential = await repository.find_pending("default", "ada")
    assert credential is not None
    with pytest.raises(SecretDecryptionError):
        _ = AesGcmSecretEncrypter([KEY]).decrypt(credential.get_secret())


async def test_the_uri_carries_the_secret_and_the_configured_label() -> None:
    state = await _enrollment(
        TotpCredentialRepository(),
        issuer="Shop",
        server_name="shop.example",
    ).begin(a_user())

    parts = urlsplit(state.provisioning_uri)
    assert parts.path == "/Shop:ada@shop.example"
    assert parse_qs(parts.query) == {"secret": [state.secret], "issuer": ["Shop"]}


async def test_the_enrolment_keeps_the_configured_shape() -> None:
    repository = TotpCredentialRepository()

    state = await _enrollment(repository, algorithm="sha256", digits=8, period=60).begin(a_user())

    credential = await repository.find_pending("default", "ada")
    assert credential is not None
    shape = (credential.get_algorithm(), credential.get_digits(), credential.get_period())
    assert shape == ("sha256", 8, 60)
    assert state.provisioning_uri.endswith("&algorithm=SHA256&digits=8&period=60")


async def test_an_enrolment_is_kept_in_the_realm_named() -> None:
    repository = TotpCredentialRepository()

    _ = await _enrollment(repository).begin(a_user(), realm="staff")

    assert await repository.find_pending("default", "ada") is None
    assert await repository.find_pending("staff", "ada") is not None


async def test_an_enrolment_is_of_the_configured_class() -> None:
    repository = TotpCredentialRepository()

    _ = await _enrollment(repository, credential_class=AppTotpCredential).begin(a_user())

    assert isinstance(await repository.find_pending("default", "ada"), AppTotpCredential)


async def test_beginning_again_replaces_the_enrolment_begun() -> None:
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository)
    first = await enrollment.begin(a_user())

    second = await enrollment.begin(a_user())

    credential = await repository.find_pending("default", "ada")
    assert credential is not None
    assert first.secret != second.secret
    assert opened(credential) == _secret_of(second.secret)


async def _confirmed_app(enrollment: TotpEnrollment, clock: MockClock) -> bytes:
    """Enrol and confirm an app for ada, then let a time step pass; return its secret."""
    state = await enrollment.begin(a_user())
    secret = _secret_of(state.secret)
    assert await enrollment.confirm(a_user(), code_at(clock.now(), secret))
    clock.sleep(30)
    return secret


async def test_beginning_again_leaves_the_confirmed_app_the_one_a_sign_in_checks() -> None:
    clock = MockClock(_NOW)
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository, clock)
    working = await _confirmed_app(enrollment, clock)

    _ = await enrollment.begin(a_user())

    credential = await repository.find("default", "ada")
    assert credential is not None
    assert credential.is_confirmed()
    assert opened(credential) == working


async def test_confirming_the_new_app_replaces_the_one_confirmed_before() -> None:
    clock = MockClock(_NOW)
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository, clock)
    _ = await _confirmed_app(enrollment, clock)
    state = await enrollment.begin(a_user())
    new = _secret_of(state.secret)

    confirmed = await enrollment.confirm(a_user(), code_at(clock.now(), new))

    credential = await repository.find("default", "ada")
    assert confirmed
    assert credential is not None
    assert opened(credential) == new
    assert await repository.find_pending("default", "ada") is None


async def test_the_old_apps_code_confirms_no_new_app() -> None:
    clock = MockClock(_NOW)
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository, clock)
    working = await _confirmed_app(enrollment, clock)
    _ = await enrollment.begin(a_user())

    confirmed = await enrollment.confirm(a_user(), code_at(clock.now(), working))

    pending = await repository.find_pending("default", "ada")
    assert not confirmed
    assert pending is not None
    assert not pending.is_confirmed()


async def test_the_apps_code_confirms_the_enrolment() -> None:
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository)
    state = await enrollment.begin(a_user())

    confirmed = await enrollment.confirm(a_user(), code_at(_NOW, _secret_of(state.secret)))

    credential = await repository.find("default", "ada")
    assert confirmed
    assert credential is not None
    assert credential.get_confirmed_at() == _NOW


async def test_the_confirming_code_is_spent() -> None:
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository)
    state = await enrollment.begin(a_user())
    code = code_at(_NOW, _secret_of(state.secret))

    _ = await enrollment.confirm(a_user(), code)

    credential = await repository.find("default", "ada")
    assert credential is not None
    assert credential.get_last_used_time_step() == int(_NOW.timestamp()) // 30
    assert not await enrollment.confirm(a_user(), code)


async def test_a_wrong_code_confirms_nothing() -> None:
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository)
    _ = await enrollment.begin(a_user())

    confirmed = await enrollment.confirm(a_user(), "000000")

    credential = await repository.find_pending("default", "ada")
    assert not confirmed
    assert credential is not None
    assert not credential.is_confirmed()


async def test_a_user_who_began_nothing_confirms_nothing() -> None:
    assert not await _enrollment(TotpCredentialRepository()).confirm(a_user(), "123456")


async def test_an_enrolment_is_confirmed_in_its_own_realm() -> None:
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository)
    state = await enrollment.begin(a_user(), realm="staff")
    code = code_at(_NOW, _secret_of(state.secret))

    assert not await enrollment.confirm(a_user(), code)
    assert await enrollment.confirm(a_user(), code, realm="staff")


async def test_with_no_enrolment_begun_the_confirmed_apps_code_confirms_nothing() -> None:
    # Only an enrolment begun is confirmed: outside a sign-in, nothing spends
    # a time step of the app the user already signs in with.
    clock = MockClock(_NOW)
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository, clock)
    secret = await _confirmed_app(enrollment, clock)

    again = await enrollment.confirm(a_user(), code_at(clock.now(), secret))

    credential = await repository.find("default", "ada")
    assert not again
    assert credential is not None
    assert credential.get_confirmed_at() == _NOW
    assert credential.get_last_used_time_step() == int(_NOW.timestamp()) // 30


async def test_removing_forgets_the_app_confirmed_and_the_one_begun() -> None:
    clock = MockClock(_NOW)
    repository = TotpCredentialRepository()
    enrollment = _enrollment(repository, clock)
    _ = await _confirmed_app(enrollment, clock)
    _ = await enrollment.begin(a_user())

    removed = await enrollment.remove(a_user())

    assert removed is True
    assert await repository.find("default", "ada") is None
    assert await repository.find_pending("default", "ada") is None


async def test_removing_an_app_never_enrolled_says_so() -> None:
    assert await _enrollment(TotpCredentialRepository()).remove(a_user()) is False


async def test_confirming_announces_the_app_enrolled() -> None:
    announcements = Announcements(FactorChangedEvent)
    enrollment = _enrollment(TotpCredentialRepository(), announcements=announcements)
    state = await enrollment.begin(a_user(), realm="staff")

    _ = await enrollment.confirm(a_user(), code_at(_NOW, _secret_of(state.secret)), realm="staff")

    assert announcements.factor_changes() == [("ada", "staff", "totp", "enrolled", None)]


async def test_a_code_confirming_nothing_announces_nothing() -> None:
    announcements = Announcements(FactorChangedEvent)
    enrollment = _enrollment(TotpCredentialRepository(), announcements=announcements)
    _ = await enrollment.begin(a_user())

    _ = await enrollment.confirm(a_user(), "000000")

    assert announcements.events == []


async def test_removing_announces_the_app_removed() -> None:
    clock = MockClock(_NOW)
    announcements = Announcements(FactorChangedEvent)
    enrollment = _enrollment(TotpCredentialRepository(), clock, announcements=announcements)
    _ = await _confirmed_app(enrollment, clock)
    announcements.events.clear()

    _ = await enrollment.remove(a_user())

    assert announcements.factor_changes() == [("ada", "default", "totp", "removed", None)]


async def test_removing_an_app_never_enrolled_announces_nothing() -> None:
    announcements = Announcements(FactorChangedEvent)

    _ = await _enrollment(TotpCredentialRepository(), announcements=announcements).remove(
        a_user(),
    )

    assert announcements.events == []


async def test_the_app_begun_is_shown_again_while_young_enough() -> None:
    clock = MockClock(_NOW)
    enrollment = _enrollment(TotpCredentialRepository(), clock, issuer="Shop")
    state = await enrollment.begin(a_user())
    clock.sleep(599)

    shown = await enrollment.pending_state(a_user(), max_age=600)

    assert shown == state


async def test_the_app_begun_too_long_ago_is_shown_no_more() -> None:
    clock = MockClock(_NOW)
    enrollment = _enrollment(TotpCredentialRepository(), clock)
    _ = await enrollment.begin(a_user())
    clock.sleep(600)

    assert await enrollment.pending_state(a_user(), max_age=600) is None


async def test_with_no_app_begun_nothing_is_shown() -> None:
    enrollment = _enrollment(TotpCredentialRepository())

    assert await enrollment.pending_state(a_user(), max_age=600) is None


@final
class _NamedUser:
    """A user whose identifier is opaque, naming the account its app shows."""

    def __init__(self, account_name: str) -> None:
        self._account_name = account_name

    def get_roles(self) -> Sequence[str]:
        return ("ROLE_USER",)

    def get_user_identifier(self) -> str:
        return "ada"

    def get_totp_account_name(self) -> str:
        return self._account_name


def _label_of(uri: str) -> str:
    return unquote(urlsplit(uri).path)


async def test_the_uri_labels_the_account_with_the_name_the_user_gives() -> None:
    state = await _enrollment(TotpCredentialRepository(), issuer="Shop").begin(
        _NamedUser("ada@example.com"),
    )

    assert _label_of(state.provisioning_uri) == "/Shop:ada@example.com"


async def test_an_enrolment_labelled_by_name_is_kept_under_the_identifier() -> None:
    repository = TotpCredentialRepository()

    _ = await _enrollment(repository).begin(_NamedUser("ada@example.com"))

    credential = await repository.find_pending("default", "ada")
    assert credential is not None
    assert credential.get_user_identifier() == "ada"
    assert await repository.find_pending("default", "ada@example.com") is None


async def test_the_app_begun_is_shown_again_under_the_name_the_user_gives() -> None:
    enrollment = _enrollment(TotpCredentialRepository(), issuer="Shop")
    user = _NamedUser("ada@example.com")
    state = await enrollment.begin(user)

    shown = await enrollment.pending_state(user, max_age=600)

    assert shown == state
    assert _label_of(state.provisioning_uri) == "/Shop:ada@example.com"


@pytest.mark.parametrize("account_name", ["", "   "])
async def test_a_blank_account_name_falls_back_to_the_identifier(account_name: str) -> None:
    state = await _enrollment(TotpCredentialRepository(), issuer="Shop").begin(
        _NamedUser(account_name),
    )

    assert _label_of(state.provisioning_uri) == "/Shop:ada"


async def test_the_account_name_is_trimmed() -> None:
    state = await _enrollment(TotpCredentialRepository(), issuer="Shop").begin(
        _NamedUser("  ada@example.com "),
    )

    assert _label_of(state.provisioning_uri) == "/Shop:ada@example.com"
