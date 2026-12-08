"""Checking an authenticator app's code against the current time step and its neighbours.

The codes of RFC 4226 Appendix D (HOTP, one counter after another) and of RFC
6238 Appendix B (TOTP, SHA-1, SHA-256 and SHA-512 on the RFC's 20-, 32- and
64-byte seeds) are checked at the instants they belong to.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

import pytest
from xtr_clock import MockClock

from tests.support.totp import SECRET, code_at
from xtr_security_two_factor.exception import InvalidArgumentError
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_configuration import TotpConfiguration

#: RFC 4226 Appendix D: the code of each counter, on the 20-byte seed.
_RFC_4226: Final = (
    "755224",
    "287082",
    "359152",
    "969429",
    "338314",
    "254676",
    "287922",
    "162583",
    "399871",
    "520489",
)

#: RFC 6238 Appendix B: the seed of each hash.
_SEEDS: Final = {
    "sha1": b"12345678901234567890",
    "sha256": b"12345678901234567890123456789012",
    "sha512": b"1234567890123456789012345678901234567890123456789012345678901234",
}

#: RFC 6238 Appendix B: the instant, the hash and the eight-digit code it shows.
_RFC_6238: Final = (
    (59, "sha1", "94287082"),
    (59, "sha256", "46119246"),
    (59, "sha512", "90693936"),
    (1111111109, "sha1", "07081804"),
    (1111111109, "sha256", "68084774"),
    (1111111109, "sha512", "25091201"),
    (1111111111, "sha1", "14050471"),
    (1111111111, "sha256", "67062674"),
    (1111111111, "sha512", "99943326"),
    (1234567890, "sha1", "89005924"),
    (1234567890, "sha256", "91819424"),
    (1234567890, "sha512", "93441116"),
    (2000000000, "sha1", "69279037"),
    (2000000000, "sha256", "90698825"),
    (2000000000, "sha512", "38618901"),
    (20000000000, "sha1", "65353130"),
    (20000000000, "sha256", "77737706"),
    (20000000000, "sha512", "47863826"),
)

#: Where the clock of the window tests stands: the start of a time step.
_NOW: Final = datetime(2026, 12, 8, 9, 30, tzinfo=UTC)

#: The time step :data:`_NOW` falls in.
_STEP: Final = int(_NOW.timestamp()) // 30


def _at(seconds: float) -> MockClock:
    """Return a clock frozen ``seconds`` after the epoch."""
    return MockClock(datetime.fromtimestamp(seconds, tz=UTC))


@pytest.mark.parametrize(("counter", "code"), list(enumerate(_RFC_4226)))
def test_the_rfc_4226_codes_are_right_for_their_counter(counter: int, code: str) -> None:
    authenticator = TotpAuthenticator(leeway_steps=0, clock=_at(counter * 30))

    assert authenticator.check_code(TotpConfiguration(_SEEDS["sha1"]), code) == counter


@pytest.mark.parametrize(("instant", "algorithm", "code"), _RFC_6238)
def test_the_rfc_6238_codes_are_right_at_their_instant(
    instant: int,
    algorithm: str,
    code: str,
) -> None:
    configuration = TotpConfiguration(_SEEDS[algorithm], algorithm, digits=8)
    authenticator = TotpAuthenticator(leeway_steps=0, clock=_at(instant))

    assert authenticator.check_code(configuration, code) == instant // 30


def test_a_wrong_code_belongs_to_no_step() -> None:
    authenticator = TotpAuthenticator(clock=MockClock(_NOW))

    assert authenticator.check_code(TotpConfiguration(SECRET), "000000") is None


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_a_code_of_a_step_within_the_leeway_is_right(offset: int) -> None:
    authenticator = TotpAuthenticator(clock=MockClock(_NOW))
    code = code_at(datetime.fromtimestamp((_STEP + offset) * 30, tz=UTC))

    assert authenticator.check_code(TotpConfiguration(SECRET), code) == _STEP + offset


@pytest.mark.parametrize("offset", [-2, 2])
def test_a_code_of_a_step_beyond_the_leeway_is_wrong(offset: int) -> None:
    authenticator = TotpAuthenticator(clock=MockClock(_NOW))
    code = code_at(datetime.fromtimestamp((_STEP + offset) * 30, tz=UTC))

    assert authenticator.check_code(TotpConfiguration(SECRET), code) is None


def test_a_wider_leeway_reaches_further_steps() -> None:
    authenticator = TotpAuthenticator(leeway_steps=2, clock=MockClock(_NOW))
    code = code_at(datetime.fromtimestamp((_STEP - 2) * 30, tz=UTC))

    assert authenticator.check_code(TotpConfiguration(SECRET), code) == _STEP - 2


def test_with_no_leeway_only_the_current_step_is_right() -> None:
    authenticator = TotpAuthenticator(leeway_steps=0, clock=MockClock(_NOW))
    previous = code_at(datetime.fromtimestamp((_STEP - 1) * 30, tz=UTC))

    assert authenticator.check_code(TotpConfiguration(SECRET), previous) is None


def test_a_code_keeps_working_until_its_step_and_the_leeway_pass() -> None:
    clock = MockClock(_NOW)
    authenticator = TotpAuthenticator(clock=clock)
    code = code_at(_NOW)

    clock.sleep(59)
    still = authenticator.check_code(TotpConfiguration(SECRET), code)
    clock.sleep(1)
    gone = authenticator.check_code(TotpConfiguration(SECRET), code)

    assert (still, gone) == (_STEP, None)


def test_the_step_of_the_last_code_accepted_and_every_earlier_one_are_left_out() -> None:
    authenticator = TotpAuthenticator(clock=MockClock(_NOW))
    configuration = TotpConfiguration(SECRET)

    replayed = authenticator.check_code(configuration, code_at(_NOW), _STEP)
    older = authenticator.check_code(
        configuration,
        code_at(datetime.fromtimestamp((_STEP - 1) * 30, tz=UTC)),
        _STEP,
    )

    assert (replayed, older) == (None, None)


def test_a_later_step_than_the_last_code_accepted_is_right() -> None:
    authenticator = TotpAuthenticator(clock=MockClock(_NOW))
    code = code_at(datetime.fromtimestamp((_STEP + 1) * 30, tz=UTC))

    assert authenticator.check_code(TotpConfiguration(SECRET), code, _STEP) == _STEP + 1


def test_spaces_inside_a_code_are_ignored() -> None:
    authenticator = TotpAuthenticator(clock=MockClock(_NOW))
    code = code_at(_NOW)

    assert authenticator.check_code(TotpConfiguration(SECRET), f" {code[:3]} {code[3:]} ") == _STEP


@pytest.mark.parametrize("code", ["", "12345", "1234567", "12345a", "١٢٣٤٥٦"])
def test_text_that_is_no_code_of_the_shape_is_wrong(code: str) -> None:
    authenticator = TotpAuthenticator(clock=MockClock(_NOW))

    assert authenticator.check_code(TotpConfiguration(SECRET), code) is None


def test_a_code_of_another_shape_is_checked_in_that_shape() -> None:
    configuration = TotpConfiguration(SECRET, "sha256", digits=7, period=60)
    authenticator = TotpAuthenticator(clock=MockClock(_NOW))
    code = code_at(_NOW, digits=7, algorithm="sha256", period=60)

    assert authenticator.check_code(configuration, code) == int(_NOW.timestamp()) // 60


def test_a_step_before_the_epoch_is_never_weighed() -> None:
    authenticator = TotpAuthenticator(clock=_at(0))

    assert authenticator.check_code(TotpConfiguration(SECRET), _RFC_4226[0]) == 0


def test_a_new_secret_is_160_random_bits() -> None:
    authenticator = TotpAuthenticator()

    first, second = authenticator.generate_secret(), authenticator.generate_secret()

    assert (len(first), len(second)) == (20, 20)
    assert first != second


def test_a_negative_leeway_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="zero or more"):
        _ = TotpAuthenticator(leeway_steps=-1)


def test_its_text_form_names_the_leeway() -> None:
    assert repr(TotpAuthenticator(leeway_steps=2)) == "TotpAuthenticator(leeway_steps=2)"


def test_without_a_clock_it_reads_the_systems() -> None:
    code = code_at(datetime.now(tz=UTC))

    assert TotpAuthenticator().check_code(TotpConfiguration(SECRET), code) is not None
