"""Registering the controllers of the enrolment routes, and the guard they share."""

from __future__ import annotations

from xtr_security_http.authentication import FactorChangeGuardInterface

from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.bundle import TwoFactorConfig
from xtr_security_two_factor.bundle._enrollment_wiring import register_enrollment
from xtr_security_two_factor.controller import (
    BackupCodeEnrollmentController,
    EmailEnrollmentController,
    EnrollmentStatusController,
    TotpEnrollmentController,
)
from xtr_security_two_factor.controller._enrollment_guard import EnrollmentGuard
from xtr_security_two_factor.controller._enrollment_page import EnrollmentPage
from xtr_security_two_factor.enrollment import TwoFactorChangeGuard
from xtr_security_two_factor.enrollment._enrolled_factors import EnrolledFactors


def _registered(config: TwoFactorConfig) -> RecordingConfigurator:
    services = RecordingConfigurator()
    register_enrollment(services.as_configurator(), config, translated=False)
    return services


def test_every_enrolment_controller_and_the_guard_are_built_per_request() -> None:
    services = _registered(TwoFactorConfig())

    for registered in (
        EnrollmentGuard,
        EnrollmentPage,
        EnrollmentStatusController,
        TotpEnrollmentController,
        BackupCodeEnrollmentController,
        EmailEnrollmentController,
    ):
        assert services.registered(registered, None).lifetime == "scoped"


def test_the_guard_waits_for_the_methods_a_second_factor_is_proven_by() -> None:
    guard = _registered(TwoFactorConfig()).registered(EnrollmentGuard, None)

    assert guard.arguments == {"second_factor_methods": ()}


def test_the_guard_of_a_change_of_factors_is_registered_with_the_routes() -> None:
    services = _registered(TwoFactorConfig())

    assert services.aliases[(FactorChangeGuardInterface, None)] == (TwoFactorChangeGuard, None)
    assert services.registered(EnrolledFactors, None).lifetime == "singleton"


def test_the_enrolment_guard_asks_the_one_guard_the_family_asks() -> None:
    guard = _registered(TwoFactorConfig()).registered(EnrollmentGuard, None)

    assert guard.provider.__annotations__["factor_change_guard"] is FactorChangeGuardInterface
