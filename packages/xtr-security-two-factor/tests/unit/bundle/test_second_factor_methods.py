"""Settling the methods a proof of the second factor is recorded under."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_dependency_injection import Kernel, unit_of_work
from xtr_mailer.bundle import MailerBundle
from xtr_security_http.authentication import FactorChangeGuardInterface

from tests.fixtures.email_settings.environments import (
    EMAIL_ENV,
    LEAVING_OUT_OTP_ENV,
    SECRET_VARIABLE,
)
from tests.fixtures.tagged_services.backup_codes import (
    BACKUP_CODES_ENV,
    BACKUP_CODES_LEAVING_OUT_OTP_ENV,
    BACKUP_CODES_NAMING_OTP_ENV,
)
from tests.fixtures.tagged_services.bundles import MethodNamingProviderBundle
from tests.support.emails import SECRET
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.bundle._second_factor_methods import SECOND_FACTOR_METHODS
from xtr_security_two_factor.controller._enrollment_guard import EnrollmentGuard
from xtr_security_two_factor.enrollment import TwoFactorChangeGuard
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


def _with_a_provider_naming_its_method(env: str = "test") -> Kernel:
    return Kernel(
        "tests.fixtures.tagged_services",
        env=env,
        debug=True,
        bundles={TwoFactorBundle: {"all": True}, MethodNamingProviderBundle: {"all": True}},
        resources=("tests.fixtures.tagged_services.backup_codes",),
    )


async def _methods_of(kernel: Kernel) -> frozenset[str]:
    async with await kernel.boot() as booted, unit_of_work(booted.container) as scoped:
        guard = await scoped.get(EnrollmentGuard)
    return guard.settings.second_factor_methods


def test_the_argument_is_named_for_the_setting() -> None:
    assert SECOND_FACTOR_METHODS == "second_factor_methods"


async def test_left_out_they_are_the_methods_the_shipped_providers_record() -> None:
    assert await _methods_of(_sending_codes_by_email(EMAIL_ENV)) == frozenset({"otp"})


async def test_the_guard_of_a_change_of_factors_weighs_the_same_methods() -> None:
    async with await _sending_codes_by_email(EMAIL_ENV).boot() as booted:
        guard = await booted.container.get(FactorChangeGuardInterface)

    assert isinstance(guard, TwoFactorChangeGuard)
    assert guard._second_factor_methods == frozenset({"otp"})


async def test_left_out_they_take_the_method_a_providers_tag_names() -> None:
    assert await _methods_of(_with_a_provider_naming_its_method()) == frozenset({"sms"})


async def test_with_no_provider_registered_no_method_proves_a_second_factor() -> None:
    kernel = Kernel(
        _EMAIL_FIXTURE,
        env="test",
        debug=True,
        bundles={TwoFactorBundle: {"all": True}},
    )

    assert await _methods_of(kernel) == frozenset()


def test_named_leaving_out_a_registered_providers_method_is_refused_naming_both() -> None:
    with pytest.raises(InvalidConfigurationError, match='"second_factor_methods"') as refused:
        _ = _sending_codes_by_email(LEAVING_OUT_OTP_ENV).build()

    assert '"otp"' in str(refused.value)
    assert 'provider "email"' in str(refused.value)


async def test_left_out_with_backup_codes_on_they_hold_the_method_a_backup_code_records() -> None:
    methods = await _methods_of(_with_a_provider_naming_its_method(BACKUP_CODES_ENV))

    assert methods == frozenset({"otp", "sms"})


def test_named_leaving_out_the_method_a_backup_code_records_is_refused_naming_backup_codes() -> (
    None
):
    kernel = _with_a_provider_naming_its_method(BACKUP_CODES_LEAVING_OUT_OTP_ENV)

    with pytest.raises(InvalidConfigurationError, match='"second_factor_methods"') as refused:
        _ = kernel.build()

    assert '"otp"' in str(refused.value)
    assert "backup code" in str(refused.value)


async def test_named_holding_the_method_a_backup_code_records_they_are_kept() -> None:
    methods = await _methods_of(_with_a_provider_naming_its_method(BACKUP_CODES_NAMING_OTP_ENV))

    assert methods == frozenset({"otp", "sms"})
