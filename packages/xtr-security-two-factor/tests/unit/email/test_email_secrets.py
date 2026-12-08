"""The secrets the emailed codes are hashed with, as the setting names them."""

from __future__ import annotations

import re

import pytest

from tests.support.emails import OTHER_SECRET, SECRET
from xtr_security_two_factor.email._email_secrets import NO_OTHER_SECRETS, email_secrets_of
from xtr_security_two_factor.exception import InvalidConfigurationError


def test_one_secret_is_the_one_hashing() -> None:
    assert email_secrets_of(SECRET, NO_OTHER_SECRETS) == (SECRET,)


def test_several_are_kept_in_order_the_first_hashing() -> None:
    assert email_secrets_of((SECRET, OTHER_SECRET), NO_OTHER_SECRETS) == (SECRET, OTHER_SECRET)


@pytest.mark.parametrize("secret", [None, "", (), (SECRET, "")])
def test_no_secret_is_refused_naming_the_setting(secret: str | tuple[str, ...] | None) -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"email.secret"')):
        _ = email_secrets_of(secret, NO_OTHER_SECRETS)


def test_a_secret_shorter_than_32_bytes_is_refused_naming_its_position() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"position 1 .* holds 5 bytes"):
        _ = email_secrets_of((SECRET, "short"), NO_OTHER_SECRETS)


def test_a_secret_another_setting_holds_is_refused_naming_that_setting_never_the_secret() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        _ = email_secrets_of(SECRET, {"throttling.secret": (OTHER_SECRET, SECRET)})

    assert '"throttling.secret"' in str(refused.value)
    assert SECRET not in str(refused.value)


def test_secrets_of_other_settings_it_does_not_share_are_no_refusal() -> None:
    assert email_secrets_of(SECRET, {"encryption_keys": (OTHER_SECRET, "")}) == (SECRET,)
