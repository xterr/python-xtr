"""The second step's provider of codes from an authenticator app."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Final

import pytest
from xtr_clock import MockClock
from xtr_security_core.exception import AuthenticationError, AuthenticationServiceError

from tests.support.encryption import KEY, OTHER_KEY, sealed
from tests.support.models import a_totp_credential
from tests.support.sign_in import a_context, a_user
from tests.support.totp import SECRET, code_at
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.exception import ReusedTwoFactorCodeError
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_authenticator_two_factor_provider import (
    TotpAuthenticatorTwoFactorProvider,
)

pytestmark = pytest.mark.anyio

#: Where the clock of these tests stands.
_NOW: Final = datetime(2026, 12, 8, 9, 30, tzinfo=UTC)

#: The time step :data:`_NOW` falls in.
_STEP: Final = int(_NOW.timestamp()) // 30


async def _enrolled(
    realm: str = "default",
    *,
    confirmed: bool = True,
    key: str = KEY,
) -> TotpCredentialRepository:
    """Return a repository holding ada's enrolment of :data:`SECRET` in ``realm``."""
    repository = TotpCredentialRepository()
    credential = a_totp_credential(
        realm=realm,
        secret=sealed(SECRET, key=key),
    )
    if confirmed:
        _ = credential.confirm(_NOW)
    await repository.save(credential)
    return repository


def _provider(
    repository: TotpCredentialRepository,
    clock: MockClock | None = None,
) -> TotpAuthenticatorTwoFactorProvider:
    frozen = clock if clock is not None else MockClock(_NOW)
    return TotpAuthenticatorTwoFactorProvider(
        repository,
        AesGcmSecretEncrypter([KEY]),
        TotpAuthenticator(clock=frozen),
        frozen,
    )


def test_it_is_a_provider() -> None:
    assert isinstance(_provider(TotpCredentialRepository()), TwoFactorProviderInterface)


def test_it_is_registered_as_totp() -> None:
    assert TotpAuthenticatorTwoFactorProvider.ALIAS == "totp"


def test_its_proof_is_a_one_time_password() -> None:
    assert _provider(TotpCredentialRepository()).get_authentication_method() == "otp"


def test_it_needs_no_preparation() -> None:
    assert not _provider(TotpCredentialRepository()).needs_preparation()


async def test_preparing_it_sends_nothing() -> None:
    repository = await _enrolled()

    await _provider(repository).prepare_authentication(a_user(), "default")

    credential = await repository.find("default", "ada")
    assert credential is not None
    assert credential.get_last_used_time_step() is None


async def test_a_user_with_a_confirmed_enrolment_is_asked_for_a_code() -> None:
    assert await _provider(await _enrolled()).begin_authentication(a_context())


async def test_a_user_whose_enrolment_is_unconfirmed_is_not() -> None:
    repository = await _enrolled(confirmed=False)

    assert not await _provider(repository).begin_authentication(a_context())


async def test_a_user_with_no_enrolment_is_not() -> None:
    assert not await _provider(TotpCredentialRepository()).begin_authentication(a_context())


async def test_an_enrolment_of_another_realm_is_not_the_firewalls() -> None:
    repository = await _enrolled("staff")

    assert not await _provider(repository).begin_authentication(a_context())
    assert await _provider(repository).begin_authentication(a_context(realm="staff"))


async def test_the_apps_current_code_proves_it() -> None:
    provider = _provider(await _enrolled())

    assert await provider.validate_authentication_code(a_user(), code_at(_NOW), "default")


async def test_a_wrong_code_proves_nothing() -> None:
    provider = _provider(await _enrolled())

    assert not await provider.validate_authentication_code(a_user(), "000000", "default")


async def test_a_right_code_spends_its_time_step() -> None:
    repository = await _enrolled()

    _ = await _provider(repository).validate_authentication_code(a_user(), code_at(_NOW), "default")

    credential = await repository.find("default", "ada")
    assert credential is not None
    assert credential.get_last_used_time_step() == _STEP
    assert credential.get_last_used_at() == _NOW


async def test_a_code_accepted_once_is_refused_as_reused() -> None:
    provider = _provider(await _enrolled())
    code = code_at(_NOW)
    _ = await provider.validate_authentication_code(a_user(), code, "default")

    with pytest.raises(ReusedTwoFactorCodeError):
        _ = await provider.validate_authentication_code(a_user(), code, "default")


async def test_a_code_older_than_the_last_accepted_is_refused_as_reused() -> None:
    clock = MockClock(_NOW)
    provider = _provider(await _enrolled(), clock)
    older = code_at(_NOW)
    clock.sleep(30)
    _ = await provider.validate_authentication_code(
        a_user(),
        code_at(datetime.fromtimestamp((_STEP + 1) * 30, tz=UTC)),
        "default",
    )

    with pytest.raises(ReusedTwoFactorCodeError):
        _ = await provider.validate_authentication_code(a_user(), older, "default")


async def test_of_two_sign_ins_submitting_one_code_at_once_one_is_let_in() -> None:
    provider = _provider(await _enrolled())
    code = code_at(_NOW)

    outcomes = await asyncio.gather(
        provider.validate_authentication_code(a_user(), code, "default"),
        provider.validate_authentication_code(a_user(), code, "default"),
        return_exceptions=True,
    )

    assert sorted(type(outcome).__name__ for outcome in outcomes) == [
        "ReusedTwoFactorCodeError",
        "bool",
    ]


async def test_a_reused_code_fails_as_an_authentication_error() -> None:
    assert issubclass(ReusedTwoFactorCodeError, AuthenticationError)


async def test_a_code_is_checked_against_the_enrolment_of_the_realm_named() -> None:
    provider = _provider(await _enrolled("staff"))

    assert not await provider.validate_authentication_code(a_user(), code_at(_NOW), "default")
    assert await provider.validate_authentication_code(a_user(), code_at(_NOW), "staff")


async def test_an_unconfirmed_enrolment_proves_nothing() -> None:
    provider = _provider(await _enrolled(confirmed=False))

    assert not await provider.validate_authentication_code(a_user(), code_at(_NOW), "default")


async def test_a_secret_that_does_not_decrypt_fails_the_sign_in_as_a_service_error() -> None:
    provider = _provider(await _enrolled(key=OTHER_KEY))

    with pytest.raises(AuthenticationServiceError, match="cannot be read"):
        _ = await provider.validate_authentication_code(a_user(), code_at(_NOW), "default")


async def test_a_stored_shape_no_app_computes_fails_the_sign_in_as_a_service_error() -> None:
    repository = TotpCredentialRepository()
    credential = a_totp_credential(secret=sealed(b"short"))
    await repository.save(credential.confirm(_NOW))

    with pytest.raises(AuthenticationServiceError):
        _ = await _provider(repository).validate_authentication_code(
            a_user(),
            code_at(_NOW),
            "default",
        )


async def test_a_secret_copied_from_another_enrolment_fails_the_sign_in_as_a_service_error() -> (
    None
):
    # Whoever can write the store, but holds no key, copies the secret of an
    # app they hold into another user's enrolment: it reads back for none.
    repository = TotpCredentialRepository()
    credential = a_totp_credential("totp-1", secret=sealed(SECRET, "totp-2"))
    await repository.save(credential.confirm(_NOW))

    with pytest.raises(AuthenticationServiceError, match="cannot be read"):
        _ = await _provider(repository).validate_authentication_code(
            a_user(),
            code_at(_NOW),
            "default",
        )
