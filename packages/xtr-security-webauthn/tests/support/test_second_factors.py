"""The second factors a served test gives a user."""

from __future__ import annotations

import datetime

import pytest
from xtr_clock import MockClock
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_configuration import TotpConfiguration

from tests.support.second_factors import (
    ADDRESS,
    code_now,
    holding_an_address,
    holding_an_app,
)

pytestmark = pytest.mark.anyio


async def test_the_app_held_is_confirmed_and_its_secret_kept_encrypted() -> None:
    apps, secret = await holding_an_app()

    held = await apps.find("default", "ada")

    assert held is not None
    assert held.is_confirmed()
    assert held.get_secret().encode() != secret


async def test_the_code_shown_now_is_one_the_step_accepts_now() -> None:
    _, secret = await holding_an_app()
    authenticator = TotpAuthenticator(clock=MockClock(datetime.datetime.now(datetime.UTC)))

    step = authenticator.check_code(TotpConfiguration(secret, "sha1", 6, 30), code_now(secret))

    assert step is not None


async def test_the_address_held_is_confirmed_in_the_realm() -> None:
    addresses = await holding_an_address(realm="staff")

    held = await addresses.find("staff", "ada")

    assert held is not None
    assert (held.get_recipient(), held.is_confirmed()) == (ADDRESS, True)
