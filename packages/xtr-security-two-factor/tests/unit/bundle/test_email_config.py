"""Codes sent by email as a second factor, described as inert data."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, cast, final

import pytest

from xtr_security_two_factor.bundle.email_config import EmailConfig
from xtr_security_two_factor.bundle.email_send_limit_config import EmailSendLimitConfig
from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface
from xtr_security_two_factor.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from collections.abc import Callable


@final
class _OwnMailer:
    """Stands for an application's own mailer of the codes."""


def test_it_is_off_unless_switched_on() -> None:
    assert EmailConfig().enabled is False


def test_its_defaults_are_the_announced_ones() -> None:
    config = EmailConfig()

    assert (config.digits, config.lifetime, config.max_attempts, config.resend_interval) == (
        6,
        600,
        5,
        60,
    )
    assert config.send_limit == EmailSendLimitConfig(5)
    assert config.recipient_send_limit == EmailSendLimitConfig(3)
    assert config.notify_factor_changes is True
    assert (config.secret, config.sender, config.html_template, config.mailer) == (
        None,
        None,
        None,
        None,
    )
    # Escaped, as a configuration string is: the kernel reads it as "%code%".
    assert "%%code%%" in config.text_template
    assert "%%minutes%%" in config.text_template


def test_the_secret_is_left_out_of_its_text_form() -> None:
    assert "secret-of-the-test" not in repr(EmailConfig(secret="secret-of-the-test"))


def test_a_list_of_secrets_reads_as_the_tuple_it_stands_for() -> None:
    secrets = cast("tuple[str, ...]", cast("object", ["first", "second"]))

    assert EmailConfig(secret=secrets).secret == ("first", "second")


@pytest.mark.parametrize("digits", [5, 9])
def test_a_code_of_another_length_than_six_to_eight_digits_is_refused(digits: int) -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"email.digits"')):
        _ = EmailConfig(digits=digits)


@pytest.mark.parametrize(
    ("setting", "value"),
    [("lifetime", 0), ("max_attempts", 0), ("resend_interval", 0), ("resend_interval", -1)],
)
def test_a_count_out_of_range_is_refused_naming_it(setting: str, value: int) -> None:
    # Built as an application that is never type-checked would build it.
    build = cast("Callable[..., EmailConfig]", EmailConfig)

    with pytest.raises(InvalidConfigurationError, match=re.escape(f'"email.{setting}"')):
        _ = build(**{setting: value})


def test_a_resend_interval_of_zero_is_refused_saying_what_the_send_slot_does() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"at least 1.*one code at a time"):
        _ = EmailConfig(resend_interval=0)


def test_a_resend_interval_of_one_second_is_kept() -> None:
    assert EmailConfig(resend_interval=1).resend_interval == 1


def test_a_mailer_of_the_applications_own_is_kept() -> None:
    mailer = cast("type[AuthCodeMailerInterface]", _OwnMailer)

    assert EmailConfig(mailer=mailer).mailer is _OwnMailer


def test_a_mailer_named_by_something_else_than_a_class_is_refused() -> None:
    named = cast("type[AuthCodeMailerInterface]", "OwnMailer")

    with pytest.raises(InvalidConfigurationError, match=re.escape('"email.mailer"')):
        _ = EmailConfig(mailer=named)
