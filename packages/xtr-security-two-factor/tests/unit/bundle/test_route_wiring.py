"""Registering the step's own routes, and the controllers answering them."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_dependency_injection import Kernel, unit_of_work
from xtr_mailer.bundle import MailerBundle
from xtr_security_http.authentication import FactorChangeGuardInterface
from xtr_translation.bundle import TranslationBundle

from tests.fixtures.email_settings.environments import (
    EMAIL_ENV,
    ENROLLMENT_ENV,
    SECRET_VARIABLE,
    TRANSLATED_ENV,
)
from tests.support.emails import SECRET
from tests.support.wiring import RecordingConfigurator, with_peers
from xtr_security_two_factor.bundle import TwoFactorBundle, TwoFactorConfig
from xtr_security_two_factor.bundle._route_wiring import register_routes
from xtr_security_two_factor.controller import (
    BackupCodeEnrollmentController,
    EmailCodeResendController,
    EmailEnrollmentController,
    EnrollmentStatusController,
    TotpEnrollmentController,
)
from xtr_security_two_factor.controller._enrollment_guard import EnrollmentGuard
from xtr_security_two_factor.controller._enrollment_page import EnrollmentPage
from xtr_security_two_factor.enrollment import TwoFactorChangeGuard
from xtr_security_two_factor.enrollment._enrolled_factors import EnrolledFactors

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.email_settings"


def _kernel(env: str) -> Kernel:
    return Kernel(
        _FIXTURE,
        env=env,
        debug=True,
        bundles={
            TwoFactorBundle: {"all": True},
            MailerBundle: {"all": True},
            TranslationBundle: {TRANSLATED_ENV: True},
        },
        environ={SECRET_VARIABLE: SECRET},
    )


def test_the_routes_are_loaded_whatever_the_configuration() -> None:
    services = RecordingConfigurator()

    register_routes(services.as_configurator(), TwoFactorConfig(), with_peers())

    assert services.loaded == ["xtr_security_two_factor.routing"]


def test_every_controller_is_registered_per_request() -> None:
    services = RecordingConfigurator()

    register_routes(services.as_configurator(), TwoFactorConfig(), with_peers())

    for controller in (
        EmailCodeResendController,
        EnrollmentStatusController,
        TotpEnrollmentController,
        BackupCodeEnrollmentController,
        EmailEnrollmentController,
        EnrollmentGuard,
        EnrollmentPage,
    ):
        assert services.registered(controller, None).lifetime == "scoped"


def test_what_a_user_enrolled_is_registered_whether_or_not_the_routes_serve() -> None:
    services = RecordingConfigurator()

    register_routes(services.as_configurator(), TwoFactorConfig(), with_peers())

    assert services.registered(EnrolledFactors, None).lifetime == "singleton"


@pytest.mark.parametrize("env", ["test", EMAIL_ENV])
async def test_the_resend_controller_is_built_whether_email_is_offered_or_not(env: str) -> None:
    async with await _kernel(env).boot() as booted, unit_of_work(booted.container) as scoped:
        controller = await scoped.get(EmailCodeResendController)

    assert repr(controller) == f"EmailCodeResendController(enabled={env == EMAIL_ENV})"


@pytest.mark.parametrize(
    "controller",
    [
        EnrollmentStatusController,
        TotpEnrollmentController,
        BackupCodeEnrollmentController,
        EmailEnrollmentController,
    ],
)
async def test_every_enrolment_controller_is_built_with_the_routes_off(
    controller: type[object],
) -> None:
    async with await _kernel("test").boot() as booted, unit_of_work(booted.container) as scoped:
        built = await scoped.get(controller)

    assert repr(built).endswith("(enabled=False)")


async def test_every_enrolment_controller_is_built_with_the_routes_on() -> None:
    async with await _kernel(ENROLLMENT_ENV).boot() as booted:
        async with unit_of_work(booted.container) as scoped:
            email = await scoped.get(EmailEnrollmentController)
            page = await scoped.get(EnrollmentPage)
        factors = await booted.container.get(EnrolledFactors)

    assert repr(email) == "EmailEnrollmentController(enabled=True)"
    assert repr(page) == "EnrollmentPage(enabled=True)"
    assert repr(factors) == "EnrolledFactors()"


async def test_with_the_translation_bundle_active_a_refusal_is_translated() -> None:
    async with (
        await _kernel(TRANSLATED_ENV).boot() as booted,
        unit_of_work(booted.container) as scoped,
    ):
        controller = await scoped.get(EmailCodeResendController)

    assert controller._translator is not None


async def test_by_default_the_enrolment_guard_asks_the_steps_own_guard() -> None:
    async with await _kernel(ENROLLMENT_ENV).boot() as booted:
        async with unit_of_work(booted.container) as scoped:
            guard = await scoped.get(EnrollmentGuard)
        shared = await booted.container.get(FactorChangeGuardInterface)

    assert isinstance(shared, TwoFactorChangeGuard)
    assert guard._factor_change_guard is shared
