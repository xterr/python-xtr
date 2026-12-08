"""Settling the methods a proof of the second factor is recorded under."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_dependency_injection import Kernel, unit_of_work
from xtr_mailer.bundle import MailerBundle

from tests.fixtures.email_settings.environments import (
    EMAIL_ENV,
    LEAVING_OUT_OTP_ENV,
    SECRET_VARIABLE,
)
from tests.fixtures.tagged_services.bundles import MethodNamingProviderBundle
from tests.support.emails import SECRET
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.bundle._second_factor_methods import SECOND_FACTOR_METHODS
from xtr_security_two_factor.controller._enrollment_guard import EnrollmentGuard
from xtr_security_two_factor.exception import InvalidConfigurationError

pytestmark = pytest.mark.anyio

_EMAIL_FIXTURE: Final = "tests.fixtures.email_settings"


def _sending_codes_by_email(env: str) -> Kernel:
    return Kernel(
        _EMAIL_FIXTURE,
        env=env,
        debug=True,
        bundles={TwoFactorBundle: {"all": True}, MailerBundle: {"all": True}},
        environ={SECRET_VARIABLE: SECRET},
    )


def _with_a_provider_naming_its_method() -> Kernel:
    return Kernel(
        "tests.fixtures.tagged_services",
        env="test",
        bundles={TwoFactorBundle: {"all": True}, MethodNamingProviderBundle: {"all": True}},
        resources=(),
    )


async def _methods_of(kernel: Kernel) -> frozenset[str]:
    async with await kernel.boot() as booted, unit_of_work(booted.container) as scoped:
        guard = await scoped.get(EnrollmentGuard)
    return guard.settings.second_factor_methods


def test_the_argument_is_named_for_the_setting() -> None:
    assert SECOND_FACTOR_METHODS == "second_factor_methods"


async def test_left_out_they_are_the_methods_the_shipped_providers_record() -> None:
    assert await _methods_of(_sending_codes_by_email(EMAIL_ENV)) == frozenset({"otp"})


async def test_left_out_they_take_the_method_a_providers_tag_names() -> None:
    assert await _methods_of(_with_a_provider_naming_its_method()) == frozenset({"sms"})


async def test_with_no_provider_naming_one_they_are_a_one_time_password() -> None:
    kernel = Kernel(
        _EMAIL_FIXTURE,
        env="test",
        debug=True,
        bundles={TwoFactorBundle: {"all": True}},
    )

    assert await _methods_of(kernel) == frozenset({"otp"})


def test_named_leaving_out_a_registered_providers_method_is_refused_naming_both() -> None:
    with pytest.raises(InvalidConfigurationError, match='"second_factor_methods"') as refused:
        _ = _sending_codes_by_email(LEAVING_OUT_OTP_ENV).build()

    assert '"otp"' in str(refused.value)
    assert 'provider "email"' in str(refused.value)
