"""Building the services that send and check the codes sent by email."""

from __future__ import annotations

import pytest
from xtr_logging_contracts import LoggerInterface

from xtr_security_two_factor.bundle import EmailConfig, TwoFactorConfig
from xtr_security_two_factor.bundle._email_service_wiring import (
    code_generator,
    email_code_resender,
    email_enrollment,
    email_provider,
    factor_change_notice_listener,
)
from xtr_security_two_factor.email.code_generator import CodeGenerator
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
from xtr_security_two_factor.email.email_enrollment import EmailEnrollment
from xtr_security_two_factor.email.email_two_factor_provider import EmailTwoFactorProvider
from xtr_security_two_factor.event_listener.factor_change_notice_listener import (
    FactorChangeNoticeListener,
)

_CONFIG = TwoFactorConfig(email=EmailConfig(enabled=True))


@pytest.mark.parametrize(
    ("factory", "built"),
    [
        (code_generator(_CONFIG, logging_active=False), CodeGenerator),
        (email_provider(_CONFIG), EmailTwoFactorProvider),
        (email_code_resender(), EmailCodeResender),
        (email_enrollment(_CONFIG), EmailEnrollment),
        (factor_change_notice_listener(logging_active=False), FactorChangeNoticeListener),
    ],
)
def test_each_factory_names_what_it_builds(factory: object, built: type) -> None:
    assert getattr(factory, "__annotations__", {})["return"] is built


@pytest.mark.parametrize("logging_active", [True, False])
def test_a_logger_is_asked_for_only_with_the_logging_bundle_active(logging_active: bool) -> None:
    factory = code_generator(_CONFIG, logging_active=logging_active)

    assert (factory.__annotations__.get("logger") is LoggerInterface) is logging_active
