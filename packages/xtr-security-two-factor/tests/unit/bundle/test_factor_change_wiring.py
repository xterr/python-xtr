"""Registering the step's guard of a change of factors, and the reader of what a user enrolled."""

from __future__ import annotations

from xtr_security_http.authentication import FactorChangeGuardInterface

from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.bundle import (
    EnrollmentConfig,
    InMemoryPersistenceConfig,
    TwoFactorConfig,
)
from xtr_security_two_factor.bundle._factor_change_wiring import register_factor_change_guard
from xtr_security_two_factor.enrollment import TwoFactorChangeGuard
from xtr_security_two_factor.enrollment._enrolled_factors import EnrolledFactors


def _registered(config: TwoFactorConfig) -> RecordingConfigurator:
    services = RecordingConfigurator()
    register_factor_change_guard(services.as_configurator(), config)
    return services


def test_the_guard_of_a_change_of_factors_is_the_one_the_family_asks() -> None:
    services = _registered(TwoFactorConfig())

    assert services.aliases[(FactorChangeGuardInterface, None)] == (TwoFactorChangeGuard, None)


def test_the_guard_waits_for_the_methods_a_second_factor_is_proven_by() -> None:
    guard = _registered(TwoFactorConfig()).registered(TwoFactorChangeGuard, None)

    assert guard.arguments == {"second_factor_methods": ()}


def test_what_a_user_enrolled_is_read_whether_or_not_the_routes_serve() -> None:
    off = _registered(TwoFactorConfig())
    on = _registered(
        TwoFactorConfig(
            persistence=InMemoryPersistenceConfig(),
            recency_requires_second_factor=True,
            enrollment=EnrollmentConfig(enabled=True),
        ),
    )

    assert off.registered(EnrolledFactors, None).lifetime == "singleton"
    assert on.registered(EnrolledFactors, None).lifetime == "singleton"
