"""Registering the step's own routes, and the controllers answering them."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_dependency_injection import Kernel, unit_of_work
from xtr_mailer.bundle import MailerBundle
from xtr_translation.bundle import TranslationBundle

from tests.fixtures.email_settings.environments import EMAIL_ENV, SECRET_VARIABLE, TRANSLATED_ENV
from tests.support.emails import SECRET
from tests.support.wiring import RecordingConfigurator, with_peers
from xtr_security_two_factor.bundle import TwoFactorBundle, TwoFactorConfig
from xtr_security_two_factor.bundle._route_wiring import register_routes
from xtr_security_two_factor.controller import EmailCodeResendController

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

    assert services.registered(EmailCodeResendController, None).lifetime == "scoped"


@pytest.mark.parametrize("env", ["test", EMAIL_ENV])
async def test_the_resend_controller_is_built_whether_email_is_offered_or_not(env: str) -> None:
    async with await _kernel(env).boot() as booted, unit_of_work(booted.container) as scoped:
        controller = await scoped.get(EmailCodeResendController)

    assert repr(controller) == f"EmailCodeResendController(enabled={env == EMAIL_ENV})"


async def test_with_the_translation_bundle_active_a_refusal_is_translated() -> None:
    async with (
        await _kernel(TRANSLATED_ENV).boot() as booted,
        unit_of_work(booted.container) as scoped,
    ):
        controller = await scoped.get(EmailCodeResendController)

    assert controller._translator is not None
