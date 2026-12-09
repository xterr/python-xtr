"""The guard telling from the second step whether a finished sign-in may change its factors."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_security_http.authentication import FactorChangeGuardInterface, FactorChangeStanding

from tests.support.enrollments import Enrolling
from tests.support.models import EARLIER, a_totp_credential, an_email_credential
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.enrollment import TwoFactorChangeGuard

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface

pytestmark = pytest.mark.anyio

#: How long a sign-in stays recent: the trust resolver's default window.
_RECENT_WINDOW = 2 * 3600


async def _standing(
    enrolling: Enrolling,
    token: TokenInterface,
    *,
    firewall_name: str = "main",
    realm: str = "default",
) -> FactorChangeStanding:
    user = token.get_user()
    assert user is not None
    return await enrolling.change_guard().standing(token, user, firewall_name, realm)


def test_it_honours_the_contract_every_package_asks() -> None:
    assert isinstance(Enrolling().change_guard(), FactorChangeGuardInterface)


async def test_a_password_alone_is_recent_while_no_factor_is_held() -> None:
    enrolling = Enrolling()

    assert await _standing(enrolling, enrolling.signed_in()) is FactorChangeStanding.RECENT


@pytest.mark.parametrize("held", ["app", "address"])
async def test_a_password_alone_cannot_change_a_factor_held_in_the_realm(held: str) -> None:
    enrolling = Enrolling()
    if held == "app":
        await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    else:
        await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))

    standing = await _standing(enrolling, enrolling.signed_in())

    assert standing is FactorChangeStanding.SECOND_FACTOR_REQUIRED


async def test_a_factor_held_in_another_realm_asks_for_no_second_factor() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(realm="staff", confirmed_at=EARLIER))

    assert await _standing(enrolling, enrolling.signed_in()) is FactorChangeStanding.RECENT


async def test_a_firewall_without_the_step_cannot_change_a_factor_held_in_the_realm() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))

    standing = await _standing(enrolling, enrolling.signed_in(), firewall_name="passkeys_only")

    assert standing is FactorChangeStanding.SECOND_FACTOR_REQUIRED


async def test_a_second_factor_proven_with_the_password_is_recent() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    now = int(enrolling.clock.now().timestamp())

    standing = await _standing(enrolling, enrolling.signed_in({"pwd": now, "otp": now}))

    assert standing is FactorChangeStanding.RECENT


async def test_a_first_factor_stating_mfa_may_change_a_factor_held() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    now = int(enrolling.clock.now().timestamp())

    standing = await _standing(enrolling, enrolling.signed_in({"pop": now, "mfa": now}))

    assert standing is FactorChangeStanding.RECENT


async def test_a_non_passkey_proof_stating_mfa_may_change_a_factor_held() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    now = int(enrolling.clock.now().timestamp())

    standing = await _standing(enrolling, enrolling.signed_in({"pwd": now, "mfa": now}))

    assert standing is FactorChangeStanding.RECENT


async def test_a_key_proven_without_its_holder_cannot_change_a_factor_held() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    now = int(enrolling.clock.now().timestamp())

    standing = await _standing(enrolling, enrolling.signed_in({"pop": now, "user": now}))

    assert standing is FactorChangeStanding.SECOND_FACTOR_REQUIRED


async def test_a_browser_trusted_to_skip_the_step_signs_in_again() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))

    standing = await _standing(enrolling, enrolling.signed_in(trusted=True))

    assert standing is FactorChangeStanding.REAUTHENTICATION_REQUIRED


async def test_a_sign_in_past_its_window_signs_in_again() -> None:
    enrolling = Enrolling()
    now = int(enrolling.clock.now().timestamp())
    token = enrolling.signed_in({"pwd": now, "otp": now})
    enrolling.clock.sleep(_RECENT_WINDOW + 1)

    assert await _standing(enrolling, token) is FactorChangeStanding.REAUTHENTICATION_REQUIRED


async def test_a_sign_in_proving_its_second_factor_never_reads_what_the_user_enrolled() -> None:
    enrolling = Enrolling()
    now = int(enrolling.clock.now().timestamp())
    token = enrolling.signed_in({"pwd": now, "otp": now})
    factors = OneServiceLocator(enrolling.factors())
    user = token.get_user()
    assert user is not None

    standing = await TwoFactorChangeGuard(
        enrolling.trust_resolver(),
        factors.as_locator(),
        second_factor_methods=("otp",),
    ).standing(token, user, "main", "default")

    assert (standing, factors.asked) == (FactorChangeStanding.RECENT, 0)
