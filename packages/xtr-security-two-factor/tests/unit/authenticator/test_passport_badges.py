"""The badges a submission of the code form carries besides its code."""

from __future__ import annotations

import pytest
from xtr_security_http.authenticator.passport.badge.csrf_token_badge import CsrfTokenBadge
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge

from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import a_submission
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authenticator._passport_badges import PassportBadges
from xtr_security_two_factor.authenticator.passport.badge.trusted_device_badge import (
    TrustedDeviceBadge,
)

pytestmark = pytest.mark.anyio


def _badges(
    *,
    trusted_devices: bool = False,
    remember_me_sets_trusted: bool = False,
    csrf_token_id: str | None = None,
) -> PassportBadges:
    return PassportBadges(
        post_only=True,
        trusted_devices=trusted_devices,
        trusted_parameter_name="_trusted",
        remember_me_sets_trusted=remember_me_sets_trusted,
        csrf_parameter="_csrf_token",
        csrf_token_id=csrf_token_id,
    )


def _pending(*, remembered: bool = False) -> TwoFactorToken:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    if remembered:
        pending.set_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME, value=True)
    return pending


async def test_a_plain_submission_carries_no_badge_beside_its_code() -> None:
    assert await _badges().of(a_submission(fields={}), _pending()) == []


async def test_a_remember_me_held_back_is_asked_for_again() -> None:
    [badge] = await _badges().of(a_submission(fields={}), _pending(remembered=True))

    assert isinstance(badge, RememberMeBadge)
    assert badge.is_enabled()


async def test_a_form_asking_to_trust_the_browser_carries_its_badge_where_users_may() -> None:
    request = a_submission(fields={"_trusted": "1"})

    trusting = await _badges(trusted_devices=True).of(request, _pending())
    not_offered = await _badges().of(request, _pending())

    assert [type(badge) for badge in trusting] == [TrustedDeviceBadge]
    assert not_offered == []


async def test_asking_to_be_remembered_trusts_the_browser_where_the_step_says_so() -> None:
    badges = await _badges(trusted_devices=True, remember_me_sets_trusted=True).of(
        a_submission(fields={}),
        _pending(remembered=True),
    )

    assert TrustedDeviceBadge in {type(badge) for badge in badges}


async def test_the_forgery_token_is_carried_only_when_the_form_has_one() -> None:
    request = a_submission(fields={"_csrf_token": "token"})

    [badge] = await _badges(csrf_token_id="two_factor").of(request, _pending())

    assert isinstance(badge, CsrfTokenBadge)
    assert (badge.get_csrf_token_id(), badge.get_csrf_token()) == ("two_factor", "token")
