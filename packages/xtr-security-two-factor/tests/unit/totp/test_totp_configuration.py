"""The shape of an authenticator app's codes, and the secret they are computed from."""

from __future__ import annotations

import pytest

from tests.support.totp import SECRET
from xtr_security_two_factor.exception import InvalidArgumentError
from xtr_security_two_factor.totp.totp_configuration import TotpConfiguration


def test_the_shape_every_app_reads_is_the_default() -> None:
    configuration = TotpConfiguration(SECRET)

    assert (configuration.algorithm, configuration.digits, configuration.period) == (
        "sha1",
        6,
        30,
    )


def test_the_secret_is_kept_out_of_the_text_form() -> None:
    assert "1234" not in repr(TotpConfiguration(SECRET))


@pytest.mark.parametrize("algorithm", ["sha1", "sha256", "sha512"])
def test_every_hash_rfc_6238_names_is_accepted(algorithm: str) -> None:
    assert TotpConfiguration(SECRET, algorithm).algorithm == algorithm


def test_another_hash_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="'md5'"):
        _ = TotpConfiguration(SECRET, "md5")


@pytest.mark.parametrize("digits", [5, 9])
def test_digits_out_of_range_are_refused(digits: int) -> None:
    with pytest.raises(InvalidArgumentError, match="6 to 8 digits"):
        _ = TotpConfiguration(SECRET, digits=digits)


def test_a_period_of_no_time_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="at least a second"):
        _ = TotpConfiguration(SECRET, period=0)


def test_a_secret_shorter_than_128_bits_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="16 bytes"):
        _ = TotpConfiguration(b"0123456789")
