"""Keeping an emailed code as a keyed hash, bound to what it was sent for."""

from __future__ import annotations

import hmac
import re
from hashlib import sha256

import pytest

from tests.support.emails import OTHER_SECRET, SECRET
from xtr_security_two_factor.email.email_code_hasher import EmailCodeHasher
from xtr_security_two_factor.exception import InvalidConfigurationError

#: What a code of these tests is bound to.
_FIELDS = {
    "purpose": "sign_in",
    "realm": "default",
    "user_identifier": "ada",
    "identifier": "emailed-1",
}


def test_a_code_is_kept_as_the_domain_separated_hmac_of_everything_it_is_bound_to() -> None:
    expected = hmac.new(
        SECRET.encode(),
        b"two_factor_email|v1|sign_in|default|ada|emailed-1|123456",
        sha256,
    ).hexdigest()

    assert EmailCodeHasher(SECRET).hash("123456", **_FIELDS) == expected


def test_the_code_it_was_made_of_is_told_from_its_hash() -> None:
    hasher = EmailCodeHasher(SECRET)

    assert hasher.verify(hasher.hash("123456", **_FIELDS), "123456", **_FIELDS) is True


def test_another_code_is_not() -> None:
    hasher = EmailCodeHasher(SECRET)

    assert hasher.verify(hasher.hash("123456", **_FIELDS), "123457", **_FIELDS) is False


@pytest.mark.parametrize("field", list(_FIELDS))
def test_a_hash_is_good_only_for_what_it_was_sent_for(field: str) -> None:
    hasher = EmailCodeHasher(SECRET)
    code_hash = hasher.hash("123456", **_FIELDS)

    assert hasher.verify(code_hash, "123456", **{**_FIELDS, field: "other"}) is False


def test_a_code_hashed_under_a_secret_replaced_since_is_still_told() -> None:
    before = EmailCodeHasher(SECRET).hash("123456", **_FIELDS)

    assert EmailCodeHasher((OTHER_SECRET, SECRET)).verify(before, "123456", **_FIELDS) is True


def test_the_first_secret_hashes() -> None:
    assert EmailCodeHasher((OTHER_SECRET, SECRET)).hash("123456", **_FIELDS) == (
        EmailCodeHasher(OTHER_SECRET).hash("123456", **_FIELDS)
    )


def test_it_is_built_without_a_secret_and_names_it_when_first_used() -> None:
    hasher = EmailCodeHasher(None)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"email.secret"')):
        _ = hasher.hash("123456", **_FIELDS)


def test_a_secret_another_setting_holds_is_refused_when_first_used() -> None:
    hasher = EmailCodeHasher(SECRET, other_secrets={"trusted_device.secret": (SECRET,)})

    with pytest.raises(InvalidConfigurationError, match=re.escape('"trusted_device.secret"')):
        _ = hasher.verify("hash", "123456", **_FIELDS)


def test_its_reading_names_no_secret() -> None:
    assert repr(EmailCodeHasher(SECRET)) == "EmailCodeHasher()"
